# Beacon Alert System: simulator

Evaluation of the Beacon Alert System on synthetic traces in which the ground truth is known by
construction (Section 7.2 of the paper): an evaluation against a ground truth external to the
metrics, with precision/recall, false-alarm rates and detection latency, including on partially
elapsed windows.

The simulator does **not** reimplement the classifier: traces are generated in the exact format of
the dataset of this repository and classified by the `beacon_alert` package (in the parent folder).

## Quick start

```bash
python tests/test_simulator.py              # consistency checks (6 tests)
python scripts/run_simulations.py --quick   # small run, a few seconds
python scripts/run_simulations.py           # full grid, results/ (summary.md, CSVs, figures)
```

Requirements: numpy, pandas, matplotlib. Run the commands from the `simulation/` folder.

## Design

The design avoids any circularity with the thresholds of the system:

1. **Realistic scenarios** (`scenarios.py`), on a network of 750,000 active validators
   (`--validators`), with shares taken from the current client and hosting distribution:

   | Scenario | Mechanism | Share of validators |
   |---|---|---|
   | `large_client_consensus_bug` / `large_client_crash` (major) | wrong fork / crash | 20 % (Prysm) to 50 % (Lighthouse) |
   | `minor_client_consensus_bug` / `minor_client_crash` (moderate) | wrong fork / crash | 5 % (Lodestar) to 10 % (Nimbus) |
   | `el_client_consensus_bug` / `el_client_crash` | wrong fork / crash of the attached beacon nodes | 20 % (Nethermind) to 60 % (Geth) |
   | `mev_relay_outage` (benign: proposers fall back to local blocks) | a few missed proposals | 1 % to 5 % of slots |
   | `staking_operator_outage` | offline | 2 % (node operator) to 10 % (large custodian), approximate |
   | `cloud_outage` | offline | 10 % (OVH) to 15 % (AWS) |
   | `cloud_ban` (provider bans blockchain activity) | offline until the end of the trace | 10 % to 15 % |

   A generic sweep of every mechanism over its whole range of depths is also run, as a
   sensitivity analysis (`--no-sweep` to skip it).

   **Scenarios are defined by failure mechanism, never by the thresholds** (`faults.py`):

   | Mechanism | What fails | Main parameter |
   |---|---|---|
   | `validators_offline` (also `client_crash`, `network_partition`) | a share of validators neither attest nor propose | share of validators |
   | `client_consensus_bug` | a client's validators follow an invalid fork: wrong target and head votes, their blocks are orphaned | client share |
   | `late_blocks` | blocks arrive late: part of the committee votes for the parent as head, some late blocks are orphaned | probability that a slot's block is late |
   | `proposer_outage` | proposals fail (e.g. relay outage); attestations are unaffected | share of failed proposals |
   | `may_2023_like` (`incidents.py`) | two bursts of overload (offline + late blocks), approximate reconstruction | durations, share |

   Each fault has an onset, a duration and an optional ramp, and parameters are swept on a grid
   (default: 7–8 depths x 9 durations from 1 to 256 epochs x 3 repetitions).

2. **Realistic background** (`background.py`): every trace is built from real epochs resampled
   with a moving-block bootstrap (blocks of 16 epochs), from the 30-day sample of the analysis
   repository by default. Any other dataset in the same format, or an epoch range of it (e.g. one
   fork era of the full dataset), can be used with `--background`, `--first-epoch`, `--last-epoch`.

3. **Ground truth from protocol outcomes, computed before classification** (`ground_truth.py`),
   on the hidden state of the simulation and on **stake**, as the protocol does:
   - *critical*: a checkpoint cannot be justified (correct target votes < 2/3 of the stake) or the
     head loses its majority (correct head votes < 1/2 of the stake). Finality delay is also
     recorded;
   - otherwise *major* / *moderate* / *minor* from the peak share of the network affected by the
     fault (default boundaries 20 % and 5 %, in `ground_truth.TIERS`), or *none* without fault.

   The tier boundaries are a modeling choice of the evaluation, unrelated to the thresholds of the
   system; the heatmaps per mechanism, depth and duration do not depend on them.
   `stake_ratio` > 1 models faults that hit validators with a larger balance (post-Pectra
   consolidation): the protocol outcome then differs from the count-weighted metrics of the paper.

4. **Negative controls**: traces without any fault (default 200), to measure false alarms.

5. **Detectors** (`detectors.py`):
   - `paper_windows`: the paper's classification of completed aligned windows (retrospective);
   - `confirmed`: online, aligned windows, only the conditions that are already certain
     (monotonic minimum and missed-slot count, Section 6.3 of the paper), final at the window end;
   - `provisional`: online, the rules applied to the elapsed part of the window (CV not final);
   - `sliding`: the rules applied at every epoch to the last 112 epochs;
   - baselines: `finality` (alerts only when justification fails, as finality notifications do)
     and `zscore` (rolling z-score > 4 on target, head and missed slots).

6. **Latency**: from the fault onset to the first epoch at which the detector is at the level (or
   worse), plus two epochs because the data of an epoch is final only at the end of the next epoch.
   Detections already present before the onset (background) are excluded.

## Outputs (`results/`)

- `summary.md`: all tables
  - outcome of each realistic scenario, per share and per duration;
  - ground-truth tier x level confusion matrices, per window (combined, safety, liveness);
  - protocol events x Level 1;
  - precision, recall and false-positive rate for alert levels against tiers;
  - detection rate per tier and detector;
  - detection latency per mechanism;
  - false alarms per day on negative controls.
- `windows.csv`, `traces.csv`: raw results, one row per window and per trace.
- `heatmap_scenarios.png`, `heatmap_sweep.png`: worst level reached per scenario (or mechanism), share and duration.
- `latency_cdf.png`: detection-latency distribution per detector.

## Tests (`tests/test_simulator.py`)

- The vectorized rules give the same levels as the analysis code on the real sample and on
  simulated faults.
- The online and sliding evaluators give the paper's level at the end of each window.
- Confirmed levels are never more severe than the final level.
- Negative controls have no protocol event and match the background statistics.
- Faults have the expected protocol consequences, including the stake-weighted case.

## Open choices to review

- Tier boundaries (`ground_truth.TIERS`): major from 20 % of the validators (a large client),
  moderate from 5 % (a minor client; a cloud provider at 10-15 % is therefore moderate).
- Effect sizes of `late_blocks` (`late_voters`, `orphan_rate`).
- Parameters of `may_2023_like`: check the durations and separation against the post-mortem. If the
  full dataset is available, the real epochs of the incident can be classified directly instead.
- Background era: the 30-day sample is from 2025. Earlier eras were noisier, so false-alarm rates
  should also be measured on them with the full dataset.
