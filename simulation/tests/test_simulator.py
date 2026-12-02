"""
Consistency checks. Run with `python tests/test_simulator.py` (or pytest).

1. The vectorized rules give the same levels as the analysis code of the paper,
   on the real 30-day sample and on simulated traces with faults.
2. The online evaluator, at the last epoch of each window, gives the paper's level.
3. The sliding window, at the last epoch of each aligned window, gives the same level.
4. Confirmed levels never contradict the final level of the window.
5. A trace without faults has no protocol event, and its observed data is
   statistically close to the background.
6. Faults have the expected protocol consequences.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from beacon_sim import detectors, ground_truth  # noqa: E402
from beacon_sim.background import BlockBootstrap, load_background  # noqa: E402
from beacon_sim.config import DEFAULT_BACKGROUND, WINDOW  # noqa: E402
from beacon_sim.faults import make_fault  # noqa: E402
from beacon_sim.trace import simulate_trace  # noqa: E402

BG = load_background()
SAMPLER = BlockBootstrap(BG)


def _traces(n=16, seed=1):
    rng = np.random.default_rng(seed)
    mechs = ["validators_offline", "client_consensus_bug", "late_blocks", "proposer_outage"]
    out = []
    for i in range(n):
        m = mechs[i % len(mechs)]
        depth = [0.03, 0.1, 0.25, 0.45][(i // len(mechs)) % 4]
        f = make_fault(m, depth, onset=int(rng.integers(WINDOW, 2 * WINDOW)), duration=int(rng.integers(1, 200)))
        out.append(simulate_trace(SAMPLER, 4 * WINDOW, rng, [f]))
    return out


def _vectorized(w):
    s = detectors.safety_level(w["source_min"], w["target_min"], w["source_cv"], w["target_cv"])
    lv = detectors.liveness_level(w["head_min"], w["head_cv"], w["average_missed_slots"])
    return s, lv


def test_rules_match_paper_code_on_real_data():
    obs = pd.read_csv(DEFAULT_BACKGROUND)
    w = detectors.paper_windows(obs)
    s, lv = _vectorized(w)
    assert (s == w["safety_level"]).all() and (lv == w["liveness_level"]).all()
    assert len(w) == 60


def test_rules_match_paper_code_on_faults():
    levels = set()
    for obs, _ in _traces():
        w = detectors.paper_windows(obs)
        s, lv = _vectorized(w)
        assert (s == w["safety_level"]).all() and (lv == w["liveness_level"]).all()
        levels |= set(w["safety_level"]) | set(w["liveness_level"])
    assert levels == {1, 2, 3, 4}, levels  # all levels are exercised


def test_online_and_sliding_match_paper_at_window_end():
    for obs, _ in _traces():
        w = detectors.paper_windows(obs)
        m = detectors.epoch_metrics(obs)
        onl = detectors.online_aligned(m)
        sld = detectors.sliding(m)
        ends = np.arange(WINDOW - 1, len(onl), WINDOW)
        assert (onl["safety_confirmed"].to_numpy()[ends] == w["safety_level"]).all()
        assert (onl["liveness_confirmed"].to_numpy()[ends] == w["liveness_level"]).all()
        assert (sld["safety_sliding"].to_numpy()[ends] == w["safety_level"]).all()
        assert (sld["liveness_sliding"].to_numpy()[ends] == w["liveness_level"]).all()


def test_confirmed_levels_are_never_too_severe():
    for obs, _ in _traces():
        m = detectors.epoch_metrics(obs)
        onl = detectors.online_aligned(m)
        final = onl.groupby("window").transform("last")
        assert (onl["safety_confirmed"] >= final["safety_confirmed"]).all()
        assert (onl["liveness_confirmed"] >= final["liveness_confirmed"]).all()


def test_negative_control():
    rng = np.random.default_rng(7)
    obs, state = simulate_trace(SAMPLER, 20 * WINDOW, rng, [])
    ev = ground_truth.protocol_events(state)
    assert not ev["protocol_event"].any()
    assert ground_truth.tier(ev) == "none"
    m = detectors.epoch_metrics(obs)
    real = detectors.epoch_metrics(pd.read_csv(DEFAULT_BACKGROUND))
    for c in ("source", "target", "head"):
        assert abs(m[c].median() - real[c].median()) < 0.2, c
    assert abs(m["missed"].mean() - real["missed"].mean()) < 0.05


def test_fault_consequences():
    rng = np.random.default_rng(3)
    # 40% offline: justification fails, safety Level 1.
    obs, st = simulate_trace(SAMPLER, 3 * WINDOW, rng, [make_fault("validators_offline", 0.4, 150, 5)])
    ev = ground_truth.protocol_events(st)
    assert ev["justification_failure"].sum() == 5
    assert ground_truth.tier(ev) == "critical"
    assert detectors.paper_windows(obs)["safety_level"].min() == 1
    # Proposer outage: no effect on attestations, more missed slots.
    obs, st = simulate_trace(SAMPLER, 3 * WINDOW, rng, [make_fault("proposer_outage", 0.5, 150, 20)])
    ev = ground_truth.protocol_events(st)
    assert not ev["protocol_event"].any()
    assert obs["total_missed_slots"].iloc[150:170].mean() > 10
    # Stake-weighted ground truth: 30% of validators holding 2x the average stake.
    obs, st = simulate_trace(SAMPLER, 3 * WINDOW, rng,
                             [make_fault("validators_offline", 0.3, 150, 5, stake_ratio=2.0)])
    ev = ground_truth.protocol_events(st)
    assert ev["justification_failure"].sum() == 5  # 46% of stake offline
    m = detectors.epoch_metrics(obs)
    assert m["target"].iloc[150:155].min() > 66  # but the count-weighted metric stays above 66%


if __name__ == "__main__":
    tests = [v for k, v in dict(globals()).items() if k.startswith("test_")]
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"{len(tests)} tests passed")
