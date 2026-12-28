"""Private 253/255 paintings: only the current native relic scene or a committed 163 receipt.
The existing story/receipt is authoritative; this module neither writes state nor rolls outcomes.
"""
ROOT = "/assets/relic-story257-private/"
OFFER = {
    "250_axe": "253_widow_yard",
    "250_shield": "253_cemetery_gate",
    "250_boots": "253_boots_causeway",
    "250_ward": "253_amber_home",
}
STORY = {
    "250_axe": "253_dead_queue",
    "250_boots": "253_sleeping_postman",
    "250_ward": "255_empty_hearth",
}
BRANCH = {("250_ward", "a"): "253_domovoi_family"}
FINALS = {
    ("250_axe", "a", "free"): "253_last_supper",
    ("250_axe", "b", "free"): "255_last_guest",
    ("250_boots", "a", "free"): "255_postman_return",
    ("250_boots", "b", "free"): "253_letter_road",
}
# No generic final/branch reuse for an unillustrated outcome: its region fallback
# remains available. Keeping an introductory image of the found object after
# acquisition would falsely show it still there.
def descriptor(name):
    return {"src": ROOT + name + ".webp", "effects": [], "roadScene": True} if name else None

def scene(code, kind, phase=None, branch=None):
    if kind == "offer":
        return descriptor(OFFER.get(code))
    if kind != "story":
        return None
    if phase == "scene":
        return descriptor(STORY.get(code))
    if phase == "choice":
        return descriptor(BRANCH.get((code, branch)) or ("253_dead_queue" if code=="250_axe" else None))
    return None

def result(receipt):
    """Derive only from the actual authored terminal prose + exact accepted action.
    No new persistent metadata, no client-chosen filename, no speculative scene.
    """
    from app.domains.world import relic252
    code=receipt.get("eventId")
    text=receipt.get("text")
    if not isinstance(text,str) or not isinstance(code,str) or code not in relic252.DATA:
        return None
    d=relic252.DATA[code]
    for (item,branch,end),art in FINALS.items():
        idx=0 if end=="free" else 1
        if item==code and receipt.get("choice")==d["end"][idx]:
            committed=d["paths"][branch][2 if end=="free" else 3]
            # The resolver appends its definitive phase sentence, before any
            # extra measured result. Old valid receipts remain replayable.
            suffix=" Реликвия очищена: часть силы ушла навсегда." if end=="free" else " Реликвия сохраняет силу и цену при ношении."
            if text.startswith(committed+suffix):
                return descriptor(art)
    return None
