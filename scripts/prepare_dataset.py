"""
Build the published dataset from the two full GotEth exports.

    python scripts/prepare_dataset.py EPOCH_METRICS_CSV MISSED_SLOTS_CSV [--days 30] [--out data/...]

Steps
1. Read both exports and remove exact duplicate rows. Check that each epoch
   then appears only once in each table.
2. Keep the last `--days` days of data available in BOTH tables
   (1 epoch = 32 slots x 12 s = 384 s, so 30 days = 6,750 epochs).
3. Move the first epoch forward to the next boundary of the half-day grid of
   the full dataset (at most 111 epochs), so that every half-day window of the
   sample is exactly one of the windows of the paper. Its metrics and alert
   levels are then identical to the ones obtained on the full dataset.
4. Join both tables on the epoch number (one row per epoch), check again that
   there is no duplicate and no missing value, and write the CSV.
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from beacon_alert import preprocessing as pp  # noqa: E402
from beacon_alert.alert_levels import GRANULARITY  # noqa: E402

SECONDS_PER_EPOCH = 32 * 12


def check_unique(df, name):
    n_dup = df['f_epoch'].duplicated().sum()
    if n_dup:
        raise ValueError(f'{name}: {n_dup} epochs appear more than once')
    print(f'  {name}: {len(df):,} rows, {df["f_epoch"].nunique():,} distinct epochs, no duplicate')


def half_day_grid_starts(df_metrics, df_missed):
    """First epoch of every complete half-day window of the full dataset (same cleaning as the paper)."""
    epochs = pp.process_epoch_metrics(df_metrics.copy())
    epochs = pp.drop_duplicates(epochs)
    epochs = pp.calculate_correctness_percentages(epochs)
    epochs = pp.drop_wrong_values(epochs)
    epochs = pp.merge_missed_slots_attestations(pp.preprocess_df_missed_slots(df_missed.copy()), epochs)
    epochs = epochs.reset_index(drop=True)
    return epochs['epoch'].iloc[::GRANULARITY].tolist()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('epoch_metrics_csv')
    parser.add_argument('missed_slots_csv')
    parser.add_argument('--days', type=float, default=30)
    parser.add_argument('--out', default=None)
    args = parser.parse_args()

    print('1. Reading the full exports')
    metrics = pd.read_csv(args.epoch_metrics_csv)[pp.EPOCH_METRICS_COLUMNS]
    missed = pd.read_csv(args.missed_slots_csv)[pp.MISSED_SLOTS_COLUMNS]
    for df, name in [(metrics, 'epoch metrics'), (missed, 'missed slots')]:
        n = df.duplicated().sum()
        print(f'  {name}: {n} exact duplicate rows removed')
    metrics = metrics.drop_duplicates().reset_index(drop=True)
    missed = missed.drop_duplicates().reset_index(drop=True)
    check_unique(metrics, 'epoch metrics')
    check_unique(missed, 'missed slots')

    print('2. Selecting the last days of data')
    last_epoch = min(metrics['f_epoch'].max(), missed['f_epoch'].max())
    n_epochs = int(round(args.days * 86400 / SECONDS_PER_EPOCH))
    first_epoch = last_epoch - n_epochs + 1
    print(f'  last epoch available in both tables: {last_epoch}')
    print(f'  {args.days:g} days = {n_epochs:,} epochs -> first epoch {first_epoch}')

    print('3. Aligning on the half-day grid of the full dataset')
    starts = [e for e in half_day_grid_starts(metrics, missed) if e >= first_epoch]
    first_epoch = starts[0]
    print(f'  first epoch moved to {first_epoch} ({last_epoch - first_epoch + 1:,} epochs, '
          f'{(last_epoch - first_epoch + 1) * SECONDS_PER_EPOCH / 86400:.2f} days)')

    print('4. Joining both tables')
    in_range = lambda df: df[(df['f_epoch'] >= first_epoch) & (df['f_epoch'] <= last_epoch)]
    metrics, missed = in_range(metrics), in_range(missed)
    check_unique(metrics, 'epoch metrics (sample)')
    check_unique(missed, 'missed slots (sample)')
    data = metrics.merge(missed, on='f_epoch', how='inner', validate='one_to_one')
    data = data.sort_values('f_epoch').reset_index(drop=True)
    data = data[['f_epoch', 'f_timestamp'] + [c for c in data.columns if c not in ('f_epoch', 'f_timestamp')]]
    check_unique(data, 'joined sample')
    if data.isna().any().any():
        raise ValueError('the joined sample contains missing values')
    lost = len(metrics) - len(data), len(missed) - len(data)
    print(f'  epochs without a match: {lost[0]} in epoch metrics, {lost[1]} in missed slots')

    start = pd.to_datetime(data['f_timestamp'].min(), unit='s')
    end = pd.to_datetime(data['f_timestamp'].max() + SECONDS_PER_EPOCH, unit='s')
    out = Path(args.out) if args.out else (
        Path(__file__).resolve().parents[1] / 'data' / f'beacon_chain_epochs_{start:%Y-%m-%d}_{end:%Y-%m-%d}.csv')
    out.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(out, index=False)
    print(f'Written {out} : {len(data):,} epochs ({data["f_epoch"].min()} to {data["f_epoch"].max()}), '
          f'{start:%Y-%m-%d %H:%M} to {end:%Y-%m-%d %H:%M} UTC')


if __name__ == '__main__':
    main()
