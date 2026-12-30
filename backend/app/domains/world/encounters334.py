"""Additional short encounters, using actual travel supply stock."""
from app.core.config import settings
from app.models.game import ItemCategory
from app.domains.world import fate200,pack261
STATE="roadStories164"
def eligible(raw,story,edge):
    if story["region"]=="REG_268_TIKHOVODIE":
        from app.domains.world import tikhovodie268_region
        if not tikhovodie268_region.admitted(raw,edge):return False
    if story["id"]=="ADV_334_SECRET_03":
        w=((raw.get(STATE) or {}).get("ADV_327_LAST_STREET",{}).get("world333") or {})
        return w.get("ending")=="E_BOTH" and w.get("praskovya") in ("rescued","self_rescue") and w.get("lavr")=="alive"
    return True

def refresh(items,edge):
    edge["encStock334"]={code:sum(i.quantity for i in items if i.template_code==code and i.category in (ItemCategory.RESOURCE,ItemCategory.CONSUMABLE) and not fate200.protected(i)) for code in ("trail_ration","scrap_metal","dry_branch","rags")}

def allowed(req,edge):
    c,n=req.removeprefix("PAY334_").rsplit("_",1)
    return edge.get("encStock334",{}).get(c,0)>=int(n)

async def pay(db,char,raw,edge,items,saved,fx):
    from app.domains.world import survival as core
    code,n=fx["code"],fx["quantity"]
    rows=[i for i in pack261.items_available(edge,items) if i.template_code==code and i.category in (ItemCategory.RESOURCE,ItemCategory.CONSUMABLE) and not fate200.protected(i) and i.quantity>0]
    core.check(sum(i.quantity for i in rows)>=n,"Припас недоступен")
    left=n
    for i in sorted(rows,key=lambda i:str(i.id)):
        take=min(i.quantity,left);i.quantity-=take;left-=take
        if i.quantity==0:await db.delete(i)
        if not left:break
    core.journey_spend(edge,code,n)
    return "Из собственных припасов передано: "+str(n)+"."
