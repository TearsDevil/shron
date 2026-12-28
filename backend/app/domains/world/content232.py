"""Authorial roads 231/232/234 adapted to 164's single transactional engine.

Original manuscripts remain backend-only. All gates read native facts; editorial
names are not inventory codes. No client RNG, second wallet, API or save model.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from functools import lru_cache

from app.core.config import settings

PREFIX = "ADV_232_"
EDGE = "overgrown_edge"
SCHED = "roadContent232Offers"
PIN = "roadContent232Offer"
MARK = "roadContent232"
REGIONS = {"Чернолесье": "REG_045_BLACKWOODS", "Гнилая Топь": "REG_045_ROTTEN_MIRE", "Заросшая опушка": EDGE}
CUES = {
    "LIPA": "Подойти к свадебному сундуку", "LAPOT": "Присмотреться к паре следов",
    "EGG": "Остановиться у курицы", "SALT": "Подойти к суетящимся на гати людям",
    "SHOES": "Присмотреться к одинокому сапожку", "RING": "Подойти к женщине у воды",
    "DOG": "Окликнуть белого пса", "WAKE": "Посмотреть, кто бродит по лесу на рассвете",
    "PAY": "Разузнать, отчего опять спорят у берёзы", "STOVE": "Подойти к столу среди деревьев",
    "BOG": "Послушать, что продают на гати", "MUSH": "Заглянуть под берёзовую ветку",
    "SUN": "Подойти к старухам у пня", "BROOD": "Подойти к знакомой Рябой",
    "FLOAT": "Окликнуть знакомого мальчика", "KNOCK": "Спросить Прошку про стук за стеной",
    "CUCKOO": "Послушать спор под берёзой", "HAY": "Подойти к косцам в воде",
    "ROOF": "Заглянуть под знакомую стреху", "MILK": "Подойти к женщине с подойником",
}
# Actual material identities. "Береста" has no material template in 0.9.1:
# preserve it as an observed memento, not a fabricated resource or stack.
MATERIALS = {"nails2": ("rusty_nails", 2), "bast2": ("bast", 2), "stick1": ("dry_branch", 1)}
MEMENTOS = {"bark1": "Береста", "resin": "Свёрток болотной смолы", "craft_gift": "Клеймо водоносов",
            "hoop_gift": "Обруч сестёр", "thimble": "Медный напёрсток", "cards": "Берестяные карты",
            "tiny_pair": "Крохотные лапти", "dolls_gift": "Парные куклы", "wooden_spoon": "Деревянная ложка",
            "reed_pipe": "Берестяной рожок", "six_toes": "Чулки на шесть пальцев"}
# The manuscript explicitly leaves the three named curses' concrete
# mechanics for separate balance approval. Existing global curses are not
# semantically interchangeable. Preserve reached literary facts in the closed
# candidate without pretending that an unapproved mechanical affliction exists.
DRAFT_CURSES = {"curse_breath": "Чужой вдох", "curse_braid": "Седая петля", "curse_axe": "Ночная делянка"}
CROSS_FACTS = {"tiny_pair": "LAPOT", "shift_small": "LAPOT", "old_cap": "MUSH",
               "mush_kin": "MUSH", "frogs": "BOG", "bells": "LIPA", "fishing": "SALT",
               "cu_chorus": "CUCKOO", "hay_seam": "HAY"}
STATS = {"strength", "dexterity", "endurance", "intellect", "will", "charisma"}
NUMERIC = re.compile(r"(strength|dexterity|endurance|intellect|will|charisma|level)>=(\d+)$")
# Explicit review, not mechanically awarding success for any ending. Short
# encounters have the native partial achievement cap. No XP for an adverse/
# unresolved outcome. Longer accomplishments receive the usual full grant.
ADVERSE = {
    "LIPA": {"E2", "E3", "E6", "E11"}, "LAPOT": {"E1", "E4", "E6"}, "EGG": {"E4", "E6"},
    "SALT": {"E1", "E2", "E3"}, "SHOES": {"E3"}, "RING": set(), "DOG": {"E1"},
    "WAKE": set(), "PAY": set(), "STOVE": {"E1", "E5", "E8", "E9", "E10", "E13"},
    "BOG": {"E1", "E2"}, "MUSH": {"E1", "E3"}, "SUN": {"E2"}, "BROOD": set(),
    "FLOAT": {"E5"}, "KNOCK": set(),
    "CUCKOO": {"E1", "E4"}, "HAY": {"E1", "E3"}, "ROOF": {"E2"}, "MILK": {"E2"},
}
FULL = {"LIPA", "STOVE", "SALT", "BOG"}
# These authorial outcomes are definitive; no ending-replay that changes a
# named person's fate. Rejected offers and pauses/rescued survivors resume;
# there is no new wallet on alternate endings of older 164 stories.


def enabled():
    from app.domains.world import adventure164
    return settings.enable_road_content232 and adventure164.enabled()


def key(short):
    return PREFIX + short


@lru_cache(maxsize=1)
def manuscripts():
    return tuple(json.loads((settings.game_data_dir / ("road_stories_" + n + "_source.json")).read_text(encoding="utf-8"))
                 for n in ("231", "232", "234"))


# One finite, authored find per story. Existing supplies win.
FINDS251={
    "LIPA":"rawhide_strap","LAPOT":"bast","EGG":"wolf_sinew","SALT":"bog_oak",
    "SHOES":"rawhide_strap","RING":"iron_strip","DOG":"wolf_fang","WAKE":"hazel_rod",
    "PAY":"rusty_nails","STOVE":"forged_spike","BOG":"bog_amber","MUSH":"dry_branch",
    "SUN":"bog_amber","BROOD":"rags","FLOAT":"bone_hook","KNOCK":"rusty_nails",
    "CUCKOO":"hazel_rod","HAY":"bast","ROOF":"dry_branch","MILK":"rags",
}

def find251(story,ending,saved):
    if saved.get("rewarded") or saved.get("stepClaims") or ending.get("reward"):return None
    if ending["outcome_type"] not in {"good","bittersweet"}:return None
    if not story.startswith(PREFIX):return None
    return FINDS251.get(story[len(PREFIX):])

def native_effects(codes):
    result = []
    supplies = {}
    for code in codes:
        if code in MATERIALS:
            item, qty = MATERIALS[code]
            supplies[item] = supplies.get(item, 0) + qty
        elif code == "heal4":
            result.append(dict(type="hp", delta=4))
        elif match := re.fullmatch(r"hp-(\d+)", code):
            result.append(dict(type="injury232", amount=int(match[1])))
        elif match := re.fullmatch(r"stamina-(\d+)", code):
            result.append(dict(type="stamina", delta=-int(match[1])))
        elif code in DRAFT_CURSES:
            result.append(dict(type="draft_curse232", code=code, name=DRAFT_CURSES[code]))
        elif code in MEMENTOS:
            result.append(dict(type="memento232", code=code, name=MEMENTOS[code]))
        else:
            result.append(dict(type="fact232", code=code))
    if supplies:
        result.append(dict(type="supply_gain", materials=supplies))
    return result


def _base_transition(to, text, effects):
    return dict(next_scene=None if to.startswith("E") else to,
                ending_id=to if to.startswith("E") else None,
                result_text=text, effects=native_effects(effects))


def _choice(row):
    return dict(id=row["id"], label=row["label"],
                requirements=["CONTENT232:" + row["when"]] if row.get("when") else [],
                set_flags=row.get("mark", []),
                variants232=[dict(when=v["when"], **_base_transition(v["to"],v["result"],v.get("effects", [])))
                             for v in row.get("variants", [])],
                **_base_transition(row["to"], row["result"], row.get("effects", [])))


def scene_text233(story, node, text):
    # Match the accepted SUN illustration without rewriting the manuscript.
    if story == "SUN" and node == "1":
        return text.replace("Три старухи несут крошечные носилки из двух лучин. На носилках лежит блин.",
                            "Две старухи несут крошечные носилки из двух лучин. Третья шагает следом, прижав платок к сердцу. На носилках лежит блин.")
    return text


@lru_cache(maxsize=1)
def motifs233():
    return json.loads((settings.game_data_dir / "road_stories_233_motifs.json").read_text(encoding="utf-8"))


def known_motifs233(story_id, saved):
    """Read only committed encounter history; no gameplay grants and no future art."""
    if not story_id.startswith(PREFIX) or not saved.get("firstSeenAt"):
        return []
    from itertools import chain
    decisions = list(chain(saved.get("decisions",()), saved.get("lastDecisions",()),
                           *(a.get("decisions",()) for a in saved.get("attempts227",()))))
    stages = {d.get("stageId") for d in decisions} | {saved.get("stage")}
    choices = {d.get("choiceId") for d in decisions}
    endings = set(saved.get("endings",()))
    known = []
    for motif in motifs233().get(story_id.removeprefix(PREFIX),()):
        gate=motif["show"]
        if motif["src"].endswith("/motif_key.webp") and not any(d.get("stageId")=="1" for d in decisions):
            continue
        if gate in {"1","motif"} or gate in stages or gate in endings or (gate=="after_cup" and "KNOCK_1_1" in choices):
            known.append({"src":motif["src"],"label":motif["label"]})
    from app.domains.world import item_art243
    known.extend(item_art243.known(story_id,saved))
    return known


def extend(stories,author235236=False,marineris=False):
    """Create fresh normalized entries and insertions without touching original IDs."""
    imported = {}
    art=json.loads((settings.game_data_dir / "road_stories_232_art.json").read_text(encoding="utf-8"))
    for pack in manuscripts():
        for source in pack["stories"]:
            sid=source["id"]
            assert sid not in imported
            region=REGIONS[source["region"]]
            row=dict(id=key(sid), title=source["title"], region=region, start_scene=source["start"],
                     description=scene_text233(sid,source["start"],source["nodes"][source["start"]]["text"]).split("\n")[0],
                     art=art[sid]["default"], cue232=CUES[sid], source232=source["source"], requires232=source.get("requires"),
                     scenes=[], endings=[])
            for node_id,node in source["nodes"].items():
                if node["choices"]:
                    row["scenes"].append(dict(id=node_id, title=node["title"],text=scene_text233(sid,node_id,node["text"]),
                                              choices=[_choice(c) for c in node["choices"]],art232=art[sid]["scenes"][node_id],
                                              artFallback233=art[sid].get("fallbacks",{}).get(node_id)))
                else:
                    outcome = "escape" if node_id in ADVERSE[sid] else ("good" if sid in FULL else "bittersweet")
                    row["endings"].append(dict(id=node_id, title=node["title"], description=node["text"],
                                               chronicle_text=node["text"], outcome_type=outcome,
                                               effects=native_effects(node.get("effects",[])),
                                               reward={}, facts232=node.get("effects",[])))
            imported[sid]=row
            stories[row["id"]]=row
    for pack in manuscripts():
        for i in pack["insertions"]:
            story=stories.get(i["story"]) or imported[i["story"]]
            scene=next(s for s in story["scenes"] if s["id"]==i["scene"])
            target=i["next_scene"]
            ending=target.startswith("E") and story["id"].startswith(PREFIX)
            assert target in {n["id"] for n in (*story["scenes"],*story["endings"])}
            assert not any(c["id"]==i["id"] for c in scene["choices"])
            scene["choices"].append(dict(id=i["id"],label=i["label"],result_text=i["result_text"],
                                         requirements=["CONTENT232_NEW","CONTENT232:"+i["when"]],
                                         effects=native_effects(i.get("effects",[])),set_flags=i["set_flags"],
                                         next_scene=None if ending else target,ending_id=target if ending else None))
    from app.domains.world import content235236,marineris234w
    if author235236: stories=content235236.normalize(stories)
    if marineris: stories=marineris234w.extend(stories)
    return stories


def _facts(raw, short):
    row=(raw.get("roadStories164") or {}).get(key(short),{})
    endings=set(row.get("endings", ()))
    # Facts only from the ending actually reached. No speculative choice mark
    # from a paused/incomplete or mutually exclusive branch.
    return {fact for ending, facts in row.get("endingFacts232",{}).items()
            if ending in endings for fact in facts}


def source_ready(raw, story):
    source,need=story.get("source232"),story.get("requires232")
    if not need:
        return True
    if source.startswith("ADV_"):
        return need in (raw.get("roadStories164") or {}).get(source,{}).get("endings", ())
    facts=_facts(raw,source)
    if story["id"]==key("WAKE") and "darya_dead" in facts:
        return False
    return need in facts


def requirement(char, edge, saved, gate):
    if not gate:
        return True
    if gate.startswith("MAR_"):
        from app.domains.world import marineris234w
        return marineris234w.requirement(char,gate)
    from app.domains.world import fate201, fate199, curse202
    from app.domains.crafting import mastery
    flags=set(saved.get("flags",()))
    gear=set(edge.get("adventureGear164",()))
    raw=char.narrative or {}
    def term(token):
        if token in flags:
            return True
        if match:=NUMERIC.fullmatch(token):
            if not settings.enable_fate201:
                return False
            try:
                profile=fate201.profile(char)
                stat,threshold=match.group(1),int(match.group(2))
                value=(fate199.level_for(profile["xp"]) if stat=="level" else
                       curse202.effective_stat(stat,fate199.BASE+profile["allocated"][stat],curse202.active_codes(char)))
                return value>=threshold
            except (fate199.RuleError,KeyError,TypeError,AttributeError):
                return False
        if token in ("carpenter","tanner","herbalist"):
            return ((char.appearance or {}).get("origin")==token or mastery.level(mastery.experience(char,token))>=2)
        if token=="boots":
            return "CONTENT232_BOOTS" in gear
        if token=="knife":
            return "CONTENT232_KNIFE" in gear and not curse202.no_weapon(char)
        if token=="weapon":
            return "EQUIP_WEAPON" in gear and not curse202.no_weapon(char)
        if token=="rain":
            return (edge.get("adventureAir164") or {}).get("weather")=="rain"
        if token in CROSS_FACTS:
            return token in _facts(raw,CROSS_FACTS[token])
        return False
    return any(all(term(p) for p in group.split("+")) for group in gate.split("/"))


def resolve_variant(char,edge,saved,choice):
    for variant in choice.get("variants232", ()):
        if requirement(char,edge,saved,variant["when"]):
            return {**choice,**{k:v for k,v in variant.items() if k!="when"}}
    return choice


def available(char, raw, edge, region):
    from app.domains.world import adventure164 as adv
    if not char.hp>0 or not adv.enabled() or edge.get("sideUsed164") or edge.get("stop"):
        return []
    # Pending accepted stages may drain under a closed new-admission flag.
    if not edge.get(MARK):
        return []
    if any(edge.get(k) for k in ("event","encounter","foe","enemy","scene047","scene122",adv.SCENE,
                                  "sideScene123","roadAsideScene129","roadWeatherScene130","roadSecretScene131","mireScene146")):
        return []
    if (edge.get("_remains155") or {}).get("status") in {"offered","full"}:
        return []
    if region==EDGE:
        if not edge.get("resolved232"):
            return []
    elif not edge.get("solved"):
        return []
    rows=[]
    for story in adv.catalogue(raw).values():
        if not story["id"].startswith(PREFIX) or story["region"]!=region:
            continue
        saved=adv.progress(raw,story["id"])
        if story.get("buffy245"):
            from app.domains.world import buffy245_stories
            if buffy245_stories.eligible(raw,story,edge):rows.append(story)
            continue
        if story.get("buffy246"):
            from app.domains.world import buffy246_stories
            if buffy246_stories.eligible(raw,story,edge):rows.append(story)
            continue
        if saved.get("stage"):
            rows.append(story); continue
        if story["id"] in {"ADV_232_VILLAGE235","ADV_232_DEVILS236"} and not settings.enable_content235236:
            continue
        from app.domains.world import marineris234w
        repeat_mar=story.get("marineris234w") and marineris234w.repeatable(story,saved)
        if not enabled() or (not repeat_mar and (saved.get("endings") or saved.get("firstSeenAt"))) or not source_ready(raw,story):
            continue
        if story.get("marineris234w"):
            from app.domains.world import marineris234w
            if not marineris234w.eligible(raw,story,edge):
                continue
        if story["id"]==key("PAY"):
            prior=adv.progress(raw,key("LAPOT"))
            # Friday after wage; once reached it remains available (including
            # missed Friday). Timestamp is the actual source ending commit.
            stamp=prior.get("endingTimes232",{}).get("E2")
            if type(stamp)!=int:
                continue
            d=datetime.fromtimestamp(stamp,timezone(timedelta(hours=3)))
            next_friday=(d+timedelta(days=(4-d.weekday())%7 or 7)).replace(hour=0,minute=0,second=0,microsecond=0)
            if datetime.now(timezone.utc)<next_friday:
                continue
        rows.append(story)
    return rows


def ready_hero(char,raw):
    from app.domains.narrative.repository_030 import restore
    try:
        # Existing resident admission recognizes old characters, but canonical
        # first-night flag cannot be inferred from an unfinished new tutorial.
        return bool({"first_night_survived","legacy_prologue_access171"} & set(restore(char).server_flags))
    except (AttributeError,TypeError,ValueError):
        return False


def mark_departure(char,raw,edge,items):
    from app.domains.world import adventure164 as adv, weather130, curse202
    pending=any(str(k).startswith(PREFIX) and row.get("stage") for k,row in (raw.get(adv.STATE) or {}).items())
    if not (enabled() or pending) or not adv.enabled() or not ready_hero(char,raw):
        return
    edge[MARK]=True
    edge[adv.MARK]=True
    edge.setdefault("adventureAir164",weather130.conditions().public())
    edge.setdefault("wounds",0)
    adv.refresh(curse202.suppress_weapon(char,items),edge)


def pin(char,raw,edge,region):
    """Actual resolved ordinary road step only. Never reroll from a GET."""
    from app.domains.world import adventure164 as adv, progression222
    if edge.get(PIN) or edge.get("sideUsed164"):
        return
    if region!=EDGE:
        old=[s for s in adv.catalogue(raw).values() if s["region"]==region and not s["id"].startswith(PREFIX)]
        if progression222.guaranteed_story(raw,region,old) or any(adv.progress(raw,s["id"]).get("stage") for s in old):
            return
    candidates=available(char,raw,edge,region)
    if not candidates:
        return
    if not any(adv.progress(raw,s["id"]).get("stage") for s in candidates):
        from app.domains.world import marineris234w
        candidates=marineris234w.admission(char,raw,candidates)
        if not candidates:return
    history=raw.setdefault(SCHED,{}).setdefault(region,{"counts":{}})
    pending=[s for s in candidates if adv.progress(raw,s["id"]).get("stage")]
    follow=[s for s in candidates if s.get("requires232")]
    wait=history.setdefault("wait",{})
    due=[s for s in follow if wait.get(s["id"],0)>=2]
    # Give pending stages first, due/least-seen continuations and new entries
    # fair rotation. No stochastic starvation or immediate repeated cue when
    # another eligible fresh story is present.
    pool=pending or due or follow or candidates
    alternative=[s for s in pool if s["id"]!=history.get("last")]
    if not alternative and not pending:
        alternative=[s for s in candidates if s["id"]!=history.get("last")]
    if alternative:
        pool=alternative
    elif not pending and history.get("last")==pool[0]["id"] and history.get("lastTurn")==raw.get("journeys",0)-1:
        return
    counts=history.setdefault("counts",{})
    found=min(pool,key=lambda s:(-wait.get(s["id"],0),counts.get(s["id"],0),s["id"]))
    sid=found["id"]
    history.update(last=sid,lastTurn=raw.get("journeys",0))
    counts[sid]=counts.get(sid,0)+1
    for s in follow:
        other=s["id"]
        wait[other]=0 if other==sid else min(3,wait.get(other,0)+1)
    edge[PIN]={"id":sid,"region":region}


def offer(char,raw,edge,region):
    pinned=edge.get(PIN) or {}
    if pinned.get("region")!=region:
        return None
    return next((s for s in available(char,raw,edge,region) if pinned.get("id")==s["id"]),None)
