"""Dry Ridge expedition weather. Pure transition helpers; no I/O, time, HP or loot."""

from collections.abc import Mapping
from typing import Any

MAX_HEAT = 4
# First departure sees the breeze. Subsequent movements advance this forecast.
WINDS = ("breeze", "gust", "lull", "breeze", "gust", "breeze")
WIND_LABELS = {"lull": "Затишье", "breeze": "Ветер", "gust": "Порывы"}
CHOICE_LABELS = {
    "ridge_high": "Открытый гребень",
    "ridge_low": "Подветренная тропа",
    "ridge_shelter": "Укрыться у камней",
    "home": "Вернуться по сухой тропе",
}


def initial_weather() -> dict[str, Any]:
    return {"heat": MAX_HEAT, "windIndex": 0, "sheltered": False, "route": None,
            "pace": 0, "visibility": "concealed", "noise": "quiet", "returned": False}


def _high_cost(wind: str, burdened: bool, windproof: bool) -> int:
    return max(1, 1 + (wind != "lull") + (wind == "gust") + burdened - windproof)


def _wind(state: Mapping[str, Any]) -> str:
    return WINDS[state["windIndex"] % len(WINDS)]


def weather_choices(state: Mapping[str, Any], *, burdened: bool = False,
                    windproof: bool = False) -> list[dict[str, str]]:
    """Only eligible weather actions. Scope to the story's current node before exposing."""
    home = {"id": "home", "label": CHOICE_LABELS["home"],
            "note": "Спуск по знакомым вешкам, без платы и проверки тепла."}
    if state["returned"]:
        return [home]  # idempotent; outer story normally suppresses it after arrival
    wind = _wind(state)
    actions = []
    cost = _high_cost(wind, burdened, windproof)
    if state["heat"] >= cost:
        note = "В порывах хуже видны вешки, зато ветер глушит шаги." if wind == "gust" else (
            "Меньше переходов, но на виду." if wind == "lull" else "Меньше переходов, холоднее и шумнее.")
        actions.append({"id": "ridge_high", "label": CHOICE_LABELS["ridge_high"],
                        "note": f"{note} −{cost} тепла."})
    low_note = "Длиннее, зато держит тепло и скрывает шаги."
    if wind == "gust":
        low_note = "Длиннее, но вас плохо видно. Камни укрывают от порывов."
        if burdened and not windproof and state["heat"]:
            low_note = "Длиннее, вас плохо видно. С грузом в порывах: −1 тепла."
    elif burdened:
        low_note = "Длиннее, зато держит тепло. С грузом шаги слышны."
    actions.append({"id": "ridge_low", "label": CHOICE_LABELS["ridge_low"], "note": low_note})
    if not state["sheltered"] and state["heat"] < MAX_HEAT:
        actions.append({"id": "ridge_shelter", "label": CHOICE_LABELS["ridge_shelter"],
                        "note": f"Согреться: +{min(2, MAX_HEAT-state['heat'])} тепла. Погода не меняется."})
    return [*actions, home]


def step_weather(state: Mapping[str, Any], action: str, *, burdened: bool = False,
                 windproof: bool = False) -> dict[str, Any]:
    """Return a new weather state for one already-authorized story command."""
    result = dict(state)
    if action == "home":
        return {**result, "returned": True, "sheltered": False, "noise": "quiet",
                "visibility": "concealed"}
    if action not in {item["id"] for item in weather_choices(
            state, burdened=burdened, windproof=windproof)}:
        raise ValueError("ridge_weather_action_unavailable")
    if action == "ridge_shelter":
        return {**result, "sheltered": True, "heat": min(MAX_HEAT, state["heat"] + 2),
                "noise": "quiet", "visibility": "concealed"}

    wind = _wind(state)
    high = action == "ridge_high"
    return {
        **result,
        "heat": state["heat"] - _high_cost(wind, burdened, windproof) if high else
        max(0, state["heat"] - int(wind == "gust" and burdened and not windproof)),
        "windIndex": (state["windIndex"] + 1) % len(WINDS),
        "sheltered": False,
        "route": "high" if high else "low",
        "pace": state["pace"] + (2 if high else 1),
        "visibility": ("limited" if wind == "gust" else "clear") if high else "concealed",
        "noise": ("audible" if wind == "gust" else "loud") if high else
        ("audible" if burdened and wind != "gust" else "quiet"),
    }


def weather_hud(state: Mapping[str, Any], *, burdened: bool = False,
                windproof: bool = False) -> dict[str, Any]:
    wind = _wind(state)
    if state["returned"]:
        hint = "Вы вернулись по сухим вешкам."
    elif state["sheltered"]:
        hint = "За камнями теплее. Ветер на тропе не стих."
    elif state["heat"] < _high_cost(wind, burdened, windproof):
        hint = "На гребне мороз сковывает пальцы; за камнями снег лежит ровнее."
    elif wind == "gust":
        hint = "Порывы скрывают звук шагов, но на гребне трудно различить вешки."
    else:
        hint = "На гребне свистит ветер; за камнями тропа уходит в сторону."
    return {key: state[key] for key in ("heat", "sheltered", "visibility", "noise", "route", "pace")} | {
        "maxHeat": MAX_HEAT, "wind": wind, "windLabel": WIND_LABELS[wind], "hint": hint}


def detour(state: Mapping[str, Any], *, windproof: bool = False) -> dict[str, Any]:
    """Bypass a threat without a roll or a forced encounter. Cost shown before selection."""
    exposed = state["visibility"] != "concealed" and not state["sheltered"]
    cost = int(exposed and not windproof)
    return {**state, "heat": max(0, state["heat"] - cost), "sheltered": True,
            "noise": "quiet", "visibility": "concealed"}
