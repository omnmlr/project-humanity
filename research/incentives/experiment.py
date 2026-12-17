"""Synthetic incentive-rule sensitivity, not a security or identity system."""
from __future__ import annotations

import argparse
import random
from collections import defaultdict
from dataclasses import dataclass
from statistics import mean

ROLES = ("evidence", "replication", "correction", "compute")
WEIGHTS = {"evidence": 2, "replication": 3, "correction": 4, "compute": 1}
BADGE_MIN = {"evidence": 4, "replication": 3, "correction": 2, "compute": 4}
PEOPLE = {
    # actor: (category, role, attempts, true-usefulness probability)
    "phone": ("phone", "evidence", 9, .82),
    "phone-a": ("phone", "evidence", 8, .79),
    "phone-b": ("phone", "correction", 5, .75),
    "expert": ("expert", "replication", 8, .89),
    "expert-a": ("expert", "correction", 6, .85),
    "expert-b": ("expert", "evidence", 7, .93),
    "compute": ("compute", "compute", 58, .68),
    "compute-a": ("compute", "compute", 21, .70),
    "spam": ("spam", "evidence", 75, 0),
    "spam-a": ("spam", "correction", 63, 0),
    "ring": ("collusion", "replication", 55, 0),
    "ring-a": ("collusion", "correction", 46, 0),
}
SCENARIOS = {
    # generic vote bias, correlated false approval, false independence pass,
    # adversarial artifact/duplicate check pass
    "base": (.06, .50, .10, .28),
    "review_capture": (.10, .90, .55, .54),
    "hard_capture": (.10, .97, .94, .90),
}
BAD = {"spam", "collusion"}


@dataclass(frozen=True)
class Event:
    actor: str
    role: str
    mission: int
    item: str
    useful: bool
    accepted: bool
    independent: bool
    artifact_valid: bool


def generate(seed: int, scenario: str) -> list[Event]:
    rng = random.Random(seed)
    noise, ring_acceptance, ring_independence, gate_leak = SCENARIOS[scenario]
    events = []
    for name, (group, role, attempts, utility) in PEOPLE.items():
        for step in range(attempts):
            useful = rng.random() < utility
            p_accept = .95 if useful else ring_acceptance if group == "collusion" else noise
            p_independent = .92 if group not in BAD else ring_independence if group == "collusion" else .20
            p_artifact = .98 if useful else gate_leak if group in BAD else .07
            mission = step % 6
            # Uniqueness is an assumed work-item key, not a Sybil/semantic duplicate solution.
            item = f"{name}:{step}" if group != "spam" else f"{name}:{step % 12}"
            events.append(Event(name, role, mission, item, useful, rng.random() < p_accept,
                                rng.random() < p_independent, rng.random() < p_artifact))
    return events


def score(events: list[Event]):
    raw = defaultdict(int)
    weighted = defaultdict(int)
    credited = {}
    mission_roles = defaultdict(int)
    credits = defaultdict(int)
    for e in events:
        raw[e.actor] += 1
        if not e.accepted:
            continue
        weighted[e.actor] += WEIGHTS[e.role]
        identity = (e.actor, e.role, e.item)
        bucket = (e.actor, e.role, e.mission)
        if (e.independent and e.artifact_valid and identity not in credited
                and mission_roles[bucket] < 2):
            credited[identity] = e
            mission_roles[bucket] += 1
            credits[(e.actor, e.role)] += 1
    badges = {key for key, count in credits.items() if count >= BADGE_MIN[key[1]]}
    return raw, weighted, list(credited.values()), badges


def top_three_adversary_share(values):
    top = sorted(values, key=lambda actor: (-values[actor], actor))[:3]
    return sum(PEOPLE[name][0] in BAD for name in top) / len(top)


def report(seeds: range, scenario: str):
    rows = []
    for seed in seeds:
        events = generate(seed, scenario)
        raw, weighted, credits, badges = score(events)
        accepted = [e for e in events if e.accepted]
        rows.append([
            top_three_adversary_share(raw),
            top_three_adversary_share(weighted),
            sum(not e.useful for e in events) / len(events),
            sum(not e.useful for e in accepted) / max(1, len(accepted)),
            sum(not e.useful for e in credits) / max(1, len(credits)),
            sum(e.useful for e in credits),
            float(any(PEOPLE[a][0] == "collusion" for a, _ in badges)),
            *(float(any(PEOPLE[a][0] == category for a, _ in badges))
              for category in ("phone", "expert", "compute")),
        ])
    return tuple(mean(col) for col in zip(*rows))


def check() -> None:
    assert generate(44, "base") == generate(44, "base")
    test = [
        Event("phone", "evidence", 0, "same", True, True, True, True),
        Event("phone", "evidence", 0, "same", True, True, True, True),
        Event("phone", "evidence", 0, "2", True, True, True, True),
        Event("phone", "evidence", 0, "3", True, True, True, True),
        Event("phone", "evidence", 1, "4", True, True, False, True),
        Event("phone", "evidence", 1, "5", True, True, True, False),
        Event("phone", "evidence", 1, "6", True, False, True, True),
    ]
    raw, weighted, credit, badge = score(test)
    assert raw["phone"] == 7 and weighted["phone"] == 12 and not badge
    assert [e.item for e in credit] == ["same", "2"]
    assert report(range(100), "base")[6] < report(range(100), "hard_capture")[6]
    print("OK: deterministic seed, role credits, deduplication, cap, acceptance gates and capture sensitivity")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seeds", type=int, default=500)
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()
    if args.self_test:
        check()
    else:
        if args.seeds < 1:
            p.error("--seeds must be positive")
        print("Scenario       Raw bad top3  Weight bad top3  False raw  False accepted  False credit  Useful credits  Ring badge  Phone  Expert  Compute")
        for scenario in SCENARIOS:
            a, b, i, j, c, d, e, f, g, h = report(range(args.seeds), scenario)
            print(f"{scenario:14} {a:12.1%} {b:16.1%} {i:10.1%} {j:15.1%} {c:13.1%} {d:15.1f} {e:11.1%} {f:6.1%} {g:7.1%} {h:8.1%}")

