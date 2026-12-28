"""One-player authored branches inside the existing road transaction.

No new API, scheduler, wallet or commit. The current edge owns the visible
scene and the character narrative owns durable progress/one-time claims.
"""
from __future__ import annotations
from app.domains.world import curse202, content232, content235236, buffy245_stories, buffy246_stories

import hashlib
import json
import time
from functools import lru_cache

from app.core.config import settings
from app.domains.crafting import mastery
from app.models.game import ItemCategory

STATE = "roadStories164"
SCENE = "adventure164"
PREFIX = "side164:"
OPEN = PREFIX + "open:"
MARK = "stories164"
DEFER = "roadStories164Deferred"
ENDING_RECEIPT = "_adventure164CommittedEnding"
FATAL = {"fatal", "captured_fatal", "cursed_fatal"}
# Audited outcomes where the danger was left behind rather than permanently
# resolved, a named NPC killed, or a spirit put to rest. A return is a fresh
# encounter with remembered choices, never an undo of consequences.
RETRYABLE227 = {
    "END_164_01_COSTLY_ESCAPE",
    "END_164_02_COSTLY_RETREAT",
    "END_164_04_PLUNDERED_ROAD",
    "END_164_08_PARTIAL_LOOT",
    "END_164_08_BITTERSWEET_PEACE",
    "END_164_09_L",
    "END_164_11_S",
    "END_164_13_S",
    "END_164_02_L227_R", "END_164_04_L227_R", "END_164_09_L227_R",
    "END_164_12_L227_R", "END_164_13_L227_R",
}
RETRY_WAIT227 = 4
RETRY_LIMIT227 = 2
RETURN_TEXT227 = {
    "END_164_01_COSTLY_ESCAPE":"В прошлый раз удалось вырваться с этого порога. Раны и потери той дороги не исчезли.",
    "END_164_02_COSTLY_RETREAT":"Сруб знаком. В прошлый раз колодец остался позади; холодная вода так и не поведала всего.",
    "END_164_04_PLUNDERED_ROAD":"Память о пустой повозке не отпускает. При предыдущем торге пропала часть припасов.",
    "END_164_08_PARTIAL_LOOT":"Тогда удалось унести часть добычи, но главный тайник оставался нетронутым.",
    "END_164_08_BITTERSWEET_PEACE":"В прошлый раз перекрёсток остался в покое. Сегодня знакомые виселицы видны снова.",
    "END_164_09_L":"В прошлый раз мельница взяла плату из припасов; удалось выбраться на отмель.",
    "END_164_11_S":"Тогда лесоруб продолжал работу после твоего ухода. Знакомые удары снова доносятся из леса.",
    "END_164_13_S":"В прошлый раз покупка не состоялась. Знакомый торг вспомнился на этой дороге.",
}


def retryable227(saved):
    return (saved.get("lastEnding") in RETRYABLE227
            and set(saved.get("endings", ())) <= RETRYABLE227
            and int(saved.get("retries227",0)) < RETRY_LIMIT227)


PROFESSIONS = {
    "PROFESSION_CRAFTSMAN": ("smith", "carpenter", "tanner"),
    "PROFESSION_HERBALIST": ("herbalist",),
    "PROFESSION_TRACKER": ("hunter",),
}
REQ_NAMES = {
    "EQUIP_ARMOR": "Нужна целая броня", "EQUIP_GLOVES": "Нужна защитная одежда",
    "EQUIP_LIGHT_SOURCE": "Нужен горящий факел", "EQUIP_MEDICINE": "Нужно лекарство в рюкзаке",
    "EQUIP_ANTIVENOM": "Нужно противоядие в рюкзаке",
    "EQUIP_TOOL": "Нужен исправный инструмент", "EQUIP_WARD": "Нужен надетый оберег",
    "EQUIP_WEAPON": "Нужно исправное оружие", "PROFESSION_CRAFTSMAN": "Нужно мастерство ремесленника",
    "PROFESSION_HERBALIST": "Нужно мастерство знахаря", "PROFESSION_TRACKER": "Нужно мастерство охотника",
}
MEDICINE = ("tonic", "antivenom")
CUES = {
    "ADV_164_01_EXTRA_SEAT":"Подойти к освещённому дому",
    "ADV_164_02_NAMING_WELL":"Прислушаться к голосу из колодца",
    "ADV_164_03_LIVING_FUNERAL":"Узнать, кто идёт с погребальными носилками",
    "ADV_164_04_EYES_MERCHANT":"Остановиться у странного торговца",
    "ADV_164_05_LAST_FIRE":"Подойти к далёкому костру",
    "ADV_164_06_HONEY_APIARY":"Заглянуть на заброшенную пасеку",
    "ADV_164_07_DEAD_DOUBLE":"Рассмотреть знакомый силуэт",
    "ADV_164_08_GALLOWS_HOARD":"Осмотреть старые виселицы",
    "ADV_164_09_FLOUR":"Проверить, кто мелет под водой",
    "ADV_164_10_REEDS":"Ответить на стук из трясины",
    "ADV_164_11_AXE":"Найти топор, который рубит сам",
    "ADV_164_12_ECHO":"Присмотреться к верёвке над пропастью",
    "ADV_164_13_THAW":"Подставить ладонь под тёплый снег",
}
LIGHT = {"hearth_torch", "pitch_torch", "lichen_torch"}

@lru_cache(maxsize=16)
def _catalogue(expanded, author232=False, author235236=False, marineris=False, buffy=False, buffy246=False):
    data = json.loads((settings.game_data_dir / "road_stories_164.json").read_text(encoding="utf-8"))
    if data["schema"] != 1:
        raise ValueError("Unsupported adventure schema")
    stories = {story["id"]: story for story in data["stories"]}
    if expanded:
        extra = json.loads((settings.game_data_dir / "road_stories_227.json").read_text(encoding="utf-8"))
        if extra["schema"] != 1:
            raise ValueError("Unsupported long adventure schema")
        for ext in extra["extensions"]:
            story = stories[ext["story"]]
            entry = next(s for s in story["scenes"] if s["id"] == ext["entry"]["scene"])
            entry["choices"].append(ext["entry"]["choice"])
            story["scenes"].extend(ext["scenes"])
            story["endings"].extend(ext["endings"])
    if author232: stories=content232.extend(stories,author235236=author235236,marineris=marineris)
    if buffy: stories=buffy245_stories.extend(stories)
    if buffy246: stories=buffy246_stories.extend(stories)
    return stories


def catalogue(raw=None):
    """Legacy graph retained exactly when no 227 content is configured or saved.

    If admission is closed, previously committed long branches remain readable
    and finishable; a new long entry still checks the server flag.
    """
    ledger = (raw or {}).get(STATE) or {}
    saved = any(
        isinstance(row, dict) and (str(row.get("stage", "")).startswith("L227_")
            or any("_L227_" in str(e) for e in row.get("endings", ())))
        for row in ledger.values())
    author = any(isinstance(row,dict) and (story_id.startswith(content232.PREFIX) or row.get("content232"))
                 for story_id,row in ledger.items())
    from app.domains.world import marineris234w
    mar_saved=any(isinstance(row,dict) and marineris234w.is_story(story_id) for story_id,row in ledger.items())
    return _catalogue(bool(settings.enable_world_stories227 or saved), bool(settings.enable_road_content232 or author), bool(settings.enable_content235236 or any(k in content235236.IDS for k in ledger)), bool(settings.enable_marineris234w or mar_saved), bool(settings.enable_buffy245 or any(buffy245_stories.is_story(k) for k in ledger)), bool(settings.enable_buffy_marineris246 or any(buffy246_stories.is_story(k) for k in ledger)))


def enabled():
    from app.domains.world import life153
    return settings.enable_adventure164 and life153.enabled()


def progress(raw, story_id):
    return (raw.get(STATE) or {}).get(story_id, {})


def encounter_roll(char, raw, region):
    # A refresh or repeated command cannot reroll the offer. No external
    # time dependence or client-provided RNG; a new real trip changes the key.
    seed = f"{char.id}:{raw.get('journeys',0)}:{raw.get('road_turn',0)}:{region}"
    return int.from_bytes(hashlib.sha256(seed.encode()).digest()[:4], "big") % 100


def current(raw, edge, region):
    marker = edge.get(SCENE)
    if not isinstance(marker, dict) or edge.get("event") or edge.get("foe") or edge.get("encounter") or edge.get("scene047") or edge.get("scene122"):
        return None
    story = catalogue(raw).get(marker.get("id"))
    if not story or story["region"] != region:
        return None
    saved = progress(raw, story["id"])
    if saved.get("stage") != marker.get("stage") or (story.get("buffy245") and saved.get(buffy245_stories.WAIT)):
        return None
    if story.get("marineris234w"):
        from app.domains.world import marineris234w
        if interrupted:=marineris234w.interruption(raw,story,saved):
            return interrupted
    if story.get("buffy245") and (interrupted:=buffy245_stories.interruption(raw,story,saved)):
        return (story,saved,interrupted)
    scene = next((s for s in story["scenes"] if s["id"] == saved.get("stage")), None)
    if not scene and story["id"].startswith(content232.PREFIX) and isinstance(saved.get("pendingEnding232"),str):
        ending_id=saved["pendingEnding232"]
        if saved.get("stage")=="resume232_"+ending_id and any(e["id"]==ending_id for e in story["endings"]):
            # The last authored decision was paid before a defeat interrupted
            # the scene; resume directly without replaying its costs or prize.
            scene=dict(id=saved["stage"], title="Знакомое место",
                text="Здесь оборвалась прежняя встреча. Теперь можно вернуться к тому, что было оставлено незавершённым.",
                choices=[dict(id="resume_end232",label="Вернуться к прерванной встрече",
                              result_text="Встреча продолжается.",requirements=[],set_flags=[],effects=[],
                              next_scene=None,ending_id=ending_id)])
    if scene and story["id"] in content235236.IDS:scene=content235236.dead_felix_scene(story,scene,raw)
    return (story, saved, scene) if scene else None


def offer(char, raw, edge, region):
    from app.domains.world import progression222
    if region==content232.EDGE:
        return content232.offer(char,raw,edge,region)
    if (not enabled() or not edge.get(MARK) or edge.get("sideUsed164")
            or (not raw.get("road_count") and not progression222.active(raw))
            or edge.get("foe") or edge.get("encounter") or edge.get("scene047") or edge.get("scene122")
            or edge.get(SCENE) or edge.get("stop")
            or any(edge.get(key) for key in ("sideScene123", "roadAsideScene129", "roadWeatherScene130",
                                             "roadSecretScene131", "mireScene146"))
            or (edge.get("_remains155") or {}).get("status") in {"offered", "full"}):
        return None
    candidates = [s for s in catalogue(raw).values() if s["region"] == region and not s["id"].startswith(content232.PREFIX)]
    pending = [s for s in candidates if progress(raw, s["id"]).get("stage")]
    if pending:
        return pending[0]
    if not edge.get("solved"):
        return None
    if required := progression222.guaranteed_story(raw, region, candidates):
        return required
    new_offer=content232.offer(char,raw,edge,region)
    if new_offer and (progress(raw,new_offer["id"]).get("stage") or new_offer.get("requires232")):
        return new_offer
    turn = raw.get("journeys", 0)
    initial = [s for s in candidates if not progress(raw,s["id"]).get("firstSeenAt")]
    repeat = [s for s in candidates if retryable227(progress(raw,s["id"]))
              and turn - progress(raw,s["id"]).get("lastTurn", turn) >= RETRY_WAIT227]
    roll = encounter_roll(char, raw, region)
    # Atmospheric conditions affect the chance gently but are never a
    # requirement. Departure captures them once; reopening cannot reroll.
    air=edge.get("adventureAir164") or {}
    bonus=5 if air.get("part") in {"dusk","night"} or air.get("weather") in {"fog","rain"} else 0
    due=[s for s in repeat if turn-progress(raw,s["id"]).get("lastTurn",turn)>=6]
    if due:
        return due[roll % len(due)]
    if new_offer and (not initial or (turn % 3 != 0)):
        return new_offer
    if initial and roll < 22+bonus:
        return initial[roll % len(initial)]
    if repeat and roll < 16+bonus:
        return repeat[roll % len(repeat)]
    return new_offer


def refresh(items, edge):
    if not edge.get(MARK) and not edge.get(SCENE):
        return
    worn = [i for i in items if i.quantity > 0 and i.equipped_slot and i.durability > 0]
    codes = {i.template_code for i in worn}
    tags = set()
    if any(i.equipped_slot == "BODY" and i.category == ItemCategory.ARMOR for i in worn):
        tags.update(("EQUIP_ARMOR", "EQUIP_GLOVES"))
    if codes & LIGHT:
        tags.add("EQUIP_LIGHT_SOURCE")
    medicines={i.template_code for i in items if i.category==ItemCategory.CONSUMABLE and i.quantity>0}
    if medicines.intersection(MEDICINE):
        tags.add("EQUIP_MEDICINE")
    if "antivenom" in medicines:
        tags.add("EQUIP_ANTIVENOM")
    if any(i.category == ItemCategory.TOOL and i.template_code not in LIGHT for i in worn):
        tags.add("EQUIP_TOOL")
    if codes & {"bark_sign", "amber_ward_talisman"}:
        tags.add("EQUIP_WARD")
    if any(i.equipped_slot == "MAIN_HAND" and i.category == ItemCategory.WEAPON for i in worn):
        tags.add("EQUIP_WEAPON")
    if edge.get(content232.MARK):
        if any(i.equipped_slot=="BOOTS" and i.template_code in {"bast_lapti","marsh_boots"} for i in worn):
            tags.add("CONTENT232_BOOTS")
        if any(i.equipped_slot=="MAIN_HAND" and i.template_code=="iron_cleaver" for i in worn):
            tags.add("CONTENT232_KNIFE")
    edge["adventureGear164"] = sorted(tags)
    edge["stock235236"] = sum(i.quantity for i in items if i.template_code=="scrap_metal" and i.category==ItemCategory.RESOURCE)
    buffy245_stories.refresh(items,edge)


def requirement(char, edge, saved, choice):
    flags = set(saved.get("flags", ()))
    gear = set(edge.get("adventureGear164", ()))
    for req in choice["requirements"]:
        if req=="BUFFY245":
            if not buffy245_stories.requirement(char,edge,saved,choice):return "Условие пока не выполнено"
        elif req=="CONTENT235236":
            if not content235236.allowed(char,edge,saved,choice):return "Условие пока не выполнено"
        elif req=="CONTENT232_NEW":
            if saved.get("content232") is not True:
                return "Условие пока не выполнено"
        elif req.startswith("CONTENT232:"):
            if not content232.requirement(char,edge,saved,req.split(":",1)[1]):
                return "Условие пока не выполнено"
        elif req == "STORY_227_ENTRY":
            if not settings.enable_world_stories227:
                return "Путь пока закрыт"
        elif req.startswith("HISTORY227_"):
            past = {
                "HISTORY227_WELL_WITNESS": ("ADV_164_02_NAMING_WELL", "END_164_02_L227_J"),
                "HISTORY227_MERCHANT_WITNESS": ("ADV_164_04_EYES_MERCHANT", "END_164_04_L227_J"),
            }.get(req)
            if not past or past[1] not in progress(getattr(char, "narrative", None) or {}, past[0]).get("endings", ()):
                return "Условие пока не выполнено"
        elif req.startswith("STAT227_"):
            from app.domains.world import attributes203
            if attributes203.excess(char, req.removeprefix("STAT227_")) < 3:
                return "Условие пока не выполнено"
        elif req.startswith("FLAG_"):
            if req not in flags:
                return "Не хватает сведений из предыдущих событий"
        elif req in PROFESSIONS:
            origin = (getattr(char,"appearance",None) or {}).get("origin")
            if not any(origin == job or mastery.level(mastery.experience(char, job)) >= 2 for job in PROFESSIONS[req]):
                return REQ_NAMES[req]
        elif req in REQ_NAMES:
            if req not in gear or (req=="EQUIP_WEAPON" and curse202.no_weapon(char)):
                return REQ_NAMES[req]
        else:
            return "Условие пока не выполнено"
    return ""


def action_id(story, scene, choice):
    return f"{PREFIX}{story['id']}:{scene['id']}:{choice['id']}"


def public_offer(story, raw=None):
    name = story.get("cue232") or CUES.get(story["id"], "Осмотреть необычный след")
    if raw is not None:
        if story["id"]==buffy245_stories.TRADE and (cue:=buffy245_stories.trade_cue(raw)):
            name=cue["label"]
        saved = progress(raw,story["id"])
        if saved.get("stage"):
            name = "Продолжить: " + story["title"]
        elif retryable227(saved):
            name = "Вернуться к истории: " + story["title"]
    return {"id": OPEN + story["id"], "name": name}


def present(char, edge, opened):
    story, saved, scene = opened
    choices=[]
    for c in scene["choices"]:
        # Hidden answers are absent until their server-side requirement
        # is met. Direct/stale commands are still denied in choose().
        if requirement(char,edge,saved,c):
            continue
        choices.append(dict(id=action_id(story,scene,c),label=c["label"],stamina_cost=0))
    from app.domains.world import adventure_art165, content232
    if story["id"] in content235236.IDS:
        description,art=content235236.scene_view(scene,saved,char)
        scene={**scene,"text":description,"art232":art}
    scene_art=scene.get("artFallback233") or scene.get("art232",story["art"])
    meta=dict(title=story["title"],storyId=story["id"],memory196=bool(edge.get(SCENE,{}).get("memory196")),stage=scene["id"],stageNumber=len(saved.get("decisions",()))+1,art=scene_art)
    if scene.get("art232") and story["id"].startswith(content232.PREFIX):
        # One authored-road layout for every current node, including regional
        # backdrops. The map is explicit, not a guess from the previous choice.
        # The rising stream belongs to the opening only, not later paragraphs.
        effects = ["rise234"] if scene["id"] == story["start_scene"] and story["id"] in {
            content232.key("ROOF"), content232.key("MILK")
        } else []
        meta["art165"]={"src":scene["art232"],"effects":effects,"roadScene":True}
    elif scene.get("artFallback233"):
        meta["art165"]={"src":scene["art232"],"effects":[]}
    elif illustration:=adventure_art165.scene(story["id"],scene["id"],saved.get("flags",()),saved.get("decisions",())):
        meta["art165"]=illustration
    description=scene["text"]
    if story.get("marineris234w") and not scene.get("marineris_interrupted"):
        from app.domains.world import marineris234w
        description=marineris234w.describe(char,scene["id"],description)
        scene_art=marineris234w.art(char,scene["id"],scene_art)
        meta["art"]=scene_art
        if "art165" in meta:meta["art165"]["src"]=scene_art
    if story.get("buffy245") and not scene.get("buffy245_interrupted"):
        description=buffy245_stories.description(story,saved,scene)
    elif story.get("buffy246"):
        description=buffy246_stories.description(story,saved,scene)
    if (story.get("buffy245") or story.get("buffy246")) and not scene.get("buffy245_interrupted"):
        from app.domains.world import buffy246_art
        if portrait:=buffy246_art.portrait(story["id"],scene["id"],saved):meta["portrait245"]=portrait
        if motif:=buffy246_art.motif(story["id"],scene["id"],saved):meta["motif245"]=motif
        if still:=buffy246_art.scene247(story["id"],scene["id"],getattr(char,"narrative",None)):
            meta["art165"]={"src":still,"effects":[],"roadScene":True}
    # Approved 239 picture for this exact current stage. Keep the established
    # scene art as a fallback and preserve all prose, choices and state.
    from app.domains.world import adventure_art239
    if accepted_still := adventure_art239.scene(story["id"], scene["id"], saved.get("flags", ())):
        meta["art165"] = {"src": accepted_still, "effects": [], "roadScene": True}
    from app.domains.world import adventure_art243
    if accepted_still := adventure_art243.scene(story["id"], scene["id"], saved.get("decisions", ())):
        meta["art165"] = {"src": accepted_still, "effects": [], "roadScene": True}
    if saved.get("retries227") and scene["id"]==story["start_scene"]:
        recall=RETURN_TEXT227.get(saved.get("lastEnding"),"Дело осталось незавершённым. Предыдущие решения и их последствия не забылись.")
        description="Знакомое место. "+recall+"\n\n"+description
    return (dict(id=story["id"]+":"+scene["id"],title=scene["title"],description=description,
                 art=scene_art,choices=choices),meta)


def open_scene(char, raw, edge, region, action):
    from app.domains.world import survival as core
    story=offer(char,raw,edge,region)
    core.check(story is not None and action==OPEN+story["id"],"На этой тропе нет нового следа")
    start_scene(char,raw,edge,story)


def start_scene(char,raw,edge,story):
    """Start/resume a server-admitted native scene, including a hut encounter."""
    from app.domains.world import survival as core
    if story.get("buffy245"):
        core.check(buffy245_stories.eligible(raw,story,edge),"Встреча пока недоступна")
    elif story.get("buffy246"):
        core.check(buffy246_stories.eligible(raw,story,edge),"Встреча пока недоступна")
    now=int(time.time())
    rows=raw.setdefault(STATE,{})
    saved=rows.setdefault(story["id"],{"firstSeenAt":now,"endings":[]})
    repeat=bool(saved.get("lastDecisions") or saved.get("decisions"))
    if not saved.get("stage"):
        if saved.get("lastEnding"):
            from app.domains.world import marineris234w
            repeat_mar=story.get("marineris234w") and marineris234w.repeatable(story,saved)
            core.check(retryable227(saved) or repeat_mar,"История уже имеет окончательную развязку")
            saved["retries227"]=int(saved.get("retries227",0))+1
            # Retain exact past choices and observed flags. Do not mix branch
            # checks across mutually exclusive encounters; prior effects and
            # reward claims are stored elsewhere and never restored.
            saved.setdefault("attempts227",[]).append({
                "ending":saved["lastEnding"],"decisions":list(saved.get("lastDecisions",())),
                "flags":list(saved.get("lastFlags227",()))})
            if repeat_mar:
                saved["attempts227"]=saved["attempts227"][-8:]
                saved["effectClaims232"]=[]
        saved.update(stage=story["start_scene"],flags=[],decisions=[])
        if (content232.enabled() and edge.get(content232.MARK)) or story["id"].startswith(content232.PREFIX):
            saved["content232"]=True
            saved["facts232"]=[]
    if story.get("buffy245"):buffy245_stories.on_open(char,raw,story,saved)
    elif story.get("buffy246"):buffy246_stories.on_open(char,raw,story,saved)
    saved.update(lastSeenAt=now,lastTurn=raw.get("journeys",0))
    if saved.get("content232"):
        from app.domains.world import weather130
        if "air232" not in saved:
            saved["air232"]=weather130.conditions().public()
        edge["adventureAir164"]=dict(saved["air232"])
    edge.update({SCENE:{"id":story["id"],"stage":saved["stage"],"memory196":repeat and settings.enable_decision_memory196},"sideUsed164":True,"notice":""})


def _worn(items):
    return [i for i in items if i.quantity > 0 and i.equipped_slot and i.durability > 0]


def _consume_loot(edge, quantity):
    from app.domains.world import life153
    remaining=quantity
    for code,row in list(edge["bag"].items()):
        if not remaining:
            break
        if life153.eligible_material(code,row):
            take=min(remaining,row["qty"])
            remaining-=take
            from app.domains.hut import orders252
            take=orders252.protect_loss(edge,code,row,take)
            row["qty"]-=take
            if row["qty"]==0:
                del edge["bag"][code]
    return remaining


async def _lose_supplies(db,items,edge,quantity):
    from app.domains.world import survival as core
    remaining=_consume_loot(edge,quantity)
    for item in items:
        if not remaining:
            break
        if item.category!=ItemCategory.RESOURCE or item.equipped_slot or item.quantity<=0:
            continue
        if item.template_code.startswith(("hunt_trophy_","quest_","story_","riddle_")):
            continue
        if item.template_code not in core.materials or (item.genetics or {}).get("unique"):
            continue
        take=min(remaining,item.quantity)
        item.quantity-=take
        remaining-=take
        core.journey_spend(edge,item.template_code,take)
        if not item.quantity:
            await db.delete(item)
    return remaining


def apply_poison(raw,edge):
    # Antidotal story endings must not clear an unrelated old poisoning.
    edge.setdefault("adventurePoison164", {"poison":edge.get("poison",0),"sick":bool(edge.get("sick")),
                                              "raw":raw.get("poison",0)})
    edge.update(poison=max(edge.get("poison",0),2),sick=True)


def consume_deferred_poison(raw,edge):
    state=raw.get(DEFER) or {}
    if not state.pop("poison",False):
        return ""
    apply_poison(raw,edge)
    return "Отложенное недомогание настигло тебя на тропе."


def arrive_deferred(char,raw,edge):
    """Narrative hooks take effect only on a subsequent actual departure."""
    state=raw.get(DEFER) or {}
    pending=state.get("echoes",{})
    if not pending:
        return
    due=raw.get("journeys",0)
    notices=[]
    for key,row in list(pending.items()):
        if row["due"]<=due:
            notices.append(row["text"])
            del pending[key]
            if hasattr(char,"biography_log"):
                char.biography_log=[*(char.biography_log or []),{"ts":str(int(time.time())),"text":row["text"]}]
    if notices:
        edge["notice"]=" ".join(notices)


async def _effects(db,char,raw,edge,items,saved,story,choice_key,effects):
    from app.domains.combat import traits169
    from app.domains.world import survival as core, expedition
    notes=[]
    authored=story["id"].startswith(content232.PREFIX)
    passed=saved.setdefault("effectClaims232",[]) if authored else []
    for index,effect in enumerate(effects):
        identity=f"{choice_key}:{index}"
        if authored and identity in passed:
            continue
        kind=effect["type"]
        if kind=="buffy245_choice":
            notes.extend(await buffy245_stories.choice_effect(db,char,raw,edge,items,saved,story,effect))
        elif kind=="buffy245_ending":
            notes.extend(buffy245_stories.ending_effect(char,raw,edge,saved,effect))
        elif kind=="buffy246_choice":
            notes.extend(await buffy246_stories.choice_effect(db,char,raw,edge,items,saved,story,effect))
        elif kind=="buffy246_ending":
            notes.extend(await buffy246_stories.ending_effect(db,char,raw,edge,saved,story,effect))
        elif kind=="marineris234w":
            from app.domains.world import marineris234w
            before_gifts=set(marineris234w.read(raw)["gifts"])
            notes.extend(marineris234w.effect(char,raw,edge,saved,effect,items))
            if set(marineris234w.read(raw)["gifts"])-before_gifts:
                saved["materialPrize252"]=True
        elif kind=="injury232":
            _,armor,_,_=mastery.benefits(_worn(curse202.suppress_weapon(char,items)))
            loss=max(1,round(effect["amount"]*(1-armor)))
            loss=traits169.travel(edge,items,"160_road_coat",loss,minimum=1)
            char.hp-=curse202.damage(char,loss)
            edge["wounds"]=edge.get("wounds",0)+1
        elif kind=="metal235236":
            need=effect["quantity"]
            core.check(sum(i.quantity for i in items if i.template_code=="scrap_metal" and i.category==ItemCategory.RESOURCE)>=need,"Металла больше нет в рюкзаке")
            for item in items:
                if item.template_code=="scrap_metal" and item.category==ItemCategory.RESOURCE and need and item.quantity:
                    take=min(item.quantity,need);item.quantity-=take;need-=take
                    core.journey_spend(edge,item.template_code,take)
                    if not item.quantity:await db.delete(item)
            edge["stock235236"]=sum(i.quantity for i in items if i.template_code=="scrap_metal" and i.category==ItemCategory.RESOURCE)
            # The authoritative decision receipt measures the inventory debit.
        elif kind=="felix235236":
            from app.domains.world import felix212
            felix212.apply_raw(raw,effect["flags"])
        elif kind=="draft_curse232":
            saved["facts232"]=sorted(set(saved.get("facts232",()))|{effect["code"]})
            notes.append("След этой встречи остался в летописи: "+effect["name"]+".")
        elif kind=="memento232":
            facts=set(saved.get("facts232",()))
            if effect["code"] not in facts:
                notes.append("В летописи осталось: "+effect["name"]+".")
            saved["facts232"]=sorted(facts|{effect["code"]})
        elif kind=="fact232":
            saved["facts232"]=sorted(set(saved.get("facts232",()))|{effect["code"]})
        elif kind=="injury":
            _,armor,_,_=mastery.benefits(_worn(items))
            loss=max(1,round(expedition.cfg["wounds"][effect["severity"]]*(1-armor)))
            loss=traits169.travel(edge,items,"160_road_coat",loss,minimum=1)
            char.hp-=curse202.damage(char,loss)
            edge["wounds"]+=1
        elif kind=="poison":
            apply_poison(raw,edge)
        elif kind=="bleed":
            edge["bleed"]=True
        elif kind=="curse":
            if edge.get("curse",0)<3:
                edge["curse"]=max(edge.get("curse",0),traits169.travel(edge,items,"160_bark_ward",3,cap=1))
        elif kind=="stamina":
            delta=effect["delta"]
            if delta<0 and char.stamina>0:
                delta=-traits169.travel(edge,items,"160_firm_lapti",min(-delta,char.stamina),cap=1)
            char.stamina=max(0,min(char.max_stamina,char.stamina+curse202.stamina(char,delta)))
        elif kind=="hp":
            char.hp=min(char.max_hp,char.hp+effect["delta"])
        elif kind=="medicine":
            choices=MEDICINE if effect["code"]=="any" else (effect["code"],)
            item=next((i for code in choices for i in items
                       if i.template_code==code and i.category==ItemCategory.CONSUMABLE and i.quantity>0),None)
            core.check(item is not None,"Лекарства больше нет в рюкзаке")
            item.quantity-=1
            core.journey_spend(edge,item.template_code,1)
            if effect["code"]=="antivenom":
                edge.pop("adventurePoison164",None)
                edge["poison"]=0
                edge["sick"]=False
                raw["poison"]=0
            if not item.quantity:
                await db.delete(item)
        elif kind=="supply_loss":
            left=await _lose_supplies(db,items,edge,effect["quantity"])
            if left==effect["quantity"]:
                notes.append("В этот раз потерять из припасов было нечего.")
        elif kind=="gear_damage":
            slot=effect["slot"]
            target=next((i for i in _worn(items) if slot=="ANY" or i.equipped_slot==slot),None)
            if target:
                from app.domains.hut import orders252
                amount=orders252.weapon_wear(edge,target,curse202.wear(char,effect["amount"]))
                target.durability=max(0,target.durability-amount)
            else:
                notes.append("Надетой вещи, которую можно было повредить, не оказалось.")
        elif kind=="delayed":
            state=raw.setdefault(DEFER,{})
            seen=state.setdefault("seen",[])
            key=story["id"]+":"+effect["id"]
            if key not in seen:
                seen.append(key)
                state.setdefault("echoes",{})[key]={"due":raw.get("journeys",0)+1,"text":effect["text"]}
        elif kind=="delayed_poison":
            raw.setdefault(DEFER,{})["poison"]=True
        elif kind=="clear_story_poison":
            if prior:=edge.pop("adventurePoison164",None):
                edge["poison"]=prior["poison"]
                edge["sick"]=prior["sick"]
                raw["poison"]=prior["raw"]
            (raw.get(DEFER) or {}).pop("poison",None)
        elif kind=="supply_gain":
            # Never grant a second journey's copy, even if the player leaves
            # midway, completes another ending or reconnects after a commit.
            claimed=saved.setdefault("stepClaims",[])
            if saved.get("rewarded") or choice_key in claimed:
                notes.append("Повторная находка уже не принесла новых припасов.")
                continue
            claimed.append(choice_key)
            for code,qty in effect["materials"].items():
                core.add_material(edge,code,qty)
        else:
            raise ValueError(f"Unknown normalized effect {kind}")
        if authored:
            passed.append(identity)
            if char.hp<=0:
                break
    return notes


async def _reward(db,char,raw,edge,items,saved,story,reward):
    from app.domains.world import survival as core, sparks153, life153
    from app.domains.crafting import equipment160
    if not reward:
        return ""
    if saved.get("rewarded"):
        return "Эта история уже была записана. Уникальная награда не появляется снова."
    notes=[]
    materials=dict(reward.get("materials",{}))
    if reward.get("spark"):
        updated,result=sparks153.story_restore(raw,now=life153.now())
        if result["applied"]:
            raw.update(updated)
            notes.append("У очага разгорелась ещё одна искра жизни.")
        else:
            materials.update(reward.get("fallback_materials",{}))
            notes.append("Огонь не может вернуть ещё одну искру. Вместо неё тебе достались припасы.")
    if reward.get("recipe"):
        # The same learned-recipe field used by native salvage discovery.
        # The recipe keeps all existing workshop/material requirements.
        from app.core.game_data import game_data_manager
        code=reward["recipe"]
        recipe=game_data_manager.current.recipes_riddles.recipes[code]
        if code not in (char.unlocked_recipes or []):
            char.unlocked_recipes=[*(char.unlocked_recipes or []),code]
            notes.append("В мастерской записан рецепт: "+recipe.name+".")
        else:
            notes.append("Ты уже знаешь этот рецепт; записка напомнила его состав.")
    if reward.get("gear"):
        found=await equipment160.grant_story_reward(db,char,raw,items,reward["gear"],story["title"])
        if found:
            notes.append("Найдена вещь: "+found+".")
            from app.domains.combat import traits169
            from app.core.game_data import game_data_manager
            if prop:=traits169.fields(reward["gear"]):
                entry=equipment160.rows(game_data_manager.current)[reward["gear"]]
                edge.setdefault("trait169_loot",[]).append(dict(code=entry.base,name=found,
                    variant=entry.id,rarity=entry.rarity.lower(),quantity=1,**prop))
        else:
            materials.update(reward.get("fallback_materials",{}))
            notes.append("Другого экземпляра этой вещи не будет; тебе достались припасы.")
    for code,qty in materials.items():
        core.add_material(edge,code,qty)
    if story["id"] in content235236.IDS and materials.get("scrap_metal"):
        notes.append("Пригодный металл остаётся в походной сумке.")
    return " ".join(notes)


async def choose(db,char,raw,edge,region,action,items):
    from app.domains.world import survival as core, expedition, life153
    from app.domains.world.decision_receipt163 import PROSE
    opened=current(raw,edge,region)
    core.check(opened is not None,"Этот рассказ уже закончился")
    story,saved,scene=opened
    if story.get("buffy245") or story.get("buffy246"):core.check(char.hp>0,"Для этой встречи нужно быть живым")
    choice=next((c for c in scene["choices"] if action_id(story,scene,c)==action),None)
    core.check(choice is not None,"Такого решения нет")
    items=await core.inventory(db,char) if items is None else items
    refresh(curse202.suppress_weapon(char,items),edge)
    core.check(not requirement(char,edge,saved,choice),"Условие действия не выполнено")
    if story.get("buffy245"):
        choice=buffy245_stories.resolve(raw,story,choice)
    elif story["id"] in content235236.IDS and "source235236" in choice:
        choice=content235236.resolve(char,edge,saved,choice)
    elif saved.get("content232"):
        choice=content232.resolve_variant(char,edge,saved,choice)
    candidate_ending=next((e for e in story["endings"] if e["id"]==choice["ending_id"]),None)
    if candidate_ending and candidate_ending["outcome_type"] in FATAL:
        core.check(life153.enabled() and edge.get(life153.MARK),"Опасный исход сейчас недоступен. Можно вернуться домой.")
    delayed="" if edge.get("buffyHut245") else consume_deferred_poison(raw,edge)
    effect_notes=await _effects(db,char,raw,edge,items,saved,story,choice["id"],choice["effects"])
    saved["flags"]=choice["replaceFlags235236"] if "replaceFlags235236" in choice else sorted(set(saved.get("flags",())) | set(choice["set_flags"]))
    now=int(time.time())
    saved.update(lastSeenAt=now,lastTurn=raw.get("journeys",0))
    saved.setdefault("decisions",[]).append({"stage":scene["title"],"stageId":scene["id"],"choiceId":choice["id"],"choice":choice["label"],
          "result":" ".join([choice["result_text"],*effect_notes]) if story["id"].startswith(content232.PREFIX) else choice["result_text"]})
    prose=[part for part in (delayed,choice["result_text"],*effect_notes) if part]
    ending=next((e for e in story["endings"] if e["id"]==choice["ending_id"]),None)
    if ending and story["id"] in content235236.IDS:ending=content235236.ending_view(ending,saved)
    if ending and story.get("buffy245"):ending=buffy245_stories.ending_view(story,saved,ending)
    authored=story["id"].startswith(content232.PREFIX)
    prose239=story["id"] in content235236.IDS or bool(story.get("marineris234w")) or bool(story.get("buffy245")) or bool(story.get("buffy246"))
    end_notes=await _effects(db,char,raw,edge,items,saved,story,ending["id"],ending.get("effects",[])) if ending and (not authored or char.hp>0) else []
    if ending and authored and char.hp<=0:
        # A lethal end effect interrupts the authorial scene before the final
        # resolution too (no phantom wake-up or payment). Persist applied
        # effect identities; the remaining effects resume only once.
        prose += [*end_notes,"Встреча оборвалась прежде, чем удалось узнать, чем всё закончилось."]
        if prose239:
            saved["decisions"][-1]["result"]=" ".join(part for part in prose if part)
        saved["pendingEnding232"]=ending["id"]
        saved["stage"]="resume232_"+ending["id"]
        edge.pop(SCENE,None)
        edge["defeatContext153"]={"kind":"story","cause":scene["title"],"event":story["id"]+":"+scene["id"]}
    elif ending:
        fatal=ending["outcome_type"] in FATAL
        if fatal:
            # Explicitly warned fatal outcomes are actual terminal deep wounds
            # through the existing Five Sparks machinery, not a second debit.
            char.hp=0
        if char.hp<=0:
            edge["defeatContext153"]={"kind":"story","cause":ending["title"],"event":story["id"]+":"+scene["id"],"deep_wound":fatal}
        if char.hp>0:
            from app.domains.world import xp203
            if quality:=xp203.road_quality(ending):
                await xp203.award(db,char,"adventure",story["id"],quality=quality)
            reward_note=await _reward(db,char,raw,edge,items,saved,story,ending.get("reward"))
            from app.domains.world import story_rewards252
            if gift:=story_rewards252.road(story,ending,saved):
                code,found_prose=gift
                found=core.add_material(edge,code,1)
                saved["materialPrize252"]=True
                reward_note=(reward_note+" "+found_prose+" В походной сумке · "+found).strip()
        else:
            reward_note=""
        # The workshop reads the recorded ending.
        recipe251={"ADV_232_EGG":"Перевязь «Красный шов»","ADV_232_STOVE":"Дичь на ореховом вертеле"}.get(story["id"])
        if (char.hp>0 and recipe251 and ending["outcome_type"] in {"good","bittersweet"}
                and not (set(saved.get("endings",()))-content232.ADVERSE[story["id"][len(content232.PREFIX):]])):
            reward_note=(reward_note+" В мастерской открыт рецепт · "+recipe251+".").strip()
        saved.setdefault("endings",[])
        if ending["id"] not in saved["endings"]:
            saved["endings"].append(ending["id"])
        saved["lastEnding"]=ending["id"]
        if story["id"].startswith(content232.PREFIX):
            # Record only facts whose effects actually completed and the exact
            # final reached, never marks from paths not taken.
            actual=set(saved.get("facts232",()))
            saved.setdefault("endingFacts232",{})[ending["id"]]=sorted(actual & set(ending.get("facts232",())))
            saved.setdefault("endingTimes232",{}).setdefault(ending["id"], now)
            saved.pop("pendingEnding232",None)
        # Transient server-only marker; consumed by the measured result receipt.
        edge[ENDING_RECEIPT]=ending["id"]
        # Store the prose that was actually shown, not a later projection of
        # reset flags or the generic ending for a different route. Old saves
        # keep their historical text; no invented flags or replay needed.
        if prose239 or reward_note:
            final_parts=[choice["result_text"],*effect_notes,ending["description"],*end_notes,reward_note]
            final_text=" ".join(part for part in final_parts if part)
            saved["decisions"][-1]["result"]=final_text
            saved.setdefault("endingProse239",{})[ending["id"]]=final_text
        saved["lastDecisions"]=list(saved["decisions"])
        saved["lastFlags227"]=list(saved.get("flags", ()))
        saved.setdefault("endingDecisions",{}).setdefault(ending["id"],[
            {"stage":d["stage"],"choice":d["choice"]} for d in saved["decisions"]])
        # An alternative ending is exploration, never a new wallet.
        saved["rewarded"]=True
        saved.pop("stage",None)
        saved.pop("flags",None)
        edge.pop(SCENE,None)
        prose += [ending["description"],*end_notes,reward_note]
        expedition.record(char,story["title"],{"narrative":saved["endingProse239"][ending["id"]] if (prose239 or reward_note) else (
            " ".join([ending["chronicle_text"],*end_notes]) if authored else ending["chronicle_text"])})
    elif char.hp<=0:
        edge["defeatContext153"]={"kind":"story","cause":scene["title"],"event":story["id"]+":"+scene["id"]}
        # No ending claimed if an incidental injury stopped the trip before
        # its explicit transition. Resume the next authored scene, without
        # reapplying the already-committed choice.
        saved["stage"]=choice["next_scene"]
        edge.pop(SCENE,None)
    else:
        saved["stage"]=choice["next_scene"]
        edge[SCENE]["stage"]=saved["stage"]
        if story.get("buffy245") and (pause_note:=buffy245_stories.pause_after(story,saved,edge,scene,choice)):
            prose.append(pause_note)
    edge[PROSE]=" ".join(part for part in prose if part)
    edge["notice"]=edge[PROSE]
    if char.hp<=0:
        await core.finish(db,char,raw,edge,True)
    else:
        if "region" in edge:
            expedition.refresh(items,edge,char)
        else:
            edge["stock"]=core.stock(items)
            refresh(curse202.suppress_weapon(char,items),edge)
        if saved.get("content232") and saved.get("stage"):
            from app.domains.world import weather130
            # Each next scene snapshots its actual entrance's weather. Merely
            # reopening the current scene never changes which options exist.
            saved["air232"]=weather130.conditions().public()
            edge["adventureAir164"]=dict(saved["air232"])


def retreat(raw,edge):
    edge.pop(SCENE,None)
    edge["notice"]="Этот след остаётся позади. К истории можно вернуться позднее."


def chronicle(raw):
    saved=raw.get(STATE) or {}
    if not saved:
        return []
    from app.domains.world import expedition
    region_names = {r["id"]: r["name"] for r in expedition.regions}
    region_names[content232.EDGE]="Заросшая опушка"
    region_names[buffy245_stories.HUT]="Изба"
    result=[]
    for story_id,progress_data in saved.items():
        story=catalogue(raw).get(story_id)
        if not story or not progress_data.get("firstSeenAt"):
            continue
        # The joint-story interruption is synthesized only after confirmed
        # Felix death. It was not in the catalogue's authored graph.
        endings=story["endings"]
        if story.get("marineris234w") and "MAR_FELIX_ABSENT" in progress_data.get("endings",()):
            endings=[*endings,{"id":"MAR_FELIX_ABSENT","title":"Несостоявшаяся встреча",
                "chronicle_text":"Маринерис молча убирает приготовленное для Феликса место."}]
        ending=next((e for e in endings if e["id"]==progress_data.get("lastEnding")),None)
        def ending_text(e):
            if actual:=progress_data.get("endingProse239",{}).get(e["id"]):
                return actual
            facts=progress_data.get("endingFacts232",{}).get(e["id"],())
            names=[content232.MEMENTOS[f] for f in facts if f in content232.MEMENTOS]
            return e["chronicle_text"]+(" В летописи: "+", ".join(names)+"." if names else "")
        known=[{"id":e["id"],"title":e["title"],"text":ending_text(e)}
               for e in endings if e["id"] in progress_data.get("endings",())]
        stage=next((sc for sc in story["scenes"] if sc["id"]==progress_data.get("stage")),None)
        if not stage and progress_data.get("pendingEnding232"):
            stage={"title":"Прерванная встреча"}
        result.append(dict(id=story_id,title=story["title"],description=story["description"],
                           resume={"place":region_names.get(story["region"],"Долина"),"stage":stage["title"]} if stage else None,
                           firstSeenAt=progress_data["firstSeenAt"],lastSeenAt=progress_data.get("lastSeenAt"),
                           decisions=progress_data.get("decisions") if progress_data.get("stage") else progress_data.get("lastDecisions",[]),
                           ending={"id":ending["id"],"title":ending["title"],"text":ending_text(ending)} if ending else None,
                           endings=known,openedEndings=len(known),
                           motifs233=content232.known_motifs233(story_id,progress_data),
                           returnPossible227=bool(retryable227(progress_data)) and not stage,
                           attempts227=[dict(ending=a["ending"],decisions=a.get("decisions",[])) for a in progress_data.get("attempts227",[])],
                           **({} if settings.enable_decision_memory196 or story_id.startswith(content232.PREFIX) else {"totalEndings":len(story["endings"])})))
    return sorted(result,key=lambda r:r["lastSeenAt"] or r["firstSeenAt"], reverse=True)
