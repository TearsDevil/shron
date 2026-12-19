#!/usr/bin/env python3
"""Paired synthetic SHR-DEV-092 sensitivity; no server or player data."""
from argparse import ArgumentParser
from dataclasses import dataclass
from math import ceil
import json
import random

import sparks090_economy as r1
from sparks092_rules import severity_distribution

HOUR = 60
NATURAL = 48 * HOUR
FREE = 24 * HOUR
FLOOR = 12 * HOUR
TASK_REDUCTION = 3 * HOUR
# Abstract surplus units and a second, non-tradable ritual token.
RITE4 = 8
RITE5 = 12
TOKEN_CHANCE = {"novice": .02, "regular": .04, "expert": .08, "high_risk": .07}
TASK_CHANCE = {"novice": .72, "regular": .65, "expert": .55, "high_risk": .50}
PROFILE_NAMES = {"novice": "Начинающий", "regular": "Обычный",
                 "expert": "Опытный", "high_risk": "Высокий риск"}


@dataclass
class Clock:
    sparks: int = 5
    natural_at: int | None = None
    entered_at: int | None = None
    ready_at: int | None = None
    used_tasks: int = 0

    def natural(self, now):
        accrued = 0
        while self.natural_at is not None and now >= self.natural_at:
            assert self.entered_at is None and 1 <= self.sparks < 3
            self.sparks += 1
            accrued += 1
            self.natural_at = self.natural_at + NATURAL if self.sparks < 3 else None
        return accrued

    def debit(self, now):
        if self.entered_at is not None or not self.sparks:
            return False
        self.sparks -= 1
        if not self.sparks:
            self.entered_at, self.ready_at = now, now + FREE
            self.used_tasks = 0
            self.natural_at = None
        elif self.sparks < 3 and self.natural_at is None:
            self.natural_at = now + NATURAL
        return True

    def task(self, task_id, now):
        if type(task_id) is not int or not 0 <= task_id < 4:
            return False
        bit = 1 << task_id
        if self.entered_at is None or self.used_tasks & bit or now >= self.ready_at:
            return False
        self.used_tasks |= bit
        self.ready_at = max(self.entered_at + FLOOR, self.ready_at - TASK_REDUCTION)
        return True

    def claim(self, now):
        if self.entered_at is None or now < self.ready_at:
            return None
        duration = now - self.entered_at
        self.entered_at = self.ready_at = None
        self.used_tasks = 0
        self.sparks = 1
        self.natural_at = now + NATURAL
        return duration

    def rite(self, wanted, bank, token):
        if self.entered_at is not None or wanted != self.sparks + 1:
            return bank, token, False
        cost = {4: RITE4, 5: RITE5}.get(wanted)
        if cost is None or bank < cost or (wanted == 5 and not token):
            return bank, token, False
        self.sparks = wanted
        return bank - cost, token - int(wanted == 5), True




def expanded(profile, planned, rng, *, chores=2, rites=True):
    clock = Clock()
    bank = token = 0
    attempts = deaths = entries = claims = extras_used = blocked_attempts = 0
    blocked_whole_sessions = closed_minutes = natural_count = rite4 = rite5 = tasks = 0
    safe_pending = profile.name == "novice"
    for day, (sessions, daily_extra_roll) in enumerate(planned, 1):
        # Pre-generate comparison draws unconditionally. Variants consume the
        # same per-visit opportunities even when prior outcomes diverge.
        visit_rolls = [(rng.random(), rng.random(), [rng.random() for _ in turns])
                       for _, turns in sessions]
        for index, ((hour, rolls), (task_roll, token_roll, after_fight)) in enumerate(
                zip(sessions, visit_rolls, strict=True)):
            minute = hour * HOUR
            natural_count += clock.natural(minute)
            # If already ready, always take the free rite before optional chores.
            if clock.entered_at is not None:
                duration = clock.claim(minute)
                if duration is None and task_roll < TASK_CHANCE[profile.name]:
                    free_tasks = [i for i in range(4) if not clock.used_tasks & (1 << i)]
                    for task in free_tasks[:chores]:
                        if clock.task(task, minute):
                            tasks += 1
                    duration = clock.claim(minute)
                if duration is not None:
                    claims += 1
                    closed_minutes += duration
            if index == 0 and clock.sparks:
                bank += profile.surplus
                if token_roll < TOKEN_CHANCE[profile.name]:
                    token = min(1, token + 1)
                if rites and daily_extra_roll < profile.extra_chance and clock.sparks in (3, 4):
                    wanted = clock.sparks + 1
                    bank, token, applied = clock.rite(wanted, bank, token)
                    extras_used += applied
                    rite4 += int(wanted == 4 and applied)
                    rite5 += int(wanted == 5 and applied)
            if rolls and not clock.sparks:
                blocked_whole_sessions += 1
            for turn, lethal in enumerate(rolls):
                time = minute + 5 * turn
                if not clock.sparks:
                    blocked_attempts += 1
                    continue
                natural_count += clock.natural(time)
                attempts += 1
                if safe_pending:
                    safe_pending = False
                    continue
                if lethal:
                    assert clock.debit(time)
                    deaths += 1
                    if not clock.sparks:
                        entries += 1
                        if after_fight[turn] < TASK_CHANCE[profile.name]:
                            for task in range(chores):
                                assert clock.task(task, time)
                                tasks += 1
        if day in r1.HORIZONS:
            observed = closed_minutes + (day * 24 * HOUR - clock.entered_at if clock.entered_at is not None else 0)
            yield ((attempts, deaths, int(entries > 0), observed, claims, int(blocked_whole_sessions > 0),
                    int(clock.entered_at is not None), extras_used, blocked_attempts),
                   (natural_count, rite4, rite5, tasks))


def row(profile, day, variant, samples, extras):
    n = len(samples)
    totals = [sum(col) for col in zip(*samples, strict=True)]
    att, dead, ever, hours, revives, blocked, ending, _, denied = totals
    affected = sorted(r[3] / 60 for r in samples if r[2])
    tally = sorted(r[3] / 60 for r in samples)
    p90 = lambda v: v[ceil(len(v) * .9) - 1] if v else None
    return dict(profile=profile, day=day, variant=variant, attempts=att/n,
                deaths=dead/n, deaths_per_100=100*dead/att if att else 0,
                ever_zero_pct=100*ever/n, spirit_hours=hours/(60*n),
                spirit_p90=p90(tally), spirit_p90_affected=p90(affected), claims=revives/n,
                necessary_revives=(revives+ending)/n,
                blocked_session_pct=100*blocked/n, spirit_at_end_pct=100*ending/n,
                blocked_attempts_pct=100*denied/(denied+att) if denied+att else 0,
                recovery={k: sum(x[i] for x in extras)/n for i, k in enumerate(("natural","rite4","rite5","tasks"))}
                if extras else None)


def run(players, seed):
    data = []
    variants = ("r1_24", "r2", "r2_no_chores", "r2_no_rites")
    for profile_n, profile in enumerate(r1.PROFILES):
        rng = random.Random(seed + profile_n)
        cells = {(v, d): ([], []) for v in variants for d in r1.HORIZONS}
        for player in range(players):
            planned = list(r1.schedule(profile, rng))
            for day, stats in zip(r1.HORIZONS, r1.trajectory(profile, planned, 24, True), strict=True):
                cells["r1_24", day][0].append(stats)
            for variant, chores, rites in (("r2", 2, True), ("r2_no_chores", 0, True), ("r2_no_rites", 2, False)):
                local = random.Random((seed + profile_n) * 1_000_003 + player)
                for day, (stats, extra) in zip(r1.HORIZONS, expanded(profile, planned, local, chores=chores, rites=rites), strict=True):
                    samples, extras = cells[variant, day]
                    samples.append(stats)
                    extras.append(extra)
        for day in r1.HORIZONS:
            for variant in variants:
                data.append(row(profile.name, day, variant, *cells[variant, day]))
    return data


def format_pair(rows):
    by_key = {(r["profile"], r["day"], r["variant"]): r for r in rows}
    keys = ("deaths", "ever_zero_pct", "spirit_hours", "spirit_p90_affected", "necessary_revives",
            "blocked_session_pct", "blocked_attempts_pct")
    for profile, name in PROFILE_NAMES.items():
        print(f"### {name}\n")
        print("| Дней | Смерти | Ноль, % | Навь, ч | P90 в Нави*, ч | Нужные возвраты | Сеанс пропущен, % | Попытки пропущены, % |")
        print("|---:|---:|---:|---:|---:|---:|---:|---:|")
        for day in r1.HORIZONS:
            a = by_key[profile, day, "r1_24"]
            b = by_key[profile, day, "r2"]
            show = lambda value: f"{value:.2f}" if value is not None else "н/д"
            print("| " + " | ".join([str(day), *(f"{show(a[k])} → {show(b[k])}" for k in keys)]) + " |")
        print()
    print("### Чувствительность, 90 дней\n")
    print("| Профиль | Простой, ч: R2 / без дел / без обрядов 4–5 | Пропущено попыток, %: R2 / без дел / без обрядов 4–5 | Естественные искры / обряды 4 / обряды 5 (R2) |")
    print("|---|---:|---:|---:|")
    for profile, name in PROFILE_NAMES.items():
        main, no_action, no_rites = (by_key[profile, 90, v] for v in ("r2", "r2_no_chores", "r2_no_rites"))
        rows = (main, no_action, no_rites)
        series = lambda k: " / ".join(f"{r[k]:.2f}" for r in rows)
        recovered = " / ".join(f"{main['recovery'][k]:.2f}" for k in ("natural", "rite4", "rite5"))
        print(f"| {name} | {series('spirit_hours')} | {series('blocked_attempts_pct')} | {recovered} |")


def self_test():
    c = Clock()
    for _ in range(5):
        assert c.debit(0)
    assert c.sparks == 0 and c.ready_at == FREE and c.natural(48 * HOUR) == 0
    assert not c.debit(1) and c.claim(1) is None
    for i in range(4):
        assert c.task(i, 0)
        assert not c.task(i, 0)
    assert c.ready_at == FLOOR
    assert not c.task(4, 0) and not c.task(-1, 0)
    assert c.claim(FLOOR - 1) is None and c.claim(FLOOR) == FLOOR
    assert c.claim(FLOOR) is None and c.sparks == 1
    assert c.natural(FLOOR + NATURAL - 1) == 0
    assert c.natural(FLOOR + 100*NATURAL) == 2 and c.sparks == 3
    assert c.natural(FLOOR + 100*NATURAL) == 0
    assert c.rite(4, RITE4, 0) == (0, 0, True)
    assert c.rite(4, RITE4, 0) == (RITE4, 0, False)
    assert c.rite(5, RITE5, 0) == (RITE5, 0, False)
    assert c.rite(5, RITE5, 1) == (0, 0, True)
    assert c.rite(5, RITE5, 1) == (RITE5, 1, False)
    assert run(7, r1.SEED) == run(7, r1.SEED)
    prior = {(x["profile"],x["day"]):x for x in r1.run(31, r1.SEED, True) if x["wait"]==24}
    for x in run(31, r1.SEED):
        if x["variant"] == "r1_24":
            y = prior[x["profile"],x["day"]]
            assert x["deaths"] == y["deaths"] and x["spirit_hours"] == y["spirit_hours"]
    low = severity_distribution(region=.2,enemy=.25,hp=.6,stamina=.7,gear=.8,escape=.65)
    high = severity_distribution(region=.8,enemy=.85,hp=.1,stamina=.2,gear=.25,escape=.2)
    assert abs(sum(low.values()) - 1) < 1e-12
    assert abs(sum(high.values()) - 1) < 1e-12 and high["death"] > low["death"]


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--players",type=int,default=r1.DEFAULT_PLAYERS)
    parser.add_argument("--seed",type=int,default=r1.SEED)
    parser.add_argument("--self-test",action="store_true")
    parser.add_argument("--markdown",action="store_true")
    args = parser.parse_args()
    if args.players < 1:
        parser.error("--players must be positive")
    self_test()
    if args.self_test:
        print("SHR-DEV-092 paired simulation invariants: PASS")
        return
    rows = run(args.players, args.seed)
    if args.markdown:
        format_pair(rows)
    else:
        print(json.dumps(rows,indent=2,allow_nan=False))

if __name__ == "__main__":
    main()
