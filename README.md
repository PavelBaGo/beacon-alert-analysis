# Beacon Alert System

Code and data for the paper **"A Beacon Alert System for Monitoring the Safety and Liveness of the Beacon Chain"**
(P. Bautista, L. Bautista-Gomez, MigaLabs).

The analysis measures, for every epoch of the Ethereum Beacon Chain, the correctness of source, target and head
attestations and the number of missed slots. It groups the epochs into half-day windows, identifies safety- and
liveness-critical periods and assigns each window a **safety** and a **liveness alert level**, from 1 (maximum alert)
to 4 (no alert).

## Repository structure

```
beacon_alert/              Python package (all formulas)
    preprocessing.py       loading of the GotEth data, per-epoch correctness
    metrics.py             half-day windows, window metrics, critical periods
    alert_levels.py        Beacon Alert levels and threshold derivation
    pipeline.py            the whole analysis, in the order used for the paper
    plots.py               figures of the paper
data/                      dataset (last 30 days of the paper's data, see below)
notebooks/
    01_safety_analysis.ipynb             Section 4 of the paper (source and target)
    02_liveness_analysis.ipynb           Section 5 of the paper (head and missed slots)
    03_safety_liveness_comparison.ipynb  safety vs liveness levels
scripts/
    prepare_dataset.py     builds data/ from the full GotEth exports
    run_analysis.py        runs everything and writes results/
results/                   output of run_analysis.py on data/
simulation/                evaluation on synthetic traces with a known ground truth (see below)
```

## Quick start

Python 3.11:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/run_analysis.py            # tables, summary.md and figures in results/
jupyter notebook notebooks/               # step-by-step analysis
```

`run_analysis.py` takes about one minute on the dataset of `data/`. It accepts any other dataset with the same columns:
`python scripts/run_analysis.py path/to/dataset.csv --out path/to/results`.

## Data

**Source.** The data was collected with [GotEth](https://github.com/migalabs/goteth), the open-source Ethereum
consensus-layer indexer developed by MigaLabs. Two per-epoch tables were exported from its database: the epoch metrics
(attestation counts) and the number of missed slots per epoch.

**Published dataset.** `data/beacon_chain_epochs_2025-01-09_2025-02-08.csv` contains the last 30 days of the data
used in the paper: 6,742 consecutive epochs, from epoch 337,587 (2025-01-09 21:17 UTC) to epoch 344,328
(2025-02-08 20:25 UTC). It was built from the full exports with `scripts/prepare_dataset.py`:

1. exact duplicate rows were removed from the exports (2 rows in the epoch metrics), and each table was checked to
   contain each epoch only once;
2. the last 30 days available in both tables were selected (1 epoch = 32 slots x 12 s = 6 min 24 s, so 30 days =
   6,750 epochs);
3. the first epoch was moved 8 epochs later, to the start of a half-day window of the paper. The 60 half-day windows
   of this dataset are therefore exactly 60 windows of the paper, with the same metrics and alert levels;
4. both tables were joined on the epoch number. The result has one row per epoch, no duplicate, no gap and no
   missing value.

| Column | Description |
|---|---|
| `f_epoch` | epoch number |
| `f_timestamp` | start time of the epoch (Unix seconds, UTC) |
| `f_num_att_vals` | $N_{att}$: validators whose attestation was included |
| `f_missing_source` | $M_{source}$: attesting validators whose source vote was not correct |
| `f_missing_target` | $M_{target}$: attesting validators whose target vote was not correct |
| `f_missing_head` | $M_{head}$: attesting validators whose head vote was not correct |
| `f_num_active_vals` | $N_{active}$: active validators |
| `f_num_slashed_vals` | cumulative number of slashed validators |
| `total_missed_slots` | slots of the epoch (out of 32) without a block |

The paper uses the full history, epochs 1 to 344,328 (2020-12-01 to 2025-02-08). To run the analysis on it, export
both tables from a GotEth database and run
`python scripts/prepare_dataset.py EPOCH_METRICS.csv MISSED_SLOTS.csv --days 2000 --out data/full.csv`.

## Methodology

All the formulas are in `beacon_alert/` and are documented in the docstrings of each module.

**Per epoch.** For x in {source, target, head}:

$$\text{correctness}_x = 100 \times \left(1 - \frac{N_{active} - N_{att} + M_x}{N_{active}}\right)$$

(the fraction is rounded to 5 decimals). Correctness is **count-weighted**: it is the share of active validators that
cast a correct x vote, each validator counting once, regardless of its effective balance. Epochs with an inconsistent
(negative) correctness or without a missed-slots value are discarded.

**Half-day windows.** Consecutive windows of 112 epochs (11.95 h). For each window: mean, minimum and coefficient of
variation of each correctness, $CV = 100 \times \text{std} / \text{mean}$ (sample standard deviation), total and
maximum missed slots, and the average number of missed slots per epoch (AMS). Incomplete windows are discarded.

**Critical periods.** A window is safety-critical when its minimum source or target correctness is in the worst 1 % of
all windows, and liveness-critical when its minimum head correctness is in the worst 1 % or its total number of missed
slots in the highest 1 %. Consecutive critical windows are merged into one critical period. These percentiles depend
on the dataset: on the 30-day dataset, the critical periods are the worst windows of that month.

**Alert levels.** Rules evaluated in order, so that every window receives exactly one level:

| Level | Safety (lowest_min = min of source_min and target_min) | Liveness |
|---|---|---|
| 1 – Maximum | lowest_min < 2/3 (66.67 %) | head_min < 50 % |
| 2 – Strong | lowest_min ≥ 2/3, not Level 4, and source CV or target CV > 3 % | head CV > 4.5 % or AMS > 2 |
| 3 – Moderate | otherwise | otherwise |
| 4 – No alert | lowest_min > 95 % | head_min > 88 % and AMS ≤ 0.8 |

For safety, Level 4 is tested before Level 2. For liveness, Level 2 is tested before Level 4. Each alert is reported
with the metric(s) that triggered it.

**Thresholds.** 2/3 (66.67 %) and 50 % are protocol bounds: the two-thirds supermajority required by Casper FFG for
justification and finalization, and the majority required by LMD-GHOST for head agreement. The other thresholds were
derived on the full dataset (`alert_levels.threshold_diagnostics` recomputes them on any dataset):

| Threshold | Derivation | Value on the full dataset |
|---|---|---|
| 95 % (safety) | 1st percentile of the per-epoch source / target correctness | 95.51 % / 94.89 % |
| 88 % (liveness) | 1st percentile of the per-epoch head correctness | 88.05 % |
| 3 % (source and target CV) | CV of a window with one epoch at 2/3 and the others at the median | 3.11 % / 3.11 % |
| 4.5 % (head CV) | CV of a window with one epoch at 50 % and the others at the median | 4.63 % |
| AMS 0.8 | 99th percentile of the window AMS | 0.79 |
| AMS 2 | 99th percentile of the missed slots per epoch | 2 |

The classification always uses these fixed values, whatever the dataset.

## Results on the published dataset

`results/summary.md` lists the threshold diagnostics, the level distribution of all windows and the critical periods.
On the 30-day dataset, all 60 windows are at Level 3 or 4: 18 at safety Level 3 and 42 at Level 4, 24 at liveness
Level 3 and 36 at Level 4.

On the full dataset (3,074 half-day windows), the analysis gives:

| Level | Safety windows | Liveness windows |
|---|---|---|
| 1 | 2 | 2 |
| 2 | 16 | 28 |
| 3 | 1,170 | 1,298 |
| 4 | 1,886 | 1,746 |

## Simulation

`simulation/` evaluates the Beacon Alert System on synthetic traces whose ground truth is known by construction:
realistic disruptions (consensus- and execution-layer client bugs and crashes, cloud-provider outages, staking-operator
outages, MEV-relay outages) are injected into real background epochs resampled from `data/`, the ground truth is
computed from the protocol outcome (justification, head majority), and the traces are classified by the
`beacon_alert` package. See `simulation/README.md`.

```bash
cd simulation
python tests/test_simulator.py          # consistency checks
python scripts/run_simulations.py       # about 30 s, results in simulation/results/
```

## Reproducibility

The functions of `beacon_alert/` contain the code used for the paper, without any change to the formulas. On the
30-day dataset, the package was checked against the original analysis code: all per-epoch values, window metrics,
critical periods and alert levels are identical. The 60 windows are also identical to the corresponding windows of
the analysis on the full dataset. Library versions are pinned in `requirements.txt`.

## License

The code and data of this repository are released under the [MIT License](LICENSE).
