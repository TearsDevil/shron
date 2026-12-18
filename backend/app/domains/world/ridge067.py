"""Private, additive chapter 2 state. No inference from inventory or legacy regions."""
from copy import deepcopy
from ipaddress import ip_address

from app.core.config import settings
from app.domains.world import mire063

KEY = "dry_ridge067"
TROPHY = {"code": "ridge_cracked_clapper", "name": "Расколотое било"}
BRANCHES = {
    "restore": ("Дозор ждёт", "Борислав кладёт на стол копию открытого перечня. На краю три зарубки: дальняя дозорная точка ещё могла отвечать.", "Сверить список дозора", "Список с зарубками"),
    "burn": ("Сухая дорога", "Под золой старой гати нашли след сапога к сухому берегу. Борислав просит проверить, куда повели людей, не возвращая старую переправу.", "Взять зарисовку сухого обхода", "След на сухой кромке"),
    "secret": ("Ответ без свидетелей", "Борислав выжидает, пока изба опустеет. Промежутки между тремя ударами совпали с пометкой у дальней дозорной точки.", "Запомнить интервалы стука", "Интервалы трёх ударов"),
}
DECISIONS = {
    "beacon": ("Зажечь безопасный сигнал", "Выжившие узнают путь к укрытию. Имена в дозорном списке остаются закрыты."),
    "silent": ("Отметить тропу без звона", "Дорогу найдут по вешкам; открытый сигнал не выдаст места, где прячутся люди."),
    "witness": ("Вернуться со свидетельством", "Схема пути остаётся у проводников; в летопись попадёт рассказ с согласия свидетелей."),
}
CONSEQUENCES = {
    "restore": "Новая дорога дополняет общинную переправу; общий дозор остаётся.",
    "burn": "Сухая тропа становится основным путём. Сожжённую гать не восстанавливают.",
    "secret": "Проводники получают путь без стёртой приписки и имён свидетелей.",
}


def isolated(url):
    """No production activation in this candidate, even with a flag set by mistake."""
    if not settings.enable_ridge067 or settings.app_env.strip().lower() not in {"development", "test"}:
        return False
    if url.drivername != "postgresql+asyncpg" or url.database != "shron_mire063_ridge067" or url.query:
        return False
    try:
        return ip_address(url.host or "").is_loopback
    except ValueError:
        return False


def branch(raw):
    old = raw.get(mire063.KEY) or {}
    decision = old.get("decision")
    if (decision in BRANCHES and old.get("status") in {"complete", "pending"} and old.get("atHut") is True
            and old.get("readyForNext") is True and mire063.BOSS in old.get("defeated", ())):
        return decision
    return None


def away(raw):
    return bool((raw.get(KEY) or {}).get("away"))


def initial(decision):
    assert decision in BRANCHES
    return dict(v=1, revision=0, step="briefing", firstDecision=decision, away=False,
                clues=[], weather=None, visited=[], encounter=None, battle=None,
                choice=None, rewardGranted=False, log=[], checkpoint="ascent", favor=None)


def copy_state(raw):
    saved = raw.get(KEY)
    return deepcopy(saved) if saved else initial(branch(raw))


def entry(raw, enabled):
    if not enabled or raw.get("edge") or not branch(raw):
        return None
    return {"canOpen": True, "mustResume": away(raw)}
