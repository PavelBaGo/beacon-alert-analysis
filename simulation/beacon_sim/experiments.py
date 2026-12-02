"""
Experiment design and execution.

Each trace has N_WINDOWS aligned half-day windows. The first window is a clean
warm-up (needed by the z-score baseline). The fault starts at a random epoch of
the second window, so that it can fall anywhere relative to window boundaries,
and lasts `duration` epochs.

For every trace we record:
  * window level: ground truth and paper classification of every window;
  * trace level: ground truth of the whole trace, worst level reached, and the
    detection latency of each detector for each alert level.

Latency (in epochs) is measured from the start of the fault to the moment the
alert can be raised: first epoch e >= onset at which the detector is at the
given level or worse, plus DATA_LAG (the data of epoch e is final two epochs
after e starts). If the detector was already at that level in the epoch before
the onset (because of background behavior), the detection is marked as
pre-existing and excluded from latency statistics.
"""

import itertools

import numpy as np
import pandas as pd

from . import detectors, ground_truth
from .config import DATA_LAG, WINDOW
from .faults import make_fault
from .scenarios import CATALOG, UNTIL_END
from .trace import simulate_trace

N_WINDOWS = 5
N_EPOCHS = N_WINDOWS * WINDOW

DEFAULT_GRID = {
    "validators_offline": [0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5],
    "client_consensus_bug": [0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.4],
    "late_blocks": [0.02, 0.05, 0.1, 0.2, 0.4, 0.6, 0.8],
    "proposer_outage": [0.02, 0.05, 0.1, 0.2, 0.4, 0.6],
}
DEFAULT_DURATIONS = [1, 2, 4, 8, 16, 32, 64, 128, 256]

# Detectors evaluated online: name -> function(per-epoch frame) -> boolean alert per epoch for level k.
ALERT_LEVELS = (1, 2, 3)


def _first_alert(alert, onset):
    """(latency in epochs, pre-existing flag) of a boolean alert series."""
    pre = bool(onset > 0 and alert[onset - 1])
    idx = np.flatnonzero(alert[onset:])
    if len(idx) == 0:
        return np.nan, pre
    return float(idx[0] + DATA_LAG), pre


def run_trace(sampler, rng, fault=None, trace_id=0, meta=None):
    """Simulate one trace and evaluate all detectors. Returns (window_rows, trace_row)."""
    faults = [fault] if fault is not None else []
    observed, state = simulate_trace(sampler, N_EPOCHS, rng, faults)
    events = ground_truth.protocol_events(state)
    metrics = detectors.epoch_metrics(observed)

    # Retrospective classification with the code of the paper.
    win = detectors.paper_windows(observed)
    truth_w = ground_truth.window_truth(events)
    win = truth_w.merge(win, on="window", how="left")
    win["level"] = win[["safety_level", "liveness_level"]].min(axis=1)
    meta = dict(meta or {})
    for k, v in meta.items():
        win[k] = v
    win["trace_id"] = trace_id

    row = {"trace_id": trace_id, **meta, **ground_truth.trace_truth(events),
           "worst_safety": int(win["safety_level"].min()),
           "worst_liveness": int(win["liveness_level"].min())}
    row["worst_level"] = min(row["worst_safety"], row["worst_liveness"])

    # Online detectors.
    onl = detectors.online_aligned(metrics)
    sld = detectors.sliding(metrics)
    combined = {
        "confirmed": np.minimum(onl["safety_confirmed"], onl["liveness_confirmed"]).to_numpy(),
        "provisional": np.minimum(onl["safety_provisional"], onl["liveness_provisional"]).to_numpy(),
        "sliding": np.where(sld["safety_sliding"] > 0,
                            np.minimum(sld["safety_sliding"], sld["liveness_sliding"]), 9).astype(int),
    }
    baselines = {"finality": detectors.finality_monitor(events),
                 "zscore": detectors.zscore_monitor(metrics)}

    # Negative controls have no onset: use the start of window 1, as for faults.
    onset = fault.onset if fault is not None else WINDOW
    row["onset"] = onset
    for name, lvl in combined.items():
        for k in ALERT_LEVELS:
            lat, pre = _first_alert(lvl <= k, onset)
            row[f"lat_{name}_L{k}"], row[f"pre_{name}_L{k}"] = lat, pre
    for name, alert in baselines.items():
        lat, pre = _first_alert(alert, onset)
        row[f"lat_{name}"], row[f"pre_{name}"] = lat, pre

    # Alarm onsets per detector over the whole trace (for false-alarm rates).
    for name, lvl in combined.items():
        for k in ALERT_LEVELS:
            a = (lvl <= k).astype(int)
            row[f"alarms_{name}_L{k}"] = int(np.sum(np.diff(np.r_[0, a]) == 1))
    for name, alert in baselines.items():
        a = alert.astype(int)
        row[f"alarms_{name}"] = int(np.sum(np.diff(np.r_[0, a]) == 1))
    row["n_epochs"] = N_EPOCHS
    return win, row


def run_grid(sampler, grid=None, durations=None, reps=3, n_negative=200, seed=0,
             extra_scenarios=(), progress=True, scenarios=None):
    """
    Run the full experiment:
      * every realistic scenario of the catalog (``scenarios.py``) x depth x duration x reps;
      * optionally, a generic sweep of the mechanisms (`grid`, e.g. DEFAULT_GRID), as a
        sensitivity analysis over the whole range of depths;
      * `n_negative` negative controls and optional extra (name, fault-builder) scenarios.
    Returns (windows, traces) DataFrames.
    """
    durations = durations or DEFAULT_DURATIONS
    root = np.random.SeedSequence(seed)

    jobs = []
    for sc in (scenarios if scenarios is not None else CATALOG):
        for depth, dur, rep in itertools.product(sc.depths, sc.durations or durations, range(reps)):
            jobs.append(("scenario", sc, depth, dur, rep))
    for mech, depths in (grid or {}).items():
        for depth, dur, rep in itertools.product(depths, durations, range(reps)):
            jobs.append(("fault", mech, depth, dur, rep))
    for i in range(n_negative):
        jobs.append(("negative", "none", 0.0, 0, i))
    for name, builder in extra_scenarios:
        for rep in range(reps):
            jobs.append(("extra", name, builder, None, rep))

    seeds = root.spawn(len(jobs))
    windows, traces = [], []
    for tid, (job, ss) in enumerate(zip(jobs, seeds)):
        rng = np.random.default_rng(ss)
        kind, mech, depth, dur, rep = job
        if kind == "scenario":
            sc = mech
            onset = int(rng.integers(WINDOW, 2 * WINDOW))
            d = N_EPOCHS - onset if dur == UNTIL_END else dur
            fault = make_fault(sc.mechanism, depth, onset, d)
            meta = dict(kind=kind, scenario=sc.name, mechanism=sc.mechanism, depth=depth,
                        duration=dur, rep=rep)
        elif kind == "fault":
            onset = int(rng.integers(WINDOW, 2 * WINDOW))
            fault = make_fault(mech, depth, onset, dur)
            meta = dict(kind=kind, scenario=f"sweep:{mech}", mechanism=mech, depth=depth,
                        duration=dur, rep=rep)
        elif kind == "negative":
            fault, meta = None, dict(kind=kind, scenario="none", mechanism="none", depth=0.0,
                                     duration=0, rep=rep)
        else:
            onset = int(rng.integers(WINDOW, 2 * WINDOW))
            fault = depth(onset)  # builder
            meta = dict(kind=kind, scenario=mech, mechanism=mech, depth=fault.depth(),
                        duration=fault.duration, rep=rep)
        w, r = run_trace(sampler, rng, fault, trace_id=tid, meta=meta)
        windows.append(w)
        traces.append(r)
        if progress and (tid + 1) % 200 == 0:
            print(f"  {tid + 1}/{len(jobs)} traces")
    return pd.concat(windows, ignore_index=True), pd.DataFrame(traces)
