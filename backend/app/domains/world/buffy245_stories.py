"""Authored Buffy prototype → authoritative 164 scene graph.

The manuscript files are preserved byte-for-byte; prototype start wallets and
browser localStorage never enter a real Character. All writes happen in the
native locked choice transaction; local flags are namespaced per episode.
"""
from __future__ import annotations

import json
from functools import lru_cache

from app.core.config import settings

PREFIX = "ADV_232_BUFFY_"
MEET, HOUSE, COURT, TRADE, NINTH = IDS = tuple(PREFIX + x for x in ("MEET", "HOUSE", "COURT", "TRADE", "NINTH"))
HUT = "buffy245_hut"
WOODS = "REG_045_BLACKWOODS"
MIRE = "REG_045_ROTTEN_MIRE"
LEDGER = "roadStories164"
LOCAL = "buffy245State"
WAIT = "awaitRest245"
FISH = "fresh_fish"
ABSENT = "BUFFY_FELIX_ABSENT"
CANCELLED = "Феликса уже нет в живых. Баффи молча садится у пустого рыбного лотка. Несостоявшийся торг не принёс ни платы, ни награды."
SPECS = {
    MEET: ("buffy", 0, 3, 4, 4, HUT, "Первое знакомство", "Прислушаться к Бориславу"),
    HOUSE: ("buffy", 4, 15, 16, 21, HUT, "Кто в доме хозяин", "Осмотреть метёлку у люка"),
    COURT: ("b2r", 0, 18, 19, 22, HUT, "Суд над хозяйкой", "Принять воронью повестку"),
    TRADE: ("b2r", 23, 31, 32, 35, WOODS, "Кошка, которая продала Феликса", "Подойти к рыбному торгу"),
    NINTH: ("b3", 0, 19, 20, 24, MIRE, "Девятая жизнь", "Помочь вознице у переправы"),
}

@lru_cache(maxsize=3)
def source(package):
    return json.loads((settings.game_data_dir / "buffy245" / (package + ".json")).read_text(encoding="utf-8"))["nodes"]


def is_story(story_id):
    return story_id in IDS


def art(package, pic):
    return f"/assets/buffy245/{package}-{pic}.webp"


def choice_id(index, ordinal):
    return f"N{index}_{ordinal + 1}"


def extend(stories):
    for sid, (package, start, stop, first_end, last_end, region, title, cue) in SPECS.items():
        data = source(package)
        scenes=[]; endings=[]
        for index in range(start, stop+1):
            n=data[index]; choices=[]
            for ordinal,c in enumerate(n["choices"]):
                terminal = c["to"] >= first_end
                choices.append(dict(id=choice_id(index,ordinal), label=c["label"], result_text=c["result"],
                    requirements=["BUFFY245"], buffy245=c,
                    effects=[dict(type="buffy245_choice",package=package,index=index,ordinal=ordinal,delta=c["delta"])],
                    set_flags=[], next_scene=None if terminal else f"N{c['to']}", ending_id=f"E{c['to']}" if terminal else None))
            # Before the lantern has been discovered, do not depict the captive souls.
            scene_art="/assets/shron221-private/backgrounds/blackwoods.webp" if sid==COURT and index in {4,5} else art(package,n["pic"])
            scenes.append(dict(id=f"N{index}", title=n["title"],text=n["text"],choices=choices,art232=scene_art))
        for index in range(first_end,last_end+1):
            n=data[index]
            # N4 is next independent episode, NOT its introduction or reward.
            if sid==MEET:
                n=dict(title="Знакомство состоялось",text="Баффи теперь знает, кто живёт рядом с ней. У люка всё по-прежнему.",pic=1)
            endings.append(dict(id=f"E{index}",title=n["title"],description=n["text"],chronicle_text=n["text"],
                art232=art(package,n["pic"]),outcome_type="escape",effects=[] if sid==MEET else [dict(type="buffy245_ending",package=package,index=index)],reward={},facts232=[]))
        if sid==TRADE:
            endings.append(dict(id=ABSENT,title="Несостоявшаяся встреча",description="",chronicle_text=CANCELLED,
                outcome_type="escape",effects=[],reward={},facts232=[]))
        stories[sid]=dict(id=sid,title=title,region=region,start_scene=f"N{start}",description=data[start]["text"].split("\n")[0],
            art=art(package,data[start]["pic"]),cue232=cue,buffy245=True,scenes=scenes,endings=endings)
    return stories


def progress(raw,story_id):
    return (raw.get(LEDGER) or {}).get(story_id,{})


def finished(raw,story_id):
    return bool(progress(raw,story_id).get("lastEnding"))


def felix_available(raw):
    from app.domains.world import felix212
    f=felix212.read(raw)
    # The manuscript remembers his acquaintance and never depicts a dead Felix.
    return not f["dead"] and bool(f["seen"] or f["appliedFlags"] or f["trust"] or f["debts"])


def eligible(raw,story,edge=None):
    sid=story["id"]; saved=progress(raw,sid)
    if sid not in IDS:return False
    if saved.get("stage"):
        return not saved.get(WAIT)
    if not settings.enable_buffy245 or saved.get("firstSeenAt") or finished(raw,sid):return False
    if sid==MEET:return True
    if not finished(raw,MEET):return False
    if sid==TRADE:return finished(raw,COURT) and felix_available(raw)
    return True


def rest_ready(raw):
    """Called only by authoritative completed bed rest, never GET/open bed."""
    row=progress(raw,MEET)
    if row.get("stage")=="N2" and row.get(WAIT):
        row.pop(WAIT,None)
        return True
    return False


def trade_cue(raw):
    try: end=int(progress(raw,COURT)["lastEnding"][1:])
    except (ValueError,TypeError,KeyError):return None
    return source("b2r")[end]["choices"][0] if 19<=end<=22 else None


def on_open(char,raw,story,saved):
    sid=story["id"]
    if sid not in IDS or LOCAL in saved:return
    from app.domains.world import buffy245
    state={}
    if sid==HOUSE:
        # Facts personally witnessed during first meeting continue naturally.
        state=dict(progress(raw,MEET).get(LOCAL,{}))
    elif sid==TRADE:
        prior=progress(raw,COURT)
        # Keep the four possible court outcomes; never re-initialize demo fish.
        state={k:v for k,v in prior.get(LOCAL,{}).items() if k in {"служу","суд","рядом","ночлег"}}
        if c:=trade_cue(raw):
            saved["arrival245"]={"label":c["label"],"result":c["result"],"from":prior["lastEnding"]}
    if sid in {MEET,COURT,TRADE,NINTH}:
        state["свои"]=int(buffy245.read(raw)["trust"]>=2)
    saved[LOCAL]=state


def stock(items,edge,code=FISH):
    from app.models.game import ItemCategory
    return sum(i.quantity for i in items if i.quantity>0 and i.template_code==code and i.category==ItemCategory.RESOURCE and not i.equipped_slot)+max(0,(edge.get("bag") or {}).get(code,{}).get("qty",0))


def refresh(items,edge):
    edge["stockBuffy245"]=stock(items,edge)
    edge["stockBuffyItems245"]={code:stock(items,edge,code) for code in ("story_buffy_service","story_buffy_seal")}


def requirement(char,edge,saved,choice):
    c=choice.get("buffy245")
    if c is None:return True
    needs=dict(c["need"])
    if c["delta"].get("рыба",0)<0: needs["рыба"]=max(needs.get("рыба",0),-c["delta"]["рыба"])
    state=saved.get(LOCAL) or {}
    # The two court mementos are actual items in the character inventory.
    needed_item={"Предъявить знак прислуги":"story_buffy_service","Приложить печать к купчей":"story_buffy_seal"}.get(c["label"])
    if needed_item and edge.get("stockBuffyItems245",{}).get(needed_item,0)<1:return False
    return all((edge.get("stockBuffy245",0) if k=="рыба" else state.get(k,0))>=v for k,v in needs.items())


def resolve(raw,story,choice):
    if story["id"]==TRADE and choice["id"]=="N23_2":
        from app.domains.world import buffy245_rewards,xp203
        until=buffy245_rewards.read(raw).get("pending",{}).get("service_until",0)
        if xp203.game_day()>=until:
            # The expired badge remains a souvenir that identifies the court,
            # not permission to act in the name of the mistress indefinitely.
            return {**choice,"result_text":"Торгаш поклонился. «Знак настоящий. Срок вышел. Но хозяйке я всё равно должен две сельди». Он протянул старый чек."}
    return choice


def description(story,saved,scene):
    """Exact prototype condition inserts; only facts already selected."""
    sid=story["id"]; s=saved.get(LOCAL) or {}; extras=[]
    try:i=int(scene["id"][1:])
    except (ValueError,TypeError):return scene["text"]
    if sid in {MEET,HOUSE}:
        if i==14 and s.get("погоня") and not s.get("защита"): extras.append("Дверь ударила о стену. Трое продрогших людей ввалились вслед за Баффи. На её усах блестел иней.")
        if i==12 and s.get("зов"):extras.append("Ты припомнил конец сна и впервые сказал вслух «Выходи». Пустодом ослабил хватку.")
        if i==11 and s.get("свидетель"):extras.append("Борислав встал рядом с тобой, крепко сжав ухват.")
        if i==6 and s.get("след"):extras.append("Шаги, от которых дрожала вода, оборвались у ларя.")
    elif sid in {COURT,TRADE}:
        if i==23 and saved.get("arrival245"):extras.append(saved["arrival245"]["result"])
        if i==13:extras.append("По новым доскам застучали первые шаги." if s.get("мост") else "Савва вытряхнул из кафтана последнего пассажира.")
        if i==15 and s.get("признание") and not s.get("улика"):extras.append("Тут к пню подкатилась бочка, и Влас сам во всём сознался.")
        if i==16 and s.get("предки"):extras.append("Покойники принесли с собой бумаги на дом.")
        if i==26 and s.get("артель"):extras.append("Девятеро из Ключей остались у ворот на случай драки.")
        if i==27 and s.get("петух"):extras.append("Тебе осталось найти живого петуха.")
        if i==30 and s.get("книга2"):extras.append("Ты узнал в стороже одного из троих должников из книги.")
        if i==31 and s.get("куплен"):extras.append("Работники ещё были под замком. Баффи стукнула по засову. Феликс понял распоряжение и открыл ледник.")
    elif sid==NINTH:
        if i==7 and s.get("мальчик"):extras.append("Мальчишка на ходу выжимал рубаху.")
        if i==9 and s.get("конь"):extras.append("Из-за стены опять донеслось знакомое фырканье.")
        if i==17 and s.get("монета"):extras.append("Ты бросил медяк реке за переправу.")
        if i==19 and s.get("спина"):extras.append("На спине всё ещё покалывало от коготков.")
    return "\n".join([*extras,scene["text"]])


def ending_view(story,saved,ending):
    sid=story["id"]; s=saved.get(LOCAL) or {}; extras=[]
    if sid==HOUSE:
        if s.get("долг") and ending["id"]!="E19":extras.append("Устинья осталась в стене. Из щели у пола торчит письмо на твоё имя.")
        if s.get("свобода") and ending["id"]!="E17":extras.append("На рассвете Устинья ушла по следам дочери.")
    elif sid==NINTH:
        if s.get("долг") and ending["id"]!="E21":extras.append("На подоконнике ждала записка. «Нож вернёшь до ледохода. Пелагея».")
        if s.get("игла") and not s.get("связь"):extras.append("С последним ударом сердца в Нави игла исчезла из кармана.")
    if extras:
        return {**ending,"description":"\n".join([*extras,ending["description"]])}
    return ending


def interruption(raw,story,saved):
    if story["id"]!=TRADE:return None
    from app.domains.world import felix212
    if not felix212.read(raw)["dead"]:return None
    return dict(id=saved["stage"], title="Несостоявшаяся встреча",text="Феликса уже нет в живых. Начатый с ним торг больше невозможен.",
        choices=[dict(id="felix_absent245",label="Оставить пустой лоток",result_text=CANCELLED,requirements=[],effects=[],set_flags=[],next_scene=None,ending_id=ABSENT)],
        art232="/assets/shron221-private/backgrounds/blackwoods.webp",buffy245_interrupted=True)


# Actual physical burdens only. Prose and branch choice do not change; strong
# heroes/prepared artisans can spend up to two fewer points on that very action.
# Neither an attribute nor a tool manufactures a missing plot clue.
PHYSICAL={("buffy",6,1),("buffy",8,1),("b2r",10,2),("b2r",12,0),("b3",14,1),("b3",18,3)}

async def choice_effect(db,char,raw,edge,items,saved,story,effect):
    from app.domains.world import survival, fate201, xp203, buffy245, attributes203
    from app.models.game import ItemCategory
    from app.domains.crafting import mastery
    d=effect["delta"]; state=saved.setdefault(LOCAL,{})
    notes=[]
    for k,value in d.items():
        if k=="рыба":
            if value>0:survival.add_material(edge,FISH,value)
            else:
                need=-value
                survival.check(stock(items,edge)>=need,"В сумке больше нет рыбы")
                row=edge.get("bag",{}).get(FISH)
                if row:
                    take=min(need,row["qty"]);row["qty"]-=take;need-=take
                    if not row["qty"]:edge["bag"].pop(FISH)
                for item in items:
                    if need and item.template_code==FISH and item.category==ItemCategory.RESOURCE and item.quantity>0 and not item.equipped_slot:
                        take=min(need,item.quantity);item.quantity-=take;need-=take
                        survival.journey_spend(edge,FISH,take)
                        if not item.quantity:await db.delete(item)
                edge["stockBuffy245"]=stock(items,edge)
        elif k=="здоровье":char.hp=max(1,min(char.max_hp,char.hp+value))
        elif k=="силы":
            if value<0 and (effect["package"],effect["index"],effect["ordinal"]) in PHYSICAL:
                origin=(char.appearance or {}).get("origin")
                artisan=origin=="craftsman" or mastery.level(mastery.experience(char,"carpenter"))>=2
                equipped="EQUIP_TOOL" in edge.get("adventureGear164",())
                bonus=min(2,attributes203.excess(char,"strength")//4+int(artisan or equipped))
                value=min(-1,value+bonus)
                if bonus:notes.append("Привычка к тяжёлой работе помогла сберечь силы.")
            char.stamina=max(0,min(char.max_stamina,char.stamina+value))
        elif k=="опыт":
            if fate201.enabled():
                await xp203.claim(db,char,f"245:{story['id']}:{effect['index']}:{effect['ordinal']}",value)
        else:
            state[k]=state.get(k,0)+value
            if k=="свои":
                raw.update(buffy245.adjust(raw,value,f"{story['id']}:{effect['index']}:{effect['ordinal']}"))
    # A bite already in prose costs actual health but never kills the hero.
    # Personal offense is recorded when the author explicitly marks the bite.
    if d.get("укус") and story["id"]==MEET:
        raw.update(buffy245.adjust(raw,-1,f"{story['id']}:bite:{effect['index']}:{effect['ordinal']}"))
    return notes


def ending_effect(char,raw,edge,saved,effect):
    from app.domains.world import buffy245_rewards
    updated, notes=buffy245_rewards.award(char,raw,edge,effect["package"],effect["index"],flags=dict(saved.get(LOCAL,{})))
    raw.update(updated)
    return notes


def pause_after(story,saved,edge,scene,choice):
    if story["id"]==MEET and scene["id"]=="N1" and choice["next_scene"]=="N2":
        saved[WAIT]=True
        edge.pop("adventure164",None)
        return "Кошка оставила тебя в покое. Увидитесь снова после следующего отдыха."
    return ""


@lru_cache(maxsize=1)
def _projection_graph():
    return extend({})


def result_art(story_id,stage,receipt):
    if story_id not in IDS:return None
    story=_projection_graph()[story_id]
    current=next((x for x in story["scenes"] if x["id"]==stage),None)
    if not current:return None
    choice=next((x for x in current["choices"] if x["label"]==receipt.get("choice")),None)
    if not choice:return None
    if receipt.get("endingId") and receipt["endingId"]==choice["ending_id"]:
        end=next((x for x in story["endings"] if x["id"]==receipt["endingId"]),None)
        if end:return end.get("art232")
    return None
