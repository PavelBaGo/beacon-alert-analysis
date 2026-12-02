"""
Parameterized reconstructions of documented incidents.

These are APPROXIMATE, mechanism-level reconstructions built from public
post-mortem reports, not replays of the real data. If the full GotEth dataset is
available, the real epochs of an incident can be used directly instead (load
them with ``background.load_background`` and feed them to the detectors).

May 2023 finality incidents (post-mortem [PMEth] of the paper): on 11 and 12 May
2023, beacon nodes of some clients were overloaded while processing attestations
for old checkpoints, so that many validators failed to attest and to propose.
Finality was lost twice, for a few epochs the first time and for longer the
second time. The two bursts are modeled as validators going offline (a share
`offline` large enough to stop justification) together with late blocks, and
separated by `gap` epochs. The durations are parameters; please check them, and
the separation, against the post-mortem before reporting results.
"""

from .faults import Composite, LateBlocks, ValidatorsOffline


def may_2023_like(onset, first=4, second=9, gap=112, offline=0.40, p_late=0.3, ramp=1):
    """Two bursts of overload separated by `gap` epochs (durations in epochs)."""
    f1 = ValidatorsOffline(onset=onset, duration=first, ramp=ramp, fraction=offline)
    l1 = LateBlocks(onset=onset, duration=first, ramp=ramp, p_late=p_late)
    o2 = onset + first + gap
    f2 = ValidatorsOffline(onset=o2, duration=second, ramp=ramp, fraction=offline)
    l2 = LateBlocks(onset=o2, duration=second, ramp=ramp, p_late=p_late)
    return Composite([f1, l1, f2, l2], name="may_2023_like")


INCIDENTS = {
    "may_2023_like": may_2023_like,
}
