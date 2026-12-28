"""Night raid seal: one voluntary exact-UUID consent, one paid native strike/ward."""
from app.core.config import settings
from app.domains.world import fate200 as f, fate201
from app.domains.combat import fate201_magic as m

# Automatic raid has no dodge, opening or targeted root/free action. Do not
# charge a seal whose native benefit cannot be offered here.
COMPATIBLE={"force","guard","ward"}

def quote(char,items):
    if not settings.enable_fate201:return None
    cs=fate201.condition_state(char);w=f.actual_weapon(char,cs,items)
    code=f.ready_magic(char,cs,items)
    if not code or not w:return None
    spec=f.INCANTATIONS[code]
    if spec["benefit"] not in COMPATIBLE:return None
    wear=m.effective_wear(w,cs,spec,char=char,items=items)
    if w.durability<=wear:return None
    if any(f.resources(char,cs,[v for v in items if not f.protected(v)])[k]<n for k,n in spec["price"].items()):return None
    return {"itemId":str(w.id),"code":code,"benefit":spec["benefit"],"label":m.cost_label(spec,wear)}

async def cast(db,char,items,consent,benefits):
    q=quote(char,items)
    if not q or not consent or q["itemId"]!=consent.get("itemId") or q["code"]!=consent.get("code") or q["benefit"] not in benefits:return None
    cs=fate201.condition_state(char);w=f.actual_weapon(char,cs,items);before=w.durability;qty={str(v.id):v.quantity for v in items};obs=[]
    f.apply_magic(char,cs,items,q["code"],obs,fate201.secret())
    cs["step"]+=1;f.expire_curses(cs);fate201.save_condition_state(char,cs)
    for row in items:
        if row.quantity==0 and qty.get(str(row.id),0)>0:await db.delete(row)
    spec=f.INCANTATIONS[q["code"]]
    return {**q,"name":spec["name"],"extraWear":before-w.durability,"hpCost":spec["hp"],"staminaCost":spec["stamina"],"resources":dict(spec["price"]),"observed":obs}
