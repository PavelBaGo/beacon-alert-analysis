"""
Paths, protocol constants, and the link to the analysis code of the paper.

The simulator does not reimplement the Beacon Alert System: it imports the
package ``beacon_alert`` of the analysis repository
(https://github.com/PavelBaGo/beacon-alert-analysis), so the traces are
classified by exactly the code that produced the results of the paper.

The simulator lives in the ``simulation/`` folder of that repository, so the
package is found in the parent folder. Set the environment variable
``BEACON_ALERT_REPO`` to use another copy.
"""

import os
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_DEFAULT_REPO = _HERE.parents[1]  # beacon-alert-analysis/

REPO = Path(os.environ.get("BEACON_ALERT_REPO", _DEFAULT_REPO))
if not (REPO / "beacon_alert").is_dir():
    raise ImportError(
        f"beacon_alert package not found in {REPO}. Run the simulator from the "
        "beacon-alert-analysis repository or set BEACON_ALERT_REPO."
    )
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from beacon_alert import alert_levels as _alert_levels  # noqa: E402

# Thresholds and window length of the paper, taken from the analysis code.
SAFETY = dict(_alert_levels.SAFETY_THRESHOLDS)
LIVENESS = dict(_alert_levels.LIVENESS_THRESHOLDS)
WINDOW = _alert_levels.GRANULARITY  # 112 epochs

# Background data: the 30-day sample published with the analysis code.
DEFAULT_BACKGROUND = REPO / "data" / "beacon_chain_epochs_2025-01-09_2025-02-08.csv"

# Size of the simulated validator set (active validators, late 2026). The
# background shares (non-attesting, incorrect votes) are taken from the data and
# applied to this number of validators.
N_VALIDATORS = 750_000

# Protocol constants.
SLOTS_PER_EPOCH = 32
EPOCH_SECONDS = 32 * 12  # 384 s
EPOCHS_PER_DAY = 86400 / EPOCH_SECONDS  # 225
JUSTIFICATION_QUORUM = 2 / 3  # Casper-FFG supermajority (share of active stake)
HEAD_MAJORITY = 1 / 2  # LMD-GHOST majority (share of active stake)

# Correctness of epoch e is final at the end of epoch e + 1, i.e. two epochs after
# the beginning of epoch e (Section 6.2 of the paper). An alert based on epoch e
# can therefore be raised at the earliest DATA_LAG epochs after e starts.
DATA_LAG = 2
