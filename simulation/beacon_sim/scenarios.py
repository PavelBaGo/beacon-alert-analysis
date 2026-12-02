"""
Catalog of realistic disruption scenarios.

Each scenario is a real-world cause of disruption, translated into one of the
failure mechanisms of ``faults.py``, with a range of affected shares of the
validator set taken from the current distribution of clients and hosting
providers (approximate, late 2026, about 750,000 active validators):

    Consensus-layer clients        Prysm ~20 %, Lighthouse ~50 % (large)
                                   Lodestar ~5 %, Nimbus ~10 % (minor)
    Execution-layer clients        Geth ~60 %, Nethermind ~20 %
    Cloud providers                OVH ~10 %, AWS ~15 %
    Staking operators              a single node operator ~2 %, a large custodian ~10 %
                                   (approximate)

A client bug can show up in two ways, and both are simulated:
  * crash: the client's nodes stop, so its validators neither attest nor propose
    (``client_crash``);
  * consensus bug: the client's nodes follow an invalid fork, so its validators
    keep attesting but with wrong target and head votes (``client_consensus_bug``).

An execution-layer bug has the same two forms: the EL client crashes, so the
attached beacon nodes cannot attest or propose (``client_crash``), or it accepts
an invalid block, so the attached beacon nodes follow an invalid fork
(``client_consensus_bug``).

An MEV-relay outage only affects block production, and only briefly: proposers
fall back to a locally built block, or to a block without execution payload,
and attestations are unaffected. It is modeled as a small share of missed
proposals (``proposer_outage``), for slots in which the fallback comes too late.
It is a benign event, used to check that the system does not over-react.

A cloud provider can fail in two ways:
  * outage: its validators are offline for some time (``validators_offline``),
    swept over the same durations as the other scenarios;
  * ban of blockchain activity: its validators are offline from the onset
    until operators migrate, i.e. for the rest of the trace.

The shares are the ``depth`` of each scenario. They define the scenario, not
its severity: the ground truth (``ground_truth.py``) is computed from the
protocol outcome. For instance, a consensus bug in a client with more than
one-third of the validators prevents justification, so it is ``critical``
whatever its tier would be from its share alone.
"""

from dataclasses import dataclass, field

UNTIL_END = -1  # duration: from the onset to the end of the trace


@dataclass(frozen=True)
class Scenario:
    name: str
    mechanism: str
    depths: tuple
    labels: dict = field(default_factory=dict)  # depth -> reference (e.g. a client)
    durations: tuple = None  # None: the default durations of the experiment
    description: str = ""


CATALOG = [
    Scenario("large_client_consensus_bug", "client_consensus_bug", (0.20, 0.30, 0.40, 0.50),
             {0.20: "Prysm", 0.50: "Lighthouse"},
             description="Major disruption: a large CL client follows an invalid fork."),
    Scenario("large_client_crash", "client_crash", (0.20, 0.30, 0.40, 0.50),
             {0.20: "Prysm", 0.50: "Lighthouse"},
             description="Major disruption: all nodes of a large CL client crash."),
    Scenario("minor_client_consensus_bug", "client_consensus_bug", (0.05, 0.075, 0.10),
             {0.05: "Lodestar", 0.10: "Nimbus"},
             description="Moderate disruption: a minor CL client follows an invalid fork."),
    Scenario("minor_client_crash", "client_crash", (0.05, 0.075, 0.10),
             {0.05: "Lodestar", 0.10: "Nimbus"},
             description="Moderate disruption: all nodes of a minor CL client crash."),
    Scenario("el_client_consensus_bug", "client_consensus_bug", (0.20, 0.40, 0.60),
             {0.20: "Nethermind", 0.60: "Geth"},
             description="An EL client accepts an invalid block; its beacon nodes follow an invalid fork."),
    Scenario("el_client_crash", "client_crash", (0.20, 0.40, 0.60),
             {0.20: "Nethermind", 0.60: "Geth"},
             description="An EL client crashes; the attached beacon nodes cannot attest or propose."),
    Scenario("mev_relay_outage", "proposer_outage", (0.01, 0.02, 0.05),
             description="Relays fail; proposers fall back to local blocks, a few proposals are missed."),
    Scenario("staking_operator_outage", "validators_offline", (0.02, 0.05, 0.10),
             {0.02: "node operator", 0.10: "large custodian"},
             description="All validators of one staking operator go offline."),
    Scenario("cloud_outage", "validators_offline", (0.10, 0.125, 0.15),
             {0.10: "OVH", 0.15: "AWS"},
             description="A large cloud provider goes down."),
    Scenario("cloud_ban", "validators_offline", (0.10, 0.125, 0.15),
             {0.10: "OVH", 0.15: "AWS"}, durations=(UNTIL_END,),
             description="A large cloud provider bans blockchain activity."),
]

SCENARIOS = {s.name: s for s in CATALOG}


def depth_label(scenario, depth):
    ref = SCENARIOS[scenario].labels.get(depth) if scenario in SCENARIOS else None
    return f"{depth:g} ({ref})" if ref else f"{depth:g}"
