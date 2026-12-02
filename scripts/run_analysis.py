"""
Run the whole Beacon Alert analysis on a dataset and write all the results.

    python scripts/run_analysis.py [DATASET_CSV] [--out results] [--no-figures]

By default the dataset is the CSV file found in data/. Outputs (in --out):

    summary.md                      dataset, threshold diagnostics, level distributions,
                                    critical periods
    half_day_windows.csv            every half-day window with its metrics and levels
    safety_critical_periods.csv     safety-critical periods with their levels
    liveness_critical_periods.csv   liveness-critical periods with their levels and types
    figures/                        figures of the paper, computed on this dataset
"""

import argparse
import os
import sys
import warnings
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from beacon_alert import plots  # noqa: E402
from beacon_alert.pipeline import run_pipeline  # noqa: E402
from beacon_alert.metrics import group_by  # noqa: E402
from beacon_alert.alert_levels import (threshold_diagnostics, SAFETY_THRESHOLDS,  # noqa: E402
                                       LIVENESS_THRESHOLDS, GRANULARITY)

WINDOW_COLUMNS = ['time_periods', 'epoch', 'first_epoch', 'last_epoch', 'date', 'start_time', 'epoch_count',
                  'source_correctness', 'source_min', 'source_cv',
                  'target_correctness', 'target_min', 'target_cv',
                  'head_correctness', 'head_min', 'head_cv',
                  'total_missed_slots', 'missed_slots_max', 'average_missed_slots', 'missed_slots_cv',
                  'safety_score', 'liveness_score',
                  'safety_level', 'safety_trigger', 'liveness_level', 'liveness_trigger', 'liveness_type']
SAFETY_COLUMNS = ['label', 'epoch', 'date', 'start_time', 'epoch_count', 'safety_score',
                  'source_correctness', 'target_correctness', 'source_min', 'target_min',
                  'source_cv', 'target_cv', 'safety_level', 'safety_trigger']
LIVENESS_COLUMNS = ['label', 'epoch', 'date', 'start_time', 'epoch_count', 'liveness_score',
                    'head_correctness', 'head_min', 'head_cv', 'total_missed_slots', 'missed_slots_max',
                    'average_missed_slots', 'liveness_level', 'liveness_trigger', 'liveness_type']


def default_dataset():
    files = sorted((ROOT / 'data').glob('*.csv'))
    if len(files) != 1:
        raise SystemExit('Give the dataset path: data/ does not contain exactly one CSV file.')
    return files[0]


def level_table(series, levels=(1, 2, 3, 4)):
    counts = series.value_counts().reindex(levels, fill_value=0)
    share = (counts / counts.sum() * 100).round(2)
    return pd.DataFrame({'windows': counts, 'share (%)': share}).rename_axis('level')


def md(df, index=True, floatfmt='.3f'):
    """Small Markdown table writer (no extra dependency)."""
    df = df.reset_index() if index else df
    def fmt(v):
        if isinstance(v, float):
            if np.isnan(v):
                return ''
            return str(int(v)) if v.is_integer() and abs(v) < 1e6 and floatfmt else f'{v:{floatfmt}}'
        return str(v)
    lines = ['| ' + ' | '.join(map(str, df.columns)) + ' |', '|' + '---|' * len(df.columns)]
    lines += ['| ' + ' | '.join(fmt(v) for v in row) + ' |' for row in df.itertuples(index=False)]
    return '\n'.join(lines)


def write_summary(path, dataset, res):
    e, w, s, l = res['epochs'], res['windows'], res['safety_periods'], res['liveness_periods']
    start = pd.to_datetime(f"{e['date'].iloc[0]} {e['start_time'].iloc[0]}")
    end = pd.to_datetime(f"{e['date'].iloc[-1]} {e['start_time'].iloc[-1]}")
    diag = pd.Series(threshold_diagnostics(e, w), name='value').rename_axis('statistic')

    out = [
        '# Beacon Alert System: results', '',
        '## Dataset', '',
        f'- File: `{Path(dataset).name}`',
        f'- Epochs after cleaning: {len(e):,} (epochs {e["epoch"].min()} to {e["epoch"].max()}), '
        f'from {start:%Y-%m-%d %H:%M} to {end:%Y-%m-%d %H:%M} UTC',
        f'- Complete half-day windows ({GRANULARITY} epochs): {len(w):,}',
        f'- Thresholds: safety {SAFETY_THRESHOLDS}, liveness {LIVENESS_THRESHOLDS}', '',
        '## Threshold diagnostics on this dataset', '',
        'The paper derives its thresholds from these statistics on the full dataset '
        '(epochs 1 to 344,328). The classification below always uses the paper\'s thresholds.', '',
        md(diag), '',
        '## Alert levels of all half-day windows', '',
        '### Safety', '', md(level_table(w['safety_level'])), '',
        '### Liveness', '', md(level_table(w['liveness_level'])), '',
        '### Safety level x liveness level (number of windows)', '',
        md(pd.crosstab(w['safety_level'], w['liveness_level']).rename_axis(index='safety \\ liveness', columns=None)), '',
        '## Critical periods (worst 1 % of the windows of this dataset)', '',
        f'### Safety ({len(s)} periods)', '', md(s[SAFETY_COLUMNS], index=False), '',
        f'### Liveness ({len(l)} periods)', '', md(l[LIVENESS_COLUMNS], index=False), '',
    ]
    Path(path).write_text('\n'.join(out))


def make_figures(res, folder):
    """Draw the figures in `folder` (the plot functions save in the working directory)."""
    e, w, s, l, dist = (res['epochs'], res['windows'], res['safety_periods'],
                        res['liveness_periods'], res['distributions'])
    figures = [
        lambda: plots.plot_all_epochs(e, 'source'),
        lambda: plots.plot_all_epochs(e, 'target'),
        lambda: plots.plot_all_epochs(e, 'head'),
        lambda: plots.plot_all_epochs_missed_slots(e),
        lambda: plots.plot_distribution_bins(group_by(e, 'source_bin'), 'source_bin', 'epoch'),
        lambda: plots.plot_distribution_bins(group_by(e, 'target_bin'), 'target_bin', 'epoch'),
        lambda: plots.plot_distribution_bins(group_by(e, 'head_bin'), 'head_bin', 'epoch'),
        lambda: plots.plot_missed_slots_bins(e),
        lambda: plots.plot_distribution_time_periods(w, 'source'),
        lambda: plots.plot_distribution_time_periods(w, 'target'),
        lambda: plots.plot_distribution_time_periods(w, 'head'),
        lambda: plots.plot_distribution_time_periods_missed_slots(w),
        lambda: plots.plot_distribution_bad_periods(s, e),
        lambda: plots.plot_safety_radar_charts_level_3(s),
        lambda: plots.plot_safety_radar_charts_level_1_2(s),
        lambda: plots.plot_safety_scatter(w, metric='min', save_path='safety_scatter_min'),
        lambda: plots.plot_safety_scatter(w, metric='cv', save_path='safety_scatter_cv'),
        lambda: plots.plot_distribution_liveness_bad_periods(l, e, 'head'),
        lambda: plots.plot_liveness_radar_charts_level_3(l),
        lambda: plots.plot_liveness_radar_charts_level_2_1(l),
        lambda: plots.plot_liveness_bubble_chart(w, save_path='liveness_bubble_chart'),
        lambda: plots.plot_head_min_vs_missed_slots(w),
        lambda: plots.plot_head_vs_missed_slots_epochs(e),
        lambda: plots.plot_levels_heatmap(w),
        lambda: plots.plot_scores_over_time(w),
        lambda: plots.plot_levels_over_time(w),
    ]
    folder.mkdir(parents=True, exist_ok=True)
    cwd = os.getcwd()
    os.chdir(folder)
    failed = []
    try:
        for draw in figures:
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter('ignore')
                    draw()
            except Exception as exc:  # a figure that cannot be drawn on this dataset
                failed.append(f'{exc.__class__.__name__}: {exc}')
            finally:
                plt.close('all')
    finally:
        os.chdir(cwd)
    return failed


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('dataset', nargs='?', default=None)
    parser.add_argument('--out', default=str(ROOT / 'results'))
    parser.add_argument('--no-figures', action='store_true')
    args = parser.parse_args()

    dataset = Path(args.dataset) if args.dataset else default_dataset()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        res = run_pipeline(dataset)

    res['windows'][WINDOW_COLUMNS].to_csv(out / 'half_day_windows.csv', index=False)
    res['safety_periods'][SAFETY_COLUMNS].to_csv(out / 'safety_critical_periods.csv', index=False)
    res['liveness_periods'][LIVENESS_COLUMNS].to_csv(out / 'liveness_critical_periods.csv', index=False)
    write_summary(out / 'summary.md', dataset, res)
    print(f'Results written to {out}')

    if not args.no_figures:
        failed = make_figures(res, out / 'figures')
        print(f'Figures written to {out / "figures"}' + (f' ({len(failed)} failed)' if failed else ''))
        for f in failed:
            print('  ' + f)


if __name__ == '__main__':
    main()
