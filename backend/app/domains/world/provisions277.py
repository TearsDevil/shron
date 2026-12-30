"""Personal recipes, learned from canonical endings including prior saves."""
from app.core.config import settings
from app.domains.world import pack261

BELL = "bell277"
STEAM = "steam277"
COST = 3
HEAL = 12
DATA = {
    BELL: ("Гусиный караул", "GOOSE", ("FARE","FREE","COLD","DEBT"), {"scrap_metal":1,"bast":1,"dry_branch":2}),
    STEAM: ("Берёзовая припарка", "BATH", ("NAME","SCRUB","DRAFT","RING"), {"raw_firewood":1,"rags":1,"bast":1}),
}


# Equivalent supplies keep their normal stats. One alternative use of stock
# per character, no automatic item or repeatable grant on inspection.
LESSONS = {
    "lamp": ("Угольный отвар фонарщика", "antivenom", {"ash_dust":2,"wood_chips":1,"hazel_rod":1}),
    "guard": ("Дозорный паёк", "trail_ration", {"wild_game":1,"dry_branch":1,"wood_chips":1}),
    "break": ("Полоса без зарубок", "field_wrap", {"bast":2,"ash_dust":1}),
    "pair": ("Ужин на два поста", "dried_catch", {"fresh_fish":2,"wood_chips":2,"dry_branch":1}),
}


def recipes(raw):
    if not settings.enable_craft277:
        return {}
    known={}
    for code,(name,story,ends,cost) in DATA.items():
        record=(raw.get("roadStories164") or {}).get("ADV_275_"+story) or {}
        if any("END_275_"+story+"_"+e in record.get("endings",()) for e in ends):
            known[code]=dict(name=name, out=code, cost=cost, field277=True)
    chapter=raw.get("hearth276") or {}
    ending=chapter.get("ending")
    if ending in LESSONS and chapter.get("stage")==ending:
        name,out,cost=LESSONS[ending]
        known["watch277_"+ending]=dict(name=name,out=out,cost=cost,lesson277=True,qty=2 if ending=="pair" else 1)
    return known


def find(edge,items,code):
    # Existing consumables can be spent after switching production of new ones off.
    return next((i for i in items if i.template_code==code and pack261.eligible(i)
                 and pack261.available(edge,i)),None)


async def consume(db,edge,items,item):
    from app.domains.world import survival
    items.remove(item)
    survival.journey_spend(edge,item.template_code,1)
    await db.delete(item)
