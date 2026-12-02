"""
Generation of a simulated trace.

A trace is a sequence of epochs made of resampled background epochs plus the
effects of zero or more faults. It is returned in two forms:

* ``observed``: a DataFrame with exactly the columns of the dataset of the
  analysis repository (f_epoch, f_num_att_vals, f_missing_*, ...), so that it
  can be processed by the code of the paper without any change;
* ``state``: the hidden per-epoch state of the simulation (affected shares by
  validator count and by stake), from which the ground truth is computed.

Combination of background and fault, per epoch (independent failures):
    nonatt     = 1 - (1 - nonatt_bg) * (1 - off)
    pinc_x     = 1 - (1 - pinc_x_bg) * (1 - wrong_x / (1 - off))
    N_att      = round(N_active * (1 - nonatt))
    M_x        = round(N_att * pinc_x)
    missed     = missed_bg + Binomial(32 - missed_bg, p_miss)
"""

import numpy as np
import pandas as pd

from .config import EPOCH_SECONDS, SLOTS_PER_EPOCH
from .faults import Effects

# Arbitrary origin of the simulated epochs (any value works with the analysis code).
FIRST_EPOCH = 1_000_000
GENESIS = 1606824023  # Beacon Chain genesis (Unix time), for realistic timestamps


def simulate_trace(sampler, n_epochs, rng, faults=()):
    """
    Parameters
    ----------
    sampler : background.BlockBootstrap
    n_epochs : int
    rng : numpy.random.Generator
    faults : iterable of faults (``faults.py``), possibly empty (negative control)

    Returns
    -------
    observed, state : DataFrames with one row per epoch
    """
    bg = sampler.sample(n_epochs, rng)
    eff = Effects.zeros(n_epochs)
    for f in faults:
        eff = eff.combine(f.effects(n_epochs))

    n = bg["n_active"].to_numpy(np.int64)
    off = np.clip(eff.off, 0, 1)
    nonatt = 1 - (1 - bg["nonatt"].to_numpy()) * (1 - off)
    att_share = np.where(off < 1, 1 - off, 1.0)
    n_att = np.rint(n * (1 - nonatt)).astype(np.int64)

    missing = {}
    for x, wrong in (("source", eff.wrong_s), ("target", eff.wrong_t), ("head", eff.wrong_h)):
        w = np.clip(wrong / att_share, 0, 1)
        pinc = 1 - (1 - bg[f"pinc_{x}"].to_numpy()) * (1 - w)
        missing[x] = np.rint(n_att * pinc).astype(np.int64)

    missed_bg = bg["missed"].to_numpy(int)
    extra = rng.binomial(SLOTS_PER_EPOCH - missed_bg, np.clip(eff.p_miss, 0, 1))
    missed = missed_bg + extra

    epochs = FIRST_EPOCH + np.arange(n_epochs)
    observed = pd.DataFrame({
        "f_num_att_vals": n_att,
        "f_epoch": epochs,
        "f_timestamp": GENESIS + epochs * EPOCH_SECONDS,
        "f_missing_source": missing["source"],
        "f_missing_target": missing["target"],
        "f_missing_head": missing["head"],
        "f_num_active_vals": n,
        "f_num_slashed_vals": 0,
        "total_missed_slots": missed,
    })

    state = pd.DataFrame({
        "epoch": epochs,
        "bg_nonatt": bg["nonatt"].to_numpy(),
        "bg_pinc_source": bg["pinc_source"].to_numpy(),
        "bg_pinc_target": bg["pinc_target"].to_numpy(),
        "bg_pinc_head": bg["pinc_head"].to_numpy(),
        "off": off,
        "wrong_s": eff.wrong_s,
        "wrong_t": eff.wrong_t,
        "wrong_h": eff.wrong_h,
        "p_miss": eff.p_miss,
        "extra_missed": extra,
        "fault_active": (off + eff.wrong_s + eff.wrong_t + eff.wrong_h + eff.p_miss) > 0,
    })
    state.attrs["stake_ratio"] = eff.stake_ratio
    return observed, state
