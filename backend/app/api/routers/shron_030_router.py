
from app.domains.world import grave173, memory175, starosta177, shrine178, leshy179, rune193, origin222, first_evening224
from app.domains.crafting import professions132
from app.domains.narrative import residents124
from app.domains.world import storage_room648, floor172, floor174, floor176, floor194, hearth276, campaign171, hunt087, mire060, mire063, ridge067, survival, weather130, state223, buffy245_hut
from app.domains.world.edge import advance, present
from app.domains.world.chronicle097 import public_chronicle
from app.domains.combat.sandbox_061 import KEY as COMBAT_TEST_KEY
import json
import math
import time
import uuid
from fastapi import APIRouter, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ws.manager import ws_manager
from app.api.hut import UserId, Database, load_character
from app.core.config import settings
from app.domains.narrative.models_030 import Command
from app.domains.narrative.repository_030 import restore, save
from app.domains.narrative.story_engine_030 import StoryEngine030
from app.domains.world.navigation_030 import DEFAULT_IZBA_NAVMESH as hut, DEFAULT_CELLAR_1_NAVMESH as cellar, LIVING_IZBA_NAVMESH as shared_hut, DEFAULT_BUTCHERY_2_NAVMESH as butchery, DEFAULT_SMELTERY_3_NAVMESH as smeltery, DEFAULT_HERBALIST_4_NAVMESH as herbalist, DEFAULT_SANCTUM_5_NAVMESH as sanctum
from app.domains.world import chronicle158, legacy155, life153, adventure164, adventure_art165
from app.domains.world import map_presence154, visual182, decision_memory196 as memory196
from app.domains.hut.service import publish_resident, repair_old_craft_room229
from app.models.game import Character, CharacterGender, Hut, HutRoom, Item, ItemCategory

router = APIRouter(prefix="/v030", tags=["Последний очаг"])
engine = StoryEngine030(json.loads((settings.game_data_dir / "prologue_030.json").read_text()))
night_events=json.loads((settings.game_data_dir/"night.json").read_text())["events"]
lines = json.loads((settings.game_data_dir / "dialogues.json").read_text())["dialogues"]
origins = json.loads((settings.game_data_dir / "origins.json").read_text())["backgrounds"]
presets = json.loads((settings.game_data_dir / "characters_030.json").read_text())["starter_presets"]
# A target is resolved against the current room, never a position supplied by a client.
steps = [
    (1, "player_moved_once", "stove", "Подойти к печи"),
    (2, "stove_inspected", "stove", "Осмотреть холодную печь"),
    (2, "tinder_collected", "chest", "Взять лучину из сундука"),
    (2, "firewood_collected", "south_east", "Подобрать дрова"),
    (2, "stove_lit", "stove", "Разжечь огонь"),
    (3, "cellar_key_found", "hatch_stand", "Примерить ключ к люку"),
    (4, "hatch_unlocked", "hatch_stand", "Отпереть люк"),
    (4, "descended_to_cellar_1", "hatch_stand", "Спуститься в Сырую клеть"),
    (5, "workbench_inspected", "workbench", "Осмотреть верстак"),
    (5, "first_weapon_crafted", "workbench", "Смастерить суковатую дубину"),
    (5, "first_weapon_equipped", "workbench", "Взять дубину в руку"),
    (6, "upstairs", "stairs", "Подняться по лестнице"),
    (6, "door_exited", "door", "Проверить засов"),
    (6, "first_expedition_resolved", "door", "Взять хворост у порога"),
    (7, "door_entered", "door", "Затворить дверь"),
    (7, "loot_deposited_to_chest", "chest", "Сложить хворост в сундук"),
    (8, "first_night_survived", "stove", "Проверить очаг на рассвете"),
]


def dialogue_node224(raw,st,node_id):
    """Visible prose and the exact text recorded after a native choice share
    one source. Old saves keep their original dialogue and trust effects."""
    node=engine.nodes.get(node_id,{})
    row={k:node[k] for k in ("text","narration") if k in node}
    fresh=first_evening224.marked(raw)
    if fresh:
        warm=st.prologue_space.stove_state=="BURNING" and "stove_lit" not in st.server_flags
        if node_id=="prologue_wake":
            row["text"]=("— Слышишь меня? Я Борислав. На рассвете у тропы, кроме тебя, уже никого не было. "
                         "А на запястье у тебя знак Хранителей Межи. За стеной Чёрный Мор. Пока держится огонь, у нас есть время.")
        elif node_id=="node_what_happened":
            row["text"]=("— Ты всё про колокол да про шаги в тумане. Я оглянулся — тропа пуста. "
                         "Чьи это были шаги, не знаю. Идём к печи, у тебя руки ледяные.")
        elif node_id=="node_where_am_i":
            row["text"]="— В межевой избе на краю долины. Чёрный Мор всё ближе. Подойдём к очагу."
        elif node_id=="node_need_to_leave":
            row["text"]="— За порогом туман и хворь, а у тебя ни орудия, ни припасов. Сначала позаботимся об огне."
        elif node_id=="node_stove_briefing":
            work="Подложи немного дров в печь, чтобы огонь не погас." if warm else "Раздуй угли и разожги печь."
            row["text"]=("— По долине стелется ледяной туман, ночью тьма тянется к живому теплу. "
                "Лучина в сундуке, дрова у стены. "+work+" Потом найдём ключ.")
            row["narration"]="Борислав поправляет полено в горящем очаге." if warm else "Борислав смотрит на остывший очаг."
        elif node_id=="node_first_expedition_briefing":
            row["text"]=("— Теперь у тебя есть оружие. Проверь засов и выйди за хворостом на опушку. "
                "Не забывай возвращаться к дыму над избой. За порогом бывает всякое.")
    if fresh and node_id=="node_key_riddle":
        row["text"]=row.get("text","")+" По дороге собери сухой сук и лыко: из них у верстака сделаем оружие."
    if node_id=="node_key_riddle" and "stove_lit" in st.server_flags and life153.enabled():
        prefix=("— Видишь пять огоньков? Пять искр — пять жизней. Поражение не всегда означает смерть: можно вернуться с раной. Когда погибаешь, гаснет одна искра. Сердце — здоровье, золотая молния — силы. Коснись огоньков, чтобы узнать, как их вернуть.\n\n"
            if fresh else "— Видишь пять огоньков? Это твои жизни, не здоровье и не силы. Поражение не всегда означает смерть: можно вернуться с раной. Когда погибаешь, гаснет одна искра. Коснись огоньков, чтобы узнать, как их вернуть. ")
        row["text"]=prefix+row.get("text","")
    return row

def view(char, mire_scope=None, ridge_url=None, *, ridge_enabled=False, butchery172=None, smeltery174=None, herbalist176=None, sanctum194=None):
    from app.domains.world import curse202
    trust_penalty=int("oath_bind" in curse202.active_codes(char))
    raw = char.narrative or {}
    st = restore(char)
    room = "cellar_1" if 4 in st.completed_stages and "upstairs" not in st.server_flags else "izba"
    node = engine.nodes.get(st.current_dialogue_node)
    trip = raw.get("edge") or {}
    air = weather130.conditions()
    result = dict(serverTime=state223.server_time(),selfVitals=state223.vitals(char),edge=buffy245_hut.present(char,trip) if trip.get(buffy245_hut.KEY) else survival.present(char,trip,air=air) if trip.get("area") else present(char), world130=air.public(),
                  recover=survival.recovery(raw),poison=raw.get("poison",0),receipt=raw.get("receipt"),revision=raw.get("revision", 0), stage=st.active_stage, done=st.chapter_completed,
                  title=engine.stages_by_id[st.active_stage]["title"], room=room,
                  position=raw.get("position", [185, 765]), preset=visual182.combat_appearance(char).get("preset"),
                  name=char.name, heroMax217={"hp": char.max_hp, "energy": char.max_stamina},
                  trust=st.elder_trust-trust_penalty, flags=sorted(st.server_flags),
                  journal=st.chronicle, items=st.prologue_space.tutorial_items)
    if first_evening224.offered(char):
        result.update(firstEvening224=True,intro224Seen=first_evening224.marked(raw),
                      intro224={"pages":list(first_evening224.INTRO)},
                      initialRoute224=first_evening224.initial_route(raw),
                      personalStove224=st.prologue_space.stove_state)
        if st.active_stage==2 and st.prologue_space.stove_state=="BURNING" and "stove_lit" not in st.server_flags:
            result["title"]="Тёплый очаг"
    def campaign():
        return campaign171.project(raw,result,st,mire_scope=mire_scope,ridge_url=ridge_url,
                                   ridge_enabled=ridge_enabled,biography=char.biography_log or [])
    result["sparks153"] = life153.public(raw)
    from app.domains.narrative.voices_072 import completed_notes217
    if notes := completed_notes217(raw):
        result["voicesRead217"] = notes
    if butchery172 is not None:
        result["butchery172"] = butchery172
    if smeltery174 is not None:
        result["smeltery174"] = smeltery174
    if sanctum194 is not None:
        result["sanctum194"]=sanctum194
    if herbalist176 is not None:
        result["herbalist176"] = herbalist176
    if room=="izba" and not hut.is_point_walkable(tuple(result["position"])):
        result["position"]=[185,765]
    if st.chapter_completed or (char.onboarding_step >= 5 and (not (raw.keys() - {COMBAT_TEST_KEY,"fate201Presence","fate201Conditions"}) or raw.get("resident"))):
        if not trip:
            result["bedRest"] = survival.bed_rest_state(raw)
            from app.domains.world.expedition import plan
            result["roads"] = plan(raw)
            if raw.get("return_summary"):
                summary=raw["return_summary"]
                receipt=summary.get("decisionResult163")
                result["returnSummary"] = ({**summary,"decisionResult163":adventure_art165.project_receipt(receipt)}
                                           if receipt else summary)
        result.update(lastUnits=raw.get("last_units"),fever=bool(raw.get("fever")),alarm=bool(raw.get("alarm")),tracks=list(survival.tracks(raw)),trust=max(-20,st.elder_trust+raw.get("trust_delta",0)-trust_penalty),done=True,room=raw.get("room","izba"),title="Общий сруб")
        mire = mire060.state(raw, st.server_flags, result["trust"])
        if mire:
            result["mire"] = mire
        mire_story = mire063.entry_flags(raw, st.server_flags, char.biography_log or [], mire_scope)
        if mire_story:
            result["mireStory"] = mire_story
        ridge = (ridge067.entry_flags(raw, ridge_url) if ridge_url is not None
                 else ridge067.entry(raw, ridge_enabled))
        if ridge:
            result["ridgeStory"] = ridge
        if rune := rune193.entry(raw):
            result["runeStory"] = rune
        if leshy := leshy179.entry(raw):
            result["leshyStory"] = leshy
        if shrine := shrine178.entry(raw):
            result["shrineStory"] = shrine
        if starosta := starosta177.entry(raw):
            result["starostaStory"] = starosta
        if memory := memory175.entry(raw):
            result["memoryStory"] = memory
        if grave := grave173.entry(raw):
            result["graveStory"] = grave
        result["position"]=raw.get("position", [185,765])
        if result["room"]=="izba" and not shared_hut.is_point_walkable(tuple(result["position"])):
            result["position"]=[185,765]
        if result["room"]=="cellar_1":
            result["title"]="Сырая клеть · Мастерская"
            if not cellar.is_point_walkable(tuple(result["position"])):
                result["position"]=list(cellar.waypoints["wp_stairs"])
        if result["room"]==storage_room648.ROOM:
            result["title"]="Личная мастерская"
            if not storage_room648.NAV.is_point_walkable(tuple(result["position"])):
                result["position"]=list(storage_room648.ARCH)
        if result["room"]=="butchery_2":
            result["title"]="Мясницкий погреб"
            if not butchery.is_point_walkable(tuple(result["position"])):
                result["position"]=list(butchery.waypoints["wp_stairs"])
        if result["room"]=="smeltery_3":
            result["title"]="Старая плавильня"
            if not smeltery.is_point_walkable(tuple(result["position"])):
                result["position"]=list(smeltery.waypoints["wp_stairs"])
        if result["room"]=="sanctum_5":
            result["title"]="Запечатанное капище"
            if not sanctum.is_point_walkable(tuple(result["position"])):
                result["position"]=list(sanctum.waypoints["wp_stairs"])
        if result["room"]=="herbalist_4":
            result["title"]="Знахарский чулан"
            if not herbalist.is_point_walkable(tuple(result["position"])):
                result["position"]=list(herbalist.waypoints["wp_stairs"])
        if result["edge"]:
            result["title"]=result["edge"].get("title","Заросшая опушка")
        if not raw.get("position") and result["room"]=="izba":
            result["position"]=[185,765]
        result["chronicleBook"] = public_chronicle(raw, result)
        result["chronicleBook"]["memory196Enabled"]=settings.enable_decision_memory196
        residents = residents124.view(raw)
        result["chronicleBook"]["relationships"] = residents124.relationships(residents)
        if residents124.can_talk(char, raw, done=True, room=result["room"], active=result["edge"]):
            for resident in residents:
                if topics := professions132.topics(char, resident["id"]):
                    resident["practice132"] = topics
            result["residents124"] = residents
        result["campaign171"] = campaign()
        if buffy_offer := buffy245_hut.public_offer(char,raw):
            result["buffy245Offer"] = buffy_offer
        from app.domains.world import home341
        if home_offer:=home341.public_offer(char,raw):result["home341Offer"]=home_offer
        return result
    if room=="cellar_1" and not cellar.is_point_walkable(tuple(result["position"])):
        result["position"]=list(cellar.waypoints["wp_stairs"])
    if "onboarding142" in st.server_flags:
        result["guide142"] = True
        if st.current_dialogue_node == "prologue_wake" and "first_approach142" not in st.server_flags:
            result["opening142"] = True
    if node:
        result["dialogueId142"] = st.current_dialogue_node
    if st.active_stage==8:
        result["nightPhase217"] = "dawn" if raw.get("night_index",0)>=2 else "night"
    if st.active_stage==8 and raw.get("night_index",0)<3:
        result["dialogueId142"] = night_events[raw.get("night_index",0)]["id"]
        event=night_events[raw.get("night_index",0)]
        result["dialogue"]=dict(speaker=event["title"],text=event["description"],choices=[{"id":c["id"],"label":c["label"]} for c in event["choices"]])
        result["campaign171"] = campaign()
        return result
    if not char.customization_completed and not char.onboarding_step:
        result.update(presets=presets, origins=origin222.public(origins) if settings.enable_origin222 else origins, intro=" ".join(lines[0]["lines"]))
    elif node:
        result["dialogue"] = {k:v for k,v in node.items() if k in {"speaker","text","narration","portrait"}} | {
            "choices":[{"id": c["id"], "label": c["label"]} for c in node.get("choices", ())]}
        result["dialogue"].update(dialogue_node224(raw,st,st.current_dialogue_node))
        if first_evening224.marked(raw) and st.prologue_space.stove_state=="BURNING" and "stove_lit" not in st.server_flags:
            for choice in result["dialogue"]["choices"]:
                if choice["id"]=="confirm_stove":
                    choice["label"]="Поддержать огонь в печи"
                elif choice["id"]=="go_stove":
                    choice["label"]="Подойду к огню"
    else:
        _, action, target, label = next(row for row in steps if row[0] == st.active_stage and row[1] not in st.server_flags)
        if action=="cellar_key_found" and not raw.get("key"):
            action,target,label="depart","door","Искать ключ на Заросшей опушке"
        if first_evening224.marked(raw):
            if st.prologue_space.stove_state=="BURNING" and "stove_lit" not in st.server_flags:
                if action=="stove_inspected":
                    label="Осмотреть горящую печь"
                elif action=="stove_lit":
                    label="Поддержать огонь"
            if action=="first_expedition_resolved" and not first_evening224.outing_returned(raw):
                action,target,label="depart","door","Собрать хворост на опушке"
            elif action=="first_expedition_resolved":
                label="Вернуться с хворостом"
            elif action=="loot_deposited_to_chest":
                label="Пересчитать принесённые припасы"
        result.update(action=action, target=target, label=label)
    result["campaign171"] = campaign()
    return result


@router.get("/world")
async def world(response: Response):
    # Shared atmosphere, no character lookup and no session or game-state writes.
    response.headers["Cache-Control"] = "no-store"
    return weather130.conditions().public()


async def first_evening_projection(db,char,response):
    if not first_evening224.active_tutorial(char) or not char.customization_completed:
        return response
    stage=response["stage"]
    rows=await first_evening224.owned_rows(db,char)
    # Local tinder/key props remain illustrative only; all actual loot and the
    # weapon are projected from the authoritative personal inventory rows.
    response["items"]={**response["items"],**first_evening224.inventory_view(rows)}
    if stage not in (3,5) or response.get("edge"):
        return response
    craft=await first_evening224.project_craft(db,char,rows=rows)
    if stage==5:
        response["craft224"]=craft
        if response.get("action")=="first_weapon_crafted" and not craft["ready"]:
            response.update(action="gather_materials224",target="stairs",label="Сходить за суком и лыком")
    elif response.get("action")=="cellar_key_found" and not craft["ready"]:
        response.update(action="depart",target="door",label="Собрать сук и лыко на опушке")
    # Current goal must follow the same projection, never the previous label.
    if "campaign171" in response:
        active=campaign171._hearth_goal(char.narrative or {},response)
        response["campaign171"]["goal"]=active
    return response


async def travel_visual182(db, char, response):
    response=await first_evening_projection(db,char,response)
    await storage_room648.view(db,char,response)
    from app.domains.world import wisdom266
    response["wisdom266Enabled"]=wisdom266.enabled()
    if wisdom266.enabled():response["wisdom266Trigger"]=wisdom266.trigger(char,getattr(char,"_relic252_items",()) or char.__dict__.get("items",()))
    # The story state deliberately retains a compact durability receipt only.
    # Project actual equipped rows after the command, not into the save.
    if not response.get("edge") or not response.get("done"):
        from app.domains.world import injuries261
        raw=char.narrative or {}
        if response.get("done") and response.get("room")=="izba" and injuries261.active(raw):
            rows=injuries261.public(raw,char=char)
            if rows:
                inventory=(await db.scalars(select(Item).where(Item.owner_char_id==char.id,Item.category==ItemCategory.CONSUMABLE))).all()
                response["injuries261"]=rows
                response["injuryCare261"]=injuries261.home_options(raw,char,inventory,int(time.time()))
                response["injuryWait261"]=max(0,raw.get(injuries261.CARE,0)-int(time.time()))
            if note:=raw.get("injuryNotice261"):response["injuryNotice261"]=note
        return response
    if memory196.enabled():
        public_edge=response["edge"]
        actual_edge=(char.narrative or {}).get("edge") or {}
        event=public_edge.get("event") or {}
        if actual_edge and event.get("id") and event.get("choices"):
            if adventure:=public_edge.get("adventure164"):
                story_id=adventure.get("storyId") if adventure.get("memory196") else None
            else:
                first=event["choices"][0]["id"]
                identity=memory196.road_identity(actual_edge,{"title":event["title"],"eventId":event["id"]},first)
                story_id=identity["story_id"]
            if story_id and await memory196.known_story(db,char,story_id):
                public_edge["memoryStory196"]=story_id
    # Short-road action prices must follow the actual physical equipment,
    # including breakage/repair and the current relic flag, not cached travel
    # or UI state. Reuse this same query for the ordinary 182 gear projection.
    has_rig=visual182.combat_appearance(char).get("preset") in visual182.RIGS
    short_event=survival.short_price_event((char.narrative or {}).get("edge"),response["edge"])
    if not (has_rig or short_event):
        return response
    items = (await db.scalars(select(Item).where(
        Item.owner_char_id == char.id, Item.equipped_slot.is_not(None)).order_by(Item.id))).all()
    if short_event:
        survival.project_short_prices(char,(char.narrative or {}).get("edge"),response["edge"],items)
    if not has_rig:
        return response
    kit = visual182.world_kit182(char, items)
    if kit is not None:
        response["travelKit182"] = kit
    return response


@router.get("/snapshot")
async def snapshot(response: Response, user_id: uuid.UUID = UserId, db: AsyncSession = Database):
    response.headers["Cache-Control"] = "private, no-store"
    url = db.get_bind().url
    char=await load_character(db,user_id)
    if floor194.ROOM in (floor172.current_room(char),char.room_location):
        if not await floor194.permitted_here(db,char):
            char=await load_character(db,user_id,lock=True,allow_sleep251=True)
            if not await floor194.permitted_here(db,char) and await floor194.evacuate_to(db,char):
                await db.commit()
                await publish_resident(db,char)
    if floor176.current_room(char)==floor176.ROOM or char.room_location==floor176.ROOM:
        if not await floor176.permitted_here(db,char):
            char=await load_character(db,user_id,lock=True,allow_sleep251=True)
            if not await floor176.permitted_here(db,char) and await floor176.evacuate_to(db,char):
                await db.commit()
                await publish_resident(db,char)
    if floor174.current_room(char)==floor174.ROOM or char.room_location==floor174.ROOM:
        if not await floor174.permitted_here(db,char):
            char=await load_character(db,user_id,lock=True,allow_sleep251=True)
            if not await floor174.permitted_here(db,char) and floor174.evacuate(char,await floor174.lower_open(db,char)):
                await db.commit()
                await publish_resident(db,char)
    if floor172.current_room(char)==floor172.ROOM or char.room_location==floor172.ROOM:
        if not floor172.accessible(char,await floor172.load_room(db,char)):
            char=await load_character(db,user_id,lock=True,allow_sleep251=True)
            if not floor172.accessible(char,await floor172.load_room(db,char)) and floor172.evacuate(char):
                await db.commit()
                await publish_resident(db,char)
    # Re-read under the writer lock after any evacuation transaction. Holding
    # the row while projecting the authentic state also serializes snapshots
    # racing ordinary travel/battle/crafting commands.
    char=await load_character(db,user_id,lock=True,allow_fate201=True,allow_sleep251=True)
    repaired_room = await storage_room648.repair_mirror(db,char) or await repair_old_craft_room229(db,char)
    changed = await state223.settle_home(db, char)
    changed = await first_evening224.settle_home(db,char) or changed
    result = await travel_visual182(db, char, view(char,mire063.binding_scope(url),url,butchery172=await floor172.public(db,char),smeltery174=await floor174.public(db,char),herbalist176=await floor176.public(db,char),sanctum194=await floor194.public(db,char)))
    if changed or repaired_room:
        await db.commit()
    if repaired_room:
        await publish_resident(db,char)
    return result


@router.post("/command")
async def command(body: Command, user_id: uuid.UUID = UserId, db: AsyncSession = Database):
    # Same lock order as shared-stock actions and scheduled night combat: hut, character, items.
    house = None
    if body.action=="storage648:enter":
        hut_id=await db.scalar(select(Character.hut_id).where(Character.user_id==user_id))
        if hut_id is not None:
            house=await db.scalar(select(Hut).where(Hut.id==hut_id).with_for_update(key_share=True))
    elif (settings.enable_stove222 and body.action=="stove_lit") or body.action in {"home", "mire:return", legacy155.SEARCH,"floor172:unlock","floor174:unlock","floor174:restore","floor176:unlock","floor176:restore","floor176:credit","floor176:treat"} or body.action.startswith((adventure164.PREFIX,"floor194:open:","buffy245:")):
        hut_id = await db.scalar(select(Character.hut_id).where(Character.user_id == user_id))
        if hut_id is not None:
            house = await db.get(Hut, hut_id, with_for_update=True, populate_existing=True)
    char = await load_character(db, user_id, lock=True,allow_sleep251=body.action in {"bed_collect","bed_open"})
    if house is not None and char.hut_id != house.id:
        raise HTTPException(409, "Состав избы изменился")
    if floor194.ROOM in (floor172.current_room(char),char.room_location):
        if not await floor194.permitted_here(db,char) and await floor194.evacuate_to(db,char):
            await db.commit()
            await publish_resident(db,char)
            url=db.get_bind().url
            return await travel_visual182(db,char,view(char,mire063.binding_scope(url),url,butchery172=await floor172.public(db,char),smeltery174=await floor174.public(db,char),herbalist176=await floor176.public(db,char),sanctum194=await floor194.public(db,char)))
    if floor176.current_room(char)==floor176.ROOM or char.room_location==floor176.ROOM:
        if not await floor176.permitted_here(db,char) and await floor176.evacuate_to(db,char):
            await db.commit()
            await publish_resident(db,char)
    if floor174.current_room(char)==floor174.ROOM or char.room_location==floor174.ROOM:
        if not await floor174.permitted_here(db,char) and floor174.evacuate(char,await floor174.lower_open(db,char)):
            await db.commit()
            await publish_resident(db,char)
            url=db.get_bind().url
            return await travel_visual182(db, char, view(char,mire063.binding_scope(url),url,butchery172=await floor172.public(db,char),smeltery174=await floor174.public(db,char),herbalist176=await floor176.public(db,char),sanctum194=await floor194.public(db,char)))
    if floor172.current_room(char)==floor172.ROOM or char.room_location==floor172.ROOM:
        if not floor172.accessible(char,await floor172.load_room(db,char)) and floor172.evacuate(char):
            await db.commit()
            await publish_resident(db,char)
            url=db.get_bind().url
            return await travel_visual182(db, char, view(char,mire063.binding_scope(url),url,butchery172=await floor172.public(db,char),smeltery174=await floor174.public(db,char),herbalist176=await floor176.public(db,char),sanctum194=await floor194.public(db,char)))
    if rune193.away(char.narrative or {}):
        raise HTTPException(409,"Сначала вернись из Разлома под корнями")
    if leshy179.away(char.narrative or {}):
        raise HTTPException(409,"Сначала вернись с расследования Лешего")
    if shrine178.away(char.narrative or {}):
        raise HTTPException(409,"Сначала вернись из Капища")
    if starosta177.away(char.narrative or {}):
        raise HTTPException(409,"Сначала вернись с расследования старосты")
    if memory175.away(char.narrative or {}):
        raise HTTPException(409,"Сначала вернись с Каменной межи")
    if grave173.away(char.narrative or {}):
        raise HTTPException(409,"Сначала вернись с Заброшенного погоста")
    if hunt087.away(char.narrative or {}):
        raise HTTPException(409,"Сначала заверши охоту")
    if mire063.away(char.narrative or {}):
        raise HTTPException(409,"Сначала вернись из расследования на старой гати")
    if ridge067.away(char.narrative or {}):
        raise HTTPException(409,"Сначала вернись с Сухого Кряжа")
    async def projection(*, equipped=True):
        url = db.get_bind().url
        response = view(char,mire063.binding_scope(url),url,butchery172=await floor172.public(db,char),smeltery174=await floor174.public(db,char),herbalist176=await floor176.public(db,char),sanctum194=await floor194.public(db,char))
        return await travel_visual182(db, char, response) if equipped else await first_evening_projection(db,char,response)
    changed_rest = await storage_room648.repair_mirror(db,char)
    changed_rest = await state223.settle_home(db, char, house=house) or changed_rest
    changed_rest = await first_evening224.settle_home(db,char) or changed_rest
    current = await projection(equipped=False)
    if body.action=="bed_open" and (char.narrative or {}).get("bed_sleep_until"):
        # Read-only reopening of the already occupied bed. No movement,
        # additional sleep, or move revision.
        if changed_rest: await db.commit()
        return {**(await travel_visual182(db,char,current)), "arrived":"bed_open"}
    if body.revision != current["revision"]:
        # No gameplay action is replayed. Any already-earned elapsed recovery
        # is independent of the supplied revision.
        result = await travel_visual182(db, char, current)
        if changed_rest:
            await db.commit()
        return result
    st = restore(char)
    action = body.action
    if action.startswith("storage648:") or current["room"]==storage_room648.ROOM or storage_room648.current(char):
        route=await storage_room648.navigate(db,char,current,action,body.goal,body.revision)
        await db.commit()
        await ws_manager.broadcast_hut(char.hut_id,"WALK",{
            "id":str(char.id),"rev":body.revision+1,"path":route["route"],"ms":route["ms"],
            "from":route["from_room"],"room":route["room"],"end":route["end"],"action":action,
        },exclude_char_id=char.id)
        return {**(await projection()),"route":route["route"],"arrived":action}
    if action in (buffy245_hut.OPEN,"home341:story") or buffy245_hut.current_edge(char.narrative):
        await buffy245_hut.command(db,char,action)
        await publish_resident(db,char)
        return await projection()
    if action == "depart" or action.startswith(("depart:", "tale:")):
        life153.ensure_alive(char.narrative or {})
    pos = current["position"]
    route = []
    key = str(body.revision)
    space = st.prologue_space
    active = current["edge"]
    if current["done"] and (char.narrative or {}).get("arrive_at",0) > time.time():
        raise HTTPException(409,"Сначала закончи путь")
    async def record_floor_choice(domain, title, room_label, stage):
        # The report may reveal more than the decision screen. Never record the
        # future report until the player has actually returned to Borislav.
        is_choice = action.startswith(domain.KEY + ":decision:")
        if not is_choice and action != domain.KEY + ":report":
            return
        option = domain.personal(char.narrative)["decision"]
        label, report = domain.DECISIONS[option]
        if is_choice:
            decision_label, result = label, "Принято решение: " + label[0].lower() + label[1:] + "."
            place, name = domain.ROOM, room_label
        else:
            decision_label = {"floor172":"Доложить Бориславу", "floor174":"Доложить о клейме", "floor176":"Рассказать Бориславу"}[domain.KEY]
            result = report + getattr(domain, "REPORT_TAIL", "")
            place, name = "izba", "Изба"
        await memory196.record(db, char, scope=domain.KEY, location_id=place, location_label=name,
            story_id=domain.KEY, story_label=title, stage_id="decision" if is_choice else "report",
            stage_label=stage if is_choice else "Разговор с Бориславом", decision_id=option if is_choice else "report:"+option,
            decision_label=decision_label, result=result, changes=[], source=f"{domain.KEY}:{body.revision}:{action}")
    floor_action=(action.startswith("floor172:") or action in {"down2","up2"})
    floor3_action=(action.startswith("floor174:") or action in {"down3","up3"})
    floor4_action=(action.startswith("floor176:") or action in {"down4","up4"})
    floor5_action=action.startswith("floor194:") or action in {"down5","up5"}
    if floor_action or floor3_action or floor4_action or floor5_action or current["room"] in {"butchery_2","smeltery_3","herbalist_4","sanctum_5"}:
        # Joint modes reserve the actor before any physical-room changes.
        from app.domains.combat import coop_battle157
        from app.domains.world import coop156
        row=await coop156.actor_live(db,char.id) if coop156.stories() else None
        if await coop_battle157.active(db,char.id) or (row and row["status"]=="active" and row["expires_at"]>coop156.clock()):
            raise HTTPException(409,"Сначала заверши совместное приключение.")
        if not current["done"]:
            raise HTTPException(409,"Сначала заверши пролог.")
        if current["room"]=="butchery_2" and not floor3_action and action not in {*floor172.MOVES,"walk","up2","floor172:read"} and not action.startswith("floor172:decision:"):
            raise HTTPException(409,"Это действие выполняется в избе или Сырой клети.")
        if current["room"]=="smeltery_3" and not floor4_action and action not in {*floor174.MOVES,"walk","up3","floor174:survey","floor174:restore","floor174:clue"} and not action.startswith("floor174:decision:"):
            raise HTTPException(409,"Сначала поднимись из плавильни.")
        if current["room"]=="herbalist_4":
            floor172.require(await floor176.permitted_here(db,char),"Проход закрыт.")
            floor172.require(floor5_action or action in {*floor176.MOVES,"walk","up4","floor176:survey","floor176:restore","floor176:archive","floor176:clue","floor176:treat"} or action.startswith("floor176:decision:"),"Сначала поднимись из чулана.")
        if current["room"]==floor194.ROOM:
            floor172.require(await floor194.permitted_here(db,char) and (action in {*floor194.MOVES,"walk","up5"} or action.startswith(hearth276.PREFIX)),"Сначала поднимись из капища.")
        if floor5_action:
            floor172.require(floor194.enabled() and floor194.entitlement(char.narrative) and floor172.idle(char),"Сначала закончи расследование ключа.")
            if action.startswith(hearth276.PREFIX):
                floor172.require(current["room"]==floor194.ROOM and await floor194.permitted_here(db,char),"Сначала спустись в капище.")
                await hearth276.choose(db,char,action)
                await db.commit()
                return {**(await projection()),"arrived":action}
            if action.startswith("floor194:open:"):
                room=await floor194.load_room(db,char,lock=True)
                if await floor194.unlock(db,char,house,room,action.removeprefix("floor194:open:"),body.floorQuote,body.floorDebitConfirm):
                    from app.domains.world import xp203
                    await xp203.award(db,char,"room","sanctum_5")
                    char.narrative={**(char.narrative or {}),"revision":body.revision+1}
                    await db.commit()
                    await ws_manager.broadcast_hut(char.hut_id,"ACTIVITY",{"id":str(char.id),"action":"floor194:open"},exclude_char_id=char.id)
                return {**(await projection()),"arrived":action}
        if floor4_action:
            floor172.require(floor176.enabled() and floor172.idle(char),"Сначала закончи дела.")
            if action in {"floor176:brief","floor176:mark","floor176:survey","floor176:archive","floor176:clue","floor176:report"} or action.startswith("floor176:decision:"):
                room=await floor176.load_room(db,char)
                if floor176.story_action(char,action,room):
                    char.narrative={**(char.narrative or {}),"revision":body.revision+1}
                    await record_floor_choice(floor176, "Знахарский чулан", "Знахарский чулан", "Судьба записи")
                    if action=="floor176:report":
                        from app.domains.world import xp203
                        await xp203.award(db,char,"chapter","herbalist")
                    await db.commit()
                return {**(await projection()),"arrived":action}
            if action in {"floor176:unlock","floor176:restore","floor176:credit","floor176:treat"}:
                room=await floor176.load_room(db,char,lock=True)
                op={"floor176:unlock":floor176.unlock,"floor176:restore":floor176.restore_cauldron,"floor176:credit":floor176.forge_credit,"floor176:treat":floor176.treat}[action]
                if await op(db,char,house,room,body.floorQuote):
                    if action=="floor176:unlock":
                        from app.domains.world import xp203
                        await xp203.award(db,char,"room","herbalist_4")
                    char.narrative={**(char.narrative or {}),"revision":body.revision+1}
                    await db.commit()
                    await ws_manager.broadcast_hut(char.hut_id,"ACTIVITY",
                        {"id":str(char.id),"action":action},exclude_char_id=char.id)
                return {**(await projection()),"arrived":action}
        if floor3_action and current["room"]=="butchery_2":
            floor172.require(await floor174.lower_open(db,char),"Мясницкий погреб закрыт.")
        if floor3_action and current["room"]=="smeltery_3":
            floor172.require(await floor174.permitted_here(db,char),"Проход закрыт.")
        if action in {"floor174:brief","floor174:mark","floor174:survey","floor174:clue","floor174:report"} or action.startswith("floor174:decision:"):
            room=await floor174.load_room(db,char)
            if floor174.story_action(char,action,room):
                char.narrative={**(char.narrative or {}),"revision":body.revision+1}
                await record_floor_choice(floor174, "Дым старого горна", "Старая плавильня", "Судьба клинка")
                if action=="floor174:report":
                    from app.domains.world import xp203
                    await xp203.award(db,char,"chapter","smeltery")
                await db.commit()
            return {**(await projection()),"arrived":action}
        if action in {"floor174:unlock","floor174:restore"}:
            room=await floor174.load_room(db,char,lock=True)
            op=floor174.unlock if action=="floor174:unlock" else floor174.restore_forge
            if await op(db,char,house,room,body.floorQuote):
                if action=="floor174:unlock":
                    from app.domains.world import xp203
                    await xp203.award(db,char,"room","smeltery_3")
                char.narrative={**(char.narrative or {}),"revision":body.revision+1}
                await db.commit()
                await ws_manager.broadcast_hut(char.hut_id,"ACTIVITY",
                    {"id":str(char.id),"action":action},exclude_char_id=char.id)
            return {**(await projection()),"arrived":action}
        if action in {"floor172:brief","floor172:read","floor172:report"} or action.startswith("floor172:decision:"):
            if current["room"]=="butchery_2":
                floor172.require(floor172.accessible(char,await floor172.load_room(db,char)),"Проход закрыт.")
            if floor172.story_action(char,action):
                char.narrative={**(char.narrative or {}),"revision":body.revision+1}
                await record_floor_choice(floor172, "Под половицами", "Мясницкий погреб", "Книга учёта")
                if action=="floor172:report":
                    from app.domains.world import xp203
                    await xp203.award(db,char,"chapter","butchery")
                await db.commit()
            return {**(await projection()),"arrived":action}
        if action=="floor172:unlock":
            room=await floor172.load_room(db,char,lock=True)
            if await floor172.unlock(db,char,house,room,body.floorQuote):
                from app.domains.world import xp203
                await xp203.award(db,char,"room","butchery_2")
                char.narrative={**(char.narrative or {}),"revision":body.revision+1}
                await db.commit()
                await ws_manager.broadcast_hut(char.hut_id,"ACTIVITY",
                    {"id":str(char.id),"action":"floor172:unlock"},exclude_char_id=char.id)
            return {**(await projection()),"arrived":action}
    if action.startswith(residents124.PREFIX):
        raw = char.narrative or {}
        if not residents124.can_talk(char, raw, done=current["done"], room=current["room"], active=active):
            raise HTTPException(409, "Поговорить можно только в избе")
        try:
            char.narrative = residents124.apply(raw, action)
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        _, who, stage, choice = action.split(":")
        node = residents124.catalogue[who][stage]
        selected = next(c for c in node["choices"] if c["id"] == choice)
        await memory196.record(db, char, scope="residents124", location_id="izba", location_label="Изба",
            story_id=who, story_label=residents124.catalogue[who]["name"], stage_id=stage, stage_label=node["title"],
            decision_id=choice, decision_label=selected["label"], result=selected["response"], changes=[],
            source=f"residents124:{body.revision}:{action}")
        await db.commit()
        return await projection()
    if current["done"] and (action in survival.BED_ACTIONS or action.startswith("injury261:")):
        # Reservations and bed activation share the character row lock. Pending
        # invitations can expire; active companions cannot be left in battle.
        if action != "bed_collect":
            from app.domains.combat import coop_battle157
            from app.domains.world import coop156
            row = await coop156.actor_live(db,char.id) if coop156.stories() else None
            if await coop_battle157.active(db,char.id) or (row and row["status"]=="active" and row["expires_at"]>coop156.clock()):
                raise HTTPException(409,"Сначала заверши совместное приключение.")
        if active or current["room"] != "izba" or math.dist(pos, shared_hut.waypoints["wp_bed"]) > 4:
            raise HTTPException(409, "Подойди к лежанке в избе")
        if action=="bed_sleep":
            # The logical bed position is already validated above; mirror
            # it for old clients and room occupants before the atomic commit.
            char.room_location="izba"
            char.pos_x,char.pos_y=pos[0]/540,pos[1]/960
        await survival.advance(db, char, action, story_flags=st.server_flags)
        await publish_resident(db,char)
        await ws_manager.send_personal(char.hut_id,char.id,"BED_SLEEP251",{"revision":(char.narrative or {}).get("revision",0)})
        return await projection()
    if current["done"] and ((active and active.get("area")) or
                            (not active and (action in ("rest","depart") or action.startswith(("depart:","tale:","mire:"))))):
        map_before = map_presence154.position(char)
        await survival.advance(db, char, "depart:overgrown_edge" if action=="depart" else action,
                               story_flags=st.server_flags, mire_house=house, public_before=active)
        if not active or not (char.narrative or {}).get("edge"):
            await publish_resident(db, char)
        elif map_before != map_presence154.position(char):
            await map_presence154.try_publish(db, char.hut_id)
        return await projection()
    if active or (action in {"depart","gather_materials224"} and current.get("action")==action):
        map_before = map_presence154.position(char)
        await advance(db,char,action,not current["done"])
        if action in {"home","depart","gather_materials224"}:
            await publish_resident(db, char)
        elif map_before != map_presence154.position(char):
            await map_presence154.try_publish(db, char.hut_id)
        return await projection()
    if current["done"]:
        nav = {"izba":shared_hut,"cellar_1":cellar,"butchery_2":butchery,"smeltery_3":smeltery,"herbalist_4":herbalist,"sanctum_5":sanctum}.get(current["room"])
        if nav is None:
            raise HTTPException(409,"Это помещение недоступно.")
        targets = {"izba":{"bed":"bed","bed_open":"bed","stove":"stove","chest":"chest","door":"door","down":"hatch_stand"},
                   "cellar_1":{"up":"stairs","bench":"workbench","floor172:mark":"rune_door","down2":"rune_door"},
                   "butchery_2":{"up2":"stairs","down3":"lower_hatch174","floor174:inspect":"lower_hatch174",**{k:v.removeprefix("wp_") for k,v in floor172.MOVES.items()}},
                   "smeltery_3":{"up3":"stairs","down4":"lower_hatch176","floor176:inspect":"lower_hatch176",**{k:v.removeprefix("wp_") for k,v in floor174.MOVES.items()}},
                   "herbalist_4":{"up4":"stairs","down5":"lower_hatch194","floor194:inspect":"lower_hatch194",**{k:v.removeprefix("wp_") for k,v in floor176.MOVES.items()}},
                   "sanctum_5":{"up5":"stairs",**{k:v.removeprefix("wp_") for k,v in floor194.MOVES.items()}}}
        if floor5_action or current["room"]=="sanctum_5":
            floor172.require(floor194.enabled() and floor172.idle(char),"Сначала закончи дела.")
            if action=="floor194:inspect":
                floor172.require(current["room"]==floor176.ROOM and floor194.entitlement(char.narrative) and await floor176.permitted_here(db,char),"Сначала закончи расследование ключа.")
            else:
                floor172.require(await floor194.permitted_here(db,char),"Проход закрыт.")
        if floor4_action or current["room"]=="herbalist_4":
            floor172.require(floor176.enabled() and floor172.idle(char),"Сначала закончи дела.")
            raw=char.narrative or {}
            if action=="floor176:inspect":
                floor172.require(current["room"]=="smeltery_3" and floor176.eligible(raw) and floor176.personal(raw)["briefed"] and await floor176.lower_open(db,char),"Сначала поговори с Бориславом.")
            else:
                floor172.require(await floor176.permitted_here(db,char),"Проход закрыт.")
        if floor3_action or current["room"]=="smeltery_3":
            floor172.require(floor174.enabled() and floor172.idle(char),"Сначала вернись к очагу и закончи дела.")
            raw=char.narrative or {}
            if action=="floor174:inspect":
                floor172.require(floor174.eligible(raw) and floor174.personal(raw)["briefed"] and current["room"]==floor172.ROOM and await floor174.lower_open(db,char),"Сначала поговори с Бориславом.")
            else:
                floor172.require(await floor174.permitted_here(db,char),"Проход закрыт.")
        if floor_action or current["room"]=="butchery_2":
            floor172.require(floor172.enabled() and floor172.idle(char),"Сначала вернись к очагу и закончи дела.")
            raw=char.narrative or {}
            if action=="floor172:mark":
                floor172.require(floor172.eligible(raw) and floor172.personal(raw)["briefed"] and current["room"]=="cellar_1",
                                 "Сначала поговори с Бориславом.")
            else:
                floor172.require(floor172.accessible(char,await floor172.load_room(db,char)),"Проход закрыт.")
        target = targets[current["room"]].get(action)
        goal = body.goal if action=="walk" else nav.waypoints.get("wp_"+str(target))
        route = goal and nav.find_path(tuple(pos), goal)
        if not route:
            raise HTTPException(409,"Туда не пройти")
        room = current["room"]
        if action == "down":
            unlocked = await db.scalar(select(HutRoom.is_unlocked).where(
                HutRoom.hut_id==char.hut_id,HutRoom.room_code=="cellar_1"))
            if not unlocked:
                raise HTTPException(409,"Люк заперт")
        ms = round(sum(math.dist(a,b) for a,b in zip(route,route[1:])) * 3.5)
        char.narrative = {**(char.narrative or {}), "arrive_at":time.time()+ms/1000}
        async def moved():
            await ws_manager.broadcast_hut(char.hut_id,"WALK",{
                "id":str(char.id), "rev":body.revision+1, "path":route, "ms":ms,
                "from":current["room"], "room":room, "end":goal, "action":action,
            },exclude_char_id=char.id)
        if action in {"bed", "bed_open"}:
            char.narrative={**(char.narrative or {}),"position":goal,"resident":True}
            char.pos_x,char.pos_y=goal[0]/540,goal[1]/960
            await survival.advance(db, char, "rest")
            await moved()
            return {**(await projection()),"route":route,"arrived":action}
        if action=="down":
            room,goal="cellar_1",cellar.waypoints["wp_stairs"]
        elif action=="up":
            room,goal="izba",hut.waypoints["wp_hatch_stand"]
        elif action=="down2":
            room,goal="butchery_2",butchery.waypoints["wp_stairs"]
            floor172.update_personal(char,visited=True)
        elif action=="up2":
            room,goal="cellar_1",cellar.waypoints["wp_rune_door"]
        elif action=="floor172:mark":
            floor172.update_personal(char,marked=True)
        elif action=="floor174:inspect":
            if not floor174.personal(char.narrative)["inspected"]:
                floor174.update_personal(char,inspected=True)
        elif action=="down3":
            room,goal="smeltery_3",smeltery.waypoints["wp_stairs"]
            floor174.update_personal(char,opened=True,visited=True)
        elif action=="up3":
            room,goal="butchery_2",butchery.waypoints["wp_lower_hatch174"]
        elif action=="floor176:inspect":
            if not floor176.personal(char.narrative)["inspected"]:
                floor176.update_personal(char,inspected=True)
        elif action=="down4":
            room,goal="herbalist_4",herbalist.waypoints["wp_stairs"]
            floor176.update_personal(char,opened=True,visited=True)
        elif action=="down5":
            room,goal="sanctum_5",sanctum.waypoints["wp_stairs"]
        elif action=="up5":
            room,goal="herbalist_4",herbalist.waypoints["wp_lower_hatch194"]
        elif action=="up4":
            room,goal="smeltery_3",smeltery.waypoints["wp_lower_hatch176"]
        char.narrative={**(char.narrative or {}),"resident":True,"room":room,"position":goal,"revision":body.revision+1}
        char.pos_x,char.pos_y=goal[0]/540,goal[1]/960
        char.room_location=room
        if action in {"floor194:inspect","floor194:altar"}:
            gate=action=="floor194:inspect"
            if not gate:
                char.narrative={**(char.narrative or {}),"floor194AltarSeen":True}
            await memory196.record(db,char,scope="floor194",location_id=room,
                location_label="Знахарский чулан" if gate else "Запечатанное капище",
                story_id="floor194",story_label="Запечатанное капище",stage_id="gate" if gate else "altar",
                stage_label="Древняя печать" if gate else "Каменный алтарь",decision_id="inspect" if gate else "altar",
                decision_label="Осмотреть печать" if gate else "Осмотреть алтарь",
                result="Под резьбой печати виден знакомый узор из Разлома." if gate else (hearth276.panel(char)["text"] if hearth276.admitted(char.narrative) else floor194.ALTAR_TEXT),
                source=f"{body.revision}:{action}")
        await db.commit()
        await moved()
        return {**(await projection()),"route":route,"arrived":action}
    memory_entry = None
    if "presets" in current and action=="intro224_seen" and current.get("firstEvening224"):
        if not first_evening224.marked(char.narrative):
            now=int(time.time())
            existing_house=await db.get(Hut,char.hut_id)
            if existing_house and ((existing_house.world_flags or {}).get("stove044") or {}).get("until",0)>now:
                st.prologue_space.stove_state="BURNING"
            first_evening224.activate(char,now)
        else:
            if changed_rest:
                await db.commit()
            return await projection()
    elif "presets" in current:
        if current.get("firstEvening224") and not current.get("intro224Seen"):
            raise HTTPException(409,"Сначала прочитай или пропусти вступление")
        preset = next((p for p in presets if p["id"] == action), None)
        if not preset or not body.name.strip().isprintable() or not body.name.strip():
            raise HTTPException(400, "Выберите облик и укажите имя")
        origin=next((o for o in origins if o["id"]==body.origin),None)
        if not origin or body.motive not in ["Вернуть близких","Раскрыть тайну Мора","Защитить общину"]:
            raise HTTPException(400,"Неизвестное прошлое")
        if settings.enable_origin222:
            origin222.grant(char,origin["id"])
        else:
            for skill, bonus in origin["stat_modifiers"].items():
                if skill=="stamina":
                    char.max_stamina+=bonus
                    char.stamina+=bonus
                elif skill in char.skills:
                    char.skills={**char.skills,skill:{**char.skills[skill],"level":char.skills[skill]["level"]+bonus}}
        char.name = body.name.strip()
        char.gender = CharacterGender.MALE if preset["gender"] == "M" else CharacterGender.FEMALE
        char.appearance = {**char.appearance, "origin":body.origin,"motive":body.motive,"preset": action, "customized": True}
        char.customization_completed = True
        st.server_flags.add("onboarding142")
        if first_evening224.marked(char.narrative):
            raw=dict(char.narrative or {})
            state223.reset_anchor(raw,int(time.time()))
            char.narrative=raw
    elif action == "approach_stove142" and current.get("opening142"):
        # A real, server-validated movement, not an automatic dialogue choice.
        # Only record the optional marker so older builds can still finish stage 1.
        goal = hut.waypoints["wp_stove"]
        route = hut.find_path(tuple(pos), goal)
        if not route:
            raise HTTPException(409, "Путь перекрыт")
        pos = list(goal)
        engine.record_server_action(st, key, "first_approach142")
    elif st.active_stage==8 and "dialogue" in current:
        index=char.narrative.get("night_index",0)
        choice=next((c for c in night_events[index]["choices"] if c["id"]==action),None)
        if not choice:
            raise HTTPException(409,"Событие завершено")
        before_stamina = char.stamina
        cost=choice["stamina_cost"]
        effort=min(char.stamina,cost)
        char.stamina=min(char.max_stamina,char.stamina-effort+choice.get("stamina_restore",0))
        bonus=choice.get("defense_contribution",0) if effort==cost else 0
        char.narrative={**char.narrative,"night_index":index+1,"defense":char.narrative.get("defense",0)+bonus}
        char.traits={**char.traits,**{k:char.traits.get(k,0)+v for k,v in choice["trait_delta"].items()}}
        st.chronicle.append({"type":"FIRST_NIGHT","label":choice["chronicle_entry"]})
        char.biography_log=[*char.biography_log,{"ts":"night_1","text":choice["chronicle_entry"]}]
        event = night_events[index]
        memory_entry = dict(scope="first_night", location_id="izba", location_label="Изба",
            story_id="first_night", story_label="Первая ночь", stage_id=event["id"], stage_label=event["title"],
            decision_id=choice["id"], decision_label=choice["label"], result=choice["chronicle_entry"],
            changes=[dict(kind="stamina", name="Силы", before=before_stamina, after=char.stamina, delta=char.stamina-before_stamina)]
                    if before_stamina != char.stamina else [], source=f"first_night:{body.revision}:{choice['id']}")
    elif "dialogue" in current:
        node_id = st.current_dialogue_node
        trust_before = st.elder_trust
        selected = next((c for c in current["dialogue"]["choices"] if c["id"] == action), None)
        if not engine.choose_dialogue_option(st, key, node_id, action).ok:
            raise HTTPException(409, "Ответ недоступен")
        # Only the response that is now visible; do not reveal a later branch.
        response = dialogue_node224(char.narrative or {},st,st.current_dialogue_node).get("text") or "Разговор завершён."
        if selected:
            if first_evening224.marked(char.narrative) and st.chronicle and st.chronicle[-1].get("type")=="DIALOGUE_DECISION":
                st.chronicle[-1]["label"]=selected["label"]
            memory_entry = dict(scope="prologue030", location_id=current["room"],
                location_label="Изба" if current["room"] == "izba" else "Сырая клеть",
                story_id="CHAPTER_1_LAST_HEARTH", story_label="Последний очаг", stage_id=node_id,
                stage_label=current["title"], decision_id=selected["id"], decision_label=selected["label"],
                result=response, changes=[dict(kind="trust", name="Доверие Борислава", before=trust_before,
                after=st.elder_trust, delta=st.elder_trust-trust_before)] if trust_before != st.elder_trust else [],
                source=f"prologue030:{body.revision}:{node_id}")
        if action == "confirm_stove" and st.active_stage == 1 and "first_approach142" in st.server_flags:
            # Same conditions and transition as the former second trip to the stove.
            engine.record_server_action(st, "approach:" + key, "player_moved_once")
            engine.complete_active_stage(st, "stage:" + key, 1)
    else:
        # The concise route skips two purely instructional inspections. The
        # corresponding real action still runs here (with its normal waypoint,
        # reward and stage validation), never in the browser.
        target = current["target"]
        skipped = {
            "skip_stove_inspection142": ("stove_inspected", "tinder_collected", "chest"),
            "skip_bench_inspection142": ("workbench_inspected", "first_weapon_crafted", "workbench"),
        }.get(action)
        if skipped and current.get("guide142") and skipped[0] == current["action"]:
            engine.record_server_action(st, "inspection:" + key, skipped[0])
            _, action, target = skipped
        elif action != current["action"]:
            raise HTTPException(409, "Сначала закончите текущее задание")
        nav = hut if current["room"] == "izba" else cellar
        goal = nav.waypoints["wp_" + target]
        route = nav.find_path(tuple(pos), goal)
        if not route:
            raise HTTPException(409, "Путь перекрыт")
        pos = list(goal)
        engine.record_server_action(st, key, action)
        items = space.tutorial_items
        if action == "tinder_collected":
            items["Лучина"] = 1
        elif action == "firewood_collected":
            items["Дрова"] = 1
        elif action == "stove_lit":
            # 226: the two tutorial finds are consumed by the first real
            # hearth, not a gratuitous refill of an existing communal stove.
            has_tutorial_fuel = bool(items.get("Лучина") and items.get("Дрова"))
            items.clear()
            space.stove_state = "BURNING"
            if not char.onboarding_step:
                char.has_chill = False
            if (settings.enable_stove222 and has_tutorial_fuel and house is not None
                    and first_evening224.marked(char.narrative)):
                flags226=dict(house.world_flags or {})
                if "stove044" not in flags226:
                    existing_resident = await db.scalar(select(Character.id).where(
                        Character.hut_id==house.id,Character.onboarding_step>=5).limit(1))
                    if existing_resident is None:
                        from app.domains.hut.hearth import first_tutorial_fire226
                        if first_tutorial_fire226(flags226,int(time.time())):
                            house.world_flags=flags226
        elif action == "cellar_key_found":
            items["Ключ"] = 1
        elif action == "hatch_unlocked":
            items.pop("Ключ")
            space.hatch_state = "OPEN"
            space.unlocked_floors.add(1)
        elif action == "descended_to_cellar_1":
            pos = list(cellar.waypoints["wp_stairs"])
        elif action == "first_weapon_crafted":
            if first_evening224.marked(char.narrative):
                from app.domains.crafting.service import CraftingService
                crafted=await CraftingService.craft_first_evening(db,char)
                first_evening224.record_craft(char,crafted["item"]["id"])
                char.biography_log=[*char.biography_log,{"ts":"first_evening224","text":"На верстаке изготовлена "+crafted["item"]["name"]+" из принесённого сука и лыка."}]
            else:
                items["Суковатая дубина"] = 1
        elif action == "first_weapon_equipped":
            if first_evening224.marked(char.narrative):
                from app.domains.crafting.service import CraftingService
                item_id=first_evening224.craft_id(char.narrative)
                if not item_id:
                    raise HTTPException(409,"Сначала изготовь дубину")
                await CraftingService.equip_first_evening(db,char,uuid.UUID(item_id))
            space.equipped_weapon = "knotted_cudgel"
            space.workbench_state = "COMPLETED"
        elif action == "upstairs":
            pos = list(hut.waypoints["wp_hatch_stand"])
        elif action == "first_expedition_resolved":
            if not first_evening224.marked(char.narrative):
                items["Хворост"] = 2
            elif not first_evening224.outing_returned(char.narrative):
                raise HTTPException(409,"Сначала принеси хворост с опушки")
        elif action == "loot_deposited_to_chest":
            items.pop("Хворост",None)
        required = engine.stages_by_id[st.active_stage]["required_server_flags"]
        if set(required) <= st.server_flags:
            engine.complete_active_stage(st, "stage:" + key, st.active_stage)
    first_completion = st.chapter_completed and not char.onboarding_step
    if first_completion:
        room = await db.scalar(select(HutRoom).where(HutRoom.hut_id == char.hut_id,
                              HutRoom.room_code == "cellar_1").with_for_update())
        room.is_unlocked = True
        char.room_location="izba"
        char.pos_x,char.pos_y=pos[0]/540,pos[1]/960
        char.onboarding_step = 5
        char.unlocked_recipes = list(dict.fromkeys([*char.unlocked_recipes, "knotted_cudgel"]))
        if not first_evening224.marked(char.narrative):
            db.add(Item(owner_char_id=char.id, hut_id=char.hut_id, category=ItemCategory.WEAPON,
                        template_code="knotted_cudgel", equipped_slot="MAIN_HAND", durability=35,
                        max_durability=35, genetics={"custom_name": "Суковатая дубина"}))
        char.biography_log = [*char.biography_log, {"ts": "chapter_1", "text": "Последний очаг. Первая ночь позади."}]
        await chronicle158.record(db, "arrival", [char], f"arrival:{char.id}")
    save(char, st, body.revision + 1, pos)
    if first_completion:
        raw = dict(char.narrative or {})
        state223.reset_anchor(raw, int(time.time()))
        char.narrative = raw
        from app.domains.world import xp203
        await xp203.award(db,char,"chapter","hearth")
        await xp203.award(db,char,"room","cellar_1")
    if memory_entry:
        await memory196.record(db, char, **memory_entry)
    await db.commit()
    if st.chapter_completed:
        await publish_resident(db, char)
    return {**(await projection()), "route": route}
