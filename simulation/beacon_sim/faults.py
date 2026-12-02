"""
Failure mechanisms.

Scenarios are defined by WHAT goes wrong in the network (which validators or
proposers fail, how many, for how long), never by the thresholds of the Beacon
Alert System. Each mechanism translates into per-epoch *effects*, expressed as
shares of the active validator set (count) and applied on top of the background:

    off       validators that do not attest at all (crash, offline, partitioned)
    wrong_s   validators that attest, but with an incorrect source vote
    wrong_t   ... incorrect target vote
    wrong_h   ... incorrect head vote
    p_miss    probability that a slot whose block would otherwise exist is missed

``stake_ratio`` is the average effective balance of the affected validators
relative to the unaffected ones. It is 1 for the data of the paper (all
validators had 32 ETH before Pectra), but values > 1 model a failure that hits
consolidated validators: the protocol counts stake, the paper's metrics count
validators, and the ground truth (``ground_truth.py``) is computed on stake.

Every fault has an onset epoch, a duration (epochs) and an optional linear ramp
(epochs at the start and the end during which the effect grows / shrinks).
"""

from dataclasses import dataclass, field, asdict

import numpy as np


@dataclass
class Effects:
    off: np.ndarray
    wrong_s: np.ndarray
    wrong_t: np.ndarray
    wrong_h: np.ndarray
    p_miss: np.ndarray
    stake_ratio: float = 1.0

    @classmethod
    def zeros(cls, n):
        z = lambda: np.zeros(n)  # noqa: E731
        return cls(z(), z(), z(), z(), z())

    def combine(self, other):
        """Combine two independent faults (union of the affected sets)."""
        u = lambda a, b: 1 - (1 - a) * (1 - b)  # noqa: E731
        return Effects(u(self.off, other.off), u(self.wrong_s, other.wrong_s),
                       u(self.wrong_t, other.wrong_t), u(self.wrong_h, other.wrong_h),
                       u(self.p_miss, other.p_miss), max(self.stake_ratio, other.stake_ratio))


@dataclass
class Fault:
    onset: int
    duration: int
    ramp: int = 0
    stake_ratio: float = 1.0
    name: str = field(default="fault", init=False)

    def envelope(self, n):
        """Intensity in [0, 1] of the fault in each of the n epochs of the trace."""
        e = np.zeros(n)
        start, end = self.onset, min(self.onset + self.duration, n)
        if end <= start:
            return e
        k = np.arange(end - start)
        level = np.ones(end - start)
        if self.ramp > 0:
            level = np.minimum(level, (k + 1) / (self.ramp + 1))
            level = np.minimum(level, (end - start - k) / (self.ramp + 1))
        e[start:end] = level
        return e

    def effects(self, n):  # pragma: no cover - abstract
        raise NotImplementedError

    def depth(self):
        """Main intensity parameter of the mechanism (for reporting)."""
        raise NotImplementedError

    def describe(self):
        d = asdict(self)
        d["mechanism"] = self.name
        return d


@dataclass
class ValidatorsOffline(Fault):
    """
    A share of the validators stops performing all duties (e.g. a large staking
    operator goes offline, or a client crashes on some machines). They do not
    attest, and their proposals are missed.
    """
    fraction: float = 0.1

    def __post_init__(self):
        self.name = "validators_offline"

    def effects(self, n):
        a = self.fraction * self.envelope(n)
        z = np.zeros(n)
        return Effects(off=a, wrong_s=z.copy(), wrong_t=z.copy(), wrong_h=z.copy(), p_miss=a,
                       stake_ratio=self.stake_ratio)

    def depth(self):
        return self.fraction


@dataclass
class ClientCrash(ValidatorsOffline):
    """All validators running one client crash (equivalent to ValidatorsOffline)."""

    def __post_init__(self):
        self.name = "client_crash"


@dataclass
class NetworkPartition(ValidatorsOffline):
    """
    A minority of the network is partitioned away. Seen from the canonical chain,
    its attestations are not included and its blocks are orphaned, which is the
    same effect as validators going offline.
    """

    def __post_init__(self):
        self.name = "network_partition"


@dataclass
class ClientConsensusBug(Fault):
    """
    A consensus bug in one client makes its validators follow an invalid fork.
    They keep attesting, but their target and head votes point to the wrong
    chain, and their proposals are not part of the canonical chain. The source
    vote stays correct, since the last justified checkpoint is shared.
    """
    client_share: float = 0.1

    def __post_init__(self):
        self.name = "client_consensus_bug"

    def effects(self, n):
        a = self.client_share * self.envelope(n)
        return Effects(off=np.zeros(n), wrong_s=np.zeros(n), wrong_t=a, wrong_h=a.copy(),
                       p_miss=a.copy(), stake_ratio=self.stake_ratio)

    def depth(self):
        return self.client_share


@dataclass
class LateBlocks(Fault):
    """
    Blocks propagate late (e.g. heavy blocks, overloaded relays). In each slot,
    the block is late with probability ``p_late``; a share ``late_voters`` of the
    slot's committee then votes for the parent block as head, and the late block
    is orphaned with probability ``orphan_rate`` (missed slot). The target vote is
    only affected when the first block of the epoch is late.
    """
    p_late: float = 0.2
    late_voters: float = 0.5
    orphan_rate: float = 0.3

    def __post_init__(self):
        self.name = "late_blocks"

    def effects(self, n):
        a = self.p_late * self.envelope(n)
        return Effects(off=np.zeros(n), wrong_s=np.zeros(n),
                       wrong_t=a * self.late_voters / 32, wrong_h=a * self.late_voters,
                       p_miss=a * self.orphan_rate, stake_ratio=self.stake_ratio)

    def depth(self):
        return self.p_late


@dataclass
class ProposerOutage(Fault):
    """
    Block proposals fail at a given rate (e.g. an MEV-relay or builder outage)
    while attesters keep working. Attesters of an empty slot vote for the
    previous block, which is the correct head, so attestations are unaffected.
    """
    rate: float = 0.1

    def __post_init__(self):
        self.name = "proposer_outage"

    def effects(self, n):
        a = self.rate * self.envelope(n)
        z = np.zeros(n)
        return Effects(off=z.copy(), wrong_s=z.copy(), wrong_t=z.copy(), wrong_h=z.copy(), p_miss=a,
                       stake_ratio=self.stake_ratio)

    def depth(self):
        return self.rate


@dataclass
class Composite:
    """Several independent faults in the same trace (e.g. an incident replay)."""
    faults: list
    name: str = "composite"

    @property
    def onset(self):
        return min(f.onset for f in self.faults)

    @property
    def duration(self):
        return max(f.onset + f.duration for f in self.faults) - self.onset

    def effects(self, n):
        out = Effects.zeros(n)
        for f in self.faults:
            out = out.combine(f.effects(n))
        return out

    def depth(self):
        return max(f.depth() for f in self.faults)

    def describe(self):
        return {"mechanism": self.name, "onset": self.onset, "duration": self.duration,
                "components": [f.describe() for f in self.faults]}


MECHANISMS = {
    "validators_offline": ValidatorsOffline,
    "client_crash": ClientCrash,
    "network_partition": NetworkPartition,
    "client_consensus_bug": ClientConsensusBug,
    "late_blocks": LateBlocks,
    "proposer_outage": ProposerOutage,
}

DEPTH_PARAMETER = {
    "validators_offline": "fraction",
    "client_crash": "fraction",
    "network_partition": "fraction",
    "client_consensus_bug": "client_share",
    "late_blocks": "p_late",
    "proposer_outage": "rate",
}


def make_fault(mechanism, depth, onset, duration, **kwargs):
    """Build a fault from its mechanism name and its main intensity parameter."""
    cls = MECHANISMS[mechanism]
    return cls(onset=onset, duration=duration, **{DEPTH_PARAMETER[mechanism]: depth}, **kwargs)
