"""Expeditions after the tutorial. Caller owns the character row lock and commit."""
from app.domains.world import curse202, attributes203, relic252
from app.domains.hut import orders252
from copy import deepcopy
import json
import math
import random
import time

from fastapi import HTTPException
from sqlalchemy import select

from app.core.config import settings
from app.domains.crafting import mastery
from app.domains.world import decision_receipt163 as receipts, legacy155, life153, map163, adventure164, sparks153, adventure_art165, content232
from app.models.game import CharacterStatus, Hut, Item, ItemCategory
from app.domains.combat.service import grant_item_to_character

drops = json.loads((settings.game_data_dir / "drops.json").read_text())["tables"]
rules = json.loads((settings.game_data_dir / "survival_042.json").read_text())
areas = dict(rules["areas"])
catalog = {e["id"]: e for e in rules["events"]}
materials = json.loads((settings.game_data_dir / "materials_genes.json").read_text())["materials"]


trails = json.loads((settings.game_data_dir / "trails_042.json").read_text())
stages = {s["event_ref"]: (chain, s) for chain in trails["chains"] for s in chain["stages"]}
rare = {t["location"]: t["entries"] for t in trails["rare"]}
effects = {e["trigger_flag"]: e for e in trails["effects"]}


def tracks(raw):
    flags = set(raw.get("trail_flags", []))
    for chain in trails["chains"]:
        step = next((s for s in chain["stages"] if s["sets_flag"] not in flags), None)
        if step and step["stage"] == 1:
            continue
        dest = "Завершено"
        if step:
            event = catalog[step["event_ref"]]
            dest = areas[step["location"]]
            if "night" not in event["spawn_conditions"]["time_of_day"]:
                dest += " · днём"
            elif "day" not in event["spawn_conditions"]["time_of_day"]:
                dest += " · ночью"
        yield chain["title"] + " · " + dest


def landscape(edge):
    if edge["area"] != "overgrown_edge":
        return edge["area"]
    key = (edge.get("event") or "")[-5:]
    if key in ("OE_01", "OE_14"):
        return "abandoned_well"
    if key in ("OE_06", "OE_08"):
        return "forest_camp"
    return "night_thicket" if edge["phase"] == "night" or key in ("OE_02","OE_05","OE_11") else "forest_camp"


def after_trip(raw, edge):
    """Only a trip with a visited site advances timers. Caller commits rewards atomically."""
    turn = raw["journeys"]
    flags = set(raw.get("trail_flags", []))
    due = raw.setdefault("trail_due", {})
    done = set(raw.get("trail_applied", []))
    notes = []
    if edge.get("fever"):
        raw.pop("fever", None)
    if edge.get("alarm"):
        raw.pop("alarm", None)
    for flag, effect in effects.items():
        key = effect["effect_id"]
        if key in done:
            continue
        if flag in flags:
            due.setdefault(key, turn + effect["delay_expeditions"])
        if due.get(key, turn + 1) > turn:
            continue
        done.add(key)
        del due[key]
        flags.add(flag)
        raw.get("pending", {}).pop(flag, None)
        result = effect["consequences"]
        notes.append(effect["description"])
        if "extra_cost" in result:
            raw["fever"] = result["extra_cost"]
            # The authored effect description already explains this consequence.
        if "threat" in result:
            raw["alarm"] = result["threat"]
            # The authored effect description already explains this consequence.
        if "npc_trust_delta" in result:
            delta = result["npc_trust_delta"]["delta"]
            if raw.get("version") == "0.3.0" and "narrative" in raw:
                state = raw["narrative"]
                state["elder_trust"] = max(-20, state.get("elder_trust", 0) + delta)
            else:
                raw["trust_delta"] = delta
            notes.append(f"Доверие Борислава {delta}")
        for code in result.get("bonus_loot", []):
            add_material(edge, code, 1)
    raw.update(trail_applied=sorted(done), trail_flags=sorted(flags))
    return notes


def add_material(edge, code, qty):
    item = edge["bag"].setdefault(code, dict(name=materials[code]["name"], category="RESOURCE", qty=0))
    item["qty"] += qty
    return item["name"] + f" +{qty}"


def odds(char, edge, choice, items, flags):
    gear = [i for i in curse202.suppress_weapon(char,items) if i.equipped_slot and i.durability > 0 and getattr(i,"template_code",None)!="story_buffy_swallow"]
    tags = {i.category.value.lower() for i in gear}
    if any(i.template_code == "bone_fishing_rod" for i in gear):
        tags.add("hook")
    if stock(items)["bast"]:
        tags.add("rope")
    affinity = min(5, max(0, (char.traits or {}).get(choice.get("trait_affinity"), 0)))
    synergy = .2 * bool(tags.intersection(choice.get("equipment_synergy", [])))
    power, _, ward, _ = mastery.benefits(gear)
    advantage = .04 * affinity + max(synergy, power, ward if edge["phase"] == "night" else 0)
    advantage -= .2 * (char.hp < char.max_hp / 3) + .1 * (edge["phase"] == "night")
    advantage -= edge.get("alarm", 0) + curse202.awareness(char)
    advantage += attributes203.travel_bonus(char, edge.get("event"), choice.get("id"))
    if edge.get("event") == "PROP_042_EVT_AS_04":
        advantage += .35 if "PROP_042_FLAG_MIKULA_SAVED" in flags else -.35
    antidote = "PROP_042_NPC_ULITA_HERBALIST_KNOWN" in flags
    return [o["chance"] * (1 + advantage if i == 0 else 1) * (.8 if antidote and "poison" in o else 1)
            for i,o in enumerate(choice["possible_outcomes"])]


def check(ok, reason):
    if not ok:
        raise HTTPException(409, reason)


def recovery(raw, now=None):
    return max(0, math.ceil(raw.get("recover_until", 0) - (time.time() if now is None else now)))


def rest(char, raw, now, extra=0, *, hearth_flags=None):
    """Settle elapsed rest and the recovery floor at its actual deadline.

    A recovery deadline is a time boundary, not a reward for polling. Settle
    the elapsed interval before it, apply the existing floor once, then settle
    the remaining time. Keep fractional remainders across both segments. The
    caller may supply the last real shared fire (only when at home); allocating
    its extra credit per segment also makes an expiring fire cadence-neutral.
    The old aggregate extra argument is retained for isolated/legacy callers.
    """
    last = raw.get("rest", now)
    if now < last:
        extra = 0
    elapsed = max(0, now - last)
    period = attributes203.rest_period(char, now)
    def settle(stamp, credit):
        anchor = raw.get("rest", last)
        if hearth_flags is not None and stamp >= anchor:
            from app.domains.hut.hearth import warmth
            credit = warmth(hearth_flags, raw, stamp)
        seconds = max(0, stamp - anchor) + credit
        strength, raw["rest_s"] = divmod(seconds + raw.get("rest_s", 0), period)
        healing, raw["rest_h"] = divmod(seconds + raw.get("rest_h", 0), 30)
        char.stamina = min(char.max_stamina, char.stamina + strength)
        char.hp = min(char.max_hp, char.hp + healing)
        # Never rewind the persisted anchor if wall-clock time moves backwards.
        raw["rest"] = max(anchor, stamp)
    due = raw.get("recover_until")
    if due and not recovery(raw, now):
        boundary = min(now, max(last, math.ceil(due)))
        before_extra = extra * max(0, boundary-last) // elapsed if elapsed else 0
        settle(boundary, before_extra)
        char.hp = max(char.hp, char.max_hp // 2)
        char.stamina = max(char.stamina, char.max_stamina // 2)
        raw.pop("recover_until")
        settle(now, extra-before_extra)
    else:
        settle(now, extra)
    if char.status == CharacterStatus.INFIRMARY and char.hp >= char.max_hp * .6:
        char.status = CharacterStatus.IDLE


BED_COOLDOWN = 300
BED_ACTIONS = {"bed_nap", "bed_sleep", "bed_collect"}


def bed_rest_state(raw, now=None):
    now = time.time() if now is None else now
    until = raw.get("bed_sleep_until") or 0
    return {"sleepUntil": until, "sleepSeconds": max(0, math.ceil(until - now)),
            "cooldown": max(0, math.ceil((raw.get("bed_cooldown_until") or 0) - now)),
            "interrupted": bool(raw.get("bed_interrupted")),
            **({"buffyNote245":raw["buffyRestOutcome245"]} if raw.get("buffyRestOutcome245") else {}),
            **({"duration": raw["bed_sleep_duration226"]} if until and "bed_sleep_duration226" in raw else {})}


def interrupt_bed_sleep(raw):
    raw.pop("buffyRestOutcome245",None)
    if raw.pop("bed_sleep_until", None):
        orders252.interrupt_sleep(raw)
        raw.pop("bed_sleep_duration226", None)
        raw["bed_interrupted"] = True


def bed_rest_action(char, raw, now, action, *, hearth_flags=None):
    from app.domains.world import buffy245_rewards
    strength_before = char.stamina
    raw.pop("buffyRestOutcome245",None)
    bed = bed_rest_state(raw, now)
    if action == "bed_collect":
        check(bed["sleepUntil"] and not bed["sleepSeconds"] and not recovery(raw, now), "Сон ещё не закончен")
        char.hp, char.stamina = char.max_hp, min(char.max_stamina,char.stamina+curse202.recover(char,char.max_stamina-char.stamina))
        from app.domains.world import injuries261
        injuries261.sleep(raw,char)
        raw.pop("bed_sleep_until", None)
        raw.pop("bed_sleep_duration226", None)
        raw["bed_cooldown_until"] = now + BED_COOLDOWN
        if note := orders252.finish_sleep(raw):
            char.biography_log=[*(char.biography_log or []),{"ts":str(int(now)),"text":note}]
    else:
        check(not bed["sleepUntil"], "Сначала закончи сон")
        check(not bed["cooldown"], "До следующего сна ещё немного времени")
        from app.domains.world import injuries261
        check(char.hp < char.max_hp or char.stamina < char.max_stamina or (action=="bed_sleep" and bool({"fear","exhaustion"} & set(injuries261.present_codes(raw,char=char)))), "Здоровье и силы уже полные")
        raw.pop("bed_interrupted", None)
        raw["bed_cooldown_until"] = now + BED_COOLDOWN
        if action == "bed_sleep":
            from app.domains.hut.hearth import sleep_duration
            duration = orders252.sleep_duration(raw,sleep_duration(hearth_flags or {}, now),now)
            raw["bed_sleep_until"] = max(now + duration, math.ceil(raw.get("recover_until", 0)))
            if settings.enable_stove222:
                raw["bed_sleep_duration226"] = raw["bed_sleep_until"] - now
        else:
            char.hp = min(char.max_hp, char.hp + 10)
            char.stamina = min(char.max_stamina, char.stamina + curse202.recover(char,20))
    if action in {"bed_collect", "bed_nap"}:
        if lost := buffy245_rewards.insomnia(raw, max(0,char.stamina-strength_before)):
            char.stamina -= lost
            raw["buffyRestOutcome245"] = f"Всю ночь из-за стены шептало чужое имя. Сон вернул на {lost} сил меньше."
            char.biography_log=[*(char.biography_log or []),{"ts":str(int(now)),"text":raw["buffyRestOutcome245"]}]
    if char.status == CharacterStatus.INFIRMARY and not recovery(raw, now) and char.hp >= char.max_hp * .6:
        char.status = CharacterStatus.IDLE


def needs_basic_recovery224(raw,edge):
    from app.domains.world import first_evening224, progression222
    return ((first_evening224.initial_route(raw) or progression222.active(raw)) and edge["area"]=="overgrown_edge"
            and any(edge.get("stock",{}).get(code,0)+edge.get("bag",{}).get(code,{}).get("qty",0)<1
                    for code in ("dry_branch","bast")))


def pool(raw, edge, stamina):
    flags = set(raw.get("trail_flags", []))
    available = []
    for e in catalog.values():
        spawn = e["spawn_conditions"]
        if e["location"] != edge["area"] or edge["phase"] not in spawn["time_of_day"]:
            continue
        if not set(spawn.get("required_flags", [])) <= flags or flags.intersection(spawn.get("forbidden_flags", [])):
            continue
        if e["id"] in edge["visited"] or stamina < e["stat_requirements"]["min_stamina"]:
            continue
        if e["id"] in stages:
            _, step = stages[e["id"]]
            if step["sets_flag"] in flags or step["sets_flag"] in raw.get("pending", {}):
                continue
        available.append(e)
    # The existing all-phase broken-cart encounter offers a real common
    # recovery action. Admission is restricted to enrolled heroes lacking
    # ordinary repair ingredients; no additional rare roll or free auto grant.
    if needs_basic_recovery224(raw,edge):
        chosen=next((e for e in available if e["id"]=="PROP_042_EVT_OE_04"),None)
        if chosen:
            return [chosen]
    recent = raw.get("recent", [])
    fresh = [e for e in available if not any(e["id"] in trip for trip in recent[-e["repeat_limits"]["cooldown_expeditions"]:])]
    # With a small night pool prefer the least recently visited eligible encounter.
    if fresh:
        return fresh
    for trip in reversed(recent):
        older = [e for e in available if e["id"] not in trip]
        if older:
            available = older
    return available


def short_gear(char, items):
    """The same real, usable equipment serves the quote and short resolver."""
    active_relics={id(i) for i in relic252.effect_items(char,items)}
    return [i for i in curse202.suppress_weapon(char,items)
            if i.quantity > 0 and i.equipped_slot and i.durability > 0
            and (not relic252.code_of(i) or id(i) in active_relics)
            and getattr(i,"template_code",None)!="story_buffy_swallow"]


def cost(edge, choice, char=None, *, thrift=0):
    """Exact prepayment: legacy fever/poison surcharge, then nominal thrift.

    Retain the authored short-road rounding and cap from mastery.benefits.
    A gear discount is not stamina recovery and must never be halved by
    sleepless or netted against an uncertain eventual stamina loss.
    """
    nominal = choice["action_cost"].get("stamina", 0)
    base = math.ceil(nominal * (1 + edge.get("fever", 0))) + int(edge.get("sick", False))
    return -curse202.stamina(char, -max(0,base-round(nominal*thrift)))


def short_price_event(edge, public):
    """A plain 042 choice only, never a 164/252/long expedition price."""
    event = catalog.get(edge.get("event")) if edge and "region" not in edge else None
    return event if event and (public.get("event") or {}).get("id")==event["id"] else None


def project_short_prices(char, edge, public, items):
    """Reprice a public response from authoritative equipped rows; no save or RNG."""
    event=short_price_event(edge,public)
    if not event:return
    relic252.bind(char,items)
    thrift=mastery.benefits(short_gear(char,items))[3]
    prices={c["id"]:cost(edge,c,char,thrift=thrift) for c in event["choices"]}
    for c in public["event"]["choices"]:
        if c["id"] in prices:
            c["stamina_cost"]=prices[c["id"]]


def explore_cost(char):
    return -curse202.stamina(char, -3)


def warning(choice, hp=None):
    outcomes = choice["possible_outcomes"]
    worst = max(o.get("wound", {}).get("hp_loss", 0) for o in outcomes)
    risks = []
    if worst:
        risks.append(f"до −{worst} здоровья")
    for key, label in (("poison","яд"), ("gear_wear","износ"), ("gear_break_risk","поломка"),
                       ("loot_loss_ratio","потеря добычи"), ("supplies_loss","потеря сука"),
                       ("stamina_loss","усталость")):
        if any(key in o for o in outcomes):
            risks.append(label)
    for o in outcomes:
        for flag in [*o.get("set_flags", []), o.get("delayed_effect", {}).get("flag")]:
            if flag in effects and "bonus_loot" not in effects[flag]["consequences"]:
                risks.append(effects[flag]["name"])
    danger = "Высокий" if worst >= 18 else "Средний" if risks else "Низкий"
    level = "Возможно поражение" if hp is not None and worst >= hp else danger + " риск"
    return level + (" · " + ", ".join(risks) if risks else "")


DANGEROUS_153 = {
    ("PROP_042_EVT_OE_13", "c1"),
    ("PROP_042_EVT_RM_06", "c2"),
    ("PROP_042_EVT_BG_05", "c1"),
    ("PROP_042_EVT_BG_08", "c2"),
    ("PROP_042_EVT_AS_03", "c1"),
}


def present(char, edge, *, air=None):
    from app.domains.combat import traits169
    if "region" in edge:
        from app.domains.world import expedition
        visible = dict(edge)
        if edge.get("mire"):
            from app.domains.world import mire060
            view = mire060.present(char, visible)
        else:
            expedition.restore_scene(visible)
            view = expedition.present(char,visible,air=air)
        if edge.get(traits169.NOTICE):
            view[traits169.NOTICE] = edge[traits169.NOTICE]
        if edge.get(receipts.KEY):
            view[receipts.KEY] = adventure_art165.project_receipt(edge[receipts.KEY])
        return view
    event = catalog.get(edge.get("event"))
    visible = {k: edge[k] for k in ("area","visited","bag","notice","sick","stock")}
    visible.update(phase=edge["phase"],scene=landscape(edge), hp=char.hp, energy=char.stamina, title=areas[edge["area"]],
                   step=explore_cost(char), exhausted=len(edge["visited"]) >= 5 or char.stamina < explore_cost(char) or not pool(char.narrative, edge, char.stamina - explore_cost(char)))
    visible["mapVisited163"] = map163.visited_notes(edge["visited"],catalog,alternate={k:{"title":d["name"],"region_id":relic252.REGIONS[k]} for k,d in relic252.DATA.items()})
    if edge.get(traits169.NOTICE):
        visible[traits169.NOTICE] = edge[traits169.NOTICE]
    if life153.enabled() and edge.get("battleOutcome153"):
        visible["battleOutcome153"] = edge["battleOutcome153"]
    if remains := legacy155.public(edge):
        visible["remains155"] = remains
    if edge.get(receipts.KEY):
        visible[receipts.KEY] = adventure_art165.project_receipt(edge[receipts.KEY])
    if relic_event:=relic252.present(char,edge):
        visible["event"]=relic_event
        visible["notice"]=edge.get("notice","") if edge.get("noticeWithinEvent153") else ""
    elif opened164:=adventure164.current(char.narrative,edge,content232.EDGE):
        visible["event"],visible["adventure164"]=adventure164.present(char,edge,opened164)
        visible["notice"]=""
    elif event:
        visible["notice"] = ""
        if event["id"] in stages:
            chain, step = stages[event["id"]]
            visible["chapter"] = f"{chain['title']} · {step['stage']}/{len(chain['stages'])}"
        visible["event"] = dict(id=event["id"],description=event["text"], title=event["title"],
            sign=" · ".join(event["danger_signs"]),
            choices=[dict(id=c["id"], label=c["label"],
                          stamina_cost=cost(edge,c,char),
                          supplies=c["action_cost"].get("supplies", {}))
                     for c in event["choices"]])
        from app.domains.world import buffy245_rewards
        from app.domains.world import buffy246_rewards
        visible["event"]["description"] += buffy246_rewards.scene_addendum(char.narrative,edge,event["id"])
        visible["event"]["choices"] += [dict(id=aid,label=label,stamina_cost=0,supplies={}) for aid,label in buffy245_rewards.options(char.narrative,edge,event["id"])]
    elif offered:=adventure164.offer(char,char.narrative,edge,content232.EDGE):
        visible["adventureOffer164"]=adventure164.public_offer(offered,char.narrative)
    return visible


def lose(bag, ratio, *, edge=None):
    lost = 0
    for code, item in list(bag.items()):
        if item["category"] != "RESOURCE" or code.startswith("story_buffy_"):
            continue
        amount = math.ceil(item["qty"] * ratio)
        amount = orders252.protect_loss(edge,code,item,amount)
        item["qty"] -= amount
        lost += amount
        if item["qty"] <= 0:
            bag.pop(code)
    return lost


def journey_spend(edge, code, qty):
    if edge and (totals := edge.get("journey094")) is not None and qty > 0:
        spent = totals["spent"]
        spent[code] = spent.get(code, 0) + qty


def journey_vitals(edge, before, char, *, defeated=False):
    if (totals := edge.get("journey094")) is not None:
        totals["hpLost"] += max(0, before[0] - (0 if defeated else max(0, char.hp)))
        totals["staminaSpent"] += max(0, before[1] - char.stamina)
    return totals


async def finish(db, char, raw, edge, defeated=False, *, lost_on_return=0, mire_house=None, city_loss=None):
    now = int(time.time())
    consequence = None
    if city_loss is not None:
        # Only a server-owned terminal receipt can skip the native defeat.
        # A stale repeat fails before any journey rewards/bookkeeping.
        check(defeated and isinstance(city_loss, tuple) and len(city_loss) == 2,
              "Неверное возвращение из Тиховодья")
        consequence = life153.claim_city_terminal(raw, attempt=city_loss[0], step=city_loss[1])
    if defeated:
        if consequence is None and (risk := edge.get("defeatContext153")):
            place = areas.get(edge["area"], "Долина")
            loc155 = "trail:" + edge["area"]
            if "region" in edge:
                from app.domains.world import expedition
                region = expedition.regions[edge["region"]]
                place = region["name"]
                loc155 = "road:" + region["id"]
            consequence = await life153.defeat(
                db, char, raw, edge, key=f"road:{raw.get('revision', 0)+1}",
                encounter=risk["kind"], place=place, cause=risk["cause"],
                event_id=risk.get("event"), enemy=risk.get("enemyId"), bag=edge["bag"], location155=loc155,
                deep_wound=bool(risk.get("deep_wound")),
            )
            if consequence:
                lost_on_return += sum(row["quantity"] for row in consequence.get("loot", []))
        if consequence is None:
            # Existing in-flight trips and OFF preserve their original return.
            total = sum(x["qty"] for code,x in edge["bag"].items() if x["category"] == "RESOURCE" and not code.startswith("story_buffy_"))
            left = math.ceil(total * rules["loss_ratio"])
            for code, item in list(edge["bag"].items()):
                if item["category"] == "RESOURCE" and left and not code.startswith("story_buffy_"):
                    take = min(left, item["qty"])
                    left -= take
                    take = orders252.protect_loss(edge,code,item,take)
                    lost_on_return += take
                    item["qty"] -= take
                    if not item["qty"]:
                        del edge["bag"][code]
        char.hp = 1
        raw["recover_until"] = now + rules["recovery_seconds"]
    if edge["visited"]:
        raw["recent"] = [*raw.get("recent", []), edge["visited"]][-3:]
        raw["journeys"] = raw.get("journeys", 0) + 1
        raw["poison"] = max(edge.get("poison", 0), raw.get("poison", 0) - 1, 0)
    from app.domains.world import injuries261
    injuries261.settle(raw,edge)
    notes = after_trip(raw, edge) if edge["visited"] else []
    consequences = list(notes)
    if edge.get("raid366Defeat"):
        from app.domains.world import raid366
        if note:=raid366.defeat(raw,edge,consequence):notes.append(note);consequences.append(note)
    if order_note := await orders252.finish_road(db,char,raw,edge):
        notes.append(order_note)
        consequences.append(order_note)
    if consequence and consequence.get("buffyEcho245"):
        notes.append(consequence["buffyEcho245"]["message"])
        consequences.append(consequence["buffyEcho245"]["message"])
    title = areas[edge["area"]]
    roads_before = raw.get("road_count", 0)
    if "region" in edge:
        from app.domains.world import expedition
        title = expedition.regions[edge["region"]]["name"]
        # Legacy tale completion history is recovered from authoritative
        # snapshots on a real complete return, not invented from "known" titles.
        from app.domains.world import fate201 as tales
        presence=raw.get(tales.PRESENCE) or {}
        saved_tales=presence.get("saved",())
        saved_tales=set(saved_tales) if isinstance(saved_tales,(list,tuple,dict)) else set()
        if presence.get("story") in tales.STORIES:saved_tales.add(presence["story"])
        known_records=raw.get("tale251",{})
        if (not defeated and edge["solved"]>=edge["limit"] and saved_tales
                and any(k in tales.STORIES and not known_records.get(k,{}).get("run") for k in saved_tales)):
            tales.repair_tale_history252(raw,await tales.read_state(db,char))
        road_notes = expedition.settle(char,raw,edge,defeated)
        notes += road_notes
        consequences.extend(note for note in road_notes if note != "Маршрут пройден")
        if edge.get("mire"):
            from app.domains.world import mire060
            notes.append(mire060.settle(char, raw, edge, defeated, mire_house))
    if not defeated and "region" not in edge and edge.get("relic252ShortResolved",0)>=5 and edge["area"] in relic252.SHORT_REGIONS:
        relic252.settle(raw,edge,relic252.SHORT_REGIONS[edge["area"]])
    granted = []
    for code, item in edge["bag"].items():
        await grant_item_to_character(db, char.id, char.hut_id, code, item["category"], item["qty"], item["name"])
        if item["qty"] > 0:
            granted.append({"code": code, "name": item["name"], "quantity": item["qty"]})
    if not defeated and char.hp>0:
        from app.domains.world import xp203
        if "region" in edge:
            identity=expedition.regions[edge["region"]]["id"]
            if raw.get("road_count",0)>roads_before:
                await xp203.award(db,char,"region",identity)
        elif edge["visited"] and granted:
            await xp203.award(db,char,"expedition",edge["area"])
    # This optional receipt and grants are persisted by the same transaction in advance.
    raw["return_summary"] = {
        "revision": raw.get("revision", 0) + 1, "location": title, "loot": granted,
        "defeated": defeated, "lostOnReturn": lost_on_return,
        **({"lifeOutcome153": consequence} if consequence else {}),
        **({"battleOutcome153": edge["battleOutcome153"]} if edge.get("battleOutcome153") else {}),
        "credited": raw.get("road_count", 0) > roads_before,
        **({"consequences179": consequences} if consequences else {}),
        "journey": {
            "visited": len(edge["visited"]),
            **({k: edge[k] for k in ("solved", "limit")} if "region" in edge and not edge.get("mire") else {}),
        },
    }
    clue_id = None
    if edge.get("mire"):
        mire060.save_receipt(char, raw)
        if raw["mire060"].get("clue") and raw["mire060"]["outcome"] in {"A_FULL", "B_PARTIAL"}:
            notes.append("Чёрный Мор · снят ремень старосты с межевой сваи")
            clue_id = mire060.CLUE_ID
    summary = ", ".join(f"{x['name']} ×{x['qty']}" for x in edge["bag"].values()) or "без добычи"
    prefix = ("Ранение. Половина сырья потеряна, отдых 2 мин." if defeated else "Возвращение.")
    if consequence:
        prefix = {"death": "Угасла одна искра.", "heavy_wound": "Тяжёлая рана. Новое поражение смертельно.",
                  "wound": "Получена рана, искра сохранена."}[consequence["severity"]]
    raw.update(last_units=sum(x["qty"] for x in edge["bag"].values()), edge=None, rest=now, rest_s=0, rest_h=0, receipt=" · ".join([*notes,f"{prefix} {summary}"]))
    entry = {"ts": str(now), "text": title + ". " + raw["receipt"]}
    if clue_id:
        entry["clueId"] = clue_id
    char.biography_log = [*char.biography_log, entry]


async def inventory(db, char):
    return relic252.bind(char,list((await db.scalars(select(Item).where(Item.owner_char_id == char.id)
                                     .order_by(Item.id).with_for_update())).all()))


def stock(items):
    codes={"dry_branch","bast"}|{i.template_code for i in items if i.template_code.startswith("story_buffy_") and i.category==ItemCategory.RESOURCE}
    return {k:sum(i.quantity for i in items if i.template_code == k and i.category == ItemCategory.RESOURCE) for k in codes}


async def consume(db, items, supplies, optional=False, *, edge=None):
    counts = stock(items)
    for code, qty in supplies.items():
        check(optional or counts.get(code,0) >= qty, "Проверь припасы в сумке")
        for item in items:
            if item.template_code == code and item.category == ItemCategory.RESOURCE and qty and item.quantity:
                take = min(item.quantity, qty)
                item.quantity -= take
                journey_spend(edge, code, take)
                qty -= take
                if item.quantity == 0:
                    await db.delete(item)


async def resolve(db, char, raw, edge, choice, *, items=None):
    from app.domains.combat import traits169
    items = await inventory(db, char) if items is None else items
    await consume(db, items, choice["action_cost"].get("supplies", {}), edge=edge)
    gear = short_gear(char,items)
    _, armor, _, thrift = mastery.benefits(gear)
    boots=relic252.trigger_snapshot(char,gear,"250_boots")
    neck=relic252.trigger_snapshot(char,gear,"250_ward")
    paid_cost=cost(edge,choice,char,thrift=thrift)
    thrift_no_boots=mastery.benefits([i for i in gear if i is not boots])[3] if boots is not None else thrift
    boots_saved=boots is not None and cost(edge,choice,char,thrift=thrift_no_boots)>paid_cost
    options = choice["possible_outcomes"]
    weights = odds(char, edge, choice, items, raw.get("trail_flags", []))
    common_recovery=(needs_basic_recovery224(raw,edge) and edge.get("event")=="PROP_042_EVT_OE_04" and choice["id"]=="c2")
    # Existing c2 action has a tangible successful gathering outcome. For a
    # depleted starter guarantee only those two common parts, still spend the
    # usual action/travel energy, and never allow a rare or regional bonus.
    outcome = options[0] if common_recovery else random.choices(options, weights=weights)[0]
    rare_discovery = None
    notes = []
    prose = [outcome["narrative"]] if outcome.get("narrative") else []
    for code in outcome.get("loot_gain", []):
        notes.append(add_material(edge, code, 1))
    from app.domains.world import buffy245_rewards
    if letter:=buffy245_rewards.after_wood(raw,edge,outcome.get("loot_gain",[])):
        notes.append(letter);prose.append(letter)
    if outcome.get("loot_gain") and not common_recovery and len(options) > 1 and random.random() < trails["rare_chance"]:
        entries = rare[edge["area"]]
        entry = random.choices(entries, weights=[r["weight"] for r in entries])[0]
        rare_discovery = "trail:"+edge["area"]+":"+entry["item_id"]
        notes.append(add_material(edge, entry["item_id"], random.randint(entry["min_qty"], entry["max_qty"])))
    # Only successful searches can yield a regional building resource.
    used_tools = set()
    if outcome.get("loot_gain") and not common_recovery:
        for item in gear:
            rule = mastery.rules["foraging"].get(item.template_code)
            if rule and rule[0] == edge["area"]:
                used_tools.add(item.template_code)
                catch = mastery.forage(item, edge["area"], random.random())
                if catch:
                    notes.append(add_material(edge, catch, 1))
        regional = rules["regional_drops"][edge["area"]]
        candidates = [x for table, codes in regional.items() for x in drops[table] if x["template_code"] in codes]
        bonus = random.choice(candidates)
        if random.random() < bonus["chance"]:
            qty = random.randint(bonus["min_qty"],bonus["max_qty"])
            item = edge["bag"].setdefault(bonus["template_code"], dict(name=bonus["name"], category=bonus["category"], qty=0))
            item["qty"] += qty
            notes.append(f"{item['name']} +{qty}")
        # Chapter IV's informed prospecting supplements the first successful
        # short-Mire find, never a failed choice or a remote main-story route.
        from app.domains.world import ore174
        if extra := ore174.minimum_find(edge):
            notes.append(f"По кузнечному клейму найдена болотная руда +{extra}")
    if outcome.get("supplies_loss"):
        await consume(db, items, outcome["supplies_loss"], True, edge=edge)
    if outcome.get("loot_gain") and edge["area"] == "burnt_graveyard":
        roll = random.random()
        if roll < mastery.rules["iron_chance"]:
            notes.append(add_material(edge, "iron_strip", 1))
        elif roll < mastery.rules["iron_chance"] + mastery.rules["ash_chance"]:
            notes.append(add_material(edge, "ash_dust", 1))
    before = edge["stock"]
    edge["stock"] = stock(items)
    for key, number in edge["stock"].items():
        if before.get(key,0) > number:
            notes.append(f"{materials[key]['name']} −{before[key]-number}")
    if outcome.get("loot_loss_ratio"):
        notes.append(f"Потеряно сырья · {lose(edge['bag'], outcome['loot_loss_ratio'], edge=edge)}")
    wear = outcome.get("gear_wear", {})
    slot = wear.get("slot") or outcome.get("gear_break_risk")
    practiced = set()
    for item in gear:
        code = item.template_code
        if code not in mastery.rules["recipes"] or code == "smith_hammer":
            continue
        job = mastery.rules["recipes"][code][0]
        if outcome.get("loot_gain") and job not in practiced:
            mastery.train(char, job, mastery.rules["trip_xp"])
            practiced.add(job)
        # No debit merely for being equipped. Ordinary climbing/walking
        # is accounted on the explore command; authored failures below
        # still apply exactly once, overriding routine wear.
        synergy = choice.get("equipment_synergy", ())
        wielded = item.equipped_slot == "MAIN_HAND" and (
            item.category == ItemCategory.WEAPON and "weapon" in synergy
            or item.category == ItemCategory.TOOL and ("tool" in synergy or "hook" in synergy and code == "bone_fishing_rod")
        )
        used = (wielded or code in used_tools
                or item.equipped_slot == "BODY" and bool(outcome.get("wound")))
        if used and slot not in (item.equipped_slot, item.category.value):
            item.durability = max(0,item.durability-orders252.weapon_wear(edge,item,curse202.wear(char,1)))
            if not item.durability:
                notes.append("Сломано · " + (getattr(item,"genetics",None) or {}).get("custom_name","снаряжение"))
    for item in gear:
        if slot in (item.equipped_slot, item.category.value):
            dmg = min(item.durability, orders252.weapon_wear(edge,item,curse202.wear(char,wear.get("amount", item.durability))))
            item.durability -= dmg
            notes.append(f"Прочность −{dmg}")
            break
    # The road fee has already been paid exactly. Only the authored
    # uncertain outcome changes stamina here, independently of thrift.
    delta = outcome.get("stamina_restore",0) - outcome.get("stamina_loss",0)
    if delta<0 and outcome.get("stamina_loss") and char.stamina>0:
        actual=min(-delta,char.stamina)
        discounted=traits169.travel(edge,items,"160_firm_lapti",actual,cap=1)
        if discounted<actual:
            delta=-discounted
    delta=curse202.stamina(char,delta)
    before_outcome=char.stamina
    char.stamina = min(char.max_stamina,max(0,char.stamina + delta))
    actual_delta=char.stamina-before_outcome
    if actual_delta:
        notes.append(f"Силы {actual_delta:+}")
    if outcome.get("poison"):
        edge["poison"] = max(edge.get("poison",0), outcome["poison"]["duration_expeditions"])
        edge["sick"] = True
        notes.append("Отравление · действия дороже на 1")
    if outcome.get("wound"):
        loss = max(1, round(outcome["wound"]["hp_loss"] * (1 - armor)))
        loss=traits169.travel(edge,items,"160_road_coat",loss,minimum=1)
        loss=curse202.damage(char,loss)
        char.hp -= loss
        notes.append(f"Рана −{loss}")
    flags = set(raw.get("trail_flags", []))
    if edge.get("event") in stages:
        chain, step = stages[edge["event"]]
        if step["sets_flag"] in outcome.get("set_flags", []) and step["sets_flag"] not in flags:
            final = step == chain["stages"][-1]
            note = ("Завершено: " if final else "След: ") + chain["title"] + ". " + step["summary"]
            prose.append(note)
            notes.append(("Завершено · " if final else "След · ") + chain["title"])
            char.biography_log = [*(char.biography_log or []), {"ts":str(int(time.time())),
                "text":chain["title"] + ". " + step["summary"] + " — " + choice["label"]}]
    flags.update(outcome.get("set_flags", []))
    raw["trail_flags"] = sorted(flags)
    if outcome.get("delayed_effect"):
        effect = outcome["delayed_effect"]
        if effect["flag"] in effects:
            key = effects[effect["flag"]]["effect_id"]
            raw.setdefault("trail_due", {}).setdefault(key, raw.get("journeys",0)+1+effect["in_expeditions"])
        else:
            raw.setdefault("pending", {}).setdefault(effect["flag"], raw.get("journeys",0)+effect["in_expeditions"])
        notes.append("След проявится позже")
        prose.append("След проявится позже.")
    if notice:=edge.get(traits169.NOTICE):
        notes.append(notice)
        if prose:
            prose.append(notice)
    edge[receipts.PROSE] = " ".join(prose)
    if char.hp <= 0 and (edge.get("event"), choice["id"]) in DANGEROUS_153:
        incident = edge["event"]
        edge["defeatContext153"] = {"kind": "story", "cause": "Опасный выбор: " + choice["label"],
                                    "event": incident}
    if rare_discovery and char.hp>0:
        from app.domains.world import xp203
        await xp203.award(db,char,"rare",rare_discovery)
    edge.update(event=None, notice=" · ".join(notes) or receipts.fallback_prose([]))
    if relic252.enabled() and edge["area"] in relic252.SHORT_REGIONS:
        edge["relic252ShortResolved"]=edge.get("relic252ShortResolved",0)+1
        if paid_cost>0 or actual_delta<0:
            if boots_saved:relic252.trigger(char,boots,edge)
            relic252.trigger(char,neck,edge)
    if char.hp <= 0:
        await finish(db,char,raw,edge,True)


async def advance(db, char, action, *, story_flags=(), mire_house=None, public_before=None):
    from app.domains.world import fate201
    if action != "bed_collect": fate201.require_awake251(char)
    from app.domains.world import decision_memory196 as memory196
    from app.domains.combat import traits169
    await relic252.load(db,char)
    raw = deepcopy(char.narrative or {})
    edge = raw.get("edge")
    before = (char.hp, char.stamina) if edge else None
    order_used_before=bool((edge or {}).get(orders252.KEY,{}).get("used"))
    context = receipts.locate(public_before if public_before is not None else present(char, edge), action) if edge else None
    selected_items = None
    if edge and not context and edge.get(adventure164.SCENE) and action.startswith(adventure164.PREFIX):
        # A journey's cached equipment or stock can lag behind its actual
        # locked inventory. The 164 resolver refreshes those fields before
        # validating the choice; use exactly that projection for its receipt
        # too. No command that fails the original resolver is recorded.
        selected_items=await inventory(db,char)
        adventure164.refresh(curse202.suppress_weapon(char,selected_items),edge)
        if "region" in edge:
            from app.domains.world import expedition
            region164=expedition.regions[edge["region"]]["id"]
        else:
            region164=edge["area"]
        if opened164:=adventure164.current(raw,edge,region164):
            event164,_=adventure164.present(char,edge,opened164)
            context=receipts.locate({"event":event164},action)
    memory_identity = memory196.road_identity(edge,context,action) if context and memory196.enabled() else None
    if context and selected_items is None:
        selected_items=await inventory(db,char)
    before_result = receipts.capture(char, edge, selected_items) if context else None
    spark_before = sparks153.public(raw, now=life153.now())["sparks"] if context and life153.enabled() else None
    if edge:
        edge.pop(receipts.KEY, None)
        edge.pop(receipts.PROSE, None)
        edge.pop(adventure164.ENDING_RECEIPT, None)
        edge["notice"] = ""  # text belongs only to this accepted command
        edge.pop(traits169.NOTICE, None)
        edge.pop("trait169_loot",None)
    if edge and action in legacy155.ACTIONS and edge.get(legacy155.KEY):
        previous_status = edge[legacy155.KEY]["status"]
        await legacy155.act(db, char, edge, action=action, now=life153.now(), items=selected_items if context else await inventory(db,char))
        if previous_status in legacy155.PENDING and edge[legacy155.KEY]["status"] == "claimed":
            from app.domains.world import expedition
            fresh = await inventory(db,char)
            if "region" in edge:
                expedition.refresh(fresh, edge,char)
            else:
                edge["stock"] = stock(fresh)
        raw["revision"] = raw.get("revision", 0) + 1
        if context:
            after_result=receipts.capture(char,edge,receipts.rows_after(db,char,await inventory(db,char)))
            edge[receipts.KEY]=receipts.create(raw["revision"],context,before_result,after_result,
                edge[legacy155.KEY].get("detail", ""))
        if memory_identity:
            await memory196.receipt(db,char,scope="road",**memory_identity,result=edge.get(receipts.KEY),
                                    source=raw["revision"])
        char.narrative = raw
        await db.commit()
        return
    if edge is not None:
        edge.pop("battleOutcome153", None)
        edge.pop(legacy155.KEY, None)
    now = int(time.time())
    if not edge:
        check(raw.get("room","izba") == "izba", "Поднимись в сруб")
        check(char.status in {CharacterStatus.IDLE,CharacterStatus.INFIRMARY}, "Сначала заверши текущее дело")
        house = await db.get(Hut, char.hut_id)
        flags = house.world_flags or {}
        rest(char, raw, now, hearth_flags=flags)
        if flags.get("stove044", {}).get("until", 0) > now:
            char.has_chill = False
        if action in BED_ACTIONS:
            bed_rest_action(char, raw, now, action, hearth_flags=flags)
            from app.domains.hut import needs170
            needs170.apply_nap(house,char,raw,needs170.now(),action)
            if action in {"bed_nap","bed_collect"}:
                from app.domains.world import buffy245_stories
                buffy245_stories.rest_ready(raw)
        elif action.startswith("injury261:"):
            from app.domains.world import injuries261
            life153.ensure_alive(raw)
            await injuries261.home_treatment(db,char,raw,action,now,await inventory(db,char))
        elif action=="rest":
            # At full vitals a resident may still sit on the bed; that is
            # a real rest visit, never a request to manufacture healing.
            from app.domains.world import buffy245_stories
            from app.domains.world.navigation_030 import LIVING_IZBA_NAVMESH
            if math.dist(raw.get("position",[185,765]),LIVING_IZBA_NAVMESH.waypoints["wp_bed"])<=4:
                buffy245_stories.rest_ready(raw)
        elif action.startswith("mire:"):
            from app.domains.world import mire060
            check(mire060.eligible(raw, story_flags), "Сначала заверши первую дорогу")
            mire060.at_home(char, raw, action)
        elif action.startswith("tale:"):
            from app.domains.world import expedition
            check(not recovery(raw) and char.status==CharacterStatus.IDLE,"Сначала восстановись")
            await expedition.shelter(db,char,raw,action)
        elif action != "rest":
            check(not recovery(raw) and char.status == CharacterStatus.IDLE, "Сначала восстановись у печи")
            life153.ensure_alive(raw)
            area = action.removeprefix("depart:")
            from app.domains.world import first_evening224
            if first_evening224.initial_route(raw):
                check(area=="overgrown_edge" or area.startswith("road:0:"),"Сначала исследуй Чернолесье")
            mire = area == "mire"
            if mire:
                from app.domains.world import mire060
                check(mire060.eligible(raw, story_flags), "Сначала заверши первую дорогу")
                area = f"road:{mire060.INDEX}:0"
            road = area.startswith("road:")
            if road:
                route = area
                area = "overgrown_edge"
            from app.domains.world import ore174
            f2_open = await ore174.room_open(db, house.id) if area == "rotting_marsh" and ore174.legacy_right(raw, True, char.onboarding_step) else False
            legacy_mire = area == "rotting_marsh" and ore174.legacy_right(raw, f2_open, char.onboarding_step)
            from app.domains.world import floor176
            old_smeltery = await floor176.room_open(db, house.id) if area == "burnt_graveyard" and floor176.legacy_right(raw, True, char.onboarding_step) else False
            legacy_graveyard = area=="burnt_graveyard" and floor176.legacy_right(raw, old_smeltery, char.onboarding_step)
            from app.domains.world import progression222
            if not road and progression222.active(raw):
                check(area in progression222.known_trails(raw) or legacy_mire or legacy_graveyard,"Сначала исследуй открытые тропы")
            check(area in list(areas)[:house.season_chapter] or legacy_mire or legacy_graveyard, "Открой соответствующий этаж")
            flags = set(raw.get("trail_flags", []))
            pending = dict(raw.get("pending", {}))
            for flag, turn in list(pending.items()):
                if raw.get("journeys",0) >= turn:
                    if flag in effects:
                        raw.setdefault("trail_due", {})[effects[flag]["effect_id"]] = turn
                    else:
                        flags.add(flag)
                    del pending[flag]
            raw.update(trail_flags=sorted(flags), pending=pending)
            from app.domains.hut.service import compute_msk_cycle
            phase = compute_msk_cycle()[0].value.lower()
            departure_items=await inventory(db,char)
            edge = dict(area=area, phase=phase, visited=[], bag={}, event=None,
                        journey094=dict(hpLost=0, staminaSpent=0, spent={}),
                        stock=stock(departure_items), sick=bool(raw.get("poison")),
                        notice="По следам можно идти дальше. Возвращение бесплатно.")
            if area == "rotting_marsh" and ore174.prospect_right(raw, f2_open, char.onboarding_step):
                edge["prospect174"] = True
            life153.start_marker(edge)
            traits169.pin_journey(edge,departure_items)
            if raw.get("fever"):
                edge.update(fever=raw["fever"], notice="Лихорадка · расход сил на действия +25%")
            if raw.get("alarm") and area == "burnt_graveyard":
                edge.update(alarm=raw["alarm"], notice="Звон привлёк тени · повышенный риск")
            if road:
                from app.domains.world import expedition
                if mire:
                    mire060.start(raw, edge, departure_items, warm=not char.has_chill)
                else:
                    expedition.start(raw,edge,route,departure_items,char)
                    adventure164.arrive_deferred(char,raw,edge)
            if (road and not mire) or (not road and area==content232.EDGE):
                content232.mark_departure(char,raw,edge,departure_items)
            check(road or pool(raw,edge,char.stamina-explore_cost(char)), "Нет доступных следов. Отдохни или выбери другую тропу.")
            interrupt_bed_sleep(raw)
            orders252.pin(raw,edge)
            raw["edge"] = edge
    elif edge.get("mire"):
        from app.domains.world import mire060
        await mire060.advance(db, char, raw, edge, action, mire_house, items=selected_items)
    elif "region" in edge:
        from app.domains.world import expedition
        expedition.restore_scene(edge)
        was_fighting = bool(edge.get("foe"))
        await expedition.advance(db,char,raw,edge,action,items=selected_items)
        if raw.get("edge") and action.startswith("path:"):
            from app.domains.world import injuries261
            if trauma_note:=injuries261.movement(char,raw,edge):
                edge[receipts.PROSE]=" ".join(filter(None,(edge.get(receipts.PROSE),trauma_note)))
                edge["notice"]=" · ".join(filter(None,(edge.get("notice"),trauma_note)))
                edge["noticeWithinEvent153"]=True
        if raw.get("edge"):
            if not edge.get("foe") and not edge.get(relic252.SCENE) and (action.startswith("path:") or (was_fighting and action == "strike")):
                loc = "road:" + expedition.regions[edge["region"]]["id"]
                await legacy155.offer(db, char, raw, edge, loc=loc, event=edge.get("encounter"), now=life153.now())
            expedition.store_scene(edge)
    elif action == "home":
        await finish(db,char,raw,edge)
    elif edge.get(relic252.SCENE) and relic252.enabled():
        if action=="retreat":edge.pop(relic252.SCENE,None);edge["notice"]="След остаётся до следующего похода."
        else:await relic252.choose(db,char,raw,edge,selected_items or await inventory(db,char),action,relic252.SHORT_REGIONS[edge["area"]])
    elif action.startswith(relic252.PREFIX):
        check(False,"Этот след уже исчез")
    elif edge.get(adventure164.SCENE):
        check(adventure164.current(raw,edge,content232.EDGE) is not None,"Этот рассказ уже закончился")
        if action=="retreat":
            adventure164.retreat(raw,edge)
        else:
            await adventure164.choose(db,char,raw,edge,content232.EDGE,action,selected_items)
    elif action.startswith(adventure164.OPEN):
        check(edge.get("area")==content232.EDGE,"На этой тропе нет нового следа")
        adventure164.refresh(curse202.suppress_weapon(char,await inventory(db,char)),edge)
        adventure164.open_scene(char,raw,edge,content232.EDGE,action)
    elif action.startswith(adventure164.PREFIX):
        check(False,"Этот рассказ уже закончился")
    elif action == "retreat" and edge.get("event"):
        edge.update(event=None,notice="Опасное место удалось обойти.")
    elif edge.get("event"):
        event = catalog[edge["event"]]
        from app.domains.world import buffy245_rewards
        if action.startswith(buffy245_rewards.PREFIX):
            await buffy245_rewards.choose(db,char,raw,edge,event["id"],selected_items or await inventory(db,char),action)
            edge["event"]=None
        else:
            choice = next((c for c in event["choices"] if c["id"] == action),None)
            check(choice, "Выбор недоступен")
            # Re-read locked rows if no receipt captured them. Never
            # trust a persisted quote, a prior response or client price.
            if selected_items is None:selected_items=await inventory(db,char)
            thrift=mastery.benefits(short_gear(char,selected_items))[3]
            amount = cost(edge, choice, char,thrift=thrift)
            check(char.stamina >= amount, "Не хватает сил")
            char.stamina -= amount
            await resolve(db,char,raw,edge,choice,items=selected_items)
        if raw.get("edge") and edge.get(content232.MARK):
            edge["resolved232"]=int(edge.get("resolved232",0))+1
            adventure164.refresh(curse202.suppress_weapon(char,selected_items or await inventory(db,char)),edge)
    else:
        check(action == "explore" and len(edge["visited"]) < 5, "Путь закрыт")
        amount = explore_cost(char)
        check(char.stamina >= amount, "Не хватает сил")
        available = pool(raw,edge,char.stamina-amount)
        check(available, "Нет доступных следов. Пора домой.")
        char.stamina -= amount
        from app.domains.world import expedition
        expedition.wear(selected_items if selected_items is not None else await inventory(db, char), char=char, movement=True)
        event = random.choices(available,weights=[e["weight"] * (2 if e["id"] in stages else 1) for e in available])[0]
        region=relic252.SHORT_REGIONS.get(edge["area"])
        rows=selected_items if selected_items is not None else await inventory(db,char)
        if not relic252.enabled():edge.pop(relic252.SCENE,None)
        if region and event["id"] not in stages and not needs_basic_recovery224(raw,edge) and relic252.connected(char,raw,edge,region,rows):
            edge["visited"].append(edge[relic252.SCENE]["code"])
            edge.update(event=None,notice="")
        else:
            edge["visited"].append(event["id"])
            edge.update(event=event["id"], notice="")
            await legacy155.offer(db, char, raw, edge, loc="trail:"+edge["area"], event=event["id"], now=life153.now())
    if raw.get("edge") and edge.get(content232.MARK) and not edge.get("mire"):
        if "region" in edge:
            from app.domains.world import expedition
            region232=expedition.regions[edge["region"]]["id"]
        else:
            region232=edge["area"]
        content232.pin(char,raw,edge,region232)
    if edge and raw.get("edge") and not order_used_before and (order := edge.get(orders252.KEY,{})).get("used"):
        edge["notice"]=" · ".join(filter(None,(edge.get("notice"),order["description"])))
        if edge.get(receipts.PROSE):
            edge[receipts.PROSE]+=" "+order["description"]
    if before is not None:
        totals = journey_vitals(edge, before, char, defeated=not raw.get("edge") and raw["return_summary"]["defeated"])
        if totals is not None and not raw.get("edge"):
            raw["return_summary"]["journey"].update(totals)
    if context and before_result is not None:
        returned = not raw.get("edge")
        defeated = returned and raw.get("return_summary", {}).get("defeated")
        after_rows = (await inventory(db,char) if returned and raw.get("return_summary",{}).get("custody286")
                      else receipts.rows_after(db,char,selected_items))
        after_result = receipts.capture(char, edge, after_rows, hp=0 if defeated else None)
        text = edge.pop(receipts.PROSE, None)
        if text is None:
            current_notice = edge.get("notice") or ""
            secret = edge.get("roadSecretScene131") or {}
            text = secret.get("feedback") if action.startswith("secret131:") and secret.get("feedback") else (
                current_notice)
        result = receipts.create(raw.get("revision",0)+1, context, before_result, after_result,
                                 text=text, omit_inventory_gains=returned)
        ending_id = edge.pop(adventure164.ENDING_RECEIPT, None)
        if result:
            if ending_id:
                result["endingId"] = ending_id
            if (notice:=edge.get(traits169.NOTICE)) and notice not in result["text"]:
                result["text"]=" ".join(filter(None,(result["text"],notice)))
            if edge.get("trait169_loot"):
                result["trait169_loot"]=edge["trait169_loot"]
            if spark_before is not None:
                spark_after=sparks153.public(raw,now=life153.now())["sparks"]
                if spark_after!=spark_before:
                    result["changes"].append(dict(kind="spark",name="Искры жизни",before=spark_before,
                                                  after=spark_after,delta=spark_after-spark_before))
            if returned:
                raw["return_summary"][receipts.KEY] = result
                if edge.get("mire") and raw.get("mire060", {}).get("receipt"):
                    raw["mire060"]["receipt"][receipts.KEY] = result
            else:
                edge[receipts.KEY] = result
            if memory_identity:
                # The receipt is already a server-measured delta. Include real
                # loss of a spark even in legacy roadside choices, never odds.
                memory_result={**result,"changes":[row for row in result["changes"] if row["kind"]!="spark"] +
                    memory196.sparks_delta(char.narrative or {},raw)}
                outcome=(raw.get("return_summary",{}).get("lifeOutcome153") if returned else None)
                await memory196.receipt(db,char,scope="road",**memory_identity,result=memory_result,
                    source=raw.get("revision",0)+1,extra_effects=memory196.life_effects(outcome))
        elif memory_identity:
            measured=receipts.changes(before_result,after_result)
            await memory196.record(db,char,scope="road",**memory_identity,stage_label=context["title"],
                decision_label=context["choice"],result=receipts.fallback_prose(measured),
                changes=measured,source=raw.get("revision",0)+1)
    elif edge:
        edge.pop(receipts.PROSE, None)
    if memory196.enabled():
        previous=char.narrative or {}
        # Explicitly capture delayed notices at the instant they become visible.
        # Never inspect pending prose to build an entry before its due moment.
        if edge and previous.get("edge") is None:
            old_echoes=set((previous.get(adventure164.DEFER) or {}).get("echoes",{}))
            new_echoes=set((raw.get(adventure164.DEFER) or {}).get("echoes",{}))
            if old_echoes - new_echoes and edge.get("notice"):
                ident=memory196.road_identity(edge,{"title":"Дорога"},action)
                await memory196.record(db,char,scope="road-delayed",**ident,
                    stage_label="На тропе",decision_label="Возвращение на тропу",result=edge["notice"],
                    source=f"{raw.get('revision',0)+1}:arrival")
        if edge and previous.get("edge") is not None and not raw.get("edge"):
            for key in set(raw.get("trail_applied",()))-set(previous.get("trail_applied",())):
                effect=next((v for v in effects.values() if v["effect_id"]==key),None)
                if effect:
                    ident=memory196.road_identity(edge,{"title":"Дорога"}, "home")
                    ident.update(story_id="trail-delayed",story_label="Следы решений",stage_id=key,decision_id=key)
                    await memory196.record(db,char,scope="road-delayed",**ident,stage_label="Возвращение",
                        decision_label="Наступило последствие",result=effect["description"],
                        source=f"{raw.get('revision',0)+1}:{key}")
    from app.domains.world import wisdom266
    if wisdom266.enabled():
        topics=[]
        if action in BED_ACTIONS:topics.append("sleep")
        if action.startswith("use:") or action.startswith("injury261:"):topics.append("consumables")
        if edge and before is None and raw.get("edge"):topics.append("preparation")
        if context:topics.append("consequences")
        if context and edge and (edge.get("roadDifficulty260") or action.startswith("c266_")):
            topics.append("checks")
        if context and edge and edge.get(adventure164.ENDING_RECEIPT):topics.append("endings")
        wisdom266.mark(raw,*topics)
    raw.update(resident=True, revision=raw.get("revision",0)+1)
    char.narrative = raw
    await db.commit()
