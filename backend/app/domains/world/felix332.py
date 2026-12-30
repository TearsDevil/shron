"""Real barter and collateral for the authored debt saga, within native locks."""
from app.core.config import settings
from app.models.game import ItemCategory
from app.domains.world import custody201,fate200,pack261

HOLDER="felix_debt"
STORY="ADV_325_FELIX_DEBT"
WINTER="ADV_332_FELIX_WINTER"
METAL="scrap_metal"
# Existing 235236 exchange uses 3 metal for a silver-like purchase and a
# single metal reward. This is barter, not a new monetary balance.
PRICE=3
SHARE=1

def enabled(saved):return bool(saved.get("debt332") or settings.enable_author332t)

def eligible_tool(i):
    return (i.category==ItemCategory.TOOL and i.quantity==1 and not i.equipped_slot
        and i.durability>0 and not fate200.protected(i) and not custody201.protected_item(i))

def refresh(items,edge):
    edge["felixMetal332"]=sum(i.quantity for i in items if i.category==ItemCategory.RESOURCE and i.template_code==METAL and not fate200.protected(i))
    edge["felixTools332"]=[{"id":str(i.id),"name":(i.genetics or {}).get("custom_name") or i.template_code,"durability":i.durability}
                          for i in items if eligible_tool(i)]

def token(uid):
    import base64,uuid
    return base64.urlsafe_b64encode(uuid.UUID(uid).bytes).decode().rstrip("=")

def choices(scene,saved,edge):
    if not enabled(saved) or scene["id"]!="F04" or saved.get("pledge332"):return scene
    choices=list(scene["choices"])
    for i in edge.get("felixTools332",[]):
        ident=i["id"]
        choices.append(dict(id="F04.3."+token(ident),label=f"Заложить {i['name']} ({i['durability']} ед.) за половину расписки",
            result_text="Варвара записала конкретный инструмент и передала половину расписки.",next_scene="F05",ending_id=None,
            requirements=["AUTHOR323:DEBT332","AUTHOR323:TOOL_"+ident],set_flags=["FLAG_IMPRINT"],
            effects=[{"type":"felix332","operation":"pledge","uuid":ident}]))
    return {**scene,"choices":choices}

def allowed(saved,req,edge):
    if req=="DEBT332":return enabled(saved)
    if req=="METAL3":return enabled(saved) and edge.get("felixMetal332",0)>=PRICE
    if req=="METAL1":return enabled(saved) and edge.get("felixMetal332",0)>=SHARE
    if req.startswith("TOOL_"):return enabled(saved) and not saved.get("pledge332") and any(x["id"]==req[5:] for x in edge.get("felixTools332",[]))
    return False

async def spend(db,items,edge,amount):
    from app.domains.world import survival as core
    rows=[i for i in pack261.items_available(edge,items) if i.category==ItemCategory.RESOURCE and i.template_code==METAL and not fate200.protected(i) and i.quantity>0]
    core.check(sum(i.quantity for i in rows)>=amount,"Не хватает лома для оплаты.")
    left=amount
    for i in sorted(rows,key=lambda i:str(i.id)):
        take=min(left,i.quantity);i.quantity-=take;left-=take
        if not i.quantity:await db.delete(i)
        if not left:break
    core.journey_spend(edge,METAL,amount)
    return f"Передано: металлический лом ×{amount}."

async def pledge(db,char,items,saved,uid):
    from app.domains.world import survival as core
    core.check(not saved.get("pledge332"),"Залог уже внесён.")
    all_rows=await custody201.owned_items_for_custody(db,char,lock=True)
    held=await custody201.load_custody(db,char,lock=True)
    item=next((i for i in all_rows if str(i.id)==uid and eligible_tool(i)),None)
    core.check(item is not None and item.owner_char_id==char.id and held.get(uid,{}).get("state") not in custody201.BLOCKED,"Инструмент недоступен.")
    step=int(held.get(uid,{}).get("capture_step",0))
    held[uid]={"state":"held","slot":None,"code":item.template_code,"quantity":1,"capture_step":step,"holder":HOLDER}
    await custody201.sync_custody(db,char,all_rows,held)
    saved["pledge332"]={"uuid":uid,"code":item.template_code,"state":"held"}
    items[:]=[i for i in items if str(i.id)!=uid]
    return "Конкретный инструмент находится в залоге. До возврата использовать его нельзя."

async def restore(db,char,items,saved):
    mark=saved.get("pledge332") or {}
    if mark.get("state")!="held":return ""
    from app.domains.world import survival as core
    all_rows=await custody201.owned_items_for_custody(db,char,lock=True)
    held=await custody201.load_custody(db,char,lock=True)
    uid=mark["uuid"];row=held.get(uid)
    core.check(row and row.get("holder")==HOLDER and row.get("state")=="held","Опись залога не совпала.")
    item=next((i for i in all_rows if str(i.id)==uid and i.owner_char_id==char.id),None)
    core.check(item is not None,"Заложенный инструмент не найден.")
    row.update(state="returned",return_step=row["capture_step"])
    await custody201.sync_custody(db,char,all_rows,held)
    mark["state"]="returned"
    if not any(str(i.id)==uid for i in items):items.append(item)
    return "Варвара вернула тот же инструмент по описи."

async def effect(db,char,raw,edge,items,saved,story,fx):
    from app.domains.world import survival as core
    core.check(story["id"] in (STORY,WINTER) and enabled(saved),"Договор недоступен.")
    saved["debt332"]=True
    op=fx["operation"]
    if op=="pledge":return await pledge(db,char,items,saved,fx["uuid"])
    if op in ("buy","date","settle"):
        note=await spend(db,items,edge,PRICE if op=="buy" else SHARE)
        if op=="settle":
            origin=raw["roadStories164"][STORY]
            origin.setdefault("winter332",{})["resolution"]="paid"
            for obligation in origin.get("obligations332",{}).values():
                if obligation.get("status")=="accepted" and obligation.get("resource")==METAL:obligation["status"]="fulfilled"
        return note
    if op=="silence":
        saved.setdefault("obligations332",{}).setdefault("silence",{"status":"accepted","label":"Не рассказывать о прежнем рейсе Феликса"})
        return "Данное Феликсу слово записано."
    if op=="promise":
        saved.setdefault("obligations332",{}).setdefault("sister",{"status":"accepted","label":"Передать сестре сборщика часть заработка","amount":1,"resource":METAL})
        return "Обещание записано; плата только по твоему решению."
    if op=="testify":
        origin=raw["roadStories164"][STORY]
        origin.setdefault("winter332",{})["resolution"]="testified"
        return "Слова записаны. Неотданный личный долг этим не погашен."
    raise ValueError("unknown debt operation")

def ending(saved,choice,raw):
    end=choice.get("ending_id")
    if end not in {"F13","F14","F15","F16"}:return
    flags=set(saved.get("flags",()))
    saved["world332"]={"varvara":"passenger" if end=="F16" else "livestock" if end=="F13" else "lost_ferry" if end=="F15" else "disputed",
                     "winter":"fuel_needed" if end in ("F13","F16") and "FLAG_ORDER" in flags and "FLAG_MATCH" in flags else "collection",
                     "onis_removed":("FLAG_COURT" in flags and "FLAG_ORDER" in flags and "FLAG_MATCH" in flags and end in ("F13","F16","F15")),
                     "rescued_proved":{"FLAG_CONSENT","FLAG_TRACE"}<=flags}
