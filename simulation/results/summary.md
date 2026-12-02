# Beacon Alert System: simulation results

- Background: `beacon_chain_epochs_2025-01-09_2025-02-08.csv` (6742 epochs), block bootstrap of 16 epochs
- Simulated network: 750,000 active validators
- Realistic scenarios: large_client_consensus_bug, large_client_crash, minor_client_consensus_bug, minor_client_crash, el_client_consensus_bug, el_client_crash, mev_relay_outage, staking_operator_outage, cloud_outage, cloud_ban
- Seed 2026, 3 repetition(s) per scenario, 200 negative controls
- Trace length: 5 windows of 112 epochs; fault onset uniform in window 1
- Thresholds (from beacon_alert): safety {'l1_bound': 66.66666666666667, 'min_bound': 95.0, 'cv_bound': 3.0}, liveness {'l1_bound': 50.0, 'min_bound': 88.0, 'cv_bound': 4.5, 'ams_high': 2.0, 'ams_low': 0.8}
- Ground-truth tier boundaries (peak impact): {'moderate': 0.05, 'major': 0.2}

## Traces

| kind | gt_tier | traces |
|---|---|---|
| extra | critical | 3 |
| fault | critical | 83 |
| fault | major | 160 |
| fault | minor | 189 |
| fault | moderate | 324 |
| negative | none | 200 |
| scenario | critical | 222 |
| scenario | major | 48 |
| scenario | minor | 81 |
| scenario | moderate | 441 |

## Realistic scenarios

Share of traces per worst level reached (all durations pooled), and detection at Level <= 2 by the online detectors.

| scenario | share | traces | critical (protocol) | worst L1 | worst L2 | worst L3 | worst L4 | confirmed L<=2 detected | confirmed L<=2 median (min) | sliding L<=2 detected | sliding L<=2 median (min) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| large_client_consensus_bug | 0.2 (Prysm) | 27 | 0.00 | 0.00 | 0.78 | 0.22 | 0.00 | 0.78 | 224.00 | 0.78 | 25.60 |
| large_client_consensus_bug | 0.3 | 27 | 0.04 | 0.04 | 0.85 | 0.11 | 0.00 | 0.89 | 163.20 | 0.89 | 19.20 |
| large_client_consensus_bug | 0.4 | 27 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 | 12.80 | 1.00 | 12.80 |
| large_client_consensus_bug | 0.5 (Lighthouse) | 27 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 | 12.80 | 1.00 | 12.80 |
| large_client_crash | 0.2 (Prysm) | 27 | 0.00 | 0.00 | 0.78 | 0.22 | 0.00 | 0.78 | 243.20 | 0.78 | 25.60 |
| large_client_crash | 0.3 | 27 | 0.19 | 0.22 | 0.70 | 0.07 | 0.00 | 0.93 | 326.40 | 0.93 | 19.20 |
| large_client_crash | 0.4 | 27 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 | 12.80 | 1.00 | 12.80 |
| large_client_crash | 0.5 (Lighthouse) | 27 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 | 12.80 | 1.00 | 12.80 |
| minor_client_consensus_bug | 0.05 (Lodestar) | 27 | 0.00 | 0.00 | 0.00 | 1.00 | 0.00 | 0.00 |  | 0.04 | 806.40 |
| minor_client_consensus_bug | 0.075 | 27 | 0.00 | 0.00 | 0.44 | 0.56 | 0.00 | 0.44 | 444.80 | 0.44 | 140.80 |
| minor_client_consensus_bug | 0.1 (Nimbus) | 27 | 0.00 | 0.00 | 0.56 | 0.44 | 0.00 | 0.56 | 416.00 | 0.56 | 76.80 |
| minor_client_crash | 0.05 (Lodestar) | 27 | 0.00 | 0.00 | 0.00 | 1.00 | 0.00 | 0.00 |  | 0.07 | 1574.40 |
| minor_client_crash | 0.075 | 27 | 0.00 | 0.00 | 0.44 | 0.56 | 0.00 | 0.44 | 326.40 | 0.44 | 140.80 |
| minor_client_crash | 0.1 (Nimbus) | 27 | 0.00 | 0.00 | 0.56 | 0.44 | 0.00 | 0.56 | 428.80 | 0.56 | 76.80 |
| el_client_consensus_bug | 0.2 (Nethermind) | 27 | 0.00 | 0.00 | 0.78 | 0.22 | 0.00 | 0.78 | 236.80 | 0.78 | 25.60 |
| el_client_consensus_bug | 0.4 | 27 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 | 12.80 | 1.00 | 12.80 |
| el_client_consensus_bug | 0.6 (Geth) | 27 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 | 12.80 | 1.00 | 12.80 |
| el_client_crash | 0.2 (Nethermind) | 27 | 0.00 | 0.00 | 0.78 | 0.22 | 0.00 | 0.78 | 211.20 | 0.78 | 25.60 |
| el_client_crash | 0.4 | 27 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 | 12.80 | 1.00 | 12.80 |
| el_client_crash | 0.6 (Geth) | 27 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 | 12.80 | 1.00 | 12.80 |
| mev_relay_outage | 0.01 | 27 | 0.00 | 0.00 | 0.00 | 0.96 | 0.04 | 0.00 |  | 0.00 |  |
| mev_relay_outage | 0.02 | 27 | 0.00 | 0.00 | 0.00 | 0.96 | 0.04 | 0.00 |  | 0.00 |  |
| mev_relay_outage | 0.05 | 27 | 0.00 | 0.00 | 0.00 | 0.96 | 0.04 | 0.00 |  | 0.00 |  |
| staking_operator_outage | 0.02 (node operator) | 27 | 0.00 | 0.00 | 0.00 | 1.00 | 0.00 | 0.00 |  | 0.00 |  |
| staking_operator_outage | 0.05 | 27 | 0.00 | 0.00 | 0.00 | 1.00 | 0.00 | 0.00 |  | 0.04 | 704.00 |
| staking_operator_outage | 0.1 (large custodian) | 27 | 0.00 | 0.00 | 0.56 | 0.44 | 0.00 | 0.56 | 332.80 | 0.56 | 76.80 |
| cloud_outage | 0.1 (OVH) | 27 | 0.00 | 0.00 | 0.56 | 0.44 | 0.00 | 0.56 | 377.60 | 0.56 | 76.80 |
| cloud_outage | 0.125 | 27 | 0.00 | 0.00 | 0.67 | 0.33 | 0.00 | 0.67 | 348.80 | 0.67 | 51.20 |
| cloud_outage | 0.15 (AWS) | 27 | 0.00 | 0.00 | 0.67 | 0.33 | 0.00 | 0.67 | 288.00 | 0.67 | 38.40 |
| cloud_ban | 0.1 (OVH) | 3 | 0.00 | 0.00 | 1.00 | 0.00 | 0.00 | 1.00 | 396.80 | 1.00 | 76.80 |
| cloud_ban | 0.125 | 3 | 0.00 | 0.00 | 1.00 | 0.00 | 0.00 | 1.00 | 358.40 | 1.00 | 51.20 |
| cloud_ban | 0.15 (AWS) | 3 | 0.00 | 0.00 | 1.00 | 0.00 | 0.00 | 1.00 | 268.80 | 1.00 | 38.40 |

Worst level reached (median over repetitions) per duration in epochs (1 epoch = 6.4 min, 112 epochs = 12 h):

| scenario | share | 1 | 2 | 4 | 8 | 16 | 32 | 64 | 128 | 256 | until end |
|---|---|---|---|---|---|---|---|---|---|---|---|
| large_client_consensus_bug | 0.2 (Prysm) | 3 | 3 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |  |
| large_client_consensus_bug | 0.3 | 3 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |  |
| large_client_consensus_bug | 0.4 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |  |
| large_client_consensus_bug | 0.5 (Lighthouse) | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |  |
| large_client_crash | 0.2 (Prysm) | 3 | 3 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |  |
| large_client_crash | 0.3 | 3 | 2 | 2 | 2 | 2 | 2 | 1 | 2 | 1 |  |
| large_client_crash | 0.4 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |  |
| large_client_crash | 0.5 (Lighthouse) | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |  |
| minor_client_consensus_bug | 0.05 (Lodestar) | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |  |
| minor_client_consensus_bug | 0.075 | 3 | 3 | 3 | 3 | 3 | 2 | 2 | 2 | 2 |  |
| minor_client_consensus_bug | 0.1 (Nimbus) | 3 | 3 | 3 | 3 | 2 | 2 | 2 | 2 | 2 |  |
| minor_client_crash | 0.05 (Lodestar) | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |  |
| minor_client_crash | 0.075 | 3 | 3 | 3 | 3 | 3 | 2 | 2 | 2 | 2 |  |
| minor_client_crash | 0.1 (Nimbus) | 3 | 3 | 3 | 3 | 2 | 2 | 2 | 2 | 2 |  |
| el_client_consensus_bug | 0.2 (Nethermind) | 3 | 3 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |  |
| el_client_consensus_bug | 0.4 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |  |
| el_client_consensus_bug | 0.6 (Geth) | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |  |
| el_client_crash | 0.2 (Nethermind) | 3 | 3 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |  |
| el_client_crash | 0.4 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |  |
| el_client_crash | 0.6 (Geth) | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |  |
| mev_relay_outage | 0.01 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |  |
| mev_relay_outage | 0.02 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |  |
| mev_relay_outage | 0.05 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |  |
| staking_operator_outage | 0.02 (node operator) | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |  |
| staking_operator_outage | 0.05 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |  |
| staking_operator_outage | 0.1 (large custodian) | 3 | 3 | 3 | 3 | 2 | 2 | 2 | 2 | 2 |  |
| cloud_outage | 0.1 (OVH) | 3 | 3 | 3 | 3 | 2 | 2 | 2 | 2 | 2 |  |
| cloud_outage | 0.125 | 3 | 3 | 3 | 2 | 2 | 2 | 2 | 2 | 2 |  |
| cloud_outage | 0.15 (AWS) | 3 | 3 | 3 | 2 | 2 | 2 | 2 | 2 | 2 |  |
| cloud_ban | 0.1 (OVH) |  |  |  |  |  |  |  |  |  | 2 |
| cloud_ban | 0.125 |  |  |  |  |  |  |  |  |  | 2 |
| cloud_ban | 0.15 (AWS) |  |  |  |  |  |  |  |  |  | 2 |

## Ground-truth tier x Beacon Alert level (per window, retrospective)

| ground truth | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| none | 0 | 0 | 3580 | 2846 |
| minor | 0 | 0 | 269 | 137 |
| moderate | 0 | 565 | 555 | 47 |
| major | 4 | 255 | 37 | 10 |
| critical | 450 | 0 | 0 | 0 |

Safety only:

| ground truth | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| none | 0 | 0 | 2070 | 4356 |
| minor | 0 | 0 | 183 | 223 |
| moderate | 0 | 377 | 596 | 194 |
| major | 4 | 120 | 82 | 100 |
| critical | 449 | 0 | 1 | 0 |

Liveness only:

| ground truth | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| none | 0 | 0 | 2956 | 3470 |
| minor | 0 | 0 | 201 | 205 |
| moderate | 0 | 503 | 527 | 137 |
| major | 0 | 254 | 40 | 12 |
| critical | 208 | 228 | 14 | 0 |

## Protocol events x Level 1 (per window)

| index | TP | FN | FP | TN |
|---|---|---|---|---|
| gt_justification_failure vs safety_level=1 | 449 | 0 | 4 | 8302 |
| gt_head_agreement_loss vs liveness_level=1 | 208 | 0 | 0 | 8547 |

## Binary detection metrics (per window)

| positives | alert | TP | FP | FN | TN | precision | recall | FPR (fault-free windows) |
|---|---|---|---|---|---|---|---|---|
| tier in ['critical'] | level <= 1 | 450 | 4 | 0 | 8301 | 0.991 | 1.000 | 0.000 |
| tier in ['major', 'critical'] | level <= 2 | 709 | 565 | 47 | 7434 | 0.557 | 0.938 | 0.000 |
| tier in ['moderate', 'major', 'critical'] | level <= 2 | 1274 | 0 | 649 | 6832 | 1.000 | 0.663 | 0.000 |
| tier in ['minor', 'moderate', 'major', 'critical'] | level <= 3 | 2135 | 3580 | 194 | 2846 | 0.374 | 0.917 | 0.557 |

## Detection rate per ground-truth tier (per trace, online detectors)

| gt_tier | traces | confirmed L<=1 | confirmed L<=2 | provisional L<=1 | provisional L<=2 | sliding L<=1 | sliding L<=2 | finality | zscore |
|---|---|---|---|---|---|---|---|---|---|
| minor | 270 | 0.000 | 0.000 | 0.000 | 0.289 | 0.000 | 0.000 | 0.000 | 0.959 |
| moderate | 765 | 0.000 | 0.434 | 0.000 | 0.732 | 0.000 | 0.443 | 0.000 | 0.963 |
| major | 208 | 0.014 | 0.798 | 0.014 | 0.942 | 0.014 | 0.803 | 0.000 | 0.971 |
| critical | 308 | 1.000 | 1.000 | 1.000 | 0.987 | 1.000 | 1.000 | 0.997 | 0.955 |

## Detection latency, level <= 2, major and critical faults

| scenario | traces | confirmed detected | confirmed median (min) | confirmed P90 (min) | provisional detected | provisional median (min) | provisional P90 (min) | sliding detected | sliding median (min) | sliding P90 (min) | finality detected | finality median (min) | zscore detected | zscore median (min) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| el_client_consensus_bug | 54 | 1.0 | 12.8 | 12.8 | 1.0 | 12.8 | 12.8 | 1.0 | 12.8 | 12.8 | 1.0 | 12.8 | 0.9 | 12.8 |
| el_client_crash | 54 | 1.0 | 12.8 | 12.8 | 1.0 | 12.8 | 12.8 | 1.0 | 12.8 | 12.8 | 1.0 | 12.8 | 0.9 | 12.8 |
| large_client_consensus_bug | 81 | 1.0 | 12.8 | 267.5 | 1.0 | 12.8 | 12.8 | 1.0 | 12.8 | 19.2 | 0.7 | 12.8 | 1.0 | 12.8 |
| large_client_crash | 81 | 1.0 | 12.8 | 436.5 | 1.0 | 12.8 | 12.8 | 1.0 | 12.8 | 19.2 | 0.7 | 12.8 | 1.0 | 12.8 |
| may_2023_like | 3 | 1.0 | 19.2 | 19.2 | 1.0 | 12.8 | 17.9 | 1.0 | 19.2 | 19.2 | 1.0 | 19.2 | 1.0 | 12.8 |
| sweep:client_consensus_bug | 54 | 0.9 | 12.8 | 422.4 | 1.0 | 12.8 | 12.8 | 0.9 | 12.8 | 19.2 | 0.5 | 12.8 | 1.0 | 12.8 |
| sweep:late_blocks | 54 | 0.9 | 230.4 | 563.2 | 1.0 | 12.8 | 19.2 | 0.9 | 19.2 | 25.6 | 0.0 |  | 1.0 | 12.8 |
| sweep:proposer_outage | 54 | 0.5 | 105.6 | 123.5 | 0.8 | 57.6 | 728.3 | 0.5 | 83.2 | 121.6 | 0.0 |  | 0.9 | 12.8 |
| sweep:validators_offline | 81 | 1.0 | 12.8 | 160.0 | 1.0 | 12.8 | 12.8 | 1.0 | 12.8 | 19.2 | 0.7 | 12.8 | 1.0 | 12.8 |

## False alarms on negative controls

| detector | alarms per day |
|---|---|
| confirmed (level <= 1) | 0.000 |
| confirmed (level <= 2) | 0.000 |
| confirmed (level <= 3) | 1.167 |
| provisional (level <= 1) | 0.000 |
| provisional (level <= 2) | 0.193 |
| provisional (level <= 3) | 1.434 |
| sliding (level <= 1) | 0.000 |
| sliding (level <= 2) | 0.000 |
| sliding (level <= 3) | 0.820 |
| finality | 0.000 |
| zscore | 5.852 |
