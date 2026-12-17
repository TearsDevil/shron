"""Ordinary opponents for the existing closed arena, not world encounters."""
from typing import Literal

EnemyProfile = Literal["pressure", "bulwark", "bog_wraith", "mavka", "pilot_leech", "pilot_marsh_hunter"]

# bog_wraith and mavka already exist in monsters_bosses.json. The pilot_* IDs
# explicitly denote opponents with no canonical mob ID in the live catalog.
PROFILES = {
    "bog_wraith": dict(name="Болотник", hp=85, strike=16, heavy=32,
        pattern=("brace", "heavy", "strike"), mechanic="recovery",
        note="Долгий замах. Уклонись от тяжёлого удара и бей в брешь.",
        labels={"brace":"Заносит палицу", "heavy":"Тяжёлый удар палицей"},
        hints={"brace":"Он не ударит в этот ход.", "heavy":"Уклонение откроет брешь."}),
    "mavka": dict(name="Мавка", hp=70, strike=14, heavy=22,
        pattern=("brace", "heavy", "strike"), mechanic="curse",
        note="Морок отнимает силы. Не оставайся без выносливости перед всплеском.",
        labels={"brace":"Собирает морок", "heavy":"Всплеск морока"},
        hints={"brace":"Пора восстановить силы.", "heavy":"Защита смягчит морок; уклонение сорвёт его."}),
    "pilot_leech": dict(name="Пиявочник", hp=78, strike=13, heavy=23,
        pattern=("strike", "heavy", "strike", "brace"), mechanic="poison",
        note="Заражает ядом. Защита или уклонение спасут; противоядие снимет эффект.",
        labels={"heavy":"Держись: ядовитый бросок", "brace":"Припадает к воде"},
        hints={"heavy":"Яд действует два хода. Прикройся или уйди с линии удара."}),
    "pilot_marsh_hunter": dict(name="Топяной ловчий", hp=76, strike=17, heavy=22,
        pattern=("strike", "brace", "strike", "heavy"), mechanic="counter",
        note="Уходит от быстрых ударов в стойке и отвечает на тяжёлые. Выжди.",
        labels={"strike":"Быстрый выпад", "brace":"Готовит контратаку", "heavy":"Решающий выпад"},
        hints={"brace":"Не бей в стойку. Восстанови силы или примени припас."}),
}


def choices():
    return [dict(id=key, label=p["name"], name=p["name"], note=p["note"], ordinary=True)
            for key, p in PROFILES.items()]
