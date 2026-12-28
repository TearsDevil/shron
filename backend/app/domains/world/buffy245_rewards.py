"""Authored Buffy rewards and finite deferred consequences.

All mutating entrypoints run inside the owning native character (and where
appropriate hut/item) transaction. No timers grant items; accepted actions do.
The personal ledger lives in Character.narrative, never in communal flags.
"""
from copy import deepcopy
from time import time

KEY = "buffy245_rewards"
ECHO_TEXT = "Три тихих удара у самого уха. Баффи вцепилась когтями в твою тень и вытащила её к очагу. Последняя искра не угасла."
MATERIALS = {
    "story_buffy_yarn": "Лунная пряжа",
    "story_buffy_knot": "Узел Устиньи",
    "story_buffy_fur": "Клочок серой шерсти",
    "story_buffy_coal": "Древесный уголь",
    "story_buffy_service": "Знак прислуги",
    "story_buffy_seal": "Медная судебная печать",
    "story_buffy_mitten": "Рукавица Феди",
    "story_buffy_mat": "Сухая подстилка",
    "story_buffy_net": "Рыбацкая сеть",
    "story_buffy_letter": "Письмо Устиньи",
    "story_buffy_knife": "Нож Велеса",
    "story_buffy_needle": "Игла Пелагеи",
    "story_buffy_warmer": "Грелка Борислава",
    "story_buffy_safe_net": "Безопасная рыбацкая сеть",
    "story_buffy_swallow": "Ласточка",
    "story_buffy_whistle": "Медный свисток",
    "story_buffy_double_mitten": "Двойная рукавица",
}
# Pеньковая верёвка already costs two bast in expeditions_045's hemp rope kit.
RECIPES = {
    "buffy245_knot": dict(name="Связать узел Устиньи", out="story_buffy_knot", qty=1,
                         cost={"story_buffy_yarn":1,"bast":2}, buffy245="knot"),
    "buffy245_net": dict(name="Сплести рыбацкую сеть", out="story_buffy_net", qty=1,
                        cost={"bast":5}, buffy245="net"),  # three bast + native hemp rope cost
    "buffy246_safe_net": dict(name="Усовершенствовать рыбацкую сеть",out="story_buffy_safe_net",qty=1,cost={"story_buffy_net":1,"bast":1},buffy245="safe_net"),
    "buffy246_double_mitten": dict(name="Сшить двойную рукавицу",out="story_buffy_double_mitten",qty=1,cost={"rags":2,"bast":1},buffy245="double_mitten"),
}


def read(raw):
    state = (raw or {}).get(KEY) or {}
    if not isinstance(state, dict):
        return {}
    return deepcopy(state)


def pending(raw,key):
    return bool(read(raw).get("pending", {}).get(key))


def set_pending(raw,key,value=True):
    state=read(raw);state.setdefault("pending",{})[key]=value;raw[KEY]=state


def consume(raw,key):
    state=read(raw)
    if not state.get("pending",{}).get(key):return False
    state["pending"].pop(key);state.setdefault("used",{})[key]=True;raw[KEY]=state
    return True


def _claim(raw,key):
    state=read(raw)
    if key in state.get("claims",[]):return False
    state.setdefault("claims",[]).append(key);raw[KEY]=state
    return True


def _gift(edge,code,qty=1):
    if not edge.get("bag") and "bag" not in edge:edge["bag"]={}
    entry=edge["bag"].setdefault(code,dict(name=MATERIALS[code],category="RESOURCE",qty=0,storyReward=True))
    entry["qty"]+=qty
    return f"{MATERIALS[code]} +{qty}."


def award(char,raw,edge,package,ending,flags=None):
    """Apply exactly once at an authored ending, in the same choice receipt.

    Debt is retained irrespective of the selected ending; re-reading cannot
    re-arm a consumed boon. Individual flags are server-authored, not inputs.
    """
    flags=flags or {};notes=[];ending=int(ending)
    if not _claim(raw,f"{package}:E{ending}"):return raw,notes
    # The native story adapter only admits one finish per authored root; the
    # additional permanent per-root claim also prevents future replay features
    # from awarding a different ending's boons.
    root = "court" if package=="b2r" and ending<=22 else "trade" if package=="b2r" else package
    if not _claim(raw,"root:"+root):return raw,notes
    def give(code):notes.append(_gift(edge,code))
    def grant(key,value=True):set_pending(raw,key,value)
    if package=="buffy":
        if flags.get("долг"):grant("ustinya_letter");notes.append("Письмо Устиньи ждёт у старого венца.")
        if ending==16:grant("watch_shield");notes.append("Братья прикроют дверь в следующую ночь твоего дозора.")
        elif ending==17:give("story_buffy_yarn");grant("knot_recipe")
        elif ending==18:grant("coal_contact");grant("coal_extra")
        elif ending==19:grant("insomnia");grant("ustinya_letter")
        elif ending==20:give("story_buffy_fur");grant("fur")
        elif ending==21:grant("mat_joke")
    elif package=="b2r":
        if ending==19:
            from app.domains.world import xp203
            give("story_buffy_service");grant("service_until",xp203.game_day()+30)
        elif ending==20:give("story_buffy_seal")
        elif ending==22:give("story_buffy_mitten")
        elif ending==32:give("story_buffy_mat");grant("dry_mat")
        elif ending==33:grant("net_recipe")
        elif ending==34:grant("ferry")
        elif ending==35:grant("rooster")
    elif package=="b3":
        if flags.get("долг"):grant("pelageya")
        if ending==20:grant("echo");notes.append("Три удара у очага. Этот долг Баффи запомнила.")
        elif ending==21:grant("pelageya")
        elif ending==22:give("story_buffy_warmer");grant("warmer")
        elif ending==23:grant("scent")
    if notes:
        char.biography_log=[*(getattr(char,"biography_log",None) or []),{"ts":str(int(time())),"text":"Баффи. "+" ".join(notes)}]
    return raw,notes


def rescue(raw, *, result, key, encounter):
    """Only a genuine ordinary lethal defeat on the last living spark.

    Caller previews native Five Sparks result first; zero after the preview
    establishes the actual pre-defeat spark count after natural regeneration.
    The preview is discarded if we consume this single saved charge.
    """
    if not result.get("applied") or not result.get("lost_spark") or result.get("state",{}).get("sparks") != 0:return False
    if encounter not in {"normal","elite"} or not key.startswith(("road:","hunt:","mire:","ridge:")):return False
    if not consume(raw,"echo"):return False
    state=read(raw);state["echoOutcome"]=key;raw[KEY]=state
    return True


def insomnia(raw, actual_strength):
    """A single completed sleep/nap, never a polling or offline penalty."""
    if consume(raw,"insomnia"):
        return min(5,max(0,actual_strength))
    return 0


def night_help(raw, day, damage):
    """Actual communal damage reduction, max five HP per participating night.

    Keep remaining capacity through the three native waves. The promise is
    consumed at the first participating wave even if damage is zero.
    """
    state=read(raw);p=state.get("pending",{});active=state.get("watchActive")
    if not active and p.get("watch_shield"):
        consume(raw,"watch_shield");state=read(raw);active={"day":day,"remaining":5}
    if not active or active.get("day")!=day:return 0
    saved=min(max(0,damage),active["remaining"]);active["remaining"]-=saved
    state["watchActive"]=active;raw[KEY]=state
    return saved


def dry_discount(raw, weather, effort):
    if weather in {"rain","storm"} and effort>0 and consume(raw,"dry_mat"):return min(3,effort)
    return 0


def cold_guard(raw,loss):
    if loss>0 and consume(raw,"warmer"):return min(5,loss)
    return 0


def recipe_available(raw,kind):
    return pending(raw,kind+"_recipe") and not read(raw).get("used",{}).get(kind+"_crafted")


def mark_crafted(raw,kind):
    state=read(raw);state.setdefault("used",{})[kind+"_crafted"]=True;raw[KEY]=state
    if kind in {"safe_net","double_mitten"}:set_pending(raw,kind)


def material_owned(items,code):
    return any(i.template_code==code and i.quantity>0 and not i.equipped_slot and getattr(i.category,"value",i.category)=="RESOURCE" for i in items)

# Additional *situational options* in the existing trail/region encounters.
# No menu of known/unknown adventures, no extra encounter engine, no mutation
# on read; these cannot replace mandatory saga encounters.
FERRY = frozenset({"EVT_045_R1A_RM_10","EVT_045_R1A_BW_10","EVT_045_R1A_RM_04","EVT_045_DM_08","PROP_042_EVT_OE_10"})
RIVER = FERRY
MOROK = frozenset({"EVT_045_R1A_BW_08","EVT_045_R1A_RM_05","PROP_042_EVT_OE_05","PROP_042_EVT_RM_02","EVT_045_SM_10"})
WOOD = frozenset({"EVT_045_R1A_BW_05","PROP_042_EVT_OE_02","PROP_042_EVT_OE_15","PROP_042_EVT_OE_04"})
COAL = frozenset({"EVT_045_R1A_BW_06","PROP_042_EVT_OE_06","PROP_042_EVT_OE_07"})
ROOTS = frozenset({"EVT_045_R1A_BW_04","PROP_042_EVT_OE_03"})
PREFIX = "buffy245_reward:"


def options(raw,edge,event,items=None,*,now=None):
    if not (raw or {}).get(KEY):return []
    from app.domains.world import xp203
    now = xp203.game_day() if now is None else now
    state=read(raw);p=state.get("pending",{})
    def held(code):
        return (material_owned(items,code) if items is not None else edge.get("stock",{}).get(code,0)>0) or edge.get("bag",{}).get(code,{}).get("qty",0)>0
    rows=[]
    def offer(key,label):rows.append((PREFIX+key,label))

    if event in ROOTS and p.get("ustinya_release"):offer("release","Позвать Кузьмича и поднять венец")
    if event in COAL and p.get("coal_contact"):
        if now>=state.get("coalNext",0):offer("coal","Окликнуть маленького угольщика")
        if p.get("coal_extra"):offer("coal_extra","Передать новости о Кузьмиче")
    if event in FERRY:
        if p.get("ferry"):offer("ferry","Окликнуть знакомую лодку")
        if p.get("pelageya"):offer("pelageya","Позвать Пелагею")
        if held("story_buffy_net") and p.get("net_recipe") and not state.get("used",{}).get("net_fished"):offer("net","Закинуть свою сеть у берега")
    if event in ROOTS and p.get("return_knife") and held("story_buffy_knife"):offer("knife","Вернуть нож Велеса через корни дуба")
    if event in MOROK:
        if held("story_buffy_knot"):offer("knot","Развязать узел Устиньи")
        elif held("story_buffy_fur") and p.get("fur"):offer("fur","Распустить серую шерсть на ладони")
        if p.get("scent"):offer("scent","Пойти на знакомый запах печного дыма")
    from app.domains.world import buffy246_rewards
    return rows+buffy246_rewards.options(raw,edge,event,items,day=now)


async def spend_one(db,edge,items,code):
    if (row:=edge.get("bag",{}).get(code)) and row.get("qty",0)>0:
        row["qty"]-=1
        if not row["qty"]:edge["bag"].pop(code)
        return True
    for item in sorted(items,key=lambda i:str(i.id)):
        if item.template_code==code and item.quantity>0 and not item.equipped_slot and getattr(item.category,"value",item.category)=="RESOURCE":
            item.quantity-=1
            if not item.quantity:await db.delete(item)
            from app.domains.world import survival
            survival.journey_spend(edge,code,1)
            if code in edge.get("stock",{}):edge["stock"][code]=max(0,edge["stock"][code]-1)
            return True
    return False


async def choose(db,char,raw,edge,event,items,action):
    """One accepted native decision resolves the current local encounter."""
    from app.domains.world import survival, decision_receipt163, xp203
    survival.check(action in {k for k,_ in options(raw,edge,event,items)},"Этот след уже исчез или ещё неизвестен")
    if action in {PREFIX+'safe_net',PREFIX+'dunya_lodging',PREFIX+'safe_net_replacement'}:
        from app.domains.world import buffy246_rewards
        return await buffy246_rewards.choose(db,char,raw,edge,event,items,action)
    action=action.removeprefix(PREFIX);notes=[]
    if action=="letter":
        consume(raw,"ustinya_letter");set_pending(raw,"ustinya_release")
        notes.append(_gift(edge,"story_buffy_letter"));text="«Сынок, год я наврала. А что ты вернёшься, нет». Кузьмич оставил у венца свободный рычаг."
    elif action=="release":
        consume(raw,"ustinya_release");consume(raw,"insomnia")
        text="Кузьмич упёр рычаг в венец. Из бревна вышла Устинья. В эту ночь никто не назовёт твоё имя из-за стены."
    elif action in {"coal","coal_extra"}:
        if action=="coal":
            state=read(raw);state["coalNext"]=xp203.game_day()+7;raw[KEY]=state
            text="Угольщик отсыпает горсть угля. «До следующей недели»."
        else:
            consume(raw,"coal_extra");text="Угольщик снимает шапку, услышав о Кузьмиче, и отсыпает ещё горсть угля."
        notes.append(_gift(edge,"story_buffy_coal"))
    elif action=="pelageya":
        consume(raw,"pelageya");set_pending(raw,"return_knife");notes.append(_gift(edge,"story_buffy_knife"))
        text="Пелагея протянула мокрую рукавицу. В ней нож. «А теперь ты мне должен, что дошёл» ."
    elif action=="knife":
        survival.check(await spend_one(db,edge,items,"story_buffy_knife"),"Нож остался дома")
        consume(raw,"return_knife");notes.append(_gift(edge,"story_buffy_needle"));set_pending(raw,"needle")
        text="Нож исчез между корней дуба. Пелагея достала из рукавицы иглу: одной изношенной тканевой вещи она ещё послужит."
    elif action=="ferry":
        consume(raw,"ferry");text="Знакомый отец подвинулся на скамье лодки. Дочка уже держит нос лодки у берега. За переправу не взяли ни припаса."
        if pending(raw,"dunya_lodging"):text+= " «А, это вы с кошкой. Своя шапка имеется?»"
    elif action=="net":
        survival.check(await spend_one(db,edge,items,"story_buffy_net"),"Сеть осталась дома")
        state=read(raw);state.setdefault("used",{})["net_fished"]=True;raw[KEY]=state
        notes.append(survival.add_material(edge,"fresh_fish",2));text="Сеть расправилась за бревном. На мелководье бьются две рыбины."
    elif action in {"knot","fur"}:
        code="story_buffy_"+action;survival.check(await spend_one(db,edge,items,code),"В сумке этого нет")
        if action=="fur":consume(raw,"fur")
        text="Серая нить натянулась к сухому берегу. Морок распался; ты нашёл настоящий след."
    elif action=="scent":
        consume(raw,"scent");text="Пахнуло дымом и старыми носками. Слышно, как Баффи скребётся у двери. Туман расступился, дорога домой ясна."
    else:raise ValueError("Unknown Buffy deferred option")
    edge[decision_receipt163.PROSE]=text
    edge["notice"]=" ".join([text,*notes]);char.biography_log=[*(char.biography_log or []),{"ts":str(int(time())),"text":text+" "+" ".join(notes)}]
    return text


def textile(item,cfg):
    """Only a genuine repairable cloth/fiber garment (not a metal weapon)."""
    from app.models.game import ItemCategory
    if item.category!=ItemCategory.ARMOR or item.quantity!=1 or item.durability>=item.max_durability:return False
    rec=cfg.recipes_riddles.recipes.get(item.template_code)
    if not rec or not rec.repair_cost:return False
    base=(item.genetics or {}).get("materials",[]) or [rec.slots.base]
    material=cfg.get_material(base[0]) if base else None
    return bool(material and (material.group=="CLOTH" or base[0]=="bast"))


def after_wood(raw,edge,codes):
    """The letter appears only after an actual accepted gathering gain."""
    if any(code in {"dry_branch","raw_firewood","wood_chips"} for code in codes) and consume(raw,"ustinya_letter"):
        set_pending(raw,"ustinya_release");item=_gift(edge,"story_buffy_letter")
        return "В щели между брёвнами письмо: «Сынок, год я наврала. А что ты вернёшься, нет». "+item
    return None
