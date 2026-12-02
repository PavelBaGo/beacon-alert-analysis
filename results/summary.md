# Beacon Alert System: results

## Dataset

- File: `beacon_chain_epochs_2025-01-09_2025-02-08.csv`
- Epochs after cleaning: 6,742 (epochs 337587 to 344328), from 2025-01-09 21:17 to 2025-02-08 20:19 UTC
- Complete half-day windows (112 epochs): 60
- Thresholds: safety {'l1_bound': 66.66666666666667, 'min_bound': 95.0, 'cv_bound': 3.0}, liveness {'l1_bound': 50.0, 'min_bound': 88.0, 'cv_bound': 4.5, 'ams_high': 2.0, 'ams_low': 0.8}

## Threshold diagnostics on this dataset

The paper derives its thresholds from these statistics on the full dataset (epochs 1 to 344,328). The classification below always uses the paper's thresholds.

| statistic | value |
|---|---|
| P1 of per-epoch source_correctness (%) | 96.170 |
| P1 of per-epoch target_correctness (%) | 96.325 |
| P1 of per-epoch head_correctness (%) | 89.289 |
| Share of epochs with source_correctness > 95 % (%) | 99.703 |
| Share of epochs with target_correctness > 95 % (%) | 99.867 |
| Share of epochs with head_correctness > 88 % (%) | 99.392 |
| CV of a window with one epoch at 2/3, baseline = median source_correctness (%) | 3.122 |
| CV of a window with one epoch at 2/3, baseline = median target_correctness (%) | 3.124 |
| CV of a window with one epoch at 50 %, baseline = median head_correctness (%) | 4.661 |
| P99 of per-epoch missed slots | 2 |
| P99 of window AMS | 0.241 |
| Windows with AMS > 0.8 | 0 |
| Windows with AMS > 2.0 | 0 |

## Alert levels of all half-day windows

### Safety

| level | windows | share (%) |
|---|---|---|
| 1 | 0 | 0 |
| 2 | 0 | 0 |
| 3 | 18 | 30 |
| 4 | 42 | 70 |

### Liveness

| level | windows | share (%) |
|---|---|---|
| 1 | 0 | 0 |
| 2 | 0 | 0 |
| 3 | 24 | 40 |
| 4 | 36 | 60 |

### Safety level x liveness level (number of windows)

| safety \ liveness | 3 | 4 |
|---|---|---|
| 3 | 10 | 8 |
| 4 | 14 | 28 |

## Critical periods (worst 1 % of the windows of this dataset)

### Safety (1 periods)

| label | epoch | date | start_time | epoch_count | safety_score | source_correctness | target_correctness | source_min | target_min | source_cv | target_cv | safety_level | safety_trigger |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| period1 | 343971-344082 | 2025-02-07 | 06:14:47 | 112 | 2 | 99.145 | 99.111 | 91.700 | 93.262 | 0.863 | 0.785 | 3 | source_min, target_min |

### Liveness (3 periods)

| label | epoch | date | start_time | epoch_count | liveness_score | head_correctness | head_min | head_cv | total_missed_slots | missed_slots_max | average_missed_slots | liveness_level | liveness_trigger | liveness_type |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| period1 | 338259-338370 | 2025-01-13 | 00:03:35 | 112 | 1 | 97.152 | 85.325 | 2.709 | 27 | 3 | 0.240 | 3 | head_min | 1 |
| period2 | 339379-339490 | 2025-01-18 | 00:03:35 | 112 | 1 | 97.435 | 90.306 | 2.450 | 27 | 2 | 0.240 | 4 |  |  |
| period3 | 343971-344082 | 2025-02-07 | 06:14:47 | 112 | 1 | 96.997 | 78.031 | 2.974 | 23 | 3 | 0.210 | 3 | head_min | 1 |
