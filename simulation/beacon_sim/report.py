"""
Evaluation metrics, tables and figures.

Main outputs:
  * confusion matrix of ground-truth tier x Beacon Alert level (per window);
  * protocol events x Level 1 (per window);
  * binary detection metrics (precision, recall, false-positive rate) for
    "alert at Level <= k" against "tier >= t";
  * false alarms per day of each online detector on negative controls;
  * detection latency per mechanism and detector;
  * heatmaps of the worst level reached per mechanism, depth and duration.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from .config import EPOCH_SECONDS, EPOCHS_PER_DAY
from .ground_truth import TIER_ORDER
from .scenarios import CATALOG, UNTIL_END, depth_label

DETECTORS_LEVEL = ("confirmed", "provisional", "sliding")
TITLES = {
    "large_client_consensus_bug": "Large CL client: consensus bug",
    "large_client_crash": "Large CL client: crash",
    "minor_client_consensus_bug": "Minor CL client: consensus bug",
    "minor_client_crash": "Minor CL client: crash",
    "el_client_consensus_bug": "EL client: consensus bug",
    "el_client_crash": "EL client: crash",
    "mev_relay_outage": "MEV-relay outage",
    "staking_operator_outage": "Staking operator outage",
    "cloud_outage": "Cloud provider outage",
}
BASELINES = ("finality", "zscore")


# --------------------------------------------------------------------------- #
# Tables                                                                      #
# --------------------------------------------------------------------------- #
def confusion_tier_level(windows, level_col="level"):
    t = pd.crosstab(pd.Categorical(windows["gt_tier"], TIER_ORDER),
                    windows[level_col].astype(int), dropna=False)
    t.index.name, t.columns.name = "ground truth", level_col
    return t


def protocol_vs_level1(windows):
    rows = {}
    for gt, lvl in (("gt_justification_failure", "safety_level"),
                    ("gt_head_agreement_loss", "liveness_level")):
        y, p = windows[gt].astype(bool), windows[lvl] == 1
        rows[f"{gt} vs {lvl}=1"] = {"TP": int((y & p).sum()), "FN": int((y & ~p).sum()),
                                    "FP": int((~y & p).sum()), "TN": int((~y & ~p).sum())}
    return pd.DataFrame(rows).T


def binary_metrics(windows, positive_tiers, max_level, level_col="level"):
    y = windows["gt_tier"].isin(positive_tiers)
    p = windows[level_col] <= max_level
    tp, fp = int((y & p).sum()), int((~y & p).sum())
    fn, tn = int((y & ~p).sum()), int((~y & ~p).sum())
    neg = windows["gt_tier"] == "none"
    return {
        "positives": f"tier in {sorted(positive_tiers, key=TIER_ORDER.index)}",
        "alert": f"level <= {max_level}",
        "TP": tp, "FP": fp, "FN": fn, "TN": tn,
        "precision": tp / (tp + fp) if tp + fp else np.nan,
        "recall": tp / (tp + fn) if tp + fn else np.nan,
        "FPR (fault-free windows)": float((p & neg).sum() / neg.sum()) if neg.sum() else np.nan,
    }


def binary_table(windows):
    specs = [({"critical"}, 1), ({"major", "critical"}, 2), ({"moderate", "major", "critical"}, 2),
             ({"minor", "moderate", "major", "critical"}, 3)]
    return pd.DataFrame([binary_metrics(windows, t, k) for t, k in specs])


def false_alarms(traces):
    """Alarm onsets per day on negative-control traces, per detector."""
    neg = traces[traces["kind"] == "negative"]
    days = neg["n_epochs"].sum() / EPOCHS_PER_DAY
    rows = []
    for d in DETECTORS_LEVEL:
        for k in (1, 2, 3):
            rows.append({"detector": f"{d} (level <= {k})",
                         "alarms per day": neg[f"alarms_{d}_L{k}"].sum() / days})
    for b in BASELINES:
        rows.append({"detector": b, "alarms per day": neg[f"alarms_{b}"].sum() / days})
    return pd.DataFrame(rows)


def detection_by_tier(traces):
    """Share of fault traces detected (non-pre-existing) by each detector, per ground-truth tier."""
    f = traces[traces["kind"] != "negative"]
    cols = {}
    for d in DETECTORS_LEVEL:
        for k in (1, 2):
            ok = f[f"lat_{d}_L{k}"].notna() & ~f[f"pre_{d}_L{k}"]
            cols[f"{d} L<={k}"] = ok.groupby(f["gt_tier"]).mean()
    for b in BASELINES:
        ok = f[f"lat_{b}"].notna() & ~f[f"pre_{b}"]
        cols[b] = ok.groupby(f["gt_tier"]).mean()
    out = pd.DataFrame(cols)
    out.insert(0, "traces", f.groupby("gt_tier").size())
    return out.reindex([t for t in TIER_ORDER if t in out.index])


def latency_table(traces, k=2, by="scenario"):
    """Median / P90 detection latency (minutes) per scenario, for traces at tier major or critical."""
    f = traces[(traces["kind"] != "negative") & traces["gt_tier"].isin(["major", "critical"])]
    rows = []
    for mech, g in f.groupby(by):
        row = {by: mech, "traces": len(g)}
        for d in DETECTORS_LEVEL:
            lat = g.loc[~g[f"pre_{d}_L{k}"], f"lat_{d}_L{k}"].dropna() * EPOCH_SECONDS / 60
            row[f"{d} detected"] = len(lat) / len(g)
            row[f"{d} median (min)"] = lat.median()
            row[f"{d} P90 (min)"] = lat.quantile(0.9) if len(lat) else np.nan
        for b in BASELINES:
            lat = g.loc[~g[f"pre_{b}"], f"lat_{b}"].dropna() * EPOCH_SECONDS / 60
            row[f"{b} detected"] = len(lat) / len(g)
            row[f"{b} median (min)"] = lat.median()
        rows.append(row)
    return pd.DataFrame(rows)


def _lat_min(g, d, k):
    col, pre = (f"lat_{d}_L{k}", f"pre_{d}_L{k}") if d in DETECTORS_LEVEL else (f"lat_{d}", f"pre_{d}")
    return g.loc[~g[pre], col].dropna() * EPOCH_SECONDS / 60, g[col].notna() & ~g[pre]


def scenario_table(traces):
    """Outcome of each realistic scenario, per affected share (all durations pooled)."""
    f = traces[traces["kind"] == "scenario"]
    order = {s.name: i for i, s in enumerate(CATALOG)}
    rows = []
    for (sc, depth), g in sorted(f.groupby(["scenario", "depth"]), key=lambda x: (order.get(x[0][0], 99), x[0][1])):
        row = {"scenario": sc, "share": depth_label(sc, depth), "traces": len(g),
               "critical (protocol)": (g["gt_tier"] == "critical").mean()}
        for lvl in (1, 2, 3, 4):
            row[f"worst L{lvl}"] = (g["worst_level"] == lvl).mean()
        for d in ("confirmed", "sliding"):
            lat, ok = _lat_min(g, d, 2)
            row[f"{d} L<=2 detected"] = ok.mean()
            row[f"{d} L<=2 median (min)"] = lat.median()
        rows.append(row)
    return pd.DataFrame(rows)


def scenario_by_duration(traces):
    """Worst level (median over repetitions) per scenario, share and duration."""
    order = {s.name: i for i, s in enumerate(CATALOG)}
    f = traces[traces["kind"] == "scenario"].copy()
    f = f.assign(_o=f["scenario"].map(order)).sort_values(["_o", "depth", "duration"])
    f["share"] = [depth_label(s, d) for s, d in zip(f["scenario"], f["depth"])]
    f["duration"] = f["duration"].replace(UNTIL_END, "until end")
    t = f.pivot_table(index=["scenario", "share"], columns="duration", values="worst_level",
                      aggfunc="median", sort=False)
    idx = list(dict.fromkeys(zip(f["scenario"], f["share"])))
    return t.reindex(pd.MultiIndex.from_tuples(idx, names=t.index.names))


# --------------------------------------------------------------------------- #
# Figures                                                                     #
# --------------------------------------------------------------------------- #
def heatmaps(traces, out_dir, value="worst_level", kind="scenario", filename="heatmap_scenarios.png"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.patches  # noqa: F401
    import matplotlib.pyplot as plt

    f = traces[(traces["kind"] == kind) & (traces["duration"] != UNTIL_END)]
    if f.empty:
        return None
    order = [s.name for s in CATALOG]
    mechs = sorted(f["scenario"].unique(), key=lambda m: (order.index(m) if m in order else 99, m))
    ncols = min(3, len(mechs))
    nrows = -(-len(mechs) // ncols)
    fig, axes = plt.subplots(nrows, ncols, figsize=(4.4 * ncols, 3.6 * nrows), squeeze=False)
    for ax in axes.ravel()[len(mechs):]:
        ax.axis("off")
    cmap = matplotlib.colors.ListedColormap(["#c0392b", "#e67e22", "#f1c40f", "#27ae60"])
    for ax, mech in zip(axes.ravel(), mechs):
        g = f[f["scenario"] == mech]
        piv = g.pivot_table(index="depth", columns="duration", values=value, aggfunc="median")
        ax.imshow(piv.values, origin="lower", aspect="auto", cmap=cmap, vmin=0.5, vmax=4.5)
        ax.set_xticks(range(piv.shape[1]), piv.columns, fontsize=7)
        ax.set_yticks(range(piv.shape[0]), [depth_label(mech, d) for d in piv.index], fontsize=7)
        ax.set_xlabel("duration (epochs)")
        ax.set_ylabel("depth" if kind != "scenario" else
                      "share of failed proposals" if "relay" in mech else "share of validators")
        ax.set_title(TITLES.get(mech, mech.replace("sweep:", "").replace("_", " ")), fontsize=10)
        for i in range(piv.shape[0]):
            for j in range(piv.shape[1]):
                ax.text(j, i, f"{piv.values[i, j]:.0f}", ha="center", va="center", fontsize=7)
    handles = [matplotlib.patches.Patch(color=c, label=f"Level {i + 1}") for i, c in enumerate(cmap.colors)]
    fig.legend(handles=handles, loc="lower center", ncol=4, fontsize=9, frameon=False)
    fig.suptitle("Worst Beacon Alert level reached (median over repetitions)", fontsize=11)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    p = Path(out_dir) / filename
    fig.savefig(p, dpi=150)
    plt.close(fig)
    return p


def latency_plot(traces, out_dir, k=2):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    f = traces[(traces["kind"] != "negative") & traces["gt_tier"].isin(["major", "critical"])]
    fig, ax = plt.subplots(figsize=(6, 3.8))
    for d in DETECTORS_LEVEL + BASELINES:
        col = f"lat_{d}_L{k}" if d in DETECTORS_LEVEL else f"lat_{d}"
        pre = f"pre_{d}_L{k}" if d in DETECTORS_LEVEL else f"pre_{d}"
        lat = (f.loc[~f[pre], col].dropna() * EPOCH_SECONDS / 60).sort_values()
        if len(lat):
            ax.step(lat, np.arange(1, len(lat) + 1) / len(f), where="post", label=d)
    ax.set_xscale("log")
    ax.set_xlabel("time from fault onset to alert (minutes)")
    ax.set_ylabel("share of major/critical faults detected")
    ax.set_title(f"Detection latency (Beacon Alert level <= {k})", fontsize=10)
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    p = Path(out_dir) / "latency_cdf.png"
    fig.savefig(p, dpi=150)
    plt.close(fig)
    return p


# --------------------------------------------------------------------------- #
# Summary                                                                     #
# --------------------------------------------------------------------------- #
def _md(df, floatfmt=".3f"):
    """Markdown table without extra dependencies."""
    df = df.reset_index() if not isinstance(df.index, pd.RangeIndex) else df

    def fmt(v):
        if isinstance(v, (float, np.floating)):
            return "" if np.isnan(v) else format(v, floatfmt)
        return str(v)

    head = "| " + " | ".join(str(c) for c in df.columns) + " |"
    sep = "|" + "|".join("---" for _ in df.columns) + "|"
    rows = ["| " + " | ".join(fmt(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join([head, sep] + rows)


def write_summary(windows, traces, out_dir, config_text=""):
    out = Path(out_dir)
    parts = ["# Beacon Alert System: simulation results", "", config_text, ""]
    parts += ["## Traces", "", _md(traces.groupby(["kind", "gt_tier"]).size().rename("traces").to_frame()), ""]
    if (traces["kind"] == "scenario").any():
        parts += ["## Realistic scenarios", "",
                  "Share of traces per worst level reached (all durations pooled), and detection at "
                  "Level <= 2 by the online detectors.", "",
                  _md(scenario_table(traces), ".2f"), "",
                  "Worst level reached (median over repetitions) per duration in epochs "
                  "(1 epoch = 6.4 min, 112 epochs = 12 h):", "",
                  _md(scenario_by_duration(traces), ".0f"), ""]
    parts += ["## Ground-truth tier x Beacon Alert level (per window, retrospective)", "",
              _md(confusion_tier_level(windows)), ""]
    parts += ["Safety only:", "", _md(confusion_tier_level(windows, "safety_level")), ""]
    parts += ["Liveness only:", "", _md(confusion_tier_level(windows, "liveness_level")), ""]
    parts += ["## Protocol events x Level 1 (per window)", "", _md(protocol_vs_level1(windows)), ""]
    parts += ["## Binary detection metrics (per window)", "", _md(binary_table(windows)), ""]
    parts += ["## Detection rate per ground-truth tier (per trace, online detectors)", "",
              _md(detection_by_tier(traces)), ""]
    parts += ["## Detection latency, level <= 2, major and critical faults", "",
              _md(latency_table(traces), ".1f"), ""]
    parts += ["## False alarms on negative controls", "", _md(false_alarms(traces)), ""]
    (out / "summary.md").write_text("\n".join(parts))
    return out / "summary.md"
