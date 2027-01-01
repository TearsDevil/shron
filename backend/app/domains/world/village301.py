"""Version 2 of DV: bounded actual consequences, not a second inventory.
Every mutation occurs only in the accepted journal turn under the hero lock.
The original author graph remains immutable; local objects stay local clues.
"""
import time
from copy import deepcopy
from sqlalchemy import text
from app.core.config import settings
from app.domains.world import fate201 as f, fate200 as rules, custody201, village300, life153, wisdom266, injuries261
from app.domains.crafting import mastery
from app.domains.combat.service import grant_item_to_character

KEY="village301"
GIFT="DV-003.give"
RATION="DV-031.ration"
LOCAL={
 "DV-003.01":(2,"tanner","Пятка переплетена из подручного лыка."),
 "DV-004.01":(5,"carpenter","Старик принимает работу вместо платы."),
 "DV-005.01":(3,None,"Жердь выдержала; голос в овраге стих."),
 "DV-011.01":(5,"smith","Ермолай дал местную заготовку. Шплинт остаётся частью записи, не новой вещью в сумке."),
 "DV-017.01":(5,"carpenter","Ограда починена при свидетелях."),
 "DV-017.02":(3,None,"Свёрток принят в доме."),
 "DV-017.03":(6,"carpenter","Дрова сложены; за работу дали дорожный паёк."),
 "DV-019.02":(2,None,"Защёлка поддалась."),
 "DV-022.01":(2,None,"Копия осталась в записи; оригинал не получен."),
 "DV-024.03":(2,None,"Люк прикрыт."),
 "DV-027.01":(7,None,"Мальчик вынесен из огня."),
 "DV-027.02":(7,None,"Ребёнок спасён; домовой взялся за книгу."),
 "DV-027.03":(4,None,"Соседка вынесла ребёнка; ты взял книгу."),
 "DV-029.03":(1,None,"Проба отвара предназначена для Ульяны, а не для употребления."),
 "DV-032.02":(4,None,"Печь в бане разожжена местным топливом."),
 "DV-035.04":(2,None,"Сапоги остались сушиться у печи."),
 "DV-004.02":(4,None,"Овраг остался позади."),
 "DV-005.02":(3,None,"Корни помогли перейти поверху."),
 "DV-036.03":(0,None,"Вино обожгло горло."),
}
FIRE={"DV-027.01","DV-027.02","DV-027.03"}
OBLIGATIONS={"DV-007.03":"burial","DV-028.01":"host","DV-033.01":"wedding","DV-034.01":"watch"}

def enabled(raw=None):
    if settings.app_env.strip().lower()=='production':return village300.enabled(raw)
    return settings.enable_village301 and village300.enabled()

def extend(node,opts):
    extra={3:dict(id=GIFT,label="Подарить запасные лапти",to=4,need=[],add=["friend"]),
           31:dict(id=RATION,label="Отдать свой дорожный паёк",to=33,need=[],add=["guest"])}
    return [*opts,extra[node]] if node in extra else opts

async def personal(db,char):
    # Native owned rows only; held/left items are excluded in the custody store.
    rows=await custody201.owned_items_for_custody(db,char,lock=True)
    held=await custody201.load_custody(db,char,lock=True)
    run={**f.condition_state(char),"custody":held}
    return rules.available_items(char,run,rows),run

def giftable(items):
    # Only spare common, ordinary, unequipped lapti. Never the last working pair,
    # protected/unique/relic/biographical equipment or a broken gift.
    from app.domains.world import relic252
    from app.domains.crafting import cudgel266
    shoes=[i for i in items if i.template_code=="bast_lapti" and i.durability>0]
    if len(shoes)<2:return []
    return [i for i in shoes if not i.equipped_slot and i.quantity==1
            and getattr(i.rarity,"value",i.rarity)=="COMMON" and not rules.protected(i)
            and not (i.genetics or {}).get(cudgel266.META) and not relic252.code_of(i)]

def ration_count(items):
    return sum(i.quantity for i in items if i.template_code=="trail_ration" and not rules.protected(i))

async def apply(db,char,action,chosen,*,late=False):
    if not enabled(char.narrative):f.fail("Испытание временно приостановлено")
    state=await f.read_state(db,char,lock=True)
    if f.active(state.get("run")) or not f.admission(char,None,f.STORY):
        f.fail("Продолжить можно у очага, когда герой свободен")
    from app.domains.world import coop156
    from app.domains.combat import coop_battle157
    for table,lookup in (("shron_coop_actor156",coop156.actor_live),("shron_coop_battle_actor157",coop_battle157.actor_live)):
        if await db.scalar(text(f"SELECT to_regclass('public.{table}') IS NOT NULL")):
            row=await lookup(db,char.id)
            if row and row["expires_at"]>int(time.time()):f.fail("Сначала заверши совместное дело")
    life153.ensure_alive(char.narrative)
    items,run=await personal(db,char)
    hp,stamina=char.hp,char.stamina
    raw=deepcopy(char.narrative or {})
    ledger=deepcopy(raw.get(KEY,{"receipts":{},"obligations":{}}))
    if action in ledger["receipts"]:f.fail("Это дело уже сделано")
    prose="";xp=0;resource=[];worn=[];injury=""
    from app.domains.world import village312
    from app.domains.world import village313
    from app.domains.world import village314
    local={**LOCAL,**village312.LOCAL,**village313.LOCAL,**village314.LOCAL} if late else LOCAL
    if action!=GIFT and chosen is not None:f.fail("Вещь не требуется")
    if action==GIFT:
        item=next((i for i in giftable(items) if str(i.id)==str(chosen)),None)
        if not item:f.fail("Нужна запасная исправная пара")
        resource.append({"name":"Лапти","delta":-1,"uuid":str(item.id)})
        await db.delete(item)
        prose="Путник принимает запасную пару. Твои надетые вещи остались при тебе."
    elif action==RATION or action=="DV-033.02":
        if ration_count(items)<1:f.fail("В сумке нет дорожного пайка")
        rules.consume(char,run,items,"trail_ration",1)
        resource.append({"name":"Дорожный паёк","delta":-1})
        prose="Ты отдал один дорожный паёк."
    elif action in local and not (late and 73<=int(action[3:6])<=84 and raw.get(village300.KEY)):
        cost,job,prose=local[action]
        a=f.profile(char)["allocated"]
        # Native allocated stats, job mastery and equipment reduce real effort
        # only where a physical action authorizes it. No random hidden penalty.
        if cost:
            rank=mastery.level(mastery.experience(char,job)) if job else 0
            cost=max(1,cost-min(2,a["endurance"]//3+rank//2))
            cost=rules.stamina_cost(char,run,items,cost)
            if char.stamina<cost:f.fail("Не хватает сил. Отдохни и вернись к записи.")
            char.stamina-=cost
        if job:
            mastery.train(char,job,2)
            xp=await f.grant_once(db,char,"village301:"+action,3)
        if action=="DV-017.03":
            await grant_item_to_character(db,char.id,char.hut_id,"trail_ration","CONSUMABLE",1,"Дорожный паёк")
            resource.append({"name":"Дорожный паёк","delta":1})
        if action in {"DV-004.02","DV-005.02"}:
            boots=rules.byslot(char,run,items).get("BOOTS")
            if boots:
                wear=rules.wear(run,boots,1,char=char,items=items)
                if wear:worn.append({"name":"Обувь","delta":-wear,"uuid":str(boots.id)})
        if action in FIRE or action=="DV-036.03":
            amount=5 if action in FIRE else 2
            # Fire is not a combat encounter: armor and agility can mitigate
            # contact, no artificial defeat or death is triggered by a sip.
            if action in FIRE:
                armor=rules.byslot(char,run,items).get("BODY")
                amount=max(1,amount-min(2,a["dexterity"]//3)-(1 if armor else 0))
                if armor:
                    wear=rules.wear(run,armor,1,char=char,items=items)
                    if wear:worn.append({"name":"Одежда","delta":-wear,"uuid":str(armor.id)})
                if settings.enable_difficulty260:
                    # Native persistent injury, no real/fake expedition edge.
                    injuries261.inflict(raw,{injuries261.MARK:True},"burn",char=char)
                    injury="Ожог"
            if char.hp<=amount:f.fail("Слишком тяжело ранен. Сначала восстановись.")
            char.hp-=amount
    if late:
        village312.record(raw,ledger,action)
    if action in OBLIGATIONS:
        # Local voluntary promises, not a global curse/wallet/title or automatic
        # offline punishment. Later authored nodes must resolve exact obligation.
        ledger["obligations"][OBLIGATIONS[action]]={"status":"accepted","action":action}
        prose+=" Обещание записано; исполнение ждёт продолжения истории."
    receipt={"selected":str(chosen) if chosen else None,"prose":prose,"hp":char.hp-hp,"stamina":char.stamina-stamina,"xp":xp,"items":resource,"wear":worn,"injury":injury}
    ledger["receipts"][action]=receipt
    raw[KEY]=ledger
    wisdom266.mark(raw,"village301")
    char.narrative=raw
    return receipt
