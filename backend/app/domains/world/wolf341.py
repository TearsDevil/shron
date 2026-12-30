"""The author's wolf pack uses the existing ordinary-road strike/retreat loop.
The unique committed story choice starts it once; no scripted reward or second battle.
"""
from app.core.config import settings
STORY="ADV_334_A325_03"
NEXT="A325_03_AFTER"
MARK="wolf341"
NAME="Волчья стая"
def begin(edge,saved):
    if edge.get(MARK) or saved.get("wolf341"):raise ValueError("Already encountered")
    saved["wolf341"]="active"
    edge[MARK]=True;edge["foe"]=18
def settle(raw,edge,outcome):
    if not edge.pop(MARK,None):return
    row=(raw.get("roadStories164") or {}).get(STORY)
    if not row or row.get("stage")!=NEXT or row.get("wolf341")!="active":return
    row["wolf341"]=outcome
    if outcome=="victory":row["flags"]=sorted(set(row.get("flags",()))|{"FLAG_WOLF341_WIN"})
    if outcome in ("victory","retreat"):edge["adventure164"]={"id":STORY,"stage":NEXT}
def enabled():return settings.enable_author341t and settings.enable_author334t
