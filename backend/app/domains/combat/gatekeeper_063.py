"""Deterministic solo Gatekeeper phases, never offered as an arena doctrine."""
from secrets import randbits
from typing import NamedTuple

ID = "story_gatekeeper"
NAME = "Гатейник"
HP = 138
TURN_LIMIT = 30
DOCTRINE = {"id": ID, "hp": HP, "name": NAME, "pattern": ("strike", "heavy", "strike", "heavy")}

class Phase(NamedTuple):
    label: str
    pattern: tuple[str, ...]
    strike: int
    heavy: int

PHASES = {
    1: Phase("Страж переправы", DOCTRINE["pattern"], 12, 26),
    2: Phase("Последний приказ", ("brace", "strike", "heavy", "strike"), 14, 29),
    3: Phase("Ярость утопленных", ("heavy", "brace", "strike"), 17, 39),
}
TELEGRAPH = {
    (1, "strike"): ("Короткий взмах палицей", "Быстрый взмах. Можно ответить лёгким ударом."),
    (1, "brace"): ("Ставит палицу поперёк", "Он не ударит. Восстанови силы или нанеси лёгкий удар."),
    (1, "heavy"): ("Проверяет прочность настила", "Сильный замах: уклонись или прикройся."),
    (2, "brace"): ("Держит корневую палицу наготове", "Тяжёлый удар вызовет ответ. Выжди или нанеси быстрый колющий удар."),
    (2, "strike"): ("Опускает палицу", "Пока палица опущена, удар не вызовет контратаку."),
    (2, "heavy"): ("Заносит палицу над плечом", "Уклонись от удара либо прикройся."),
    (3, "heavy"): ("Поднимает палицу обеими руками", "Опасный удар. После него противник потеряет опору."),
    (3, "brace"): ("Теряет опору", "Гатейник не атакует: самое безопасное время для сильного удара."),
    (3, "strike"): ("Взмахивает палицей с ходу", "Обычный выпад. Береги силы для следующего замаха."),
}

def number(hp: int) -> int:
    # Three separated bands; a large strike cannot skip the counter phase.
    return 3 if hp <= 44 else 2 if hp <= 92 else 1

def phase_info(state: dict) -> dict:
    n = number(state["enemyHp"])
    return {"number": n, "label": PHASES[n].label}

def telegraph(state: dict) -> tuple[str, str]:
    n = number(state["enemyHp"])
    label, hint = TELEGRAPH[n, state["intent"]] if state["status"] in {"ready", "active"} else (
        "Бой завершён", "")
    return label, hint

# A phrase contains a safe guard/recovery turn and at most one heavy. The
# phase-three heavy is always followed by its announced opening. All phrases
# end on a non-heavy, so concatenation cannot create repeated heavy attacks.
PHRASES = {
    1: (
        ("strike", "heavy", "brace", "strike"),
        ("heavy", "strike", "brace"),
        ("strike", "brace", "heavy", "strike"),
        ("brace", "strike", "heavy", "strike"),
    ),
    2: (
        ("brace", "strike", "heavy", "strike"),
        ("strike", "heavy", "brace"),
        ("heavy", "strike", "brace", "strike"),
        ("brace", "heavy", "strike"),
    ),
    3: (
        ("heavy", "brace", "strike"),
        ("strike", "heavy", "brace"),
        ("strike", "strike", "heavy", "brace"),
    ),
}
AI_KEY = "gatekeeperAI1"
_MASK = (1 << 64) - 1


def next_intent(state: dict, phase: int, *, previous: str | None) -> str:
    """Pick only the *next* turn's intent from persisted phrase/rng state.

    Does not receive or inspect the triggering command, hero equipment, HP,
    stamina or current effects. Only the boss's phase and previous intent
    constrain a new phrase. The current action always uses state['intent'].
    """
    ai = state[AI_KEY]
    step = ai["step"] + 1
    phrases = PHRASES[phase]
    if ai["phase"] != phase or step >= len(phrases[ai["phrase"]]):
        allowed = [i for i, p in enumerate(phrases)
                   if previous != "heavy" or p[0] != "heavy"]
        if ai["phase"] == phase and ai["phrase"] in allowed and len(allowed) > 1:
            allowed.remove(ai["phrase"])
        rng = (ai["rng"] * 6364136223846793005 + 1442695040888963407) & _MASK
        ai.update(phase=phase, rng=rng, phrase=allowed[(rng >> 32) % len(allowed)])
        step = 0
    ai["step"] = step
    return phrases[ai["phrase"]][step]


def seed_new_attempt(state: dict, seed: int | None = None) -> None:
    # Production players never send a seed. Tests pass one directly to the
    # engine, not through an endpoint.
    state[AI_KEY] = {"rng": randbits(64) if seed is None else seed & _MASK,
                     "phase": 0, "phrase": 0, "step": -1}
    state["intent"] = next_intent(state, 1, previous=None)
