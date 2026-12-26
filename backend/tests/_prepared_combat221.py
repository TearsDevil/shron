"""Prepared synthetic fixture; ordinary recipes, no runtime tuning."""
from sqlalchemy import select
from app.models.game import Character, Item, ItemCategory

async def equip(ss,cid,*,repair=False,weapon_code="hunter_spear"):
    # Explicit prepared character fixture, ordinary attainable crafted items,
    # not a grant to real characters nor a simulation of acquisition.
    async with ss() as db:
        char=await db.get(Character,cid)
        if repair:
            for item in (await db.scalars(select(Item).where(Item.owner_char_id==cid))).all():
                if item.equipped_slot:
                    item.durability=item.max_durability
            char.hp=char.max_hp; char.stamina=char.max_stamina
            await db.commit()
            return
        for item in (await db.scalars(select(Item).where(Item.owner_char_id==cid))).all():
            if item.equipped_slot:
                item.equipped_slot=None
        for code,slot,cap in ((weapon_code,"MAIN_HAND",38 if weapon_code=="hunter_spear" else 60),("hide_coat","BODY",38),("bark_buckler","OFF_HAND",70),("marsh_boots","BOOTS",38)):
            db.add(Item(owner_char_id=cid,hut_id=char.hut_id,category=ItemCategory.WEAPON if slot=="MAIN_HAND" else ItemCategory.ARMOR,
                        template_code=code,quantity=1,equipped_slot=slot,max_durability=cap,durability=cap,quality_score=80))
        char.hp=char.max_hp; char.stamina=char.max_stamina
        await db.commit()

def choose(c,kind):
    intent=c["enemy"]["intent"]["id"]
    enabled={a["id"] for a in c["actions"] if a["enabled"]}
    opening=c.get("opening") or c["enemy"].get("opening")
    if kind=="bell":
        candidates=("heavy","attack","guard") if opening or intent=="rest" else {
            "listen":("lure","flank","guard"),"swing":("flank","guard"),
            "bell":("cover","lure","guard"),"rampage":("cover","flank","guard")}.get(intent,("guard",))
    elif kind=="hunt":
        candidates=("heavy","attack","guard") if opening or intent in {"brace","rest"} else ("guard","dodge") if intent=="heavy" else ("attack","guard")
    else:
        candidates=("heavy","attack","guard") if opening or intent=="rest" else ("guard","dodge") if intent=="heavy" else ("guard",) if intent=="brace" else ("attack","guard")
    return next(x for x in candidates if x in enabled)
