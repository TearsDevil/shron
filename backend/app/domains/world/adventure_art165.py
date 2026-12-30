"""Presentation-only SHR-ART-069, 070 and 195.

The scene selector receives only the current server-admitted stage and flags.
The receipt selector derives from a committed 163 receipt; no new persistent
field, reward, roll, or transition. In particular, a filename is not a
discovery: the DEPTH painting contains a visible ghost face, and the cellar,
cache and medallion paintings reveal objects.
"""
ONE = "ADV_164_01_EXTRA_SEAT"
TWO = "ADV_164_02_NAMING_WELL"
ROOT = "/assets/069-adventures/"
HUT = "069_01_01_FOREST_HUT"
SUPPER = "069_01_02_SUPPER"
BUCKLE = "069_01_03_BUCKLE"
CELLAR = "069_01_04_CELLAR"
ESCAPE = "069_01_05_ESCAPE"
SECRET = "069_01_06_SECRET"
WELL = "069_02_01_WELL"
DEPTH = "069_02_02_DEPTH"
VOICE = "069_02_03_VOICE"
ROPE = "069_02_04_ROPE"
SHADOW = "069_02_05_SHADOW"
MEDALLION = "069_02_06_MEDALLION"
ART = {
    HUT: ("fog",),
    SUPPER: ("candle", "stove", "dust"),
    BUCKLE: ("dust", "stove"),
    CELLAR: ("candle", "dust"),
    ESCAPE: ("fog",),
    SECRET: ("candle", "dust"),
    WELL: ("fog",),
    DEPTH: ("water", "apparition"),
    VOICE: ("fog",),
    ROPE: ("dust", "fog"),
    SHADOW: ("fog", "apparition"),
    MEDALLION: ("dust",),
}
ONE_SCENES = {
    "S01": HUT,      # Establish the exterior, then the accepted choice's supper/buckle.
    "S02": SUPPER, "S03": SUPPER, "S04": SUPPER,
    "S05": CELLAR, "S06": CELLAR,  # Explicit capture; the hatch is now discovered.
    "S07": HUT, "S08": ESCAPE, "S09": ESCAPE,
    "S10": CELLAR,   # Only here the scene text explicitly names the opened storage.
}
TWO_SCENES = {
    "S01": WELL, "S02": VOICE, "S03": ROPE, "S04": ROPE, "S05": ROPE,
    "S06": SHADOW, "S07": VOICE, "S08": WELL, "S09": SHADOW, "S10": WELL,
}
# SHR-ART-070: two accepted establishing illustrations per story. Files
# depict facts of S01/S02, not a later reward, enemy, solution or ending.
ROOT070 = "/assets/070-adventures/"
THREE = "ADV_164_03_LIVING_FUNERAL"
FOUR = "ADV_164_04_EYES_MERCHANT"
FIVE = "ADV_164_05_LAST_FIRE"
SIX = "ADV_164_06_HONEY_APIARY"
SEVEN = "ADV_164_07_DEAD_DOUBLE"
EIGHT = "ADV_164_08_GALLOWS_HOARD"
PROCESSION = "070_03_01_PROCESSION"
CONTRACT = "070_03_02_CONTRACT"
MERCHANT = "070_04_01_MERCHANT"
GOODS = "070_04_02_GOODS"
CAMP = "070_05_01_CAMP"
BOOTS = "070_05_02_BOOTS"
APIARY = "070_06_01_APIARY"
DIARY = "070_06_02_DIARY"
DOUBLE = "070_07_01_DOUBLE"
MEMORY = "070_07_02_MEMORY"
CROSSROADS = "070_08_01_CROSSROADS"
EVIDENCE = "070_08_02_EVIDENCE"
BURIED_ALIVE = "070_03_03_BURIED_ALIVE"
SOUL_DRAINED = "070_04_03_SOUL_DRAINED"
FORGOTTEN = "070_05_03_FORGOTTEN"
ETERNAL_WORK = "070_06_03_ETERNAL_WORK"
BURIED_BY_SELF = "070_07_03_BURIED_BY_SELF"
CURSED_RING = "070_08_03_CURSED_RING"
ART070 = {
    BURIED_ALIVE: ("dust",), SOUL_DRAINED: ("fog",),
    FORGOTTEN: ("fog",), ETERNAL_WORK: ("candle", "dust"),
    BURIED_BY_SELF: ("fog",), CURSED_RING: ("fog",),
    PROCESSION: ("fog",), CONTRACT: ("fog",),
    MERCHANT: ("stove", "fog"), GOODS: ("stove",),
    CAMP: ("stove",), BOOTS: ("stove",),
    APIARY: ("snow",), DIARY: ("candle", "dust"),
    DOUBLE: ("fog",), MEMORY: ("fog",),
    CROSSROADS: ("fog",), EVIDENCE: ("fog",),
}
# Later scenes receive only context-neutral reuses compatible with EVERY
# incoming path. E.g. no whole processional tableau after the coffin opens,
# no goods after a trade, no hanged bodies after burial, no jackpot picture.
SCENES070 = {
    THREE: {"S01": PROCESSION, "S02": CONTRACT, "S03": PROCESSION},
    FOUR: {"S01": MERCHANT, "S02": GOODS, "S03": MERCHANT},
    FIVE: {"S01": CAMP, "S02": BOOTS, "S03": CAMP, "S05": CAMP},
    SIX: {"S01": APIARY, "S02": DIARY, "S03": APIARY, "S04": DIARY},
    SEVEN: {"S01": DOUBLE, "S02": MEMORY},
    EIGHT: {"S01": CROSSROADS, "S02": EVIDENCE, "S05": CROSSROADS},
}
# Only receipts for actions that still take place at the pictured setting.
# In particular no outcome changes to the next scene's image before its
# actual admission, and no illustration implies a unique item was awarded.
RECEIPTS070 = {
    THREE: {"S01": {"C01_B", "C01_C"}, "S02": {"C02_B"}},
    FOUR: {"S01": {"C01_A", "C01_C"}, "S02": {"C02_A", "C02_C"}},
    FIVE: {"S01": {"C01_A", "C01_B", "C01_D"}, "S02": {"C02_A", "C02_D"}},
    SIX: {"S01": {"C01_B", "C01_C"}, "S02": {"C02_A", "C02_D"}},
    SEVEN: {"S01": {"C01_A", "C01_B"}, "S02": {"C02_A", "C02_B", "C02_C"}},
    EIGHT: {"S01": {"C01_A", "C01_B"}, "S02": {"C02_A", "C02_B", "C02_D"}},
}

# R2 is receipt-only. The same ending may be reachable via very different
# events, so exact stage/action pairs from the accepted art contract matter.
# Only LOST has an expressly ending-wide illustration (the common epilogue).
FINAL070 = {
    (THREE, "S05", "C05_C", "END_164_03_BURIED_ALIVE"): BURIED_ALIVE,
    (FOUR, "S05", "C05_C", "END_164_04_SOUL_DRAINED"): SOUL_DRAINED,
    (SIX, "S05", "C05_D", "END_164_06_HIVE"): ETERNAL_WORK,
    (SEVEN, "S04", "C04_D", "END_164_07_BURIED_BY_SELF"): BURIED_BY_SELF,
    (EIGHT, "S09", "C09_D", "END_164_08_CURSED_HOARD"): CURSED_RING,
}
# SHR-ART-195: only supplied scenes, and only after every visible discovery
# has actually been admitted. HANDS shows two hands/rings (S07, not S05).
# WOODCUTTER shows the white dog (S03 after C01_B, not S01).
# OVERCOAT also shows the dog, so S05 requires that prior choice; S08 names
# the dog itself. R2 adds three admitted scenes and five receipt-only epilogues.
ROOT195 = "/assets/195-adventures/"
FLOUR195 = "ADV_164_09_FLOUR"
REEDS195 = "ADV_164_10_REEDS"
AXE195 = "ADV_164_11_AXE"
ECHO195 = "ADV_164_12_ECHO"
THAW195 = "ADV_164_13_THAW"
WOODCUTTER195 = "195_11_01_WOODCUTTER"
OVERCOAT195 = "195_11_02_OVERCOAT"
ART195 = {
    "195_09_01_MILL": ("water", "fog"),
    "195_09_02_SCALES": ("candle", "dust"),
    "195_10_01_REEDS": ("water", "fog"),
    "195_10_02_HANDS": ("water",),
    WOODCUTTER195: ("fog",),
    OVERCOAT195: ("fog",),
    "195_12_01_WINCH": ("fog", "candle"),
    "195_12_02_BELTS": ("fog",),
    "195_13_01_SUMMER_SNOW": ("snow",),
    "195_13_02_CUSTOMER": ("snow",),
    "195_09_END_FULL_PAYMENT": ("water", "dust"),
    "195_10_END_THIRD_REED": ("water", "fog"),
    "195_11_END_PAYDAY": ("fog",),
    "195_12_END_LEFT_HANDED": ("fog",),
    "195_13_END_ONE_SUMMER": ("candle",),

}
SCENES195 = {
    FLOUR195: {"S01": "195_09_01_MILL", "S05": "195_09_02_SCALES"},
    REEDS195: {"S01": "195_10_01_REEDS", "S07": "195_10_02_HANDS"},
    AXE195: {"S03": WOODCUTTER195, "S08": OVERCOAT195},
    ECHO195: {"S01": "195_12_01_WINCH", "S05": "195_12_02_BELTS"},
    THAW195: {"S01": "195_13_01_SUMMER_SNOW", "S04": "195_13_02_CUSTOMER"},
}

# Ending-wide illustrations depict the common authored epilogue for every
# terminal path to that exact ID. Require the committed receipt marker, not
# a merely selected/available choice, nor past discoveries.
FINAL195 = {
    (FLOUR195, "END_164_09_D"): "195_09_END_FULL_PAYMENT",
    (REEDS195, "END_164_10_D"): "195_10_END_THIRD_REED",
    (AXE195, "END_164_11_J"): "195_11_END_PAYDAY",
    (ECHO195, "END_164_12_J"): "195_12_END_LEFT_HANDED",
    (THAW195, "END_164_13_J"): "195_13_END_ONE_SUMMER",
}

# S07 may also be reached by breaking open the chest, without seeing any ghost.
SHADOW_SEEN = frozenset({"FLAG_164_02_SHADOW_HOSTILE", "FLAG_164_02_STRUCK_MIST"})


def descriptor(key):
    if key in ART195:
        return {"src": ROOT195 + key + ".webp", "effects": list(ART195[key])}
    if key in ART070:
        return {"src": ROOT070 + key + ".webp", "effects": list(ART070[key])}
    return {"src": ROOT + key + ".webp", "effects": list(ART[key])} if key else None


# 227: reuse only establishing art at a location the character has
# actually reached. No picture of a prize, ghost or future outcome. New
# interior scenes use the normal neutral story backdrop pending dedicated art.
LONG227 = {
    TWO: {"L227_02_11": ROPE},
    FOUR: {"L227_04_08": MERCHANT},
    FLOUR195: {"L227_09_05": "195_09_01_MILL", "L227_09_10": "195_09_01_MILL"},
    ECHO195: {"L227_12_14": "195_12_01_WINCH"},
    THAW195: {"L227_13_07": "195_13_01_SUMMER_SNOW"},
}


# 285T visual continuity: establishing frames were already witnessed in
# the S01 encounter. No finale, revealing hands/dog or newly found item.
DEPTH284_ART = {
    (FIVE, "X284_FIRE_01"): CAMP,
    (REEDS195, "X284_REEDS_01"): "195_10_01_REEDS",
    (ECHO195, "X284_ECHO_01"): "195_12_01_WINCH",
    (THAW195, "X284_THAW_01"): "195_13_01_SUMMER_SNOW",
}


# 288: only already witnessed setting or object, never an ending-specific
# frame. Funeral at the bench is intentionally left to the old neutral art.
DEPTH288_ART = {
    (ONE, "X288_SEAT_01"): SUPPER,
    (SIX, "X288_HONEY_01"): APIARY,
    (SIX, "X288_HONEY_06"): DIARY,
    (FOUR, "X288_MERCH_01"): MERCHANT,
    (SEVEN, "X288_DOUBLE_01"): DOUBLE,
    (EIGHT, "X288_HOARD_01"): CROSSROADS,
}


def scene_key(story_id, stage, flags=(), decisions=()):
    if key:=DEPTH288_ART.get((story_id,stage)):
        return key
    if key:=DEPTH284_ART.get((story_id,stage)):
        return key
    if isinstance(stage, str) and stage.startswith("L227_"):
        return LONG227.get(story_id, {}).get(stage)
    if story_id == ONE:
        return ONE_SCENES.get(stage)
    if story_id == TWO:
        if stage == "S07" and SHADOW_SEEN.intersection(flags):
            return DEPTH
        return TWO_SCENES.get(stage)
    if story_id == AXE195 and stage == "S05":
        dog_seen = any(d.get("stageId") == "S01" and d.get("choiceId") == "C01_B" for d in decisions)
        return OVERCOAT195 if dog_seen else None
    if story_id in SCENES195:
        return SCENES195[story_id].get(stage)
    return SCENES070.get(story_id, {}).get(stage)


# 234W: four reviewed establishing stills. Only exact current scene, no reward
# art and no branch inference. Separate private directory leaves the accepted
# road233 release packaging untouched.
STILLS234W = {
    (TWO, "L227_02_01"): "L227_02_01",
    (FLOUR195, "L227_09_01"): "L227_09_01",
    (ECHO195, "L227_12_02"): "L227_12_02",
    (THAW195, "L227_13_03"): "L227_13_03",
}


def scene(story_id, stage, flags=(), decisions=()):
    if image := STILLS234W.get((story_id, stage)):
        return {"src": "/assets/storyaudit234w-private/" + image + ".webp", "effects": []}
    return descriptor(scene_key(story_id, stage, flags, decisions))


def fresh_find(receipt):
    """Only real positive loot/inventory changes, not interpretive prose."""
    return any(row.get("kind") in {"bag", "inventory"} and row.get("delta", 0) > 0
               for row in receipt.get("changes", ()))


def result_key(story_id, stage, action_id, ending, receipt):
    # The result is projected only if the matching authoritative receipt exists.
    # A jackpot picture specifically requires confirmed material/item change.
    if story_id == ONE:
        if action_id == "C01_A":
            return BUCKLE
        if stage == "S01":
            return SUPPER
        if ending == "END_164_01_JACKPOT_RECIPE" and fresh_find(receipt):
            return SECRET
        if action_id in {"C04_C", "C06_A", "C06_B", "C07_A", "C07_B", "C07_C"}:
            return ESCAPE
        if stage == "S03":
            # Lifting one floorboard is not the wide-open hatch in the painting.
            return HUT if action_id == "C03_C" else SUPPER
        return ONE_SCENES.get(stage)
    if story_id == TWO:
        if ending == "END_164_02_JACKPOT_TROPHY" and fresh_find(receipt):
            return MEDALLION
        if action_id in {"C06_B", "C06_D"}:
            # The figure was explicitly present in S06 before this choice.
            return DEPTH
        if stage == "S01" and action_id in {"C01_A", "C01_B", "C01_C"}:
            # The DEPTH illustration has a full face. A heard voice or fleeting
            # shape is not the later confirmed apparition, so use VOICE here.
            return VOICE
        return TWO_SCENES.get(stage)
    if ending and receipt.get("endingId") == ending:
        if final := FINAL195.get((story_id, ending)):
            return final
    if final := FINAL070.get((story_id, stage, action_id, ending)):
        return final
    if story_id == FIVE and ending == "END_164_05_LOST":
        return FORGOTTEN
    if not ending and action_id in RECEIPTS070.get(story_id, {}).get(stage, ()):
        return SCENES070[story_id][stage]
    return None


def project_receipt(receipt):
    """Copy only when decorating known 163 adventure results; never mutate."""
    if not isinstance(receipt, dict):
        return receipt
    event_id=receipt.get("eventId")
    if not isinstance(event_id,str):
        return receipt
    from app.domains.world import relic_art257
    if relic_art := relic_art257.result(receipt):
        return {**receipt,"art165":relic_art}
    story_id, sep, stage = event_id.partition(":")
    from app.domains.world import adventure_art239, adventure_art243, buffy245_stories, buffy246_stories
    if sep and buffy245_stories.is_story(story_id):
        if still:=buffy245_stories.result_art(story_id,stage,receipt):
            return {**receipt,"art165":{"src":still,"effects":[],"roadScene":True}}
        return receipt
    if sep and buffy246_stories.is_story(story_id):
        if still:=buffy246_stories.result_art(story_id,stage,receipt):
            return {**receipt,"art165":{"src":still,"effects":[],"roadScene":True}}
        return receipt
    if sep and story_id == adventure_art239.DEVILS and receipt.get("endingId"):
        from app.domains.world import content235236
        source = content235236.manuscript().get(stage, {})
        selected = next((c for c in source.get("choices", ()) if c["label"] == receipt.get("choice")), None)
        if selected:
            if accepted_still := (adventure_art243.result(story_id, stage, selected["id"], receipt["endingId"])
                                  or adventure_art239.result(story_id, stage, selected["id"], receipt["endingId"])):
                return {**receipt, "art165": {"src": accepted_still, "effects": [], "roadScene": True}}
        return receipt
    if not sep or story_id not in {ONE, TWO, *SCENES070, *SCENES195}:
        return receipt
    from app.domains.world import adventure164
    story=adventure164.catalogue().get(story_id)
    current=next((s for s in (story or {}).get("scenes", []) if s["id"]==stage),None)
    if not current:
        return receipt
    choice=next((c for c in current["choices"] if c["label"]==receipt.get("choice")),None)
    if not choice:
        return receipt
    art=descriptor(result_key(story_id,stage,choice["id"],choice["ending_id"],receipt))
    return {**receipt,"art165": art} if art else receipt
