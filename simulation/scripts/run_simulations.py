"""
Run the simulation experiment and write the results.

    python scripts/run_simulations.py                       # scenarios + generic sweep
    python scripts/run_simulations.py --no-sweep            # realistic scenarios only
    python scripts/run_simulations.py --validators 750000   # size of the network (default)
    python scripts/run_simulations.py --quick               # small grid, for testing
    python scripts/run_simulations.py --background FILE     # other background dataset
    python scripts/run_simulations.py --first-epoch A --last-epoch B   # background era

Outputs (in --out, default results/):
    windows.csv        one row per simulated window (ground truth + paper levels)
    traces.csv         one row per trace (ground truth, worst level, latencies, alarms)
    summary.md         all the tables
    heatmap_worst_level.png, latency_cdf.png
"""

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from beacon_sim import experiments, report  # noqa: E402
from beacon_sim.background import BlockBootstrap, load_background  # noqa: E402
from beacon_sim.config import DEFAULT_BACKGROUND, LIVENESS, N_VALIDATORS, SAFETY  # noqa: E402
from beacon_sim.ground_truth import TIERS  # noqa: E402
from beacon_sim.incidents import INCIDENTS  # noqa: E402
from beacon_sim.scenarios import CATALOG  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--background", default=str(DEFAULT_BACKGROUND))
    ap.add_argument("--first-epoch", type=int)
    ap.add_argument("--last-epoch", type=int)
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--negatives", type=int, default=200)
    ap.add_argument("--block", type=int, default=16, help="bootstrap block length (epochs)")
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--validators", type=int, default=N_VALIDATORS,
                    help="number of active validators of the simulated network")
    ap.add_argument("--no-sweep", action="store_true",
                    help="skip the generic sweep of mechanisms (sensitivity analysis)")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "results"))
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    bg = load_background(args.background, args.first_epoch, args.last_epoch)
    sampler = BlockBootstrap(bg, block_length=args.block, n_validators=args.validators)

    grid = None if args.no_sweep else experiments.DEFAULT_GRID
    durations, reps, negatives = None, args.reps, args.negatives
    if args.quick:
        grid = grid and {m: d[::2] for m, d in grid.items()}
        durations, reps, negatives = [1, 8, 64], 1, 20

    extra = [(name, (lambda f: (lambda onset: f(onset)))(fn)) for name, fn in INCIDENTS.items()]

    t0 = time.time()
    windows, traces = experiments.run_grid(sampler, grid, durations, reps, negatives, args.seed, extra)
    print(f"{len(traces)} traces, {len(windows)} windows in {time.time() - t0:.0f} s")

    windows.to_csv(out / "windows.csv", index=False)
    traces.to_csv(out / "traces.csv", index=False)
    config_text = "\n".join([
        f"- Background: `{Path(args.background).name}` ({len(bg)} epochs), block bootstrap of {args.block} epochs",
        f"- Simulated network: {args.validators:,} active validators",
        f"- Realistic scenarios: {', '.join(s.name for s in CATALOG)}"
        + ("" if grid else "; generic sweep skipped"),
        f"- Seed {args.seed}, {reps} repetition(s) per scenario, {negatives} negative controls",
        f"- Trace length: {experiments.N_WINDOWS} windows of 112 epochs; fault onset uniform in window 1",
        f"- Thresholds (from beacon_alert): safety {SAFETY}, liveness {LIVENESS}",
        f"- Ground-truth tier boundaries (peak impact): {TIERS}",
    ])
    report.write_summary(windows, traces, out, config_text)
    report.heatmaps(traces, out)
    report.heatmaps(traces, out, kind="fault", filename="heatmap_sweep.png")
    report.latency_plot(traces, out)
    print(f"Results written to {out}")


if __name__ == "__main__":
    main()
