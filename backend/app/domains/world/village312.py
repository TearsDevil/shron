"""Immutable author continuation and local witness/obligation projections.
Author evidence is derived only from accepted action IDs, never client flags.
"""
from functools import lru_cache
import json
from app.core.config import settings
from app.domains.world import village301

@lru_cache(maxsize=1)
def edition():
    return json.loads((settings.game_data_dir/"village309_late.json").read_text(encoding="utf8"))

def limit(raw=None):
    if settings.app_env.strip().lower()=='production':return 120 if village301.enabled(raw) else 36
    if not (village301.enabled() and settings.enable_village312):return 36
    if not settings.enable_village313:return 62
    return 120 if settings.enable_village314 else 84

# Explicit tasks only; local props are not fabricated global item rows.
LOCAL={
 "DV-037.R309-02":(2,None,""),"DV-037.R309-04":(3,None,""),
 "DV-039.R309-02":(2,None,""),"DV-041.R309-04":(2,None,""),
 "DV-046.R309-03":(3,None,""),"DV-047.R309-03":(3,None,""),
 "DV-048.R309-02":(1,None,""),"DV-049.R309-01":(3,None,""),
 "DV-049.R309-02":(3,None,""),"DV-049.R309-03":(3,None,""),
 "DV-051.R309-02":(5,None,""),"DV-051.R309-03":(3,None,""),
 "DV-055.R309-01":(3,"smith",""),"DV-055.R309-02":(2,None,""),
 "DV-056.R309-03":(4,None,""),"DV-056.R309-04":(2,None,""),
 "DV-057.R309-03":(2,None,""),"DV-058.R309-03":(2,None,""),
}
# Actual accepted local relations (not global NPC IDs or inferred kinship).
REL={"DV-039.R309-02":("rescued_guest","sheltered"),
     "DV-042.R309-01":("darya","consent_to_remembrance"),
     "DV-042.R309-02":("darya","false_answer"),
     "DV-047.R309-01":("agafya","recognized_son"),
     "DV-047.R309-02":("agafya","recognized_son"),
     "DV-056.R309-02":("groom","wedding_message")}
def record(raw,ledger,action):
    state=ledger.setdefault("village309",{"relations":{},"obligations":{}})
    if action in REL:
        npc,event=REL[action];state["relations"].setdefault(npc,[]).append(event)
    if action=="DV-056.R309-02" and ledger["obligations"].get("wedding",{}).get("status")=="accepted":
        ledger["obligations"]["wedding"].update(status="fulfilled",resolution=action)
    from app.domains.world import village313
    village313.record(state,action)
    from app.domains.world import village314
    village314.record(state,ledger,action)
    if action=="DV-039.R309-01":
        state["obligations"]["shelter_rotation"]={"action":action,"status":"accepted"}

def prose(node,facts,text):
    if node==39 and "cutbelt" in facts:return "«Ты меня спас. Теперь уж не бросишь, правда?» Спасённый кивает на дверь. За ней скрипят полозья."
    if node==47 and "seam" in facts:text+=" Из рукава торчит тот самый косой шов."
    from app.domains.world import village314
    return village314.prose(node,facts,text)
