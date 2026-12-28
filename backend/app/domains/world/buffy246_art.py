"""Approved presentation only. Author scene IDs, not text or guesses.
This module is pure: it never changes the graph, inventory, effects or memory.
"""
ROOT = "/assets/buffy246/"
HOUSE = "ADV_232_BUFFY_HOUSE"
COURT = "ADV_232_BUFFY_COURT"
TRADE = "ADV_232_BUFFY_TRADE"
NINTH = "ADV_232_BUFFY_NINTH"
MAR_SEA = "ADV_232_BUFFY_MAR_SEA"

PORTRAITS = {
    "kuzmich": "Кузьмич", "ustinya": "Устинья", "pustodom": "Пустодом",
    "pelageya": "Пелагея", "savva": "Савва", "mouse-lawyer": "Мышь-стряпчая",
    "luka": "Лука", "tikhon": "Тихон", "ulyana": "Ульяна",
}
# The person is physically introduced/current in these exact authored scenes.
SCENES = {
    HOUSE: {"N5":"kuzmich","N6":"kuzmich","N13":"kuzmich","N14":"kuzmich"},
    COURT: {"N8":"savva","N9":"savva","N12":"savva","N13":"savva",
            "N15":"mouse-lawyer","N16":"mouse-lawyer","N17":"mouse-lawyer"},
    TRADE: {"N31":"mouse-lawyer"},
    NINTH: {"N3":"pelageya","N4":"pelageya"},
    MAR_SEA: {f"N{i}":"luka" for i in range(5,10)},
}

def _portrait(key):
    if key not in PORTRAITS:return None
    return {"src":ROOT+"npc-"+key+".webp","name":PORTRAITS[key]}

def portrait(story_id,stage,saved):
    local=(saved or {}).get("buffy245State") or {}
    # Node N7 only exposes an eye in the wall, so never depict Ustinya then.
    # N14 is Pustodom in his true face ONLY after N13's explicit removal.
    if story_id==HOUSE:
        if stage=="N14" and local.get("уголь",0)>0:return _portrait("pustodom")
        if stage=="N15" and local.get("свобода",0)>0:return _portrait("ustinya")
    return _portrait(SCENES.get(story_id,{}).get(stage))

def motif(story_id,stage,saved):
    # The exact current text of N11 mentions all nine loops. Do not depict
    # the thread in other scenes, never turn it into a transferable item.
    if story_id==NINTH and stage=="N11":
        return {"src":ROOT+"golden-thread-r2.webp","label":"Золотая нить с девятью узлами"}
    return None

def night_portrait(index):
    """Zero-based native Seven Nights index, only the present named guest."""
    if type(index) is not int:return None
    return _portrait({0:"ulyana",1:"tikhon",3:"tikhon",4:"ulyana"}.get(index))

# 247 stills are current-scene only. Preserve the existing regional art as the
# fallback; do not attach a new painting to a future or already committed end.
SCENES247 = {
    COURT: {"N0":"COURT_SUMMONS", "N1":"COURT_SUMMONS",
            "N4":"COURT_BRIDGE_DRY", "N5":"COURT_BRIDGE_DRY"},
    HOUSE: {"N7":"ROOT_BEAM"},
    # The market context applies only at the stall/podium. No icehouse,
    # courtyard/child, departure, or final reveal; never resurrect Felix.
    TRADE: {f"N{i}":"FELIX_MARKET_NEUTRAL" for i in (23,24,25,26,29)},
}

def scene247(story_id,stage,raw,*,interrupted=False):
    if interrupted:return None
    still=SCENES247.get(story_id,{}).get(stage)
    if not still:return None
    if story_id==TRADE:
        from app.domains.world import felix212
        if raw is None or felix212.read(raw)["dead"]:return None
    return ROOT+"BUFFY_245_"+still+".webp"
