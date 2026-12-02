"""
Full analysis, in the same order as the analysis notebooks used for the paper.

    epochs              per-epoch data (preprocessing.prepare_epochs)
    windows             half-day windows of 112 epochs with their metrics,
                        critical-window flags and safety/liveness levels
    safety_periods      safety-critical periods (consecutive critical windows merged)
    liveness_periods    liveness-critical periods
"""

from .preprocessing import prepare_epochs
from .metrics import (group_by, binning_data, group_epochs_granularity, score_periods,
                      calculate_bad_periods, group_consecutive_bad_safety_periods,
                      summary_stats_bad_epochs, group_liveness_consecutive_periods,
                      summary_stats_liveness_bad_epochs)
from .alert_levels import safety_alert_level, liveness_alert_level, GRANULARITY


def run_pipeline(path, granularity=GRANULARITY, percentile=1):
    """
    Run the whole analysis on a dataset file (see data/).

    Returns a dict with the DataFrames epochs, windows, safety_periods,
    liveness_periods and the per-epoch distributions used in the figures.
    """
    epochs = prepare_epochs(path)

    # Per-epoch distributions. As in the notebooks, group_by also rounds the
    # column to 3 decimals in place, so it is run before the window step.
    distributions = {col: group_by(epochs, col)
                     for col in ['source_correctness', 'target_correctness',
                                 'head_correctness', 'missed_slots']}
    for col in ['source_correctness', 'target_correctness', 'head_correctness']:
        epochs = binning_data(epochs, col)

    # Half-day windows and critical windows (worst `percentile` %).
    windows = group_epochs_granularity(epochs, granularity)
    windows = score_periods(windows, percentile)

    # Safety-critical periods.
    safety_periods = calculate_bad_periods(windows, 1, 'safety')
    safety_periods = group_consecutive_bad_safety_periods(safety_periods)
    safety_periods = summary_stats_bad_epochs(epochs, safety_periods)
    safety_periods = safety_alert_level(safety_periods)

    # Liveness-critical periods.
    liveness_periods = calculate_bad_periods(windows, 1, 'liveness')
    liveness_periods = group_liveness_consecutive_periods(liveness_periods)
    liveness_periods = summary_stats_liveness_bad_epochs(epochs, liveness_periods)
    liveness_periods = liveness_alert_level(liveness_periods)

    # Alert levels of every half-day window.
    windows = safety_alert_level(windows)
    windows = liveness_alert_level(windows)

    return dict(epochs=epochs, windows=windows, safety_periods=safety_periods,
                liveness_periods=liveness_periods, distributions=distributions)
