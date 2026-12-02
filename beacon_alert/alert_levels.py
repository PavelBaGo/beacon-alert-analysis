"""
Beacon Alert System: alert levels and threshold derivation.

Each half-day window (or critical period) receives a safety level and a liveness
level, from 1 (most severe) to 4 (normal). The rules are evaluated in order, so
every window receives exactly one level.

Safety levels (lowest_min = min(source_min, target_min))
    Level 1   lowest_min < 2/3 (66.67 %)                (two-thirds supermajority, Casper FFG)
    Level 4   lowest_min > 95 %
    Level 2   source_cv > 3 % or target_cv > 3 %
    Level 3   otherwise

Liveness levels (AMS = average missed slots per epoch)
    Level 1   head_min < 50 %                           (majority, LMD-GHOST)
    Level 2   head_cv > 4.5 % or AMS > 2
    Level 4   head_min > 88 % and AMS <= 0.8
    Level 3   otherwise

Every alert is reported with the metric(s) that triggered it (`*_trigger`
columns). For liveness critical periods, a type is also given:
4 = Level 1, 3 = Level 2 with AMS > 2, 2 = other Level 2, 1 = Level 3.

How the thresholds are derived (see `threshold_diagnostics`)
    2/3 and 50 %    protocol bounds (not derived from the data);
    95 % and 88 %   1st percentile of the per-epoch source/target and head correctness;
    3 % (CV)        CV of a 112-epoch window where a single epoch drops to 2/3
                    while the others stay at the median correctness;
    4.5 % (CV)      same reasoning for head, with a single epoch at 50 %;
    AMS 2 and 0.8   worst 1 % of the per-epoch missed slots and of the window AMS.
The numeric values used in the paper were derived on the full dataset
(epochs 1 to 344,328). On another dataset the diagnostics give other values,
while the classification keeps the paper's fixed thresholds.

The bodies of the two classification functions are the ones used to produce the
results of the paper (formerly `safety_defcon_level` and `defcon_liveness_function`).
"""

import numpy as np
import pandas as pd

# Thresholds used in the paper. The safety Level 1 bound is exactly two-thirds
# (Casper FFG justification requires at least 2/3 of the stake).
L1_SAFETY = 100 * 2 / 3
SAFETY_THRESHOLDS = dict(l1_bound=L1_SAFETY, min_bound=95.0, cv_bound=3.0)
LIVENESS_THRESHOLDS = dict(l1_bound=50.0, min_bound=88.0, cv_bound=4.5, ams_high=2.0, ams_low=0.8)

# Number of epochs in a half-day window.
GRANULARITY = 112


def safety_alert_level(df_grouped, l1_bound=L1_SAFETY, min_bound=95.0, cv_bound=3.0):
    """
    Safety Beacon Alert levels (rules evaluated in order, exhaustive and exclusive):
      1: source_min or target_min < l1_bound
      4: source_min and target_min > min_bound
      2: source_cv or target_cv > cv_bound
      3: otherwise
    Adds the columns safety_level and safety_trigger.
    """
    def classify_row(row):
        lowest_min = min(row['source_min'], row['target_min'])
        if lowest_min < l1_bound:
            return 1
        if lowest_min > min_bound:
            return 4
        if row['source_cv'] > cv_bound or row['target_cv'] > cv_bound:
            return 2
        return 3

    def trigger(row):
        t = []
        if row['safety_level'] == 1:
            if row['source_min'] < l1_bound: t.append('source_min')
            if row['target_min'] < l1_bound: t.append('target_min')
        elif row['safety_level'] in (2, 3):
            if row['source_min'] <= min_bound: t.append('source_min')
            if row['target_min'] <= min_bound: t.append('target_min')
            if row['safety_level'] == 2:
                if row['source_cv'] > cv_bound: t.append('source_cv')
                if row['target_cv'] > cv_bound: t.append('target_cv')
        return ', '.join(t)

    df_grouped['safety_level'] = df_grouped.apply(classify_row, axis=1)
    df_grouped['safety_trigger'] = df_grouped.apply(trigger, axis=1)
    return df_grouped


def liveness_alert_level(df_grouped, l1_bound=50.0, min_bound=88.0,
                         cv_bound=4.5, ams_high=2.0, ams_low=0.8):
    """
    Liveness Beacon Alert levels (rules evaluated in order, exhaustive and exclusive):
      1: head_min < l1_bound
      2: head_cv > cv_bound or AMS > ams_high
      4: head_min > min_bound and AMS <= ams_low
      3: otherwise
    Types (critical periods): 4 = Level 1, 3 = Level 2 with AMS > ams_high,
                              2 = other Level 2, 1 = Level 3.
    Adds the columns liveness_level, liveness_trigger and liveness_type.
    """
    def classify_row(row):
        if row['head_min'] < l1_bound:
            return 1
        if row['head_cv'] > cv_bound or row['average_missed_slots'] > ams_high:
            return 2
        if row['head_min'] > min_bound and row['average_missed_slots'] <= ams_low:
            return 4
        return 3

    def trigger(row):
        t, lvl = [], row['liveness_level']
        if lvl == 1:
            t.append('head_min')
        elif lvl == 2:
            if row['head_cv'] > cv_bound: t.append('head_cv')
            if row['average_missed_slots'] > ams_high: t.append('AMS')
        elif lvl == 3:
            if row['head_min'] <= min_bound: t.append('head_min')
            if row['average_missed_slots'] > ams_low: t.append('AMS')
        return ', '.join(t)

    def liveness_type(row):
        lvl = row['liveness_level']
        if lvl == 1: return 4
        if lvl == 2: return 3 if row['average_missed_slots'] > ams_high else 2
        if lvl == 3: return 1
        return None

    df_grouped['liveness_level'] = df_grouped.apply(classify_row, axis=1)
    df_grouped['liveness_trigger'] = df_grouped.apply(trigger, axis=1)
    df_grouped['liveness_type'] = df_grouped.apply(liveness_type, axis=1)
    return df_grouped


def single_drop_cv(baseline, drop, n_epochs=GRANULARITY, n_drops=1):
    """
    CV (%) of a window of n_epochs epochs where n_drops epochs are at `drop`
    and all the others at `baseline` (pandas std, ddof = 1).
    """
    window = pd.Series([baseline] * (n_epochs - n_drops) + [drop] * n_drops)
    return window.std() / window.mean() * 100


def threshold_diagnostics(df_epochs, df_windows):
    """
    Recompute, on the given dataset, the statistics used to derive the thresholds.

    Parameters:
    df_epochs: per-epoch DataFrame (after preprocessing).
    df_windows: half-day windows (after group_epochs_granularity).

    Returns a dict {name: value}.
    """
    d = {}
    # Minimum correctness thresholds (95 % safety, 88 % liveness): worst 1 % of epochs.
    for col in ['source_correctness', 'target_correctness', 'head_correctness']:
        d[f'P1 of per-epoch {col} (%)'] = np.percentile(df_epochs[col], 1)
    for col in ['source_correctness', 'target_correctness']:
        d[f'Share of epochs with {col} > 95 % (%)'] = (df_epochs[col] > 95).mean() * 100
    d['Share of epochs with head_correctness > 88 % (%)'] = (df_epochs['head_correctness'] > 88).mean() * 100

    # CV thresholds: one epoch at the protocol bound in an otherwise median window.
    for col in ['source_correctness', 'target_correctness']:
        base = df_epochs[col].median()
        d[f'CV of a window with one epoch at 2/3, baseline = median {col} (%)'] = single_drop_cv(base, 100 * 2 / 3)
    base = df_epochs['head_correctness'].median()
    d['CV of a window with one epoch at 50 %, baseline = median head_correctness (%)'] = single_drop_cv(base, 50.0)

    # AMS thresholds.
    d['P99 of per-epoch missed slots'] = np.percentile(df_epochs['missed_slots'], 99)
    d['P99 of window AMS'] = np.percentile(df_windows['average_missed_slots'], 99)
    for t in [0.8, 2.0]:
        d[f'Windows with AMS > {t}'] = int((df_windows['average_missed_slots'] > t).sum())
    return d
