"""Only actual accepted case evidence or paid, named roof visit unlock secrets."""
from app.core.config import settings
STATE="roadStories164"
CASE="ADV_349_SAVKA_CASE"
ROOFER="ADV_349_ROOFER"
VISIT="rooferVisit349"
def invited(raw):
    h=(raw.get(STATE,{}).get("ADV_355_CAMPAIGN") or {})
    return ((raw.get(STATE,{}).get(ROOFER) or {}).get("lastEnding")=="R349_AGREED" or h.get("lastEnding")=="END_355_DELEGATE") and not raw.get(VISIT)
def eligible(raw,story,edge):
    key=story["id"]
    if key=="ADV_349_SECRET_04":
        case=raw.get(STATE,{}).get(CASE) or {}
        return case.get("lastEnding")=="S349_ACQUITTED" and {"FLAG_SAVKA_ACQUITTED","FLAG_SAVKA_BOARD"}<=set(case.get("lastFlags227",()))
    if key=="ADV_349_SECRET_05":
        return bool(raw.get(VISIT,{}).get("completed"))
    if key==ROOFER:
        from app.domains.world import tikhovodie268_region as region
        return region.admitted(raw,edge)
    return True
