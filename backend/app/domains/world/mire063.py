"""Versioned personal investigation; the 0.6.0 route remains unchanged."""

from app.domains.world import grave173
from functools import lru_cache
import ipaddress
import json
import re

from app.core.config import settings
from app.domains.world import mire060

KEY = "mire_boss063"
REGION_ID = mire060.REGION_ID
BOSS = "story_gatekeeper"
TROPHY = {"code": "mire_gatekeeper_sign", "name": "Знак смотрителя гати"}
REQUIRED = {mire060.CLUE_ID, "patrol_track", "sluice_marks"}
OPENINGS = {"approach_bolotnik": "bog_wraith", "track_hunter": "pilot_marsh_hunter",
            "probe_silt": "pilot_leech", "listen_mavka": "mavka", "prepare_boss": BOSS}
VICTORY_LOOT = {"bog_wraith": "bog_oak", "mavka": "bast", "pilot_leech": "marsh_slime",
                "pilot_marsh_hunter": "bast"}
DECISIONS = ("restore", "burn", "secret")
LEECH = "pilot_leech"
KEEPER_GUARD = "keeper_guard_notes"
CARRY_LIMIT = 24  # only for claiming this new unique trophy, not a global inventory change
EPISODES = ("alarm", "tracks", "patrol", "backwater", "order", "sluice")
BUSY = {"prepare", "combat", "return", "decision", "report", "pending"}


@lru_cache(maxsize=1)
def content():
    return json.loads((settings.game_data_dir / "mire_story_063.json").read_text())


@lru_cache(maxsize=1)
def drop_names():
    data = json.loads((settings.game_data_dir / "drops.json").read_text())
    return {e["template_code"]:e["name"] for table in data["tables"].values()
            for e in table if e["category"]=="RESOURCE"}


def initial():
    return dict(version=1, revision=0, status="available", episode="alarm", atHut=True,
                clues=[mire060.CLUE_ID], optional=[], defeated=[], visited=[], choicesLog=[],
                chronicle=[], attempt=0, battle=None, activeEnemy=None, rewardStatus="none",
                note="", decision=None, readyForNext=False)


def supported(raw, flags, biography):
    state = raw.get(mire060.KEY) or {}
    receipt = state.get("receipt") or {}
    # Never upgrade a C/D or a pending debrief into a completed old route.
    known = state.get("clue") or any(
        isinstance(e, dict) and e.get("clueId") == mire060.CLUE_ID for e in biography)
    return (mire060.eligible(raw, flags) and state.get("state") == "goal"
            and (state.get("outcome") or receipt.get("mireOutcome")) in mire060.SUCCESS_OUTCOMES
            and bool(known))


def away(raw):
    return bool((saved := raw.get(KEY)) and not saved.get("atHut", True))


def unfinished(saved):
    return bool(saved and (not saved.get("atHut", True) or saved.get("status") in {"report", "pending"}))


def binding_scope(url):
    """Runtime route policy; validate the real SQLAlchemy session binding."""
    env = settings.app_env.strip().lower()
    if getattr(url, "drivername", None) != "postgresql+asyncpg":
        return None
    if env in {"development", "test"}:
        try:
            loopback = ipaddress.ip_address(url.host or "").is_loopback
        except ValueError:
            return None
        if loopback and not url.query and re.fullmatch(r"shron_mire063(?:_[a-z0-9_]+)?", url.database or ""):
            return "isolated"
    elif env == "production":
        # Shared/public build must not run story with the signing key committed
        # as a dev default or without the standard Telegram verification key.
        key = settings.secret_key or ""
        if (settings.bot_token and len(key.strip()) >= 32 and
                key != type(settings).model_fields["secret_key"].default):
            return "live"
    return None


def runtime_mode(saved, scope):
    if scope is None:
        return None
    opted_in = scope == "isolated" or settings.enable_mire063_live
    if opted_in and settings.mire063_mode == "on":
        return "on"
    # An emergency stop never strands a locked-in character or an earned
    # trophy. It does not expose a new start to accounts without such a save.
    if unfinished(saved) or (scope == "live" and saved):
        # Keep production GET and stale-command recovery available for the
        # owner's save, including a home/claim reply lost after commit.
        return "drain"
    if scope == "isolated" and settings.mire063_mode == "drain":
        return "drain"
    return None


def entry_flags(raw, flags, biography, scope):
    if scope is None or raw.get("edge") or grave173.any_away(raw):
        return None
    saved = raw.get(KEY)
    mode = runtime_mode(saved, scope)
    if mode == "on" and (saved or supported(raw, flags, biography)):
        return {"canOpen": True, "mustResume": away(raw)}
    if mode == "drain" and unfinished(saved):
        return {"canOpen": True, "mustResume": away(raw)}
    return None


def may_discover(s):
    return REQUIRED <= set(s["clues"]) and "bog_wraith" in s["defeated"]


def order_return(s):
    # Return to the earliest numbered stage the hero can actually re-read.
    if "patrol_track" not in s["clues"]:
        return "tracks"
    if "sluice_marks" not in s["clues"] or "bog_wraith" not in s["defeated"]:
        return "backwater"
    return "order"


def heard_keeper(s):
    """The established chronicle survives the bounded choice log."""
    if any(entry.get("id") == "hail_keeper" for entry in s.get("choicesLog", ())):
        return True
    entry = content()["episodes"]["sluice"]["choices"]["hail_keeper"]["chronicle"]
    return entry in s.get("chronicle", ())


def keeper_discovery122(s):
    """Only material the player has already discovered, not the unlock rule."""
    if not s:
        return None
    if KEEPER_GUARD in s.get("optional", ()):
        return "Гатейник: быстрый укол проходит сбоку, пока страж держит корневую палицу поперёк; тяжёлый удар может вызвать ответ."
    if heard_keeper(s):
        return "Еремей признал, что слышал три удара с другого берега."
    return None


def allowed(s, *, draining=False, torch=False):
    state, episode = s["status"], s["episode"]
    if state == "report":
        return ("report",)
    if state == "pending":
        return ("claim",)
    if state == "return":
        return ("home",)
    if state == "aftermath":
        return ("home",) if draining else ("proceed","home")
    if state == "decision":
        return DECISIONS if "hidden_order" in s["optional"] else DECISIONS[:2]
    if state == "combat":
        return ()  # battle.actions reports the independently validated combat options
    if draining:
        return () if s["atHut"] else ("home",)
    if state == "available":
        return ("investigate",)
    if state == "prepare":
        return ("fight", "home", "cancel")
    if state != "investigation":
        return ()
    if s["atHut"]:
        return ("resume",)
    fought, optional = s["defeated"], s["optional"]
    if episode == "alarm":
        return ("follow", "home")
    if episode == "tracks":
        return ("read_tracks", "home")
    if episode == "patrol":
        return ("inspect_patrol", *(() if "pilot_marsh_hunter" in fought else ("track_hunter",)),
                *(("use_torch",) if torch and "silt_path" not in optional else ()), "home")
    if episode == "backwater":
        return (("read_marks",) if "bog_wraith" in fought else ("approach_bolotnik",)) + (
            ("listen_mavka", "bypass_mavka") if "mavka" not in fought and "ferryman_name" not in optional else ()) + (
            ("probe_silt", *(("skirt_leech",) if torch or "silt_path" in optional else ()))
            if LEECH not in fought and not s.get("leechBypassed") else ()) + ("home",)
    if episode == "order":
        next_step = ("discover",) if may_discover(s) else ("retrace_order",)
        return (*(() if "hidden_order" in optional else ("examine_order",)), *next_step, "home")
    if episode == "sluice":
        return (("prepare_boss",) +
                (("trace_keeper",) if "hidden_order" in optional and KEEPER_GUARD not in optional else ()) +
                (("hail_keeper",) if "ferryman_name" in optional and not heard_keeper(s) else ()) +
                ("home",)) if s.get("discovered") else ("home",)
    return ()


def remember(s, field, value):
    if value not in s[field]:
        s[field].append(value)


def visit(s, step):
    s["episode"] = step
    remember(s, "visited", step)


def line(s, key):
    doc = content()
    return (doc.get("decisions", {}).get(key)
            or doc.get("episodes", {}).get(s["episode"], {}).get("choices", {}).get(key)
            or doc.get("common", {}).get(key) or {})


def record(s, action):
    data = line(s, action)
    s["choicesLog"] = [*s["choicesLog"][-39:], {"id": action, "episode": s["episode"]}]
    if data.get("chronicle"):
        remember(s, "chronicle", data["chronicle"])
    if data.get("note"):
        s["note"] = data["note"]


def change(s, action):
    """Apply an already-validated story selection; persistence is caller-owned."""
    record(s, action)
    if action == "investigate":
        s.update(status="investigation", atHut=False)
        visit(s, "alarm")
    elif action == "resume":
        s["atHut"] = False
        # Older partial snapshots can say sluice without recording discovery.
        # Resume at a reachable witness rather than looping home and back.
        if s["episode"] == "sluice" and not s.get("discovered"):
            visit(s, order_return(s))
    elif action == "follow":
        visit(s, "tracks")
    elif action == "read_tracks":
        remember(s, "clues", "patrol_track")
        visit(s, "patrol")
    elif action == "inspect_patrol":
        visit(s, "backwater")
    elif action == "use_torch":
        remember(s, "optional", "silt_path")
    elif action == "bypass_mavka":
        remember(s, "optional", "ferryman_name")
    elif action == "skirt_leech":
        remember(s, "optional", "silt_path")
        s["leechBypassed"] = True
    elif action == "read_marks":
        remember(s, "clues", "sluice_marks")
        visit(s, "order")
    elif action == "examine_order":
        remember(s, "optional", "hidden_order")
    elif action == "trace_keeper":
        remember(s, "optional", KEEPER_GUARD)
    elif action == "retrace_order":
        visit(s, order_return(s))
    elif action == "discover":
        if not may_discover(s):
            raise ValueError("Не хватает обязательных свидетельств")
        s["discovered"] = True
        visit(s, "sluice")
    elif action in OPENINGS:
        s.update(status="prepare", activeEnemy=OPENINGS[action], battle=None)
    elif action in {"cancel","proceed"}:
        s.update(status="investigation", activeEnemy=None, battle=None)
    elif action in DECISIONS:
        s.update(status="return", decision=action)
    elif action == "home":
        s.update(atHut=True, activeEnemy=None, battle=None,
                 status="report" if s.get("decision") and s["rewardStatus"] == "earned" else "investigation")


WORDS = {"investigate":"Расспросить Борислава", "resume":"Вернуться к расследованию",
         "fight":"Начать бой", "home":"Вернуться в избу", "cancel":"Пока не вступать в бой",
         "proceed":"Продолжить расследование", "report":"Рассказать Бориславу", "claim":"Забрать трофей"}
