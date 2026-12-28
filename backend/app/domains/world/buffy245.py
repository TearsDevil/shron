"""One autonomous cat per hut; private, generation-scoped relationships.

Projection is read-only. The shared clock selects a cozy place without writing,
granting rewards, demanding care or imposing penalties while residents are away.
Only a deliberate accepted interaction changes either JSON record. The API locks
hut, character and actual inventory in the usual native order.
"""
from __future__ import annotations

import hashlib
import time
from copy import deepcopy
from datetime import datetime, timezone

from app.core.config import settings

KEY = "npc_buffy245"
HUT_KEY = "_buffy245"
MEET = "ADV_232_BUFFY_MEET"
FISH = "fresh_fish"
GIFT = "dry_branch"
FEED_INTERVAL = 3 * 3600
ATTENTION_INTERVAL = 15 * 60
SLOT = 90

# One continuous route around the usable room, not random teleports between
# every pose. The client treats each named place as a geometry anchor.
ROUTE = (
    ("bed", "sleep"), ("bed", "groom"), ("floor", "wander"),
    ("floor", "watch"), ("floor", "groom"), ("floor", "wander"),
    ("stove", "sleep"), ("stove", "purr"), ("floor", "wander"),
    ("chest", "watch"), ("hatch", "watch"), ("floor", "attention"),
)
LABELS = {
    "feed": "Угостить рыбой",
    "pet": "Погладить",
    "play": "Пошевелить верёвочкой",
    "observe": "Посмотреть на хозяйку",
}


def enabled():
    return bool(settings.enable_buffy245 and settings.enable_road_content232 and settings.enable_adventure164 and settings.five_sparks153_enabled)


def read(raw):
    state = deepcopy((raw or {}).get(KEY) or {})
    state["trust"] = max(-5, min(15, int(state.get("trust", 0))))
    state["grudges"] = max(0, min(15, int(state.get("grudges", 0))))
    state["revision"] = max(0, int(state.get("revision", 0)))
    state["memory"] = list(state.get("memory", []))[-40:]
    return state


def adjust(raw, delta, reason):
    """Apply a witnessed story or voluntary action once, in caller's transaction.

    The native adventure ledger supplies permanent step/ending idempotency; its
    short personal memory stores only the most recent relationship impressions.
    """
    state = read(raw)
    if any(entry["reason"] == reason for entry in state["memory"]):
        return dict(raw or {})
    previous = state["trust"]
    state["trust"] = max(-5, min(15, previous + int(delta)))
    if delta < 0:
        state["grudges"] = min(15, state["grudges"] + abs(int(delta)))
    elif delta > 0 and state["grudges"]:
        state["grudges"] -= 1
    state["memory"] = (state["memory"] + [{
        "reason": str(reason)[:160], "delta": state["trust"] - previous
    }])[-40:]
    return {**(raw or {}), KEY: state}


def acquainted(raw):
    record = ((raw or {}).get("roadStories164") or {}).get(MEET) or {}
    return bool(record.get("endings") or record.get("lastEnding"))


def now():
    return int(time.time())


def _roll(*parts):
    return int(hashlib.sha256(":".join(map(str, parts)).encode()).hexdigest()[:12], 16)


def _shared(hut):
    return deepcopy((hut.world_flags or {}).get(HUT_KEY) or {})


def _pose(hut, shared, stamp):
    # A clock rollback cannot make feeding/attention payable twice.
    stamp = max(stamp, int(shared.get("lastAt", 0)))
    idx = (stamp // SLOT + _roll(hut.id) % len(ROUTE)) % len(ROUTE)
    place, action = ROUTE[idx]
    next_place, next_activity = ROUTE[(idx + 1) % len(ROUTE)]
    end = (stamp // SLOT + 1) * SLOT
    if int(shared.get("poseUntil", 0)) > stamp:
        place, action = shared["place"], shared["activity"]
        end = int(shared["poseUntil"])
        next_place, next_activity = ROUTE[idx]
    return place, action, next_place, next_activity, end


def home(char):
    from app.domains.hut.service import resident_location
    from app.domains.world import fate201
    from app.models.game import CharacterStatus
    room, at_home, _ = resident_location(char)
    raw = char.narrative or {}
    from app.domains.world import life153
    return (at_home and room == "izba" and char.onboarding_step >= 5
            and not raw.get("edge")
            and (char.hp > 0 or life153.spirit(raw))
            and char.status in (CharacterStatus.IDLE, CharacterStatus.INFIRMARY)
            and not fate201.away(raw)
            and (raw.get("_combat061") or {}).get("status") != "active")


def available(char):
    return enabled() and acquainted(char.narrative) and home(char)


def project(hut, char, *, stamp=None, items=()):
    from app.domains.world import life153, buffy_nights246
    active = available(char)
    nights = buffy_nights246.project(hut, char, items)
    if not active and not nights:
        return None
    shared = _shared(hut)
    own = read(char.narrative)
    stamp = max(now() if stamp is None else int(stamp), int(shared.get("lastAt", 0)), int(own.get("lastAt", 0)))
    place, activity, next_place, next_activity, until = _pose(hut, shared, stamp)
    spirit = life153.spirit(char.narrative)
    fed = int(shared.get("fedAt", -FEED_INTERVAL)) + FEED_INTERVAL > stamp
    # Hunger is a descriptive preference, not a decaying obligation.
    hunger = "Сыта" if fed else "Не прочь перекусить"
    jealous = bool(own["trust"] >= 3 and shared.get("attentionOwner")
                   and shared["attentionOwner"] != str(char.id)
                   and int(shared.get("attentionAt", 0)) + 300 > stamp)
    mood = ("Ревнует" if jealous else "Своим ходом" if own["grudges"] >= 5 else
            {"sleep": "Дремлет", "groom": "Занята собой", "purr": "Довольна",
             "watch": "Любопытствует", "wander": "Обходит владения",
             "attention": "Требует внимания"}.get(activity, "Осматривается"))
    relation = ("Свой человек" if own["trust"] >= 5 else "Привыкает" if own["trust"] >= 0 else "Помнит обиду")
    ready = stamp >= int(own.get("attentionAt", -ATTENTION_INTERVAL)) + ATTENTION_INTERVAL
    fish = any(row.template_code == FISH and row.quantity > 0 and row.equipped_slot is None
               and row.category.value == "RESOURCE" and row.owner_char_id == char.id and row.hut_id == hut.id for row in items)
    actions = [{"id": "observe", "label": LABELS["observe"]}]
    if ready:
        actions.append({"id": "pet", "label": "Протянуть призрачную руку" if spirit else LABELS["pet"]})
        if not spirit:
            actions.append({"id": "play", "label": LABELS["play"]})
    if fish and not fed and not spirit:
        actions.append({"id": "feed", "label": LABELS["feed"]})
    visible = {
        "present": True, "id": "buffy", "name": "Баффи",
        "place": place, "activity": activity, "nextPlace": next_place,
        "nextActivity": next_activity, "activityEndsAt": until,
        "mood": mood, "relation": relation, "hunger": hunger,
        "actions": actions if active else [], "revision": own["revision"],
        "lastResult": (own.get("lastReceipt") or {}).get("text"),
        "lastAction": (own.get("lastReceipt") or {}).get("action"),
        "lastChanges": deepcopy((own.get("lastReceipt") or {}).get("changes", [])),
    }
    if nights:
        visible["night246"] = nights
    return visible


def _note(char, text, stamp):
    char.biography_log = [*(char.biography_log or ()),
        {"ts": datetime.fromtimestamp(stamp, timezone.utc).isoformat(), "text": text}]


def _change(kind, name, before, after, code=None):
    return {"kind": kind, "name": name, "before": before, "after": after,
            "delta": after - before, **({"code": code} if code else {})}


async def apply(db, hut, char, *, action, revision, items, stamp=None):
    """Caller owns hut -> character -> inventory locks. Does not commit."""
    from app.domains.world import life153, state223
    from app.domains.hut.service import _add_item_stack
    from app.core.game_data import game_data_manager
    from app.models.game import ItemCategory
    from fastapi import HTTPException

    if not available(char):
        raise HTTPException(409, "Баффи сейчас не у очага")
    raw = deepcopy(char.narrative or {})
    own = read(raw)
    previous = own.get("lastReceipt") or {}
    if revision != own["revision"]:
        if previous.get("revision") == revision and previous.get("action") == action:
            return deepcopy(previous)
        raise HTTPException(409, "Баффи уже успела заняться другим. Посмотри снова.")
    shared = _shared(hut)
    stamp = max(now() if stamp is None else int(stamp), int(own.get("lastAt", 0)), int(shared.get("lastAt", 0)))
    current = project(hut, char, stamp=stamp, items=items)
    if action not in {a["id"] for a in current["actions"]}:
        raise HTTPException(409, "Баффи сейчас не расположена к этому")
    spirit = life153.spirit(raw)
    place, activity = current["place"], current["activity"]
    delta = 0
    changes = []
    gesture = None
    if action == "observe":
        text = {
            "sleep": "Баффи свернулась в сизый клубок. Один ус вздрагивает во сне.",
            "groom": "Баффи старательно моет лапу. Не замечать прислугу — тоже работа.",
            "watch": "Баффи следит за пылинкой. Пылинка пока не знает, в какой беде оказалась.",
            "wander": "Баффи обходит избу, проверяя, не расставил ли кто-нибудь мебель без её ведома.",
            "purr": "В тишине слышно мурчание. Баффи прикрывает глаза.",
            "attention": "Баффи усаживается на виду. По её мнению, этого распоряжения достаточно.",
        }[activity]
        if spirit:
            text = "Баффи следит за пустым, по мнению живых, углом. Тебе она медленно моргает."
    elif action == "feed":
        fish = next(row for row in items if row.template_code == FISH and row.quantity > 0
                    and row.equipped_slot is None and row.category.value == "RESOURCE" and row.owner_char_id == char.id and row.hut_id == hut.id)
        total = sum(row.quantity for row in items if row.template_code == FISH
                    and row.owner_char_id == char.id and row.hut_id == hut.id)
        fish.quantity -= 1
        if not fish.quantity:
            await db.delete(fish)
        changes.append(_change("inventory", "Свежая рыба", total, total-1, FISH))
        shared["fedAt"] = stamp
        delta, gesture = 2, "purr"
        text = "Баффи съедает рыбу, обнюхивает пустые пальцы и садится умываться. Плату за проживание приняла."
    elif action == "pet" and spirit:
        delta, gesture = 1, "watch"
        text = "Лапа проходит сквозь твою ладонь. Баффи удивлённо фыркает, но остаётся рядом."
    elif action == "pet":
        # Bad timing can earn a warning bite, never a lethal or involuntary
        # penalty. Hash of the authoritative revision (not a user RNG seed).
        bite = current["activity"] in {"sleep", "groom"} and (own["trust"] < 5 or own["grudges"] >= 5) and _roll(char.id, revision, "bite") % 3 == 0
        if bite:
            before = char.hp
            char.hp = max(1, char.hp - min(2, max(0, char.hp-1)))
            if char.hp != before:
                changes.append(_change("hp", "Здоровье", before, char.hp))
                state223.reset_anchor(raw, stamp)
            delta, gesture = -1, "groom"
            text = "Баффи прихватывает пальцы зубами. «Хозяйка не просила», — поясняет выражение её морды."
        else:
            delta, gesture = 1, "purr"
            text = ("Баффи демонстративно усаживается на ладонь, которой недавно гладили её соперника. "
                    "Потом всё же позволяет себя погладить." if current["mood"] == "Ревнует" else
                    "Баффи подставляет щёку под ладонь. Потом отворачивается, словно это была твоя просьба.")
    elif action == "play":
        delta, gesture = 1, "watch"
        text = "Баффи ловит верёвочку, прижимает лапой и смотрит, как ты будешь выпутываться из положения."
        # Deliberate playful contact, at most one commonplace gift per day;
        # no scarce treasure, XP or virtual reward just for opening the page.
        if own["trust"] >= 3 and own.get("giftDay") != stamp // 86400 and _roll(hut.id, char.id, stamp // 86400) % 4 == 0:
            previous_count = sum(row.quantity for row in items if row.template_code == GIFT
                                 and row.owner_char_id == char.id and row.hut_id == hut.id)
            await _add_item_stack(db, char, game_data_manager.current, GIFT, ItemCategory.RESOURCE, 1)
            changes.append(_change("inventory", "Сухой сук", previous_count, previous_count+1, GIFT))
            own["giftDay"] = stamp // 86400
            text += " Из-под лавки она выкатывает припрятанный сухой сук."
        elif _roll(char.id, revision, "mischief") % 5 == 0:
            # Harmless mischief is shown in prose; never touch a bag, equipment
            # UUID, unique item, story token, or common storage.
            text += " Верёвочка летит под лавку. Баффи делает вид, будто впервые её видит."
    if gesture:
        shared.update(lastAt=stamp, attentionAt=stamp, attentionOwner=str(char.id),
                      activity=gesture, place=place, poseUntil=stamp + 20)
        own["attentionAt"] = stamp
        hut.world_flags = {**(hut.world_flags or {}), HUT_KEY: shared}
    raw = {**raw, KEY: own}
    if delta:
        raw = adjust(raw, delta, f"interaction:{revision}:{action}")
    own = read(raw)
    # Observation does not create permanent chronicles or economic effects.
    if action != "observe" and (changes or own.get("noteDay") != stamp // 86400):
        _note(char, text, stamp)
        own["noteDay"] = stamp // 86400
    receipt = {"revision": revision, "action": action, "text": text, "changes": changes}
    own.update(revision=revision + 1, lastAt=stamp, lastReceipt=receipt)
    char.narrative = {**raw, KEY: own}
    return receipt
