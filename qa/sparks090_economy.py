#!/usr/bin/env python3
"""Synthetic paired-cohort Five Sparks sensitivity study; no game or network I/O."""

from argparse import ArgumentParser
from dataclasses import dataclass
import json
import random

HORIZONS = (7, 30, 90)
DELAYS = (12, 24, 48)
DAILY_CAP = 10
SEED = 90091
DEFAULT_PLAYERS = 5000
# Cost to finish at 2, 3, 4, or 5 sparks, in abstract surplus ordinary units.
COST = {1: 2, 2: 3, 3: 5, 4: 8}
METRICS = (
    "attempts", "deaths", "deaths_per_100_attempts", "ever_spirit_pct",
    "spirit_hours", "claims", "blocked_session_pct", "spirit_at_end_pct",
    "extra_sparks", "blocked_attempts_pct",
)


@dataclass(frozen=True)
class Profile:
    name: str
    hunting_from: int
    active: float
    attempts: tuple[int, int]
    lethal_normal: float
    lethal_risky: float
    risk_start: float
    risk_continue: float
    surplus: int
    extra_chance: float


PROFILES = (
    Profile("novice", 4, .75, (2, 2), .045, .18, .16, .60, 1, .30),
    Profile("regular", 1, .80, (2, 3), .035, .14, .14, .55, 2, .55),
    Profile("expert", 1, .90, (3, 5), .012, .07, .10, .45, 3, .65),
    Profile("high_risk", 1, .90, (4, 6), .085, .28, .30, .67, 2, .35),
)


def schedule(profile: Profile, rng: random.Random):
    """Emit shared candidate opportunities independent of the mechanic studied."""
    risky = False
    for day in range(1, max(HORIZONS) + 1):
        risky = rng.random() < (profile.risk_continue if risky else profile.risk_start)
        active = rng.random() < profile.active
        count = rng.randint(*profile.attempts) if active and day >= profile.hunting_from else 0
        assert count <= DAILY_CAP
        # Noon and 20:00 MSK; local zero is midnight. Per-attempt timestamps
        # separated by five minutes; no attempt overlaps the other session.
        hours = (12, 20) if count > 1 else (20,) if active else ()
        first = (count + 1) // 2 if len(hours) > 1 else count
        sessions = []
        p = profile.lethal_risky if risky else profile.lethal_normal
        for ix, hour in enumerate(hours):
            n = first if ix == 0 else count - first
            sessions.append(((day - 1) * 24 + hour, tuple(rng.random() < p for _ in range(n))))
        yield sessions, rng.random()


def trajectory(profile: Profile, planned, wait: int, extras: bool):
    sparks, bank = 5, 0
    entered_at = ready_at = None
    attempts = deaths = entries = claims = extras_used = blocked_attempts = 0
    blocked_whole_sessions = 0
    closed_spirit_minutes = 0
    safe_pending = profile.name == "novice"
    for day, (sessions, daily_extra_roll) in enumerate(planned, 1):
        for index, (hour, rolls) in enumerate(sessions):
            minute = hour * 60
            if entered_at is not None and minute >= ready_at:
                closed_spirit_minutes += minute - entered_at
                entered_at = ready_at = None
                sparks = 1
                claims += 1
            if index == 0 and sparks:
                bank += profile.surplus
                if extras and daily_extra_roll < profile.extra_chance and sparks < 5 and bank >= COST[sparks]:
                    bank -= COST[sparks]
                    sparks += 1
                    extras_used += 1
            if rolls and not sparks:
                blocked_whole_sessions += 1
            for turn, lethal in enumerate(rolls):
                time = minute + 5 * turn
                if not sparks:
                    blocked_attempts += 1
                    continue
                attempts += 1
                if safe_pending:
                    safe_pending = False
                    continue
                if not lethal:
                    continue
                deaths += 1
                sparks -= 1
                if not sparks:
                    entries += 1
                    entered_at, ready_at = time, time + 60 * wait
        if day in HORIZONS:
            observed = closed_spirit_minutes + (day * 24 * 60 - entered_at if entered_at is not None else 0)
            yield (attempts, deaths, int(entries > 0), observed, claims,
                   int(blocked_whole_sessions > 0), int(entered_at is not None), extras_used, blocked_attempts)


def run(players: int, seed: int, extras: bool):
    output = []
    for ix, profile in enumerate(PROFILES):
        rng = random.Random(seed + ix)
        totals = {w: [[0] * 9 for _ in HORIZONS] for w in DELAYS}
        for _ in range(players):
            planned = list(schedule(profile, rng))
            for w in DELAYS:
                for target, row in zip(totals[w], trajectory(profile, planned, w, extras), strict=True):
                    for i, value in enumerate(row):
                        target[i] += value
        for wait in DELAYS:
            for day, row in zip(HORIZONS, totals[wait], strict=True):
                a, d, ever, spirit_minutes, revives, blocked, ending, extra, denied = row
                result = (a/players, d/players, 100*d/a if a else 0, 100*ever/players, spirit_minutes/(60*players),
                          revives/players, 100*blocked/players, 100*ending/players, extra/players,
                          100*denied/(denied+a) if denied+a else 0)
                output.append(dict(profile=profile.name, day=day, wait=wait, **dict(zip(METRICS, result, strict=True))))
    return output


def self_test():
    p = PROFILES[-1]
    fixture = [([(12, (True,) * 10)], 1.0), ([(36, (False,))], 1.0)]
    fixture += [([], 1.0)] * 88
    short = next(trajectory(p, fixture, 12, False))
    long = next(trajectory(p, fixture, 48, False))
    assert short == (6, 5, 1, 24*60 - 20, 1, 0, 0, 0, 5), short
    assert long == (5, 5, 1, 156*60 - 20, 0, 1, 1, 0, 6), long
    novice = next(trajectory(PROFILES[0], fixture, 12, False))
    assert novice[0] == 7 and novice[1] == 5, novice
    assert run(7, SEED, True) == run(7, SEED, True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--players", type=int, default=DEFAULT_PLAYERS)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--no-extras", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.players < 1:
        parser.error("--players must be positive")
    self_test()
    if args.self_test:
        print("Five Sparks simulation invariants: PASS")
        return
    print(json.dumps(run(args.players, args.seed, not args.no_extras), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
