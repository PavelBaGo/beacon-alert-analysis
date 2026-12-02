"""
Realistic background behavior of a healthy network.

Every simulated trace starts from background epochs resampled from real data
(by default the 30-day sample of the analysis repository). The resampling is a
moving-block bootstrap: contiguous blocks of epochs are drawn at random and
concatenated, which keeps the joint distribution of the per-epoch values and
their short-range autocorrelation (e.g. bursts of late attestations).

Per-epoch background quantities (fractions in [0, 1]):
    n_active      number of active validators
    nonatt        share of active validators whose attestation was not included
    pinc_source   share of *attesting* validators with an incorrect source vote
    pinc_target   same for the target vote
    pinc_head     same for the head vote
    missed        number of slots without a block (0..32)
"""

import numpy as np
import pandas as pd

from .config import DEFAULT_BACKGROUND

BACKGROUND_COLUMNS = ["n_active", "nonatt", "pinc_source", "pinc_target", "pinc_head", "missed"]


def load_background(path=DEFAULT_BACKGROUND, first_epoch=None, last_epoch=None):
    """
    Read a dataset in the format of the analysis repository and convert it to
    per-epoch background quantities. Optionally restrict it to an epoch range
    (e.g. to use the background of a given fork era from the full dataset).
    """
    df = pd.read_csv(path).sort_values("f_epoch").drop_duplicates("f_epoch")
    if first_epoch is not None:
        df = df[df["f_epoch"] >= first_epoch]
    if last_epoch is not None:
        df = df[df["f_epoch"] <= last_epoch]
    df = df.dropna(subset=["f_num_att_vals", "total_missed_slots"])

    n = df["f_num_active_vals"].to_numpy(float)
    att = df["f_num_att_vals"].to_numpy(float)
    bg = pd.DataFrame({
        "epoch": df["f_epoch"].to_numpy(),
        "n_active": n.astype(np.int64),
        "nonatt": 1 - att / n,
        "pinc_source": df["f_missing_source"].to_numpy(float) / att,
        "pinc_target": df["f_missing_target"].to_numpy(float) / att,
        "pinc_head": df["f_missing_head"].to_numpy(float) / att,
        "missed": df["total_missed_slots"].to_numpy(int),
    })
    # Same cleaning rule as the analysis code: discard inconsistent epochs.
    ok = (bg["nonatt"] >= 0) & (bg[["pinc_source", "pinc_target", "pinc_head"]] <= 1).all(axis=1)
    return bg[ok].reset_index(drop=True)


class BlockBootstrap:
    """Moving-block bootstrap of background epochs."""

    def __init__(self, background, block_length=16, n_validators=None):
        """
        n_validators: if given, every simulated epoch has this number of active
        validators (e.g. the current size of the validator set) instead of the
        number of the background epoch; the background shares are unchanged.
        """
        if len(background) < block_length:
            raise ValueError("background shorter than one block")
        self.bg = background[BACKGROUND_COLUMNS].reset_index(drop=True)
        if n_validators is not None:
            self.bg["n_active"] = int(n_validators)
        self.block_length = block_length

    def sample(self, n_epochs, rng):
        """Return n_epochs consecutive background epochs (DataFrame)."""
        n_blocks = -(-n_epochs // self.block_length)
        starts = rng.integers(0, len(self.bg) - self.block_length + 1, size=n_blocks)
        idx = (starts[:, None] + np.arange(self.block_length)[None, :]).ravel()[:n_epochs]
        return self.bg.iloc[idx].reset_index(drop=True)
