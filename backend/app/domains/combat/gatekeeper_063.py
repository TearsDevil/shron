"""Deterministic solo Gatekeeper phases, never offered as an arena doctrine."""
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
    (1, "strike"): ("Скупой укол", "Короткий выпад. Можно ответить быстрым ударом."),
    (1, "heavy"): ("Проверяет прочность настила", "Сильный замах: уклонись или прикройся."),
    (2, "brace"): ("Выставляет щит для ответа", "Тяжёлый удар по щиту вызовет ответ. Выжди или коли."),
    (2, "strike"): ("Опускает край щита", "Пока щит опущен, удар не вызовет контратаку."),
    (2, "heavy"): ("Замахивается над щитом", "Уклонись от удара либо прикройся."),
    (3, "heavy"): ("Поднимает оружие обеими руками", "Опасный удар. После него противник потеряет опору."),
    (3, "brace"): ("Теряет опору", "Гатейник не атакует: самое безопасное время для сильного удара."),
    (3, "strike"): ("Хватает воздух, затем колет", "Обычный выпад. Береги силы для следующего замаха."),
}

def number(hp: int) -> int:
    # Three separated bands; a large strike cannot skip the shield phase.
    return 3 if hp <= 44 else 2 if hp <= 92 else 1

def phase_info(state: dict) -> dict:
    n = number(state["enemyHp"])
    return {"number": n, "label": PHASES[n].label}

def telegraph(state: dict) -> tuple[str, str]:
    n = number(state["enemyHp"])
    label, hint = TELEGRAPH[n, state["intent"]] if state["status"] in {"ready", "active"} else (
        "Бой завершён", "")
    return label, hint
