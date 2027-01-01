"""Long routes inside the existing edge transaction. No independent wallet or commit."""
from app.domains.world import curse202, wood226, relic252, pack261, voids266, tikhovodie268_region, cargo350, regional364
from collections import Counter
import json
import random

from app.core.config import settings
from app.domains.world import balance275
from app.domains.combat import road431
from app.domains.crafting import mastery
from app.models.game import ItemCategory
from app.domains.world import survival as core, provisions277 as field, saga, choices123, asides129, weather130, secrets131, mire146
from app.domains.world import legacy155, life153, map163, adventure164, first_evening224, progression222

cfg = json.loads((settings.game_data_dir / "expeditions_045.json").read_text())
regions = cfg["regions"]
formats = cfg["formats"]
events = {e["id"]: e for e in cfg["events"]}
kit = cfg["kit"]
SCENES_122 = frozenset({"EVT_122_MIRE_LANTERN", "EVT_122_MIRE_CACHE"})
AMBUSH_BAIT_122 = ("trail_ration", "dried_catch")
BAIT_REGIONS_122 = {"REG_045_BLACKWOODS", "REG_045_ROTTEN_MIRE", "REG_045_DEAD_VILLAGE"}
AMBUSH_ARMOR_COST_122, AMBUSH_EFFORT_122 = 3, 6
supplies = {"field_wrap":"Повязка", "tonic":"Настой", "antivenom":"Противоядие",
            "trail_ration":"Паёк", "dried_catch":"Вяленая рыба"}

# A suggested story itinerary, not an additional gate. The stable region
# array indices still identify routes in saved expeditions and commands.
map_notes = {
    "REG_045_BLACKWOODS": (1, True, "Первая разведка. Собери растопку и сырьё для простых рецептов.", ("dry_branch", "wolf_sinew", "raw_firewood")),
    "REG_045_ROTTEN_MIRE": (2, True, "Поищи болотные материалы. Здесь можно встретить путника, чья судьба отзовётся позже.", ("bog_amber", "iron_strip", "bast")),
    "REG_045_ABANDONED_GRAVEYARD": (2, False, "Поищи след Хранителей для дороги к Капищу и материалы для ремесла.", ("ash_dust", "bone_splinters", "scrap_metal")),
    "REG_045_DEAD_VILLAGE": (3, False, "Обыщи покинутые дворы ради припасов для шитья и ремонта.", ("rags", "rusty_nails", "hazel_rod")),
    "REG_045_STONE_MEZHA": (3, True, "Исследуй старые межевые знаки. Здесь есть ещё один след Хранителей для дороги к Капищу.", ("forged_spike", "bog_amber", "scrap_metal")),
    "REG_045_DROWNED_MILL": (3, False, "Поищи металл и крепкую древесину в затопленных развалинах.", ("iron_strip", "bog_oak", "scrap_metal")),
    "REG_045_SHATTERED_IDOL_SHRINE": (4, True, "Разберись, что случилось с Межевым Идолом и как это связано с разломом.", ("eternal_ember", "bog_amber", "ash_dust")),
    "REG_045_ROOT_RIFT": (5, True, "Проверь, что скрывается под корнями. Здесь встречаются материалы для дальнейшего ремесла.", ("forged_spike", "bog_oak", "eternal_ember")),
    tikhovodie268_region.REGION: (4, False, "На знакомых берегах Тиховодья собирают материал для собственных вещей и их починки.", ("tikh_wax", "tikh_iron", "tikh_alder")),
}


def regional_loot(region_id):
    return {cfg["loot"][code] for event in events.values() if event["region_id"] == region_id
            for choice in event["choices"] for outcome in choice["outcomes"] if outcome["probability"] > 0
            for code in outcome.get("loot_gain", [])}


map_loot = {region["id"]: regional_loot(region["id"]) for region in regions}


def wood_sources(region_id):
    if region_id == tikhovodie268_region.REGION:
        return ()
    return tuple(sorted({"dry_branch"} | {material for (event, _, _), (material, _, _) in wood226.SALVAGE.items()
                         if events[event]["region_id"] == region_id}))


def allowed(obj, flags):
    return (all(k in flags for k in obj.get("required_flags", []))
            and not any(k in flags for k in obj.get("forbidden_flags", []))
            and (not obj.get("available_if_any_flags") or any(k in flags for k in obj["available_if_any_flags"])))


def found_keeper_trace(raw, region):
    return bool(set(region["any"]).intersection(raw.get("road_flags", [])))


def lock(raw, r):
    if r["id"] == tikhovodie268_region.REGION:
        return "" if tikhovodie268_region.available(raw) and not first_evening224.initial_route(raw) else "Этот путь пока неизвестен"
    if progression222.active(raw) and r["id"] in raw[progression222.KEY].get("admitted", ()):
        return ""
    if first_evening224.initial_route(raw) and r["id"]!="REG_045_BLACKWOODS":
        return "Сначала исследуй Чернолесье"
    if raw.get("road_count", 0) < r["need"]:
        return f"Заверши походов · {r['need']}"
    if r["any"] and not found_keeper_trace(raw, r):
        return "Найди след Хранителей на меже или погосте"
    return progression222.lock(raw, r["id"])


def plan(raw):
    from app.domains.hut.service import compute_msk_cycle
    phase=compute_msk_cycle()[0].value.lower()
    at_home=[]
    if raw.get("room","izba")=="izba" and not core.recovery(raw):
        for event in saga.offer(raw,None,phase):
            choices=[]
            for c in saga.choices(raw,event):
                needs=[f"{core.materials[k]['name']} ×{n}" for k,n in price(c).items()]
                choices.append(dict(id="tale:"+event["id"]+":"+c["id"],
                                    label=" · ".join([c["text"],*needs])))
            at_home.append(dict(title=event["title"],text=saga.scene_description(raw,event),choices=choices))
    fate=saga.journal(raw)
    hints = saga.hint_entries(raw, regions)
    if progression222.active(raw):
        hints=[(region,label) for region,label in hints if not region or progression222.known(raw,region)]
    elif first_evening224.initial_route(raw):
        hints=[(region,label) for region,label in hints if region=="REG_045_BLACKWOODS"]
    completed = raw.get("road_count", 0)
    mapped = []
    for n,r in enumerate(regions):
        if r["id"] == tikhovodie268_region.REGION and lock(raw,r):
            continue  # never name the city before an actual good ending
        if progression222.active(raw) and lock(raw,r):
            if progression222.story_known(raw,r["id"]):
                mapped.append(dict(id=r["id"],name=r["name"],tier=r["tier"],lock="Личный сюжетный путь",routeIndex=n,storyOnly=True,loot=[],hints=[],purpose="",step=0,main=True,countNeeded=0,clueRequired=False,clueFound=False,enemy=""))
            continue
        if first_evening224.initial_route(raw) and r["id"]!="REG_045_BLACKWOODS":
            continue
        step, main, purpose, spotlight = map_notes[r["id"]]
        if progression222.active(raw) and r["id"] in progression222.ORDER:
            purpose = progression222.local_purpose(r["id"])
        mapped.append(dict(id=r["id"], routeIndex=n, name=r["name"], tier=r["tier"], lock=lock(raw,r), enemy=r["enemy"],
                           countNeeded=r["need"], clueRequired=bool(r["any"]),
                           clueFound=found_keeper_trace(raw, r),
                           step=step, main=main, purpose=" ".join(filter(None, (purpose, progression222.ordinary_goal(raw, r["id"])))),
                           loot=[{"code": code, "name": core.materials[code]["name"]} for code in dict.fromkeys(
                                 (*spotlight, *(wood_sources(r["id"]) if settings.enable_wood226 else ())))
                                 if code in map_loot[r["id"]] or settings.enable_wood226 and code in wood_sources(r["id"])],
                           hints=[label for region_id, label in hints if region_id == r["id"]]))
    return dict(home=at_home,hints=[label for _,label in hints],last=fate.get("last"),
                finished=[saga.endings[k]["title"] for k in fate.get("complete",{}).values()],
                formats=formats, completed=completed, regions=mapped,
                knownTrails=progression222.known_trails(raw) if progression222.active(raw) else None)


def equipped(items):
    return [i for i in items if i.equipped_slot and i.durability > 0]


def prepared(items, tier):
    gear = equipped(items)
    weapon = any(i.category == ItemCategory.WEAPON and i.template_code != "knotted_cudgel" for i in gear)
    armor = any(i.category == ItemCategory.ARMOR and getattr(i,"template_code",None) not in {"ridge_wind_cloak","story_buffy_swallow"} for i in gear)
    return tier < 3 or (weapon and (tier == 3 or armor))


def resources(items):
    result = Counter()
    for i in items:
        if i.category == ItemCategory.RESOURCE and i.quantity > 0:
            result[i.template_code] += i.quantity
    return result


def ambush_kit122(items):
    bait = next((item for code in AMBUSH_BAIT_122 for item in items
                 if item.template_code == code and item.category == ItemCategory.CONSUMABLE and item.quantity > 0), None)
    armor = next((item for item in items if item.equipped_slot == "BODY" and item.category == ItemCategory.ARMOR and item.template_code != "ridge_wind_cloak"
                  and item.quantity > 0 and item.durability >= AMBUSH_ARMOR_COST_122), None)
    return bait, armor


def ambush_choices122(char, edge):
    if not (edge.get("progress122") and edge.get("foe") and edge.get("encounter")):
        return []
    kit122 = edge.get("ambush122Kit") or {}
    options122 = []
    bait = kit122.get("bait")
    if bait in AMBUSH_BAIT_122 and regions[edge["region"]]["id"] in BAIT_REGIONS_122:
        options122.append(dict(id="ambush_bait", label="Отвлечь едой", staminaCost=0,
                               requirements=[supplies[bait]+" ×1"], mark="bag"))
    if kit122.get("bell"):
        options122.append(dict(id="ambush_bell", label="Бросить бубенец в чащу · 3 силы", staminaCost=field.COST,
                               requirements=["Гусиный караул ×1"], mark="bag"))
    if kit122.get("armor") and not edge.get("sick") and not edge.get("bleed") and char.hp * 3 >= char.max_hp:
        options122.append(dict(id="ambush_armor", label="Оттеснить и пройти", staminaCost=AMBUSH_EFFORT_122,
                               requirements=[f"Броня −{AMBUSH_ARMOR_COST_122}"], mark="back"))
    return options122


async def evade_ambush122(db, char, edge, items, action):
    chosen = next((row for row in ambush_choices122(char, edge) if row["id"] == action), None)
    core.check(chosen is not None, "Так пройти не получится")
    core.check(char.stamina >= chosen["staminaCost"], "Не хватает сил")
    bait, armor = ambush_kit122(pack261.items_available(edge,items))
    if action == "ambush_bell":
        bell=field.find(edge,items,field.BELL)
        core.check(bell is not None, "Бубенца в суме нет")
        await field.consume(db,edge,items,bell)
        char.stamina-=field.COST
        notice="За спиной звякнуло. Кто-то ринулся на звон. Из чащи донеслось оскорблённое «га»."
    elif action == "ambush_bait":
        core.check(bait is not None, "Нет еды для отвлечения")
        bait.quantity -= 1
        core.journey_spend(edge, bait.template_code, 1)
        if not bait.quantity:
            items.remove(bait)
            await db.delete(bait)
        notice = "Еда брошена в камыши; удалось пройти, пока преследователь отвлёкся."
    else:
        core.check(armor is not None, "Нужна крепкая броня")
        armor.durability -= AMBUSH_ARMOR_COST_122
        char.stamina -= AMBUSH_EFFORT_122
        notice = "Удалось оттеснить преследователя и пройти. Броня приняла удар."
    # The pending scene was not resolved, so its decision stays available.
    edge.update(foe=0, notice=notice)


def refresh(items, edge, char=None):
    relic252.bind(char,items)
    pack261.refresh(edge,items)
    usable=curse202.suppress_weapon(char,pack261.items_available(edge,items))
    edge["stock"] = dict(resources(items))
    edge["gear"] = [dict(name=(i.genetics or {}).get("custom_name") or "Снаряжение",
                         now=i.durability, maximum=i.max_durability) for i in usable if i.equipped_slot]
    from app.domains.world import injuries261
    labels={**supplies,**injuries261.EXTRA_SUPPLIES} if injuries261.active((char.narrative or {}) if char else {},edge) else supplies
    edge["supplies"] = [dict(id=str(i.id), code=i.template_code, name=labels[i.template_code]) for i in pack261.items_available(edge,items)
                        if i.template_code in labels and i.category == ItemCategory.CONSUMABLE and i.quantity == 1
                        and (i.template_code in supplies or i.template_code in injuries261.CURES)]
    edge["routes"] = [n for n,r in enumerate(regions) if prepared(usable,r["tier"])]
    from app.domains.world import road_difficulty260, story_difficulty261
    if road_difficulty260.MARK in edge:
        edge["stock261"] = story_difficulty261.stock(usable)
    adventure164.refresh(usable,edge)
    if edge.get("choices123"):
        edge["sideGear123"] = [i.template_code for i in equipped(usable) if i.quantity > 0]
    if edge.get("secrets131"):
        edge["secretGear131"] = [i.template_code for i in equipped(usable) if i.quantity > 0]
    if edge.get("progress122"):
        bait, armor = ambush_kit122(pack261.items_available(edge,items))
        edge["ambush122Kit"] = {"bait": bait.template_code if bait else None, "armor": armor is not None}
        if field.find(edge,items,field.BELL):edge["ambush122Kit"]["bell"]=True
    if field.find(edge,items,field.STEAM):edge["steam277"]=True
    else:edge.pop("steam277",None)


def price(choice):
    result = Counter()
    for key in choice.get("required_items", []):
        if key in saga.quest_items:
            continue
        tool = kit[key]
        result[tool["material"]] += tool["amount"]
    return result


def effort122(event, choice):
    return int(choice["outcomes"][0].get("stamina_cost", 0)) if event["id"] in SCENES_122 or choice.get("_voids266") else None


def options(raw, edge, event):
    if event["id"] in saga.scenes:
        yield from saga.choices(raw,event)
        return
    from app.domains.world import buffy245_rewards
    for aid,label in buffy245_rewards.options(raw,edge,event["id"]):
        yield dict(id=aid,text=label,outcomes=[{}])
    flags = raw.get("road_flags", [])
    for c in event["choices"]:
        if allowed(c,flags):
            yield c
            from app.domains.world import road_difficulty260
            if prepared261:=road_difficulty260.prepared_option(edge,event,c):yield prepared261
    yield from voids266.choices(raw,edge,event["id"])


def pool(raw, edge, n):
    if regions[n]["id"] == tikhovodie268_region.REGION and not tikhovodie268_region.admitted(raw,edge):
        return
    flags = raw.get("road_flags", [])
    for scene in saga.offer(raw,regions[n]["id"],edge["phase"]):
        if scene["id"] not in edge["visited"] and any(price(c)<=Counter(edge["stock"]) for c in saga.choices(raw,scene)):
            yield scene
    for event in events.values():
        spawn = event["spawn_conditions"]
        if event["id"] in SCENES_122 and not edge.get("progress122"):
            continue
        if event["region_id"] != regions[n]["id"] or event["id"] in edge["visited"]:
            continue
        if edge["phase"] not in spawn["time_of_day"] or not allowed(spawn,flags):
            continue
        if raw.get("road_count",0) < spawn.get("min_completed_expeditions",0):
            continue
        if any(price(c) <= Counter(edge["stock"]) for c in options(raw,edge,event)):
            yield event


def route_lock(raw,edge,r):
    if r["id"] == tikhovodie268_region.REGION:
        return "" if tikhovodie268_region.admitted(raw,edge) else "Этот путь пока неизвестен"
    return lock(raw,r)

def destinations(raw, edge):
    if edge.get("stop") or edge["solved"] >= edge["limit"]:
        return []
    here = edge["region"]
    candidates = [n for n in edge["routes"] if not route_lock(raw,edge,regions[n]) and next(pool(raw,edge,n),None)]
    if not edge["visited"] or (here in candidates and len(edge["visited"]) % 3):
        return [here] if here in candidates else []
    return candidates


def start(raw, edge, code, items, char=None):
    from app.domains.combat import traits169
    pairs = {f"road:{r}:{f}": (r,f) for r in range(len(regions)) for f in range(len(formats))}
    core.check(code in pairs, "Маршрут не найден")
    n,f = pairs[code]
    r = regions[n]
    core.check(not lock(raw,r), lock(raw,r))
    core.check(prepared(curse202.suppress_weapon(char,items),r["tier"]), "Нужно оружие лучше дубины, на четвёртом уровне также броня")
    # Pin only after admission: rejected route requests must not mutate the
    # prospective edge. Accepted journeys keep the identical trait snapshot.
    if traits169.FLAG not in edge:
        traits169.pin_journey(edge,items)
    edge.update(region=n, mode=f, limit=formats[f]["steps"], solved=0, camps=0, wounds=0, progress122=True, choices123=True, asides129=True, weather130=True, secrets131=True, mastery132=True, mire146=True,
                bleed=False, curse=0, notice="Выбери тропу. Снаряжение изнашивается в пути.")
    tikhovodie268_region.pin(raw,edge)
    pack261.pin(raw,edge,items,char,force_city=r["id"]==tikhovodie268_region.REGION)
    from app.domains.world import injuries261
    injuries261.pin(raw,edge,char)
    wood226.pin(edge)
    from app.domains.world import road_difficulty260
    road_difficulty260.pin(char, raw, edge)
    balance275.pin(char, raw, edge, items)
    voids266.pin(raw,edge)
    if relic252.enabled():edge["relic252Origin"]=r["id"]
    if adventure164.enabled():
        edge[adventure164.MARK]=True
        edge["adventureAir164"]=weather130.conditions().public()
    refresh(items,edge,char)
    capacity = sum(1 for region in edge["routes"] if not route_lock(raw,edge,regions[region]) for _ in pool(raw,edge,region))
    core.check(capacity >= edge["limit"], "Мало открытых троп. Выбери более короткий путь")
    core.check(n in destinations(raw,edge), "Сейчас здесь тихо. Выбери другую область")
    mire146.begin(raw, edge, r["id"])
    if progression222.enrolled(raw):
        edge["origin222"] = r["id"]
        edge["originSolved225"] = 0
        # Snapshot every region already available under the admission mode of
        # this accepted departure. No legacy save is migrated or restricted.
        for admitted in regions:
            if not lock(raw, admitted):
                progression222.admit(raw, admitted["id"])


def store_scene(edge):
    # A 0.4.6 client can always retreat. Never write a new ID into its event lookup.
    if edge.get("encounter") in saga.scenes:
        edge["scene047"] = edge.pop("encounter")
    elif edge.get("encounter") in SCENES_122:
        # The previous release can return home without looking up an unknown event.
        edge["scene122"] = edge.pop("encounter")


def restore_scene(edge):
    for field, catalogue in (("scene047", saga.scenes), ("scene122", SCENES_122)):
        key=edge.pop(field,None)
        if key and key in catalogue and not edge.get("encounter") and edge["visited"][-1:]==[key]:
            edge["encounter"]=key


def step_cost(edge, char=None):
    base = 2 + pack261.effort(edge) + int(edge["sick"]) + int(bool(edge.get("fever"))) + int(edge["curse"] > 0)
    return -curse202.stamina(char, -base)


def wood_offer226(char,edge):
    # Not during combat, an unresolved outcome or an old route, and not a
    # shortcut for a forced early return. A full normal route may collect once
    # before the player returns home (the bag remains exposed to loss).
    if (not edge.get(wood226.MARK) or edge.get("woodGathered226") or edge.get("stop")
            or edge.get("solved",0)<2 or edge.get("foe") or edge.get("encounter")
            or edge.get("scene047") or edge.get("scene122") or edge.get(relic252.SCENE)
            or any(edge.get(key) for key in (adventure164.SCENE,mire146.SCENE,choices123.SCENE,asides129.SCENE,weather130.SCENE,secrets131.SCENE))):
        return None
    cost=max(0,-curse202.stamina(char,-wood226.GATHER_COST))
    if char.stamina<cost:
        return None
    label=wood226.GATHER_LABELS.get(regions[edge["region"]]["id"])
    return dict(id=wood226.GATHER,name=label,cost=cost) if label else None


def present(char, edge, *, air=None):
    raw = char.narrative
    r = regions[edge["region"]]
    visible = {k:edge[k] for k in ("area","visited","bag","notice","sick","stock","gear","supplies",
                                    "wounds","bleed","curse","limit","solved","phase")}
    visible.update(road=True,regionId=r["id"],title=r["name"],scene=r["scene"],hp=char.hp,energy=char.stamina,
                   step=step_cost(edge, char),camp=formats[edge["mode"]]["camp"] and edge["camps"] < len(edge["visited"])//3,
                   paths=[],complete=edge["solved"] >= edge["limit"])
    if visible["camp"] and edge.get("steam277") and 0<char.hp<char.max_hp and not edge.get("foe") and not edge.get("encounter"):
        visible["steam277"]=min(field.HEAL,char.max_hp-char.hp)
    if packed:=pack261.public(edge):visible["pack261"]=packed
    from app.domains.world import injuries261
    if injuries:=injuries261.public(raw,edge,char):visible["injuries261"]=injuries
    visible["mapVisited163"] = map163.visited_notes(edge["visited"], events, alternate={**saga.scenes,**{k:{"title":d["name"],"region_id":relic252.REGIONS[k]} for k,d in relic252.DATA.items()}})
    if remains := legacy155.public(edge):
        visible["remains155"] = remains
    if life153.enabled() and edge.get("battleOutcome153"):
        visible["battleOutcome153"] = edge["battleOutcome153"]
    if road431.KEY in edge:
        visible["card431"]=road431.public(edge,char)
    if edge.get("foe"):
        visible.update(enemy=edge["foe"], enemyName=(cargo350.name(edge) or regional364.name(edge) or ("Волчья стая" if edge.get("wolf341") else r["enemy"])), strikeCost=-curse202.stamina(char,-2))
        if choices122 := ambush_choices122(char, edge):
            visible["ambushChoices"] = [{k:v for k,v in row.items() if k != "requirements"} for row in choices122]
    elif relic_event := relic252.present(char,edge):
        visible["event"]=relic_event
    elif edge.get("encounter"):
        event = saga.scenes.get(edge["encounter"]) or events[edge["encounter"]]
        if event["id"] in saga.scenes:
            visible["chapter"]=saga.source[event["id"]][0]["title"]
        choices = []
        for c in options(raw,edge,event):
            costs = price(c)
            extra=balance275.detour(edge,event,c)
            label=c["text"]+(f" · ещё {extra} сил за крюк" if extra else "")
            # New bypasses expose their guaranteed extra effort as a minimum,
            # without disclosing any future result or hidden check.
            required = (effort122(event,c) or 0) + (extra if balance275.extra278(edge,event,c) else 0)
            choices.append(dict(id=c["id"],label=label,stamina_cost=required,supplies=costs))
        from app.domains.world import buffy246_rewards
        visible["event"] = dict(id=event["id"],title=event["title"],description=event["description"]+buffy246_rewards.scene_addendum(raw,edge,event["id"])+voids266.addendum(raw,edge,event["id"]),
                                sign=event["environment_threat"],choices=choices)
        if event.get("region_id") == tikhovodie268_region.REGION:
            from app.domains.world import tikhovodie273_scenery
            if current_art := tikhovodie273_scenery.event(event["id"], raw, edge):
                visible["event"]["art165"] = dict(src=current_art, effects=[], roadScene=True)
    elif opened164 := adventure164.current(raw, edge, r["id"]):
        visible["event"],visible["adventure164"] = adventure164.present(char,edge,opened164)
    elif opened_mire := mire146.current(raw, edge, r["id"]):
        visible["event"] = mire146.present(raw, opened_mire)
    elif opened := choices123.current(raw, edge, r["id"]):
        visible["event"] = choices123.present(char, edge, opened)
        visible["chapter"] = opened[0]["label"]
    elif opened_aside := asides129.current(raw, edge, r["id"]):
        visible["event"] = asides129.present(opened_aside,raw,edge)
    elif opened_weather := weather130.current(raw, edge, r["id"]):
        visible["event"] = weather130.present(opened_weather, edge)
    elif opened_secret := secrets131.current(raw, edge, r["id"]):
        visible["event"] = secrets131.present(edge, opened_secret, char)
    else:
        if adventure := adventure164.offer(char,raw,edge,r["id"]):
            visible["adventureOffer164"] = adventure164.public_offer(adventure, raw)
        if marsh := mire146.offer(raw, edge, r["id"]):
            visible["marsh146"] = marsh
        if offered := choices123.offer(raw, edge, r["id"]):
            visible["sideStory"] = {"id": choices123.OPEN, "name": offered["label"]}
        if aside := asides129.offer(raw, edge, r["id"],char):
            visible["aside129"] = {"id": asides129.OPEN, "name": aside["label"]}
        air = air or weather130.conditions()
        if secret := secrets131.offer(char, raw, edge, r["id"], air):
            visible["secret131"] = dict(id=secrets131.opening(secret[0]), name=secret[0]["trace"])
        if weather := weather130.offer(raw, edge, r["id"], air):
            visible["weatherScene130"] = dict(id=weather130.opening(weather), name=weather["label"],
                                              part=air.part, weather=air.weather, slot=air.slot)
        visible["paths"] = [dict(id=f"path:{n}",name=regions[n]["name"],regionId=regions[n]["id"]) for n in destinations(raw,edge)]
        if gather := wood_offer226(char,edge):
            visible["woodGather226"]=gather
    # Earlier saves may already hold a new encounter alongside the previous
    # encounter's result. Keep prose only if it was produced inside this scene.
    if "event" in visible and not edge.get("noticeWithinEvent153"):
        visible["notice"] = ""
    return visible


async def spend(db, items, costs, *, edge=None):
    core.check(costs <= resources(items), "Не хватает припасов")
    for k,left in costs.items():
        for item in items:
            if item.category != ItemCategory.RESOURCE or item.template_code != k or not item.quantity:
                continue
            take = min(left,item.quantity)
            item.quantity -= take
            core.journey_spend(edge,k,take)
            left -= take
            if item.quantity == 0:
                await db.delete(item)
            if not left:
                break


# Routine travel and physical work must not silently damage every slot.
# Explicit authored hazards remain dangerous to the affected clothing and
# the item actually used, rather than to spare/irrelevant equipment.
def wear(items, extra=0, char=None, *, weapon=False, armor=False, movement=False, tools=(), slots=(), edge=None):
    from app.domains.hut import orders252
    for i in equipped(curse202.suppress_weapon(char,items)):
        slot = i.equipped_slot.upper()
        if (weapon and slot == "MAIN_HAND" and i.category == ItemCategory.WEAPON
                or armor and (slot == "BODY" or (slot=="OFF_HAND" and relic252.code_of(i)=="250_shield")) and i.category == ItemCategory.ARMOR
                or movement and slot == "BOOTS"
                or slot in slots
                or i.category == ItemCategory.TOOL and i.template_code in tools):
            i.durability = max(0, i.durability - orders252.weapon_wear(edge,i,curse202.wear(char,1+max(0, extra))))


# Catalog ids, not text heuristics: these choices explicitly use a weapon.
# A purchased rope, chisel, or probe in 045 is represented by resources
# (price/consume_items), NOT by the currently equipped MAIN_HAND weapon.
_WEAPON_CHOICES = frozenset({
    ("EVT_045_DV_01", "c2"), ("EVT_045_SM_08", "c2"),
    ("EVT_045_SM_10", "c3"), ("EVT_045_DM_09", "c2"),
    ("EVT_045_SIS_05", "c2"), ("EVT_045_SIS_09", "c2"),
    ("EVT_045_RR_03", "c2"), ("EVT_045_R1A_CHN01_S4", "c2"),
    ("EVT_045_R1E_CHN09_S4", "c1"),
})
# Explicit gear-wear outcomes without injury may describe clothing or
# environmental damage rather than damage to a resource-based implement.
_EXPOSURE_CHOICES = {
    ("EVT_045_R1A_BW_05", "c2"): ("BODY", "CLOAK"),
    ("EVT_045_SIS_04", "c2"): ("BODY", "BOOTS", "BACK", "BELT"),
    ("EVT_045_SIS_08", "c2"): ("BOOTS", "CLOAK"),
    ("EVT_045_RR_02", "c2"): ("BOOTS",),
    ("EVT_045_RR_08", "c1"): ("BODY", "BOOTS", "BACK"),
    ("EVT_045_RR_08", "c2"): ("BODY", "BOOTS", "BACK", "MAIN_HAND"),
    ("EVT_045_BW_03", "c1"): ("BOOTS",),
    ("EVT_045_DM_07", "c2"): ("BOOTS",),
    ("EVT_045_DM_08", "c2"): ("BOOTS",),
    ("EVT_045_SIS_07", "c2"): ("BOOTS",),
    ("EVT_045_R1E_CHN11_S5", "c2"): ("BOOTS",),
    ("EVT_045_RR_07", "c2"): ("BOOTS",),
    ("EVT_045_RR_10", "c3"): ("BODY",),
}


def wear_outcome(items, event, choice, outcome, char=None, *, edge=None):
    key = (event["id"], choice["id"])
    extra = max(0, outcome.get("gear_wear", 0))
    # Injury without a gear_wear field costs one to protective clothing.
    # An explicit hazard replaces that base cost, never an additional debit.
    slots = _EXPOSURE_CHOICES.get(key, ()) if extra else ()
    wear(items, extra=extra, char=char, weapon=key in _WEAPON_CHOICES,
         armor=bool(outcome.get("injury")), slots=slots, edge=edge)


def field_heal_amount(item,raw,region_id):
    return round(mastery.stats(item)["heal"]*(1+saga.bonus(raw,region_id,"heal")))


async def use(db, char, raw, edge, items, action):
    if action in ("camp","camp_steam"):
        core.check(formats[edge["mode"]]["camp"] and edge["camps"] < len(edge["visited"])//3
                   and not edge.get("foe") and not edge.get("encounter"), "Здесь нельзя разбить лагерь")
        steam=action=="camp_steam"
        if steam:
            bundle=field.find(edge,items,field.STEAM)
            core.check(bundle is not None and 0<char.hp<char.max_hp, "Припарка недоступна или сейчас не нужна")
            from app.domains.crafting.workshop125 import floor172_ingredients
            await spend(db,floor172_ingredients(items),Counter(dry_branch=1),edge=edge)
            await field.consume(db,edge,items,bundle)
            before=char.hp
            char.hp=min(char.max_hp,char.hp+field.HEAL)
        else:
            await spend(db,items,Counter(dry_branch=1),edge=edge)
        edge["camps"] += 1
        char.stamina = min(char.max_stamina,char.stamina+curse202.recover(char,round(25*(1+saga.bonus(raw,regions[edge["region"]]["id"],"camp")))))
        edge["notice"] = "Огонёк занялся на сухой ветке. У костра удалось перевести дух."
        if steam:
            edge["notice"]+=f" Припарка прогрелась. Здоровье +{char.hp-before}. Из пара донеслось довольное кряхтение."
    elif action == "mend":
        piece = next((i for i in items if i.equipped_slot and i.durability < i.max_durability),None)
        core.check(piece is not None, "Починка не нужна")
        await spend(db,items,Counter(iron_strip=1),edge=edge)
        piece.durability = min(piece.max_durability,piece.durability+8)
        edge["notice"] = "Железная полоска пришлась к месту. Подлатанное снаряжение ещё послужит."
    else:
        from app.domains.world import injuries261
        labels={**supplies,**injuries261.EXTRA_SUPPLIES} if injuries261.active(raw,edge) else supplies
        item = next((i for i in pack261.items_available(edge,items) if "use:"+str(i.id)==action and i.category==ItemCategory.CONSUMABLE
                     and i.quantity==1 and i.template_code in labels),None)
        core.check(item is not None,"Припас недоступен")
        code = item.template_code
        treatment=injuries261.can_treat(raw,edge,code,char)
        # Validate before mutation; treatment observes the original injury.
        detail=injuries261.treat(raw,edge,code,char) if treatment else ""
        if code in injuries261.EXTRA_SUPPLIES:
            core.check(treatment,"Этот припас нужен для другого действия")
        elif code == "antivenom":
            core.check(edge["sick"] or treatment,"Отравления нет")
            edge.update(sick=False,poison=0)
            raw.pop("poison",None)
        elif code in ("field_wrap","tonic"):
            core.check(treatment or char.hp<char.max_hp or edge["bleed"] or (code=="tonic" and edge.get("fever")), "Лечение не нужно")
            char.hp = min(char.max_hp,char.hp+field_heal_amount(item,raw,regions[edge["region"]]["id"]))
            edge.update(bleed=False,wounds=max(0,edge["wounds"]-1))
            if code=="tonic":
                edge.pop("fever",None)
                raw.pop("fever",None)
        else:
            core.check(char.stamina<char.max_stamina or treatment,"Силы полны")
            char.stamina = min(char.max_stamina,char.stamina+curse202.recover(char,round(mastery.stats(item)["energy"])))
        items.remove(item)
        core.journey_spend(edge, code, 1)
        await db.delete(item)
        edge["notice"] = {
            "antivenom": "Горькое противоядие обожгло язык, зато отрава отступила.",
            "field_wrap": "Повязка затянута; дыхание выровнялось.",
            "tonic": "Глоток настоя оказался горше воспоминаний. Стало легче.",
            "trail_ration": "Ты наскоро подкрепился пайком и восстановил силы.",
            "dried_catch": "Вяленая рыба не обрадовала зубы, зато вернула силы.",
        }.get(code,labels[code]+" использован.") + (" "+detail if detail else "")
    if action not in ("camp","camp_steam"):
        edge["noticeWithinEvent153"] = True


async def resolve(db,char,raw,edge,items,action):
    from app.domains.combat import traits169
    event = saga.scenes.get(edge["encounter"]) or events[edge["encounter"]]
    from app.domains.world import buffy245_rewards
    if action.startswith(buffy245_rewards.PREFIX) and event["id"] not in saga.scenes:
        await buffy245_rewards.choose(db,char,raw,edge,event["id"],items,action)
        edge["solved"]+=1
        if event["region_id"]==edge.get("origin222"):edge["originSolved225"]=edge.get("originSolved225",0)+1
        edge["encounter"]=None
        return
    choice = next((c for c in options(raw,edge,event) if c["id"] == action),None)
    core.check(choice, "Такого решения нет")
    detour = balance275.detour(edge,event,choice)
    precise_effort = effort122(event,choice)
    core.check(precise_effort is None or char.stamina >= precise_effort, "Не хватает сил")
    if balance275.extra278(edge,event,choice):
        core.check(char.stamina >= (precise_effort or 0) + detour, "Не хватает сил на обход")
    costs=price(choice)
    await spend(db,items,costs,edge=edge)
    from app.domains.world import road_difficulty260
    prepared_code=choice.get("_prepared261")
    if prepared_code:
        article=next((i for i in pack261.items_available(edge,items) if i.template_code==prepared_code and i.category==ItemCategory.CONSUMABLE and i.quantity==1 and not i.equipped_slot),None)
        core.check(article is not None,"Выбранного припаса больше нет")
        items.remove(article)
        core.journey_spend(edge,prepared_code,1)
        await db.delete(article)
        choice=next(c for c in event["choices"] if c["id"]==action.removesuffix(road_difficulty260.PREP_SUFFIX261))
    outcomes = choice["outcomes"]
    outcome, voids_item = voids266.resolve(char,raw,edge,items,event,choice)
    if outcome is None:
        outcome = road_difficulty260.select(char, raw, edge, items, event, choice, paid_kit=bool(costs),prepared_supply=bool(prepared_code))
    if outcome is None:
        outcome = random.choices(outcomes,weights=[o["probability"] for o in outcomes])[0]
    boots = relic252.trigger_snapshot(char,items,"250_boots")
    neck = relic252.trigger_snapshot(char,items,"250_ward")
    before_stamina = char.stamina
    _,armor,ward,thrift = mastery.benefits(equipped(curse202.suppress_weapon(char,items)))
    thrift_no_boots=mastery.benefits([i for i in equipped(curse202.suppress_weapon(char,items)) if i is not boots])[3] if boots is not None else thrift
    committed_prose=road_difficulty260.supply_prose(prepared_code,outcome) if prepared_code else outcome["narrative"]
    notes = [committed_prose]
    prose = [committed_prose]
    if prepared_code:
        from app.domains.world import injuries261
        label=injuries261.EXTRA_SUPPLIES.get(prepared_code,supplies.get(prepared_code,"припас"))
        supply_note="Использован припас: "+(article.genetics or {}).get("custom_name",label)+"."
        notes.append(supply_note);prose.append(supply_note)
    region=event["region_id"]
    if event["id"] in saga.scenes:
        note=saga.apply(raw,event,choice,outcome)
        notes.append(note)
        if outcome.get("ending_id"):
            prose.append(note)
        record(char,note,outcome)
    elif event["id"] in SCENES_122:
        record(char,event["title"],outcome)
    elif "FLAG_045_SAVED_MIRE_TRAVELER" in outcome.get("set_flags",[]):
        raw.setdefault("rescue_turn",raw.get("road_turn",0))
    if outcome.get("loot_gain") and random.random()<saga.bonus(raw,region,"find"):
        notes.append(core.add_material(edge,"bog_amber",1))
    if outcome.get("loot_loss_fraction"):
        notes.append(f"Утеряно · {core.lose(edge['bag'],outcome['loot_loss_fraction'],edge=edge)}")
    for code in outcome.get("loot_gain",[]):
        notes.append(core.add_material(edge,cfg["loot"][code],1))
    if event["id"].startswith(("EVT_045_","EVT_268_TIKH_")) and (extra := balance275.salvage(edge,choice,outcome,cfg["loot"],costs or prepared_code)):
        notes.extend(("С припасом удалось сберечь ещё немного.", core.add_material(edge,extra,1)))
    if salvage := wood226.reward(edge, event, choice, outcome):
        material, qty, detail = salvage
        notes.extend((detail, core.add_material(edge, material, qty)))
        prose.append(detail)
    if letter:=buffy245_rewards.after_wood(raw,edge,[cfg["loot"][code] for code in outcome.get("loot_gain",[])]+([salvage[0]] if salvage else [])):
        notes.append(letter);prose.append(letter)
    if outcome.get("loot_gain"):
        professions = {mastery.rules["recipes"][i.template_code][0] for i in equipped(items)
                       if i.template_code in mastery.rules["recipes"] and i.template_code!="smith_hammer"}
        for job in professions:
            mastery.train(char,job,mastery.rules["trip_xp"])
    if voids_item is not None:
        from app.domains.hut import orders252
        voids_item.durability = max(0, voids_item.durability - orders252.weapon_wear(edge,voids_item,curse202.wear(char,1)))
    wear_outcome(items,event,choice,outcome,char=char,edge=edge)
    exhausted = outcome.get("exhaustion") or any(m.get("status")=="exhaustion" for m in outcome.get("story_modifiers",[]))
    effort = round(max(outcome.get("stamina_cost",0),8 if exhausted else 0)*(1-thrift))
    effort = precise_effort if precise_effort is not None else round(effort*(1+saga.bonus(raw,region,"effort")))
    if precise_effort is None and (exhausted or outcome.get("stamina_cost",0)) and effort>0 and char.stamina>0:
        effort=traits169.travel(edge,items,"160_firm_lapti",min(effort,char.stamina),cap=1)
    if effort:
        effort=-curse202.stamina(char,-effort)
        if event["id"] in {"EVT_045_R1A_RM_09","EVT_045_R1A_RM_04","EVT_045_SM_06"}:
            if discount:=buffy245_rewards.dry_discount(raw,weather130.conditions().weather,effort):
                effort-=discount;notes.append(f"Сухая подстилка смягчила сырость: {discount} сил сохранено.");prose.append(notes[-1])
        from app.domains.world import buffy246_rewards
        if saved:=buffy246_rewards.ferry_discount(raw,edge,event["id"],choice["id"],min(effort,char.stamina),items):
            effort=max(0,min(effort,char.stamina)-saved)
            notes.append(f"Ласточка помогла на переправе: {saved} сил сохранено.");prose.append(notes[-1])
        notes.append(f"Силы −{min(char.stamina,effort)}")
        char.stamina = max(0,char.stamina-effort)
    if detour is not None:
        from app.domains.world import wisdom266
        edge[balance275.MARK]["count"] += 1
        wisdom266.mark(raw,"detour278" if balance275.extra278(edge,event,choice) else "detour275")
        if detour:
            notes.append(f"Крюк · силы −{min(detour,char.stamina)}")
            char.stamina=max(0,char.stamina-detour)
    if outcome.get("injury"):
        loss = max(1,round(cfg["wounds"][outcome["injury"]]*(1-armor)))
        loss=traits169.travel(edge,items,"160_road_coat",loss,minimum=1)
        edge["wounds"] += 1
        loss=curse202.damage(char,loss)
        if any(m.get("type")=="cold_chill_debuff" for m in outcome.get("applied_modifiers",[])) or event["id"]=="EVT_045_SM_10" or (event["id"]=="EVT_045_DM_03" and choice["id"]=="c2"):
            from app.domains.world import buffy246_rewards
            saved,source=buffy246_rewards.cold_guard(raw,loss)
            if saved:
                loss-=saved;notes.append(f"{source}: поглощено {saved} урона от холода.");prose.append(notes[-1])
        char.hp -= loss
        notes.append(f"Рана −{loss}")
    if outcome.get("poison"):
        edge.update(poison=2,sick=True)
    if outcome.get("bleeding"):
        edge["bleed"]=True
    if outcome.get("temporary_curse") and random.random() >= max(0,ward+saga.bonus(raw,region,"ward")):
        if edge.get("curse",0)<3:
            edge["curse"]=max(edge.get("curse",0),traits169.travel(edge,items,"160_bark_ward",3,cap=1))
        else:
            edge["curse"]=3  # same refresh as legacy
    from app.domains.world import injuries261
    if trauma:=injuries261.road_outcome(char,raw,edge,event,choice,outcome):
        notes.append(trauma);prose.append(trauma)
    if observed350:=cargo350.observe(raw,event["id"],choice["id"],char.hp>0):
        prose.append(observed350);notes.append(observed350)
    flags = set(raw.get("road_flags",[]))
    flags.update(outcome.get("set_flags",[]))
    flags.update(m["flag"] for m in outcome.get("story_modifiers",[]) if m["type"]=="set_flag")
    raw["road_flags"] = sorted(flags)
    from app.domains.world import xp203
    if char.hp>0:
        if learned := tikhovodie268_region.learn_from_outcome(char,raw,edge,event,choice,outcome):
            notes.append(learned);prose.append(learned)
        if outcome.get("ending_id") and event["id"] in saga.scenes:
            finale=saga.endings[outcome["ending_id"]]
            if quality:=xp203.saga_quality(finale["id"]):
                await xp203.award(db,char,"adventure",finale["chain_id"],quality=quality)
        if "FLAG_045_SAVED_MIRE_TRAVELER" in outcome.get("set_flags",()):
            await xp203.award(db,char,"rescue","mire_traveler")
    edge["solved"] += 1
    if event["region_id"] == edge.get("origin222"):
        edge["originSolved225"] = edge.get("originSolved225",0) + 1
    if notice:=edge.get(traits169.NOTICE):
        prose.append(notice)
        notes.append(notice)
    edge.update(encounter=None,notice=" · ".join(notes))
    if outcome.get("force_early_return_recommended"):
        edge["stop"] = True
        edge["notice"] += " · Тропа закрылась. Пора домой."
        prose.append("Тропа закрылась. Пора домой.")
    from app.domains.world.decision_receipt163 import PROSE
    edge[PROSE] = " ".join(prose)
    if char.stamina<before_stamina:
        if boots is not None and precise_effort is None and round(max(outcome.get("stamina_cost",0),8 if exhausted else 0)*(1-thrift)) < round(max(outcome.get("stamina_cost",0),8 if exhausted else 0)*(1-thrift_no_boots)):
            relic252.trigger(char,boots,edge)
        relic252.trigger(char,neck,edge)


def settle(char,raw,edge,defeated):
    flags = set(raw.get("road_flags",[]))
    notes = []
    if not defeated and edge["solved"] >= edge["limit"]:
        raw["road_count"] = raw.get("road_count",0)+1
        flags.add("FLAG_045_EXPEDITION_INITIATED")
        progression222.record_full_route(raw, edge)
        # A legacy completion may have no regional identity. Never mint a relic visit for it.
        if "region" in edge:
            relic252.settle(raw,edge,regions[edge["region"]]["id"])
        notes.append("Маршрут пройден")
    if edge["solved"] and not defeated:
        turn = raw["road_turn"] = raw.get("road_turn",0)+1
        due = raw.setdefault("road_due",{})
        for d in cfg["delays"]:
            if d["trigger_flag"] in flags:
                due.setdefault(d["id"],turn+d["delay_expeditions"])
            if due.get(d["id"]) == turn:
                result = d["outcome"]
                flags.update(result["set_flags"])
                notes.append({
                    "DLY_045_SAVED_GUIDE_GIFT": "Путник не забыл оказанной помощи: оставил янтарь и полынь.",
                    "DLY_045_UNHELPED_GUILT": "В памяти снова всплыл оставленный на гати путник. Тревога отняла силы.",
                    "DLY_045_SHRINE_AFTERMATH": "Расколотый Идол откликнулся: найден тлеющий уголь.",
                }.get(d["id"], d["name"]))
                for key in result.get("loot_gain",[]):
                    core.add_material(edge,cfg["loot"][key],1)
                char.stamina=max(0,char.stamina-result.get("stamina_cost",0))
    raw["road_flags"]=sorted(flags)
    return notes


async def advance(db,char,raw,edge,action,*,items=None):
    edge.pop("noticeWithinEvent153", None)
    items = await core.inventory(db,char) if items is None else items
    refresh(items,edge,char)
    if road431.KEY in edge:
        await road431.advance(db,char,raw,edge,items,action,regions[edge["region"]])
        return
    from app.domains.world import tikhovodie268
    if action == "home" and tikhovodie268.active(raw,edge):
        await tikhovodie268.emergency_exit(db,char,raw,edge,items,home=True)
        return
    if action == "home":
        from app.domains.world import wolf341
        cargo_enemy=cargo350.name(edge) or regional364.name(edge)
        cargo350.settle(raw,edge,"home")
        regional364.settle(raw,edge,"home")
        wolf341.settle(raw,edge,"home")
        # No active event is resolved by returning.
        loss = core.lose(edge["bag"],.25,edge=edge) if edge.get("foe") else 0
        if edge.get("foe") and life153.enabled():
            edge["battleOutcome153"] = {"kind": "retreat", "enemyName": cargo_enemy or regions[edge["region"]]["enemy"], "loot": []}
        await core.finish(db,char,raw,edge,lost_on_return=loss)
        return
    region = regions[edge["region"]]["id"]
    if edge.get(relic252.SCENE):
        if not relic252.enabled():
            edge.pop(relic252.SCENE,None)
        elif action=="retreat":
            edge.pop(relic252.SCENE,None)
            edge["notice"]="След остаётся до следующего похода."
            return
        else:
            await relic252.choose(db,char,raw,edge,items,action,region)
            refresh(items,edge,char)
            return
    if action.startswith(relic252.PREFIX):core.check(False,"Этот след уже исчез")
    if edge.get(adventure164.SCENE) and not adventure164.current(raw,edge,region):
        edge.pop(adventure164.SCENE,None)
    if edge.get(adventure164.SCENE):
        from app.domains.world import injuries261
        if (settings.enable_difficulty260 or injuries261.active(raw,edge) or tikhovodie268.active(raw,edge)) and action.startswith("use:") and not tikhovodie268.progress(raw).get("battle268"):
            # Real consumables in the existing locked road inventory, no story
            # transition, no re-roll, no reward. The active stage is unchanged.
            await use(db,char,raw,edge,items,action)
            refresh(items,edge,char)
            return
        if action=="retreat":
            if tikhovodie268.active(raw,edge):await tikhovodie268.emergency_exit(db,char,raw,edge,items)
            else:adventure164.retreat(raw,edge)
        else:
            neck=relic252.trigger_snapshot(char,items,"250_ward")
            before_stamina=char.stamina
            await adventure164.choose(db,char,raw,edge,region,action,items)
            if char.stamina<before_stamina:relic252.trigger(char,neck,edge)
        return
    if action.startswith(adventure164.OPEN):
        adventure164.open_scene(char,raw,edge,region,action)
        refresh(items,edge,char)
        return
    if action.startswith(adventure164.PREFIX):
        core.check(False,"Этот рассказ уже закончился")
    # A previous release can ignore this optional scene and continue its route.
    # After restoring the new build, never block such an already changed route.
    if edge.get(mire146.SCENE) and not mire146.current(raw, edge, region):
        edge.pop(mire146.SCENE)
    if edge.get(mire146.SCENE) or action.startswith(mire146.PREFIX):
        mire146.act(raw, edge, region, action)
        return
    if edge.get(asides129.SCENE) and not asides129.current(raw, edge, region):
        edge.pop(asides129.SCENE)
    if edge.get(weather130.SCENE) and not weather130.current(raw, edge, region):
        edge.pop(weather130.SCENE)
    if edge.get(secrets131.SCENE) and not secrets131.current(raw, edge, region):
        edge.pop(secrets131.SCENE)
    if action==wood226.GATHER:
        offer=wood_offer226(char,edge)
        core.check(offer is not None, "На этом месте больше нельзя собрать хворост")
        char.stamina-=offer["cost"]
        edge["woodGathered226"]=True
        found=core.add_material(edge,"dry_branch",2)
        edge["notice"]="По дороге удалось собрать сухие обломки, пригодные для ремонта. "+found+"."
        from app.domains.world.decision_receipt163 import PROSE
        edge[PROSE]="По дороге удалось собрать сухие обломки, пригодные для ремонта."
        from app.domains.world import buffy245_rewards
        if letter:=buffy245_rewards.after_wood(raw,edge,["dry_branch"]):
            edge[PROSE]+=" "+letter;edge["notice"]+=" "+letter
    elif action.startswith(secrets131.OPEN):
        offered = secrets131.offer(char, raw, edge, region, weather130.conditions())
        core.check(offered is not None and secrets131.opening(offered[0]) == action, "На этом месте больше нет следа")
        secrets131.open_scene(edge, region, *offered)
    elif action.startswith(secrets131.PREFIX):
        stage = secrets131.current(raw, edge, region)
        core.check(stage is not None, "Эта находка уже изучена")
        secrets131.choose(raw, edge, stage, action, char)
        if char.hp>0 and stage["id"] in secrets131.found(raw):
            from app.domains.world import xp203
            await xp203.award(db,char,"rare","secret:"+stage["id"])
        if settings.enable_chronicle158 and "riddle" in stage and stage["id"] in secrets131.found(raw):
            from app.domains.world import chronicle158
            await chronicle158.record(db, "discovery", [char], f"discovery:{char.id}:{stage['id']}")
    elif action == "retreat" and edge.get(secrets131.SCENE):
        edge.pop(secrets131.SCENE)
        edge["notice"] = "Этот след остаётся на потом."
    elif action.startswith(weather130.OPEN):
        core.check(not edge.get(secrets131.SCENE), "Сначала реши, что делать с находкой")
        air = weather130.conditions()
        scene = weather130.offer(raw, edge, region, air)
        core.check(scene is not None and weather130.opening(scene) == action,
                   "Место изменилось. Можно продолжить путь")
        weather130.open_scene(edge, region, scene, air)
    elif action.startswith(weather130.PREFIX):
        scene = weather130.current(raw, edge, region)
        core.check(scene is not None, "Эта встреча завершена")
        result = weather130.choose(raw, edge, scene, action)
        record(char, scene["title"], {"narrative": result})
    elif action == "retreat" and edge.get(weather130.SCENE):
        edge.pop(weather130.SCENE)
        edge["notice"] = "Находка оставлена у тропы."
    elif action == asides129.OPEN:
        core.check(not (edge.get(weather130.SCENE) or edge.get(secrets131.SCENE)), "Сначала закончи встречу")
        aside = asides129.offer(raw, edge, region,char)
        core.check(aside is not None, "Здесь больше нечего расспрашивать")
        asides129.opened(raw,aside)
        edge.update({asides129.SCENE: aside["id"], "asideUsed129": True, "notice": ""})
        from . import village588
        village588.pin_scene(edge,aside["id"])
    elif action.startswith(asides129.PREFIX):
        aside = asides129.current(raw, edge, region)
        core.check(aside is not None, "Этот разговор завершён")
        result = asides129.choose(raw, edge, aside, action,char)
        record(char, aside["title"], {"narrative": result})
    elif action == "retreat" and edge.get(asides129.SCENE):
        edge.pop(asides129.SCENE)
        edge["notice"] = "Спор остаётся на тропе."
    elif action == choices123.OPEN:
        core.check(not (edge.get(asides129.SCENE) or edge.get(weather130.SCENE) or edge.get(secrets131.SCENE)), "Сначала закончи разговор")
        offered = choices123.offer(raw, edge, region)
        core.check(offered is not None, "На этой тропе нет нового следа")
        edge.update(sideScene123=offered["id"], sideUsed123=True, notice="")
    elif action.startswith("side123:"):
        opened = choices123.current(raw, edge, region)
        core.check(opened is not None and not edge.get("foe") and not edge.get("encounter"), "Этот разговор завершён")
        title, result = choices123.choose(char, raw, edge, opened, action, edge.get("sideGear123", []))
        record(char, title, {"narrative": result})
    elif action == "retreat" and edge.get(choices123.SCENE):
        edge.pop(choices123.SCENE)
        edge["notice"] = "Этот след остаётся до следующего похода."
    elif action in ("camp","camp_steam","mend") or action.startswith("use:"):
        core.check(action not in ("camp","camp_steam") or not (edge.get(choices123.SCENE) or edge.get(asides129.SCENE) or edge.get(weather130.SCENE) or edge.get(secrets131.SCENE)), "Сначала реши, что делать с находкой")
        await use(db,char,raw,edge,items,action)
    elif action=="retreat" and (edge.get("encounter") or edge.get("foe")):
        lost = core.lose(edge["bag"],.25,edge=edge) if edge.get("foe") else 0
        edge.update(foe=0,encounter=None,notice=f"Отступление · потеряно сырья {lost}")
        from app.domains.world import wolf341
        cargo350.settle(raw,edge,"retreat")
        regional364.settle(raw,edge,"retreat")
        wolf341.settle(raw,edge,"retreat")
    elif action in {"ambush_bait", "ambush_armor", "ambush_bell"}:
        await evade_ambush122(db,char,edge,items,action)
    elif edge.get("foe"):
        cost = -curse202.stamina(char, -2)
        core.check(action=="strike" and char.stamina>=cost, f"Для удара нужно сил: {cost}")
        usable=curse202.suppress_weapon(char,items)
        axe=relic252.trigger_snapshot(char,usable,"250_axe")
        shield=relic252.trigger_snapshot(char,usable,"250_shield")
        attack,armor,_,_ = mastery.benefits(equipped(usable))
        char.stamina -= cost
        damage = random.randint(4,7)+round(attack*45)
        direct=min(damage,edge["foe"])
        edge["foe"]-=direct
        build_note=""
        if build:=edge.get("build275"):
            from app.domains.world import wisdom266
            weapon=next((i for i in usable if i.equipped_slot=="MAIN_HAND" and str(i.id)==build["weapon"]),None)
            edge["build275"],heal,tick,build_note=balance275.impact(build,
                connected=balance275.direction(weapon)==build["kind"],direct=direct,
                remaining=edge["foe"],missing=char.max_hp-char.hp)
            char.hp+=heal
            edge["foe"]-=tick
            if build_note:wisdom266.mark(raw,build["kind"])
        cargo350.record_strike(char,edge,usable,direct)
        regional364.record_strike(char,edge,usable,direct)
        contributor266=voids266.credited_strike(char,edge,items,damage,regions[edge["region"]])
        if contributor266 is not None and not edge["foe"]:
            from app.domains.crafting import cudgel266
            cudgel266.record_result(char,contributor266,voids266.encounter_context(edge,edge["encounter"]),"victory",opponent=regions[edge["region"]]["enemy"])
        wear(items, char=char, weapon=True, armor=bool(edge["foe"]), edge=edge)
        if edge["foe"]:
            hit = round((regions[edge["region"]]["tier"]*3+2)*(1-armor))
            hit = curse202.damage(char, hit)
            char.hp -= hit
            edge["notice"]=f"Удар {damage} · ранение −{hit}"
            from app.domains.world.decision_receipt163 import PROSE
            edge[PROSE]="Твой удар достиг цели, но противник успел ответить. Пройти дальше пока нельзя."
            if char.hp <= 0 and life153.enabled():
                enemy_name = cargo350.name(edge) or regional364.name(edge) or ("Волчья стая" if edge.get("wolf341") else regions[edge["region"]]["enemy"])
                from app.domains.world import wolf341
                cargo350.settle(raw,edge,"defeat")
                regional364.settle(raw,edge,"defeat")
                wolf341.settle(raw,edge,"defeat")
                edge["defeatContext153"] = {"kind": "normal", "cause": enemy_name,
                                            "event": edge.get("encounter")}
                edge["battleOutcome153"] = {"kind": "defeat", "enemyName": enemy_name, "loot": []}
        else:
            from app.domains.world import xp203
            if not edge.get(cargo350.MARK):await xp203.award(db,char,"enemy","road:"+regions[edge["region"]]["id"])
            edge["notice"]="Путь свободен"
            from app.domains.world.decision_receipt163 import PROSE
            edge[PROSE]="Противник больше не преграждает дорогу. Можно оглядеться и решить, куда идти дальше."
            if life153.enabled():
                edge["battleOutcome153"] = {"kind": "victory", "enemyName": cargo350.name(edge) or regional364.name(edge) or ("Волчья стая" if edge.get("wolf341") else regions[edge["region"]]["enemy"]), "loot": []}
            from app.domains.world import wolf341
            cargo350.settle(raw,edge,"victory")
            regional364.settle(raw,edge,"victory")
            wolf341.settle(raw,edge,"victory")
        if build_note:
            edge[PROSE]+=" "+build_note
            edge["notice"]+=" · "+build_note
        if damage>0:
            relic252.trigger(char,axe,edge)
        if edge["foe"] and hit>0 and shield is not None:
            relic252.trigger(char,shield,edge)
    elif edge.get("encounter"):
        await resolve(db,char,raw,edge,items,action)
    else:
        core.check(not (edge.get(choices123.SCENE) or edge.get(asides129.SCENE) or edge.get(weather130.SCENE) or edge.get(secrets131.SCENE)), "Сначала реши, что делать с находкой")
        n = next((n for n in destinations(raw,edge) if action==f"path:{n}"),None)
        amount = step_cost(edge, char)
        core.check(n is not None and char.stamina>=amount,"Проверь силы и маршрут")
        if regions[n]["id"]==tikhovodie268_region.REGION and pack261.KEY not in edge:
            pack261.pin(raw,edge,items,char,force_city=True)
        char.stamina -= amount
        wear(items, char=char, movement=True)
        delayed164=adventure164.consume_deferred_poison(raw,edge)
        if delayed164:
            from app.domains.world.decision_receipt163 import PROSE
            edge[PROSE]=delayed164
        edge["curse"]=max(0,edge["curse"]-1)
        if edge["bleed"]:
            char.hp-=2
            from app.domains.world.decision_receipt163 import PROSE
            edge[PROSE] = " ".join(filter(None, (edge.get(PROSE), "На ходу старая рана снова открылась.")))
        candidates=list(pool(raw,edge,n))
        story=next((ev for ev in candidates if ev["id"] in saga.scenes),None)
        # After helping at the lantern, inspect the known marker at the next
        # eligible Mire path; the player need not repeat blind expeditions.
        follow = next((ev for ev in candidates if ev["id"] == "EVT_122_MIRE_CACHE"), None)
        trace = progression222.trace_event(raw, regions[n]["id"], candidates)
        if char.hp>0 and not (trace or story or follow) and relic252.connected(char,raw,edge,regions[n]["id"],items):
            edge["visited"].append(edge[relic252.SCENE]["code"])
            edge.update(region=n,encounter=None,notice="")
            refresh(items,edge,char)
            return
        event = trace or story or follow or random.choice(candidates)
        edge["visited"].append(event["id"])
        edge.update(region=n,encounter=event["id"],notice="")
        mire146.begin(raw, edge, regions[n]["id"])
        tier=regions[n]["tier"]
        if random.random() < .06*tier + (.06 if edge["phase"]=="night" else 0) + saga.bonus(raw,regions[n]["id"],"ambush") + (.08 if "hunter_shadow" in curse202.active_codes(char) else 0):
            edge.update(foe=6+4*tier,notice="Засада на тропе")
            road431.admit(db,char,raw,edge,items,regions[n])
            edge.pop("build275",None)
            if balance275.MARK in edge and regions[n]["id"] in {"REG_045_ROTTEN_MIRE","REG_045_DEAD_VILLAGE","REG_045_ROOT_RIFT"}:
                weapon=next((i for i in curse202.suppress_weapon(char,items) if i.equipped_slot=="MAIN_HAND"),None)
                balance275.equip(edge,weapon)
            from app.domains.world.decision_receipt163 import PROSE
            edge[PROSE] = " ".join(filter(None, (edge.get(PROSE), "На тропе послышалось движение. Преследователь преградил дорогу.")))
    if char.hp<=0:
        await core.finish(db,char,raw,edge,True)
    else:
        refresh(items,edge,char)


def record(char,note,outcome):
    import time
    char.biography_log=[*(char.biography_log or []),{"ts":str(int(time.time())),"text":note+" · "+outcome["narrative"]}]


async def shelter(db,char,raw,action):
    from app.domains.hut.service import compute_msk_cycle
    phase=compute_msk_cycle()[0].value.lower()
    selected=next(((event,c) for event in saga.offer(raw,None,phase) for c in saga.choices(raw,event)
                   if action=="tale:"+event["id"]+":"+c["id"]),None)
    core.check(selected,"Этот разговор уже закончился")
    event,choice=selected
    items=await core.inventory(db,char)
    await spend(db,items,price(choice))
    outcome=random.choices(choice["outcomes"],weights=[o["probability"] for o in choice["outcomes"]])[0]
    note=saga.apply(raw,event,choice,outcome)
    char.stamina=max(0,char.stamina-outcome.get("stamina_cost",0))
    for key in outcome.get("loot_gain",[]):
        code=cfg["loot"][key]
        await core.grant_item_to_character(db,char.id,char.hut_id,code,"RESOURCE",1,core.materials[code]["name"])
    raw["fate"]["last"]=note+" · "+outcome["narrative"]
    record(char,note,outcome)
