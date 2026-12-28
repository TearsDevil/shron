"""Seven nights at the stove: authored, personal, real-night staged encounters.

The existing MSK day/night sequence is the only clock, not the three wave slots.
Reading never advances the episode, spends resources or pays rewards. Each
accepted scene is a locked, versioned transaction in the existing save JSON.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from functools import lru_cache
import json

from fastapi import HTTPException
from app.core.config import settings
from app.domains.world import buffy245, life153
from app.models.game import HutPhase, ItemCategory

KEY = "buffyNights246"
TITLE = "Семь ночей у печи"
FISH = buffy245.FISH
GUESTS = ("borislav", "ulyana", "tikhon")
IDS = ("hero", *GUESTS)
TOTAL = 7


@lru_cache(maxsize=1)
def source():
    return json.loads((settings.game_data_dir / "buffy246" / "nights.json").read_text(encoding="utf-8"))


def enabled():
    return buffy245.enabled() and settings.enable_buffy_nights246


def read(raw):
    saved = deepcopy((raw or {}).get(KEY) or {})
    saved.setdefault("revision", 0)
    saved.setdefault("stage", 0)
    saved.setdefault("flags", {})
    saved.setdefault("guestMemory", {})
    saved.setdefault("receipts", [])
    saved.setdefault("shownHistory", [])
    saved.setdefault("heroMeals", 0)
    saved.setdefault("heroLast", -1)
    return saved


def clock():
    from app.domains.hut.service import compute_msk_cycle
    phase, day, _ = compute_msk_cycle()
    return phase, day


def context_available(char):
    raw=char.narrative or {}
    return (not raw.get("edge") and buffy245.acquainted(raw)
            and buffy245.home(char) and not life153.spirit(raw))


def _clock_valid(hut, phase, day):
    from app.domains.hut.service import phase_may_advance
    return phase_may_advance(hut, phase, day)


def initial_roll(hut, char, day):
    # Stable private server roll by actual night, not every request or wave.
    from app.domains.hut.night230 import rng_for
    return rng_for(hut.id, char.id, day, 0, "buffy_nights246").random() < .38


def _acquaintance_day(raw):
    from app.domains.hut.service import compute_msk_cycle
    saved = ((raw or {}).get("roadStories164") or {}).get(buffy245.MEET) or {}
    stamp = (saved.get("endingTimes232") or {}).get(saved.get("lastEnding")) or saved.get("lastSeenAt")
    if type(stamp) not in (int, float) or stamp <= 0:
        return None
    return compute_msk_cycle(datetime.fromtimestamp(stamp, timezone.utc))[1]


def due(hut, char, state, phase, day):
    if state.get("ending") or state.get("pending") or not context_available(char):
        return False
    if phase != HutPhase.NIGHT or not _clock_valid(hut, phase, day):
        return False
    if state.get("started"):
        # Once the first encounter was admitted, keep the same run readable
        # and complete it even when the new admission switch is off.
        return day > state.get("lastNight", 0)
    if not enabled():
        return False
    after = _acquaintance_day(char.narrative)
    # Natural random discovery; nobody is forever locked out by unlucky rolls.
    return initial_roll(hut, char, day) or (after is not None and day >= after + 3)


def _person(raw, state, who):
    if who == 0:
        own = buffy245.read(raw)
        return {"trust": own["trust"], "grudge": own["grudges"],
                "meals": state["heroMeals"], "last": state["heroLast"]}
    guest = state["guestMemory"].get(IDS[who], {})
    return {"trust": guest.get("trust", 0), "grudge": guest.get("grudge", 0),
            "meals": guest.get("meals", 0), "last": guest.get("last", -1)}


def _people(raw, state):
    return [_person(raw, state, i) for i in range(4)]


def _set_guest(state, who, person):
    assert who > 0
    state["guestMemory"][IDS[who]] = person


def bond(person):
    if person["grudge"]:
        return "Не даёт к себе подойти"
    trust = person["trust"]
    if trust >= 4:
        return "Спит у сердца"
    if trust >= 2:
        return "Доверяет спину"
    if trust > 0:
        return "Подставляет лоб"
    if trust < 0:
        return "Следит за руками"
    return "Присматривается"


def visit(raw, state):
    people = _people(raw, state)
    order = sorted(range(4), key=lambda i: (-people[i]["trust"], -people[i]["last"], i))
    if state["stage"] == 0:
        return "Баффи обходит избу и проверяет, кто уже проснулся."
    if people[0]["grudge"]:
        return "Увидев твою руку, Баффи убирает лапы под себя."
    if people[0]["meals"] and state["stage"] == 1:
        return "Баффи подводит тебя к пустой миске. Вчерашнее угощение принято за начало доброй традиции."
    if people[order[0]]["trust"] <= 0:
        return "Баффи выбирает единственного надёжного соседа — тёплый кирпич."
    return (
        "Баффи спит на твоей рубахе. Ты всё ещё в ней.",
        "Баффи забралась Бориславу за ворот. У старика теперь две бороды.",
        "Ульяна шьёт левой рукой. Правую Баффи обняла и не отдаёт.",
        "Тихон несёт караул с кошкой за пазухой. Изредка караул мурчит.",
    )[order[0]]


def _fish_rows(char, items):
    return [i for i in items if i.owner_char_id == char.id and i.hut_id == char.hut_id
            and i.template_code == FISH and i.category == ItemCategory.RESOURCE
            and i.quantity > 0 and not i.equipped_slot]


def _action_id(n, ordinal):
    return f"N{n}_{ordinal}"


def choices(char, state, items):
    if state["stage"] >= TOTAL or state.get("ending"):
        return []
    raw = char.narrative or {}
    people = _people(raw, state)
    n = state["stage"]
    fish = sum(i.quantity for i in _fish_rows(char, items))
    result = []
    pending = state.get("pending")
    # Opening reserves exactly the authored option IDs that were witnessed.
    # Inventory/trust may change before a choice, but never silently add new
    # options within this opened scene; always recheck genuine affordability.
    frozen = set(pending["shown"]) if pending is not None else None
    for ordinal, a in enumerate(source()["nights"][n][3:]):
        ident = _action_id(n, ordinal)
        if frozen is not None and ident not in frozen:
            continue
        cond = a[6] if len(a) > 6 else None
        delta = a[5] if len(a) > 5 else {}
        if fish + delta.get("fish", 0) < 0:
            continue
        if cond == "friend":
            if people[0]["trust"] < 2 or people[0]["grudge"]:
                continue
        elif cond == "seam":
            if people[2]["trust"] < 2:
                continue
        elif cond and not state["flags"].get(cond):
            continue
        result.append((ident, a))
    return result


def _art(pic):
    return f"/assets/buffy246/night-{pic}.webp"


def project(hut, char, items=(), *, phase=None, day=None):
    if not context_available(char):
        return None
    state = read(char.narrative)
    if not enabled() and not state.get("started"):
        return None
    phase, day = clock() if phase is None or day is None else (phase, day)
    offer = due(hut, char, state, phase, day)
    opened = bool(state.get("pending"))
    result = {
        "offer": offer, "opened": opened, "revision": state["revision"],
        "night": state["stage"], "total": TOTAL,
        "choices": [], "receipt": state["receipts"][-1] if state["receipts"] else None,
        "ended": bool(state.get("ending")),
    }
    # Unknown future title, art, guest condition or scene data is never
    # serialized until the player accepts the natural encounter.
    if opened:
        n = source()["nights"][state["stage"]]
        result.update(title=n[1], text=n[2], art=_art(n[0]), visit=visit(char.narrative, state),
                      choices=[{"id": ident, "label": a[0]} for ident, a in choices(char, state, items)])
        from app.domains.world import buffy246_art
        if portrait := buffy246_art.night_portrait(state["stage"]):
            result["portrait245"] = portrait
    if opened or state.get("started"):
        result["relations"] = [{"name": source()["names"][i], "relation": bond(p)}
                               for i, p in enumerate(_people(char.narrative, state))]
    if state.get("ending") == "hearth":
        from app.domains.world import buffy246_rewards
        result["shadowOffer"] = buffy246_rewards.shadow_offer(char.narrative)
        if state.get("lastVisit"):
            result["shadowReceipt"] = state["lastVisit"]
    return result if offer or opened or state.get("started") else None


def open_scene(hut, char, revision, items, *, phase=None, day=None):
    if not context_available(char):
        raise HTTPException(409, "Поговорить можно у очага")
    state = read(char.narrative)
    pending = state.get("pending") or {}
    if revision != state["revision"]:
        if pending.get("openRevision") == revision:
            return deepcopy(pending["openReceipt"])
        raise HTTPException(409, "Эта ночь уже изменилась")
    phase, day = clock() if phase is None or day is None else (phase, day)
    if not due(hut, char, state, phase, day):
        raise HTTPException(409, "Баффи пока занята своими делами")
    n = state["stage"]
    receipt = {"night": n, "revision": revision, "text": "У очага раздалось знакомое мурчание.", "changes": []}
    state.update(started=True, revision=revision + 1,
                 pending={"night": n, "day": day, "openRevision": revision,
                          "openReceipt": receipt,
                          "shown": [ident for ident, _ in choices(char, state, items)]})
    char.narrative = {**(char.narrative or {}), KEY: state}
    return receipt


def _relationship(raw, state, who, delta, n, fed):
    if who == 0:
        raw = buffy245.adjust(raw, delta, f"night246:{n}:hero")
        state["heroLast"] = n
        if fed:
            state["heroMeals"] += 1
    else:
        p = _person(raw, state, who)
        p.update(trust=max(-4, min(8, p["trust"]+delta)),
                 grudge=2 if delta<0 else max(0,p["grudge"]-1), last=n)
        if fed:
            p["meals"] += 1
        _set_guest(state, who, p)
    return raw


def _decrease_other_grudges(raw, state, who):
    for i, p in enumerate(_people(raw, state)):
        if i == who or not p["grudge"]:
            continue
        if i == 0:
            own = buffy245.read(raw)
            own["grudges"] = max(0, own["grudges"] - 1)
            raw = {**raw, buffy245.KEY: own}
        else:
            p["grudge"] = max(0, p["grudge"]-1)
            _set_guest(state, i, p)
    return raw


async def choose(db, hut, char, revision, n, choice, items, *, phase=None, day=None):
    """Same hut -> actor -> native bag lock as other home actions; no commit."""
    from app.domains.world import decision_receipt163 as receipts, decision_memory196, fate201, xp203, state223
    from app.domains.combat.service import grant_item_to_character
    from app.domains.world.survival import inventory

    if not context_available(char):
        raise HTTPException(409, "Поговорить можно у очага")
    state = read(char.narrative)
    if revision != state["revision"]:
        prior = next((r for r in state["receipts"] if r["revision"] == revision and r["night"] == n), None)
        if prior and prior["choiceId"] == choice:
            return deepcopy(prior)
        raise HTTPException(409, "Решение этой ночи уже принято")
    pending = state.get("pending") or {}
    if n != state["stage"] or n != pending.get("night"):
        raise HTTPException(409, "Эта ночь ещё не началась")
    shown = choices(char, state, items)
    a = next((a for ident, a in shown if ident == choice), None)
    if a is None:
        raise HTTPException(409, "Такого решения сейчас нет")
    raw = deepcopy(char.narrative or {})
    label, text, who, trust_delta, flag = a[:5]
    delta = dict(a[5]) if len(a) > 5 else {}
    before = receipts.capture(char, {}, items)
    raw = _relationship(raw, state, who, trust_delta, n, delta.get("fish", 0)<0)
    state["flags"][flag] = True
    note = ""
    if n < TOTAL - 1:
        people = _people(raw, state)
        target = next((i for i,p in enumerate(people) if p["grudge"]>0), (n+who+1)%4)
        grudge = bool(people[target]["grudge"])
        prank_flag = f"p{target}{int(grudge)}"
        if state["flags"].get(prank_flag):
            note = source()["more"][n]
        else:
            note = source()["prank"][target][int(grudge)]
            state["flags"][prank_flag] = True
            if target == 0 and grudge:
                delta["energy"] = delta.get("energy", 0)-2
        if n == 2 and state["heroMeals"]:
            note += " Под дверь выскользнул рыбий хвост. За ним ещё один, вырезанный из бересты. Гость вернул долг."
        if n == 4 and state["flags"].get("post"):
            note += " Борислав узнаёт дудочку по звуку. «Вот кто меня тогда разбудил»."
        if n == 5 and state["flags"].get("brother"):
            note += " Тихон сжал брату плечо. «Помню тот туман. Я тебя тогда тоже звал»."
    elif flag == "home":
        delta["fish"] = 2
    raw = _decrease_other_grudges(raw, state, who)
    if delta.get("fish",0)<0:
        remaining = -delta["fish"]
        for item in _fish_rows(char, items):
            take = min(remaining, item.quantity)
            item.quantity -= take
            remaining -= take
            if not item.quantity:
                await db.delete(item)
        assert not remaining
    elif delta.get("fish",0)>0:
        # Same authoritative stack/overflow path used by route and night230.
        await grant_item_to_character(db,char.id,hut.id,FISH,"RESOURCE",delta["fish"],"Свежая рыба")
    if hp := delta.get("hp",0):
        char.hp = max(1,min(char.max_hp,char.hp+hp))
    if energy := delta.get("energy",0):
        char.stamina = max(0,min(char.max_stamina,char.stamina+energy))
    if delta.get("hp",0)<0 or delta.get("energy",0)<0:
        state223.reset_anchor(raw,life153.now())
    if delta.get("xp",0)>0 and fate201.enabled():
        await xp203.claim(db,char,f"246:nights:{n}:{choice}",delta["xp"])
    ending = None
    art = _art(source()["nights"][n][0])
    if n == TOTAL - 1:
        from app.domains.world import buffy246_rewards
        edge = {"bag": {}}
        notes = buffy246_rewards.award_nights(char,raw,edge,flag)
        for code, row in edge["bag"].items():
            if row["qty"]>0:
                await grant_item_to_character(db,char.id,hut.id,code,row["category"],row["qty"],row["name"])
        if notes:
            note = " ".join(notes)
        e = source()["outcomes"][flag]
        ending = {"id":flag,"title":e[0],"text":e[1]}
        state["ending"] = flag
        art = _art(3)
    await db.flush()
    after = receipts.capture(char,{},[i for i in await inventory(db,char) if i.hut_id==hut.id])
    receipt = {"night": n, "revision": revision, "choiceId": choice, "choice": label,
               "title": source()["nights"][n][1], "text": text, "note": note, "art": art,
               "changes": receipts.changes(before,after)}
    if ending:
        receipt["ending"] = ending
    phase, day = clock() if phase is None or day is None else (phase, day)
    # If a once-opened scene is resolved after a long absence, it still uses
    # its real admitted night. Never permit two consecutive scenes in one
    # current night or a backwards clock to reopen an old cycle.
    latest = day if phase == HutPhase.NIGHT else day-1
    state.update(stage=n+1, revision=revision+1, pending=None,
                 lastNight=max(state.get("lastNight",0),pending["day"],latest),
                 shownHistory=[*state["shownHistory"], {"night":n,"day":pending["day"],
                     "atOpen":pending["shown"],"atChoice":[ident for ident,_ in shown]}],
                 receipts=[*state["receipts"], receipt])
    raw[KEY]=state
    char.narrative=raw
    observed = " ".join(x for x in (text,note,(ending or {}).get("text")) if x)
    char.biography_log=[*(char.biography_log or ()),{"ts":datetime.now(timezone.utc).isoformat(),"text":observed}]
    if decision_memory196.enabled():
        await decision_memory196.record(db,char,scope="buffyNights246",location_id="izba",location_label="Изба",
            story_id="BUFFY_NIGHTS246",story_label=TITLE,stage_id=f"N{n}",stage_label=receipt["title"],
            decision_id=choice,decision_label=label,result=observed,changes=receipt["changes"],
            source=f"buffyNights246:{n}",outcome_id=(ending or {}).get("id"))
    return receipt


async def shadow(db, char, revision, items):
    from app.domains.world import buffy246_rewards, decision_receipt163 as receipts
    if not context_available(char):
        raise HTTPException(409, "Поговорить можно у очага")
    state=read(char.narrative)
    if revision != state["revision"]:
        prior=state.get("lastVisit") or {}
        if prior.get("revision")==revision:
            return deepcopy(prior)
        raise HTTPException(409, "Митька уже побывал у очага")
    if state.get("ending")!="hearth" or not buffy246_rewards.shadow_offer(char.narrative):
        raise HTTPException(409, "Гость пока не пришёл")
    raw=deepcopy(char.narrative or {})
    before=receipts.capture(char,{},items)
    text=buffy246_rewards.shadow_visit(char,raw)
    receipt={"revision":revision,"title":"Младший жилец","text":text,"changes":receipts.changes(before,receipts.capture(char,{},items))}
    state.update(revision=revision+1,lastVisit=receipt)
    char.narrative={**raw,KEY:state}
    return receipt
