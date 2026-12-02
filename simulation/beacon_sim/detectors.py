"""
Detectors evaluated on the simulated traces.

1. ``paper_windows``: the Beacon Alert System exactly as in the paper, i.e. the
   functions of the ``beacon_alert`` package applied to completed, aligned
   half-day windows (retrospective classification).

2. ``online_aligned``: the real-time use of Section 6.3 with aligned windows.
   At every epoch, two quantities are computed for the window in progress:
     * the CONFIRMED level: the most severe level that is already certain,
       using only monotonic statistics (minimum correctness and the running
       count of missed slots), and the final level once the window is complete;
     * the PROVISIONAL level: the rules applied to the elapsed part of the
       window, including the CV (not final until the window is complete).

3. ``sliding``: the rules applied at every epoch to the last 112 epochs.

4. Baselines:
     * ``finality_monitor``: alerts only when a checkpoint is not justified,
       which is what finality-based notifications of explorers provide;
     * ``zscore_monitor``: per-epoch rolling z-score on target correctness,
       head correctness and missed slots (single-metric anomaly detector).

The vectorized rules (``safety_level``, ``liveness_level``) use the thresholds
of the analysis code and are checked against it in ``tests/``.
"""

import warnings

import numpy as np
import pandas as pd

from .config import LIVENESS, SAFETY, WINDOW

from beacon_alert import preprocessing as _pre  # noqa: E402  (path set in config)
from beacon_alert.metrics import group_epochs_granularity  # noqa: E402
from beacon_alert.alert_levels import safety_alert_level, liveness_alert_level  # noqa: E402


# --------------------------------------------------------------------------- #
# Rules                                                                        #
# --------------------------------------------------------------------------- #
def safety_level(smin, tmin, scv, tcv, th=SAFETY):
    """Vectorized safety rules (L1, then L4, then L2, otherwise L3)."""
    low = np.minimum(smin, tmin)
    lvl = np.full(np.shape(low), 3)
    lvl = np.where((scv > th["cv_bound"]) | (tcv > th["cv_bound"]), 2, lvl)
    lvl = np.where(low > th["min_bound"], 4, lvl)
    lvl = np.where(low < th["l1_bound"], 1, lvl)
    return lvl


def liveness_level(hmin, hcv, ams, th=LIVENESS):
    """Vectorized liveness rules (L1, then L2, then L4, otherwise L3)."""
    lvl = np.full(np.shape(hmin), 3)
    lvl = np.where((hmin > th["min_bound"]) & (ams <= th["ams_low"]), 4, lvl)
    lvl = np.where((hcv > th["cv_bound"]) | (ams > th["ams_high"]), 2, lvl)
    lvl = np.where(hmin < th["l1_bound"], 1, lvl)
    return lvl


# --------------------------------------------------------------------------- #
# Per-epoch metrics                                                            #
# --------------------------------------------------------------------------- #
def epoch_metrics(observed):
    """Per-epoch correctness (same formula and rounding as the analysis code) and missed slots."""
    n = observed["f_num_active_vals"].to_numpy(float)
    att = observed["f_num_att_vals"].to_numpy(float)
    out = {"epoch": observed["f_epoch"].to_numpy()}
    for x in ("source", "target", "head"):
        m = observed[f"f_missing_{x}"].to_numpy(float)
        out[x] = (1 - np.round((n - att + m) / n, 5)) * 100
    out["missed"] = observed["total_missed_slots"].to_numpy(int)
    return pd.DataFrame(out)


# --------------------------------------------------------------------------- #
# 1. Paper classifier on completed windows (code of the paper)                 #
# --------------------------------------------------------------------------- #
def paper_windows(observed):
    """Run the per-epoch preprocessing and the window classification of the analysis code."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        em = _pre.process_epoch_metrics(observed[_pre.EPOCH_METRICS_COLUMNS].copy())
        em = _pre.drop_duplicates(em)
        em = _pre.calculate_correctness_percentages(em)
        em = _pre.drop_wrong_values(em)
        ms = _pre.preprocess_df_missed_slots(observed[_pre.MISSED_SLOTS_COLUMNS].copy())
        em = _pre.merge_missed_slots_attestations(ms, em)
        w = group_epochs_granularity(em, WINDOW)
        w = safety_alert_level(w)
        w = liveness_alert_level(w)
    w = w.rename(columns={"time_periods": "window"})
    return w[["window", "first_epoch", "last_epoch", "source_min", "target_min", "head_min",
              "source_cv", "target_cv", "head_cv", "average_missed_slots",
              "safety_level", "safety_trigger", "liveness_level", "liveness_trigger"]].reset_index(drop=True)


# --------------------------------------------------------------------------- #
# 2. Online evaluation with aligned windows                                    #
# --------------------------------------------------------------------------- #
def _running_cv(x):
    """CV (%) of x[:k+1] for every k (sample std, ddof = 1); NaN for k = 0."""
    k = np.arange(1, len(x) + 1)
    s1, s2 = np.cumsum(x), np.cumsum(x * x)
    mean = s1 / k
    with np.errstate(invalid="ignore", divide="ignore"):
        var = (s2 - s1 * s1 / k) / (k - 1)
        cv = np.sqrt(np.maximum(var, 0)) / mean * 100
    cv[0] = np.nan
    return cv


def online_aligned(metrics, window=WINDOW):
    """
    Confirmed and provisional safety/liveness levels at every epoch, for aligned windows.
    Epochs after the last complete window are ignored.
    """
    n_win = len(metrics) // window
    cols = {k: [] for k in ("safety_confirmed", "liveness_confirmed",
                            "safety_provisional", "liveness_provisional")}
    for w in range(n_win):
        m = metrics.iloc[w * window:(w + 1) * window]
        s, t, h = (m[c].to_numpy() for c in ("source", "target", "head"))
        miss = m["missed"].to_numpy()
        smin, tmin, hmin = (np.minimum.accumulate(v) for v in (s, t, h))
        low = np.minimum(smin, tmin)
        scv, tcv, hcv = _running_cv(s), _running_cv(t), _running_cv(h)
        cum_miss = np.cumsum(miss)
        k = np.arange(1, window + 1)

        # Provisional: rules on the elapsed part of the window.
        s_prov = safety_level(smin, tmin, scv, tcv)
        l_prov = liveness_level(hmin, hcv, cum_miss / k)

        # Confirmed: what is already certain (monotonic statistics).
        s_conf = np.where(low < SAFETY["l1_bound"], 1,
                          np.where(low <= SAFETY["min_bound"], 3, 4))
        l_conf = np.where(hmin < LIVENESS["l1_bound"], 1,
                          np.where(cum_miss > LIVENESS["ams_high"] * window, 2,
                                   np.where((hmin <= LIVENESS["min_bound"]) |
                                            (cum_miss > LIVENESS["ams_low"] * window), 3, 4)))
        # At the end of the window, the full classification is final.
        s_conf[-1], l_conf[-1] = s_prov[-1], l_prov[-1]

        cols["safety_confirmed"].append(s_conf)
        cols["liveness_confirmed"].append(l_conf)
        cols["safety_provisional"].append(s_prov)
        cols["liveness_provisional"].append(l_prov)

    out = pd.DataFrame({k: np.concatenate(v) if v else np.array([], int) for k, v in cols.items()})
    out.insert(0, "epoch", metrics["epoch"].to_numpy()[:n_win * window])
    out.insert(1, "window", np.repeat(np.arange(n_win), window))
    return out


# --------------------------------------------------------------------------- #
# 3. Sliding window                                                            #
# --------------------------------------------------------------------------- #
def sliding(metrics, window=WINDOW):
    """Levels of the last `window` epochs at every epoch (NaN-free from epoch window - 1 on)."""
    r = {c: metrics[c].rolling(window) for c in ("source", "target", "head")}
    cv = {c: r[c].std() / r[c].mean() * 100 for c in r}
    mn = {c: r[c].min() for c in r}
    ams = metrics["missed"].rolling(window).mean()
    out = pd.DataFrame({"epoch": metrics["epoch"]})
    ok = ams.notna().to_numpy()
    s = safety_level(mn["source"], mn["target"], cv["source"], cv["target"])
    lv = liveness_level(mn["head"], cv["head"], ams)
    out["safety_sliding"] = np.where(ok, s, 0)
    out["liveness_sliding"] = np.where(ok, lv, 0)
    return out  # level 0 = not available yet


# --------------------------------------------------------------------------- #
# 4. Baselines                                                                 #
# --------------------------------------------------------------------------- #
def finality_monitor(events):
    """Alert (True) at every epoch whose checkpoint is not justified."""
    return events["justification_failure"].to_numpy()


def zscore_monitor(metrics, z=4.0, history=WINDOW):
    """
    Alert when target or head correctness falls more than `z` standard deviations
    below, or missed slots rise more than `z` standard deviations above, their
    mean over the previous `history` epochs.
    """
    alert = np.zeros(len(metrics), bool)
    for col, sign in (("target", -1), ("head", -1), ("missed", 1)):
        x = metrics[col].astype(float)
        mu = x.rolling(history).mean().shift(1)
        sd = x.rolling(history).std().shift(1).replace(0, np.nan)
        score = sign * (x - mu) / sd
        alert |= (score > z).fillna(False).to_numpy()
    return alert
