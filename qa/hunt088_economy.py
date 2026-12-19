"""Finite-state projection, not real player telemetry or a scheduler."""
from math import ceil

RATES = {
    "slope_wolf": 14, "pilot_leech": 12, "bell_raven": 10, "pilot_marsh_hunter": 10,
    "mavka": 9, "boundary_guard": 8, "bog_wraith": 7, "frost_wanderer": 6, "lost_watchman": 8,
}
PITY = 15
POLICIES = (("4/day", 4), ("10/day", 10), ("attrition only (example: 16/day)", 16))


def expectation(p, wins=25):
    """First-drop mean; chance of first drop by ten; expected total in wins."""
    states = [1.0] + [0.0] * (PITY - 1)
    count = 0.0
    for _ in range(wins):
        drop = sum(states[:-1]) * p + states[-1]
        states = [drop, *(x * (1 - p) for x in states[:-1])]
        assert abs(sum(states) - 1) < 1e-10
        count += drop
    return sum((1-p)**n for n in range(PITY)), 1 - (1-p)**10, count


if __name__ == "__main__":
    print("species                       rate   first wins  P <=10   trophies/25  first attempts @84%")
    for enemy, rate in RATES.items():
        first, by_ten, count = expectation(rate / 100)
        print(f"{enemy:27s} {rate:3d}% {first:11.2f} {by_ten:8.1%} {count:13.2f} {first/.84:18.2f}")
    print("\nCautious trail: contact=.84, resource-only=.08, lost=.08")
    for win_rate in (0.84, 0.60):
        for label, budget in POLICIES:
            print(f"{win_rate:.0%} {label}: {win_rate*budget:.2f} wins/day, "
                  f"{(win_rate+.08)*budget:.2f} materials/day, "
                  f"25 wins/{25/(budget*win_rate):.2f} days, all 9/{225/(budget*win_rate):.2f} days; "
                  f"absolute best across all 9 {ceil(225/budget)} calendar days")
