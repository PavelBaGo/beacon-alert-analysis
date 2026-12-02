"""
Ground truth, computed from the hidden state of the simulation BEFORE and
independently of any classification.

1. Protocol events (per epoch), computed on STAKE, as the protocol does:
     justification_failure   correct target votes < 2/3 of the active stake
                             (Casper-FFG: the checkpoint cannot be justified)
     head_agreement_loss     correct head votes < 1/2 of the active stake
                             (LMD-GHOST: no majority on the head of the chain)
     finality_delay          length of the longest run of epochs without
                             justification (0 if none); finality is delayed by
                             at least that many epochs.

2. Severity tier (per window and per trace), from the impact of the fault:
     none        no fault active
     critical    at least one protocol event
     major       peak impact >= TIERS['major']
     moderate    peak impact >= TIERS['moderate']
     minor       otherwise
   where the impact of an epoch is the largest of the shares of the network
   affected by the fault: validators that fail their target vote, validators
   that fail their head vote, and proposals missed because of the fault. The
   tier boundaries are a modeling choice of the evaluation, unrelated to the
   thresholds of the Beacon Alert System; results are also reported per
   mechanism, depth and duration so that they do not depend on this choice.
"""

import numpy as np
import pandas as pd

from .config import HEAD_MAJORITY, JUSTIFICATION_QUORUM, SLOTS_PER_EPOCH, WINDOW

TIERS = {"moderate": 0.05, "major": 0.20}
TIER_ORDER = ["none", "minor", "moderate", "major", "critical"]


def _stake_share(count_share, ratio):
    """Stake share of a group holding `count_share` of the validators with relative balance `ratio`."""
    return count_share * ratio / (count_share * ratio + (1 - count_share))


def protocol_events(state):
    """Per-epoch correct-stake shares and protocol events."""
    r = state.attrs.get("stake_ratio", 1.0)
    out = pd.DataFrame({"epoch": state["epoch"]})
    for x, wrong in (("source", "wrong_s"), ("target", "wrong_t"), ("head", "wrong_h")):
        affected = np.clip(state["off"] + state[wrong], 0, 1)
        s = _stake_share(affected, r)
        out[f"{x}_stake_correct"] = (1 - s) * (1 - state["bg_nonatt"]) * (1 - state[f"bg_pinc_{x}"])
    out["justification_failure"] = out["target_stake_correct"] < JUSTIFICATION_QUORUM
    out["head_agreement_loss"] = out["head_stake_correct"] < HEAD_MAJORITY
    out["protocol_event"] = out["justification_failure"] | out["head_agreement_loss"]

    affected_t = np.clip(state["off"] + state["wrong_t"], 0, 1)
    affected_h = np.clip(state["off"] + state["wrong_h"], 0, 1)
    out["impact"] = np.maximum.reduce([affected_t, affected_h, state["p_miss"]])
    out["impact"] = np.where(state["fault_active"], out["impact"], 0.0)
    out["fault_active"] = state["fault_active"].to_numpy()
    return out


def longest_run(mask):
    best = cur = 0
    for v in mask:
        cur = cur + 1 if v else 0
        best = max(best, cur)
    return best


def tier(events):
    """Severity tier of a set of epochs (rows of `protocol_events`)."""
    if not events["fault_active"].any():
        return "none"
    if events["protocol_event"].any():
        return "critical"
    peak = events["impact"].max()
    if peak >= TIERS["major"]:
        return "major"
    if peak >= TIERS["moderate"]:
        return "moderate"
    return "minor"


def window_truth(events, window=WINDOW):
    """Ground truth of each aligned window of the trace."""
    rows = []
    for w, start in enumerate(range(0, len(events) - window + 1, window)):
        ev = events.iloc[start:start + window]
        rows.append({
            "window": w,
            "gt_tier": tier(ev),
            "gt_justification_failure": bool(ev["justification_failure"].any()),
            "gt_head_agreement_loss": bool(ev["head_agreement_loss"].any()),
            "gt_finality_delay": longest_run(ev["justification_failure"]),
            "gt_peak_impact": float(ev["impact"].max()),
            "gt_fault_epochs": int(ev["fault_active"].sum()),
        })
    return pd.DataFrame(rows)


def trace_truth(events):
    return {
        "gt_tier": tier(events),
        "gt_justification_failure": bool(events["justification_failure"].any()),
        "gt_head_agreement_loss": bool(events["head_agreement_loss"].any()),
        "gt_finality_delay": longest_run(events["justification_failure"]),
        "gt_peak_impact": float(events["impact"].max()),
    }
