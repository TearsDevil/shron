"""Experimental, birth-cohort-only ordinary-road progression (SHR-QA-036).

Existing characters have no marker and retain *all* legacy admissions.
No rewards, money, gear, chapter/quest state or shared roads are changed.
"""
from app.core.config import settings

KEY = "worldProgression222"
ORDER = (
    "REG_045_BLACKWOODS", "REG_045_ROTTEN_MIRE", "REG_045_ABANDONED_GRAVEYARD",
    "REG_045_DEAD_VILLAGE", "REG_045_STONE_MEZHA", "REG_045_DROWNED_MILL",
    "REG_045_SHATTERED_IDOL_SHRINE", "REG_045_ROOT_RIFT",
)

# Explicit editorial specification; no multi-region chain or unique NPC
# is mandatory. An authored, observed terminal ending is enough.
LOCAL = dict(zip(ORDER, (
    ("ADV_164_05_LAST_FIRE", "ADV_164_11_AXE"),
    ("ADV_164_10_REEDS",),
    ("ADV_164_03_LIVING_FUNERAL", "ADV_164_07_DEAD_DOUBLE"),
    ("ADV_164_01_EXTRA_SEAT", "ADV_164_02_NAMING_WELL"),
    ("ADV_164_04_EYES_MERCHANT", "ADV_164_06_HONEY_APIARY", "ADV_164_08_GALLOWS_HOARD"),
    ("ADV_164_09_FLOUR",),
    ("ADV_164_13_THAW",),
    ("ADV_164_12_ECHO",),
)))


def configured():
    # The 225 opt-in remains isolated by default. 228 permits a bound new
    # world only: the transaction fence validates the real database marker,
    # epoch, active state and non-owner role before any read or write.
    # An unbound production environment can never enroll a cohort here.
    if not settings.enable_world_progression222:
        return False
    from sqlalchemy.engine import make_url
    from app.core import campaign228
    from app.domains.world import mire063, ridge067
    url = make_url(settings.database_url)
    world = campaign228.configured()
    scope = mire063.binding_scope(url)
    if scope == "live":
        chapter_modes = bool(world and settings.enable_mire063_live and settings.enable_ridge067
            and settings.enable_ridge067_live and settings.ridge067_mode=="on"
            and settings.mire063_mode=="on")
    else:
        chapter_modes = (scope == "isolated" and ridge067.isolated(url)
                         and settings.mire063_mode == "on")
    return chapter_modes and all(getattr(settings, key, False) for key in (
        "enable_world_progression222", "enable_adventure164", "five_sparks153_enabled",
        "enable_grave173", "enable_floor172", "enable_floor174", "enable_memory175",
        "enable_floor176", "enable_starosta177", "enable_shrine178", "enable_leshy179",
        "enable_leshy179_art_ready", "enable_rune193",
    ))


CONFLICT363 = {ORDER[0]: ("ADV_364_FOREST", {"END_364_FOREST_PEACE","END_364_FOREST_WIN"}),
               ORDER[3]: ("ADV_364_VILLAGE", {"END_364_VILLAGE_PEACE","END_364_VILLAGE_WIN"}),
               ORDER[5]: ("ADV_364_MILL", {"END_364_MILL_PEACE","END_364_MILL_WIN"})}

def pilot(raw):return enrolled(raw) and raw[KEY].get("rule363")==1

def pilot_available():
    # No new pilot enrollment in any production binding, even if a flag is accidentally set.
    if not (settings.enable_regional363 and settings.enable_author364t):return False
    from sqlalchemy.engine import make_url
    from app.domains.world import mire063,author323t
    if mire063.binding_scope(make_url(settings.database_url))!="isolated":return False
    return all(k in author323t.load(364) for k,_ in CONFLICT363.values())

def new_narrative():
    if not configured():return None
    state={"v":1,"explored":[],"admitted":[]}
    if pilot_available():state["rule363"]=1
    return {KEY:state}



def enrolled(raw):
    state = raw.get(KEY)
    return isinstance(state, dict) and state.get("v") == 1


def active(raw):
    return enrolled(raw) and configured()


def admit(raw, region):
    if enrolled(raw) and region in ORDER:
        state = raw[KEY]
        state["admitted"] = sorted(set(state.get("admitted", ())) | {region})


def record_full_route(raw, edge):
    if not enrolled(raw):
        return
    # Origin is pinned at the accepted server departure, never client input.
    region = edge.get("origin222")
    # Preserve the native long-format crossings, but credit the starting
    # territory only if at least a full short-route quota was truly resolved
    # there. Other regions' resolutions or mid-journey combat cannot mint it.
    if region in ORDER and edge.get("originSolved225",0) >= 3:
        state = raw[KEY]
        state["explored"] = sorted(set(state.get("explored", ())) | {region})


def missing_stories(raw, region):
    from app.domains.world import adventure164
    missing = []
    for story_id in LOCAL.get(region, ()):
        story = adventure164.catalogue(raw)[story_id]
        valid = {e["id"] for e in story["endings"]}
        actual = set(adventure164.progress(raw, story_id).get("endings", ()))
        if not valid.intersection(actual):
            missing.append(story_id)
    if pilot(raw) and len(missing)<len(LOCAL.get(region,())):return []
    return missing

def conflict_done(raw,region):
    if not pilot(raw) or region not in CONFLICT363:return True
    sid,valid=CONFLICT363[region]
    return bool(valid & set((raw.get("roadStories164") or {}).get(sid,{}).get("endings",())))

def local_complete(raw, region):
    return region in raw[KEY].get("explored", ()) and not missing_stories(raw, region) and conflict_done(raw,region)


def chapter_requirements(raw, index):
    # These are native authoritative facts, not rewards/inventory heuristics.
    # Corresponding story expeditions remain native independent entrances.
    from app.domains.world import floor172, floor174, grave173, ridge067, starosta177, leshy179
    if index == 2:
        ridge = raw.get(ridge067.KEY) or {}
        floor = floor172.personal(raw)
        return (floor172.eligible(raw) and floor["ledger"] and floor["reported"]
                and floor["decision"] in floor172.DECISIONS
                and ridge.get("step") == "complete" and ridge.get("rewardGranted") is True
                and ridge.get("bossDefeated") is True and ridge.get("choice") in ridge067.DECISIONS)
    if index == 3:
        floor = floor174.personal(raw)
        return (grave173.complete(grave173.saved(raw)) and floor["produced"] and floor["reported"]
                and floor["decision"] in floor174.DECISIONS)
    if index == 5:
        return starosta177.complete(starosta177.saved(raw))
    if index == 7:
        return leshy179.complete(leshy179.saved(raw))
    return True


def lock(raw, region):
    if not active(raw) or region not in ORDER:
        return ""
    # Authorization already earned via a prior actual departure is monotonic,
    # including trips started during an operator disable/re-enable.
    if region in raw[KEY].get("admitted", ()):
        return ""
    index = ORDER.index(region)
    if index == 0:
        return ""
    if raw.get("road_count",0) < 2:
        return "Продолжи исследование леса"
    prior = ORDER[index - 1]
    if not local_complete(raw, prior):
        return "Заверши исследование открытых троп"
    # Require all earlier gates, not just a locally edited final flag.
    if any(not local_complete(raw, before) for before in ORDER[:index]):
        return "Заверши исследование открытых троп"
    if not all(chapter_requirements(raw, n) for n in range(1, index + 1)):
        return "Продолжи расследование у очага"
    return ""


TRACE_EVENTS = {
    ORDER[2]: "EVT_045_AG_03",
    ORDER[4]: "EVT_045_SM_01",
}
TRACE_FLAGS = {"FLAG_045_GRAVEYARD_CLUE_FOUND", "FLAG_045_MEZHA_CLUE_FOUND"}


def trace_event(raw, region, candidates):
    """Surface the existing trace encounter while its witness is missing.
    Its authored choices, tool prices and consequences remain unchanged.
    """
    if not active(raw) or TRACE_FLAGS.intersection(raw.get("road_flags", ())):
        return None
    return next((ev for ev in candidates if ev["id"] == TRACE_EVENTS.get(region)), None)


def guaranteed_story(raw, region, candidates):
    if not active(raw):
        return None
    missing = set(missing_stories(raw, region))
    if not missing and pilot(raw) and not conflict_done(raw,region):
        missing={CONFLICT363[region][0]}
    return next((s for s in candidates if s["id"] in missing), None)


def ordinary_goal(raw, region):
    if not active(raw) or region not in ORDER or local_complete(raw, region):
        return ""
    if pilot(raw):return "Заверши полный маршрут, хотя бы одно местное предание и разберись с замеченной угрозой. К оставленной встрече можно вернуться."
    # Only mention a title once the chronicle has actually recorded it.
    from app.domains.world import adventure164
    missing = missing_stories(raw, region)
    if region not in raw[KEY].get("explored", ()):
        return "Пройди местную тропу до конца и вернись к очагу."
    for sid in missing:
        if adventure164.progress(raw, sid).get("firstSeenAt"):
            title = adventure164.catalogue(raw)[sid]["title"]
            return f"Тропа пройдена. Вернись в эту местность и доведи до развязки предание «{title}»."
    return "Тропа пройдена. В следующей вылазке присмотрись к местным встречам — здесь осталось нераскрытое предание."


# Existing regional names and IDs are immutable engine keys. Visibility is
# derived from this cohort's own authoritative route/campaign receipts.
TRAIL_REGION = {"overgrown_edge": ORDER[0], "rotting_marsh": ORDER[1],
                "burnt_graveyard": ORDER[2], "ancient_sanctum": ORDER[6]}


def known(raw, region):
    from app.domains.world import expedition
    r = next((r for r in expedition.regions if r["id"] == region), None)
    return r is not None and not expedition.lock(raw,r)


def known_trails(raw):
    return [trail for trail, region in TRAIL_REGION.items() if known(raw, region)]


def story_known(raw, region):
    # Narrow personal entrances from authoritative chapter receipts only.
    from app.domains.world import grave173, memory175, starosta177, shrine178, leshy179, rune193
    return any(m.REGION == region and m.entry(raw) for m in
               (grave173, memory175, starosta177, shrine178, leshy179, rune193))


def local_purpose(region):
    return dict(zip(ORDER, (
        "Осмотрись, собери лесные припасы и разбери местные истории.",
        "Исследуй затопленные тропы и следы на гати.",
        "Поищи старые межевые следы и материалы для ремесла.",
        "Обыщи покинутые дворы ради припасов для шитья и ремонта.",
        "Исследуй старые межевые знаки и насечки на камнях.",
        "Поищи металл и крепкую древесину в затопленных развалинах.",
        "Исследуй каменное основание и старые межевые знаки.",
        "Проверь, что скрывается под корнями.",
    )))[region]


def chapter_available(raw, region, key):
    raw = raw or {}
    return not active(raw) or bool(raw.get(key)) or known(raw, region)


def next_local_goal(raw):
    """Explain only the earliest known incomplete prerequisite."""
    if not active(raw):
        return None
    for region in ORDER:
        if known(raw,region) and not local_complete(raw,region):
            return region, ordinary_goal(raw,region)
        if not known(raw,region):
            break
    if not TRACE_FLAGS.intersection(raw.get("road_flags",())) and known(raw,ORDER[2]):
        return ORDER[2], "Осмотри старые межевые следы; пригодятся сухие сучья."
    return None
