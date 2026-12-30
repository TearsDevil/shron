"""Voluntary upkeep with bounded native benefits. No passive fees or decay.
All mutations are performed in the authenticated owner/hut lock transaction.
"""
from collections import Counter
from app.core.config import settings
from app.domains.hut import needs170, hearth

KEY="maintenance261"
BENCH="benchService261"
DAY=86400
OFFERS={
    "roof":dict(name="Заделать щели в крыше",description="На сутки холодный сон до 30 секунд короче. Тёплый сон и медицинские сроки не меняются.",cost={"bast":2,"dry_branch":1}),
    "door":dict(name="Закрепить петли двери",description="Восстановит до 20 единиц прочности действительно повреждённой двери.",cost={"rusty_nails":2,"scrap_metal":1}),
    "stove":dict(name="Выправить заслонку печи",description="Ремонт сломанной печи, без розжига и подарков.",cost={"iron_strip":1,"ash_dust":1}),
    "bench":dict(name="Выверить личный инструмент",description="Следующие три успешных обычных крафта получают +2 качества. Без наград за обслуживание.",cost={"wood_chips":1,"scrap_metal":1,"rags":1}),
}


# Alternative materials for the SAME existing work, never an additional
# benefit. The scope and state are shared with roof/bench, including rollback.
ALTERNATIVES280={
    "roof_lath280":dict(name="Подогнать сухие рейки под кровлей",
        description="На сутки холодный сон до 30 секунд короче. Это другой способ заделать те же щели, без дополнительной выгоды.",cost={"dry_branch":4},base="roof"),
    "roof_daub280":dict(name="Затереть щели болотной мастикой",
        description="На сутки холодный сон до 30 секунд короче. Сухие рейки и вязкая болотная слизь заменяют прежнюю смету.",cost={"dry_branch":2,"marsh_slime":2},base="roof"),
    "bench_jig280":dict(name="Выстрогать мерные клинья для верстака",
        description="Следующие три успешных обычных крафта получают +2 качества. Это та же наладка без металлических деталей.",cost={"dry_branch":5},base="bench"),
}


ROOF349={"roof_visit349":dict(name="Принять ученицу кровельщика",description="Ученица придёт чинить крышу; холодный сон на сутки до 30 секунд короче.",cost={"bast":2,"dry_branch":1},base="roof")}
def offers(raw=None):
    from app.domains.world import secrets349
    rows=OFFERS | ALTERNATIVES280 if settings.enable_maintenance261 and settings.enable_economy280 else OFFERS
    return rows | ROOF349 if raw is not None and (settings.enable_author349t or settings.enable_author355t or (raw.get("roadStories164") or {}).get("ADV_355_CAMPAIGN",{}).get("lastEnding")=="END_355_DELEGATE") and secrets349.invited(raw) else rows


def owned(items):
    counts=Counter()
    for i in items:
        if needs170.usable(i):
            counts[i.template_code]+=i.quantity
    return counts


def reason(hut,raw,code,now,*,bench_open):
    row=offers(raw).get(code)
    if not row:return "Неизвестное обслуживание"
    code=row.get("base",code)
    flags=hut.world_flags or {}
    if code=="roof" and (flags.get(KEY) or {}).get("roofUntil",0)>now:return "Крыша уже обслужена"
    if code=="door" and hut.door_max_hp-hut.door_hp<10:return "Дверь не нуждается в таком ремонте"
    if code=="stove" and hearth.public(flags,now)["state"]!="damaged":return "Печь исправна"
    if code=="bench":
        if not bench_open:return "Верстак ещё закрыт"
        if raw.get(BENCH,0)>0:return "Предыдущая наладка ещё действует"
    return ""


def public(hut,raw,items,now,*,can_prepare,bench_open):
    counts=owned(items)
    rows=[]
    for code,o in offers(raw).items():
        # Do not advertise an undiscovered resource to a new hero. Its cost
        # is shown only once ordinary slime is actually in the personal bag.
        if code=="roof_daub280" and not counts["marsh_slime"]:continue
        why=reason(hut,raw,code,now,bench_open=bench_open)
        cost=[dict(code=c,quantity=n,owned=counts[c]) for c,n in o["cost"].items()]
        rows.append(dict(id=code,name=o["name"],description=o["description"],cost=cost,
                  available=can_prepare and not why and all(r["owned"]>=r["quantity"] for r in cost),
                  reason=why))
    return rows


async def apply(db,hut,raw,items,code,now,*,bench_open):
    why=reason(hut,raw,code,now,bench_open=bench_open)
    if why:raise ValueError(why)
    row=offers(raw)[code]
    req=row["cost"]
    counts=owned(items)
    if any(counts[c]<n for c,n in req.items()):
        raise ValueError("Не хватает обычных личных материалов.")
    for c,n in req.items():
        for i in items:
            if i.template_code!=c or not needs170.usable(i) or n<=0:continue
            take=min(n,i.quantity);i.quantity-=take;n-=take
            if not i.quantity:await db.delete(i)
        assert n==0
    flags=dict(hut.world_flags or {})
    state=dict(flags.get(KEY) or {})
    base=row.get("base",code)
    if base=="roof":
        state["roofUntil"]=now+DAY
        if code=="roof_visit349":
            from app.domains.world import secrets349, wisdom266
            raw[secrets349.VISIT]={"completed":True,"at":now}
            wisdom266.mark(raw,"roof_visit349")
    elif base=="door":
        hut.door_hp=min(hut.door_max_hp,hut.door_hp+20)
    elif base=="stove":
        flags["stove044"]={**flags["stove044"],"fires":0}
    elif base=="bench":
        raw[BENCH]=3
    flags[KEY]=state
    flags.update(community_rev=flags.get("community_rev",0)+1,community_note=row["name"])
    hut.world_flags=flags
    if code in ALTERNATIVES280:
        from app.domains.world import wisdom266
        wisdom266.mark(raw,"economy280")
    return row["name"]


def roof_bonus(flags,now,duration):
    if settings.enable_maintenance261 and (flags.get(KEY) or {}).get("roofUntil",0)>now:
        return max(300,duration-30)
    return duration


def bench_bonus(char):
    return 2 if settings.enable_maintenance261 and (char.narrative or {}).get(BENCH,0)>0 else 0


def consume_bench(char):
    bonus=bench_bonus(char)
    if bonus:
        raw=dict(char.narrative or {})
        raw[BENCH]-=1
        char.narrative=raw
    return bonus
