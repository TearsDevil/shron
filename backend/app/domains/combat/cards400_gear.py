"""V2 native gear projection. All values are from server-owned native rows."""
from app.domains.world import fate200,curse202,relic252
from . import gear_062

def project(char,items,s):
    available={str(i.id):i for i in fate200.worn_items(char,curse202.state(char),items) if not relic252.code_of(i)}
    weapon=available.get((s["sources"]["weapon"] or {}).get("uuid"))
    shield=available.get((s["sources"]["shield"] or {}).get("uuid"))
    stats=fate200.stats(weapon) if weapon else {}
    return {"family":fate200.family(weapon) if weapon else "none","shield":shield.durability if shield else 0,
            "condition":gear_062.condition(weapon) if weapon else 0,
            "strength":gear_062.bounded(stats.get("dmg_max"),36)//12,"wear_reduction":gear_062.bounded(stats.get("wear_reduction_pct"),20)}
