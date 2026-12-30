"""Tikhovodie content adapter for the existing adventure164 road transaction.

No API, currency, save, actor or independent world. All effect application below
runs in the existing locked character/item command and uses its revision/receipt.
"""
from __future__ import annotations
import json
import uuid
import time
from collections import Counter
from functools import lru_cache
from copy import deepcopy

from app.core.config import settings
from app.models.game import Item, ItemCategory, ItemRarity
from app.domains.world import attributes203, curse202, difficulty260, fate199, pack261, felix212
from app.domains.crafting import mastery, cudgel266

ID="ADV_268_TIKHOVODIE"
KEY="tikhovodie268"
REGION="REG_045_ROTTEN_MIRE"
PREP=":prep268"
STATE="roadStories164"
MARK="city268"
ART="/assets/042/bg_rotting_marsh.webp"
LOST="END_268_LOST"
ESCAPE="END_268_ESCAPE"
GOOD={
    "END_268_MILL":("tikh_gate_hook",{"tikh_iron":2,"tikh_alder":1}),
    "END_268_NAMES":("tikh_sluice_ward",{"tikh_wax":2,"tikh_alder":1}),
    "END_268_DRY":("tikh_dry_boots",{"tikh_wax":1,"tikh_iron":1,"tikh_alder":1}),
}
PROTECTED={"protected","storyReward","unique","quest","custody201"}
PREP_NAMES={"rope261":"закрепить страховочную верёвку","smoke261":"зажечь дымовую смесь",
            "ritual_salt261":"использовать обрядовую соль","tonic":"выпить отвар",
            "field_wrap":"приготовить повязку","trail_ration":"подкрепиться пайком"}

@lru_cache(maxsize=1)
def data():
    payload=json.loads((settings.game_data_dir/"road_stories_268.json").read_text(encoding="utf-8"))
    assert payload["schema"]==1 and len(payload["stories"])==1
    story=payload["stories"][0]
    assert story["id"]==ID and story["region"]==REGION
    # Terminal system outcomes are real, unlike unreached plot alternatives.
    known={e["id"] for e in story["endings"]}
    for ident,title,prose in ((LOST,"Город не отпустил","Путь оборвался. Город остался в памяти, но не открылся."),
                               (ESCAPE,"Уцелевший на дороге","Ты выбрался к знакомой тропе. Город не отдал своих тайн.")):
        if ident not in known:
            story["endings"].append({"id":ident,"title":title,"description":prose,
                "chronicle_text":prose,"outcome_type":"costly","reward":{},"effects":[]})
    return story

def configured():
    from app.domains.world import life153
    return bool(settings.enable_tikhovodie268 and settings.enable_adventure164 and life153.enabled() and len(settings.fate201_secret.encode())>=32)

def progress(raw):
    return (raw.get(STATE) or {}).get(ID,{})
def is_city(story):
    return story.get("id")==ID
def active(raw,edge):
    return (edge.get("adventure164") or {}).get("id")==ID and bool(progress(raw).get("stage"))
def catalogue_visible(raw):
    return configured() or bool(progress(raw))

def repeatable(story,saved):
    if not configured():return False
    endings={e["id"] for e in story["endings"] if e["id"] not in {LOST,ESCAPE}}
    return bool(saved.get("lastEnding") and endings-set(saved.get("endings",())))

def admission(char,raw,edge,region):
    if region!=REGION or not edge.get("lifeEligible153") or not edge.get("stories164"):
        return None
    saved=progress(raw)
    if saved.get("stage"):
        return data() # drain a previously admitted story even when feature is OFF
    if not configured() or not edge.get("solved") or getattr(char,"onboarding_step",0)<5:return None
    if saved.get("lastEnding"):
        if not repeatable(data(),saved) or raw.get("journeys",0)-saved.get("lastTurn",0)<3:return None
    else:
        # Guaranteed first witnessed Mire route after solving an actual point.
        # No secret location or player-selected story catalog.
        return data()
    return data() if raw.get("journeys",0)-saved.get("lastTurn",0)>=3 else None

def start(char,raw,edge,saved,fresh):
    from app.domains.world import weather130, wisdom266
    if fresh:
        saved["attempt268"]=int(saved.get("attempt268",0))+1
        air=weather130.conditions().public()
        # Pin actual meteorology; rust is a stable physical state for this admission.
        saved["air268"]=air
        saved["mist268"]=air.get("weather") in {"fog","rain"}
        saved["rust268"]=difficulty260.stable_d20(settings.fate201_secret,"city-rust",char.id,saved["attempt268"])<=7
        saved.pop("battle268",None);saved.pop("battleNext268",None)
        saved["rules268"]=1
    # city preparation is scoped to this adventure, not a global difficulty flag.
    if pack261.KEY not in edge:
        items=getattr(char,"_relic252_items",None) or []
        cap,load=pack261.capacities(items)
        edge[pack261.KEY]={"ids":pack261.selection(raw,items),"capacity":cap,"maxLoad":load}
    edge[MARK]=True
    wisdom266.mark(raw,"city268")
    refresh(getattr(char,"_relic252_items",None) or [],edge)

def safe_items(edge,items):
    return [i for i in pack261.items_available(edge,items) if i.quantity>0 and not i.equipped_slot
            and i.category in (ItemCategory.CONSUMABLE,ItemCategory.RESOURCE)
            and not PROTECTED.intersection((i.genetics or {}).keys())]

def refresh(items,edge):
    # private only, existing travel view does not serialize this key
    if not edge.get(MARK) and (edge.get("adventure164") or {}).get("id")!=ID:return
    counts=Counter()
    for i in safe_items(edge,items):counts[i.template_code]+=i.quantity
    edge["stock268"]=dict(counts)
    worn=[i for i in items if i.quantity>0 and i.durability>0 and i.equipped_slot]
    edge["gear268"]={"workingWeapon":any(i.category==ItemCategory.WEAPON and i.equipped_slot=="MAIN_HAND" for i in worn),
                     "trait":next((cudgel266.trait_id(i) for i in worn if i.equipped_slot=="MAIN_HAND" and cudgel266.enabled() and cudgel266.exact(i)),None)}

def flag(saved,key):
    if key=="mist":return bool(saved.get("mist268"))
    if key=="rust":return bool(saved.get("rust268"))
    return key in saved.get("flags",())

def variant(saved,row):
    if not isinstance(row,dict):return None
    condition=all(flag(saved,k) for k in row["all"]) if "all" in row else flag(saved,row.get("flag"))
    return row.get("whenTrue" if condition else "whenFalse")

def job_ok(char,job,minimum=2):
    if job not in mastery.rules["names"]:return False
    return (getattr(char,"appearance",None) or {}).get("origin")==job or mastery.level(mastery.experience(char,job))>=minimum

def felix_absent(raw):
    state=felix212.read(raw)
    return state["dead"]

def scene_view(raw,saved,scene):
    meta=scene.get("city268") or {}
    text=variant(saved,meta.get("textWhen")) or scene["text"]
    choices=scene["choices"]
    if meta.get("felixTextAbsent") and felix_absent(raw):
        text=meta["felixTextAbsent"]
        rewritten=[]
        for c in choices:
            cm=dict(c.get("city268") or {})
            label=cm.get("felixLabelAbsent",c["label"])
            result=cm.get("felixResultAbsent",c["result_text"])
            if "felixCostAbsent" in cm:cm["cost"]=cm["felixCostAbsent"]
            rewritten.append({**c,"label":label,"result_text":result,"city268":cm})
        choices=rewritten
    elif meta.get("felixTextUnknown") and not felix212.read(raw)["seen"]:
        text=meta["felixTextUnknown"]
    return {**scene,"text":text,"choices":choices}

def allowed(char,edge,saved,choice):
    meta=choice.get("city268") or {}
    req=meta.get("requires") or {}
    if not all(flag(saved,k) for k in req.get("all",())):return False
    if req.get("any") and not any(flag(saved,k) for k in req["any"]):return False
    gear=edge.get("gear268") or {}
    if req.get("workingWeapon") and (not gear.get("workingWeapon") or curse202.no_weapon(char)):return False
    if req.get("trait") and (gear.get("trait")!=req["trait"] or curse202.no_weapon(char)):return False
    if prof:=req.get("profession"):
        job=prof if isinstance(prof,str) else prof.get("code")
        if not job_ok(char,job,2 if isinstance(prof,str) else prof.get("min",2)):return False
    if stat:=req.get("stat"):
        if attributes203.excess(char,stat["name"])<stat.get("min",0):return False
    for code,n in {**(req.get("resource") or {}), **(meta.get("cost") or {})}.items():
        if (edge.get("stock268") or {}).get(code,0)<n:return False
    return True

def choice_label(choice):
    from app.core.game_data import game_data_manager
    from app.domains.world import injuries261
    costs=(choice.get("city268") or {}).get("cost") or {}
    names=[]
    for code,qty in costs.items():
        recipe=game_data_manager.current.recipes_riddles.recipes.get(code)
        mat=game_data_manager.current.get_material(code)
        name=recipe.name if recipe else mat.name if mat else injuries261.EXTRA_SUPPLIES.get(code,code)
        names.append(f"{name} ×{qty}")
    return choice["label"]+(" · "+", ".join(names) if names else "")

def prep_code(edge,choice):
    meta=choice.get("city268") or {}
    code=(meta.get("check") or {}).get("prep")
    return code if code in PREP_NAMES and code not in (meta.get("cost") or {}) and (edge.get("stock268") or {}).get(code,0)>0 else None

async def debit(db,char,edge,items,costs):
    from app.domains.world import survival as core
    rows=safe_items(edge,items)
    for code,n in costs.items():
        core.check(type(n) is int and n>0 and sum(i.quantity for i in rows if i.template_code==code)>=n,"Не хватает выбранных припасов")
    for code,n in costs.items():
        left=n
        for i in rows:
            if i.template_code!=code or not left or not i.quantity:continue
            take=min(left,i.quantity);i.quantity-=take;left-=take
            core.journey_spend(edge,code,take)
            if not i.quantity:
                if i in items:items.remove(i)
                await db.delete(i)
        core.check(left==0,"Припасы уже израсходованы")

async def gain(db,char,edge,items,saved,context,goods):
    from app.core.game_data import game_data_manager
    from app.domains.world import survival as core, injuries261
    data=game_data_manager.current
    claims=saved.setdefault("finds268",[])
    if context in claims:return []
    lines=[];awarded=False
    for code,n in goods.items():
        if type(n) is not int or not 0<n<=8:raise ValueError("Invalid city find")
        if code in pack261.BASE_CODES|pack261.EXTRA_CODES:
            recipe=data.recipes_riddles.recipes.get(code)
            name=recipe.name if recipe else injuries261.EXTRA_SUPPLIES.get(code)
            if not name:raise ValueError("Unknown city supply "+code)
            pack=edge[pack261.KEY]
            pack261.refresh(edge,items)
            take=min(n,max(0,pack["capacity"]-len(pack["ids"])))
            for _ in range(take):
                row=Item(id=uuid.uuid4(),owner_char_id=char.id,hut_id=char.hut_id,template_code=code,category=ItemCategory.CONSUMABLE,
                        quantity=1,durability=1,max_durability=1,quality_score=40,rarity=ItemRarity.COMMON,
                        genetics={"custom_name":name,"stats":dict(recipe.base_stats) if recipe else {},"source268":context})
                db.add(row);items.append(row);pack["ids"].append(str(row.id))
            if take:lines.append(f"{name} +{take}");awarded=True
            if take<n:lines.append("В походном комплекте не хватило места; остаток оставлен на месте.")
        elif code in core.materials:
            lines.append(core.add_material(edge,code,n));awarded=True
        else:raise ValueError("Unknown city material "+code)
    if awarded:claims.append(context)
    return lines

def check_result(char,edge,saved,scene,choice,prepared=False):
    """Native sealed D20 and effective attribute/curses/mastery; secret never projected."""
    meta=choice.get("city268") or {};rule=meta.get("check")
    if not rule:return None
    from app.domains.world import survival as core
    core.check(len(settings.fate201_secret.encode())>=32,"Городской проход временно недоступен")
    stat=rule.get("stat","intellect");base=int(variant(saved,rule.get("dcWhen")) or rule.get("dc",12))
    score=min(5,attributes203.excess(char,stat)//3)-int(char.stamina<8)*2
    gear=edge.get("gear268") or {}
    if meta.get("weaponUse") and gear.get("workingWeapon"):
        score+=7 if gear.get("trait")=="voids" and scene["id"]=="gate" else 2
    elif rule.get("gear") in edge.get("adventureGear164",()):score+=2
    job=rule.get("profession") or {"strength":"carpenter","dexterity":"hunter","intellect":"carpenter","will":"herbalist"}.get(stat)
    if job and job_ok(char,job):score+=1
    if saved.get("mist268") and rule.get("weather",True):base+=1
    die=difficulty260.stable_d20(settings.fate201_secret,"city268",char.id,saved["attempt268"],scene["id"],choice["id"],len(saved.get("decisions",())))
    margin=die+score+fate199.sealed_luck(settings.fate201_secret.encode(),char.id)+4*bool(prepared)-base
    tier="critical_success" if die==20 else "critical_failure" if die==1 else "success" if margin>=0 else "partial" if margin>=-3 else "failure"
    return tier

def decision_row(saved,scene,ident,label,text):
    saved.setdefault("decisions",[]).append({"stage":scene["title"],"stageId":scene["id"],
        "choiceId":ident,"choice":label,"result":text})
    saved["lastSeenAt"]=int(time.time())

async def finish_ending(db,char,raw,edge,items,story,saved,ending_id,prose,*,terminal=None):
    from app.domains.world import survival as core, expedition, adventure164, xp203, wisdom266
    from app.domains.combat.service import grant_item_to_character
    ending=next((e for e in story["endings"] if e["id"]==ending_id),None)
    core.check(ending is not None,"Эта развязка ещё недоступна")
    previous=set(saved.get("endings",()))
    city=raw.setdefault(KEY,{})
    rewards=city.setdefault("endingClaims",[])
    note=[]
    if terminal is None and ending_id in GOOD and char.hp>0:
        city["unlocked"]=True
        if ending_id not in rewards:
            recipe,materials=GOOD[ending_id]
            from app.core.game_data import game_data_manager
            catalogue=game_data_manager.current
            definition=catalogue.recipes_riddles.recipes.get(recipe)
            core.check(definition is not None,"Рецепт города пока недоступен")
            if recipe not in (char.unlocked_recipes or []):
                char.unlocked_recipes=[*(char.unlocked_recipes or []),recipe]
                note.append("В мастерской записан рецепт: "+definition.name+".")
            for code,qty in materials.items():
                mat=catalogue.get_material(code)
                core.check(mat is not None,"Награда города пока недоступна")
                await grant_item_to_character(db,char.id,char.hut_id,code,"RESOURCE",qty,mat.name)
                note.append(mat.name+f" +{qty}.")
            rewards.append(ending_id)
            city.setdefault("firstUnlockAt",int(time.time()))
            await xp203.award(db,char,"adventure",ID+":"+ending_id)
            wisdom266.mark(raw,"city_unlocked268")
        else:note.append("Эта благодарность уже получена. Новый путь открыт, повторного дара нет.")
    full=" ".join(filter(None,[prose,ending["description"],*note]))
    saved.setdefault("endings",[])
    if ending_id not in previous:saved["endings"].append(ending_id)
    saved["lastEnding"]=ending_id
    saved.setdefault("endingProse239",{}).setdefault(ending_id,full)
    saved["lastDecisions"]=list(saved.get("decisions",()))
    if saved["lastDecisions"]:
        saved["lastDecisions"][-1]["result"]=full
    saved["lastFlags227"]=list(saved.get("flags",()))
    saved.setdefault("endingDecisions",{}).setdefault(ending_id,[{"stage":d["stage"],"choice":d["choice"]} for d in saved["lastDecisions"]])
    for key in ("stage","flags","battle268","battleNext268","battleFlags268","delayedHeal268"):
        saved.pop(key,None)
    edge.pop(adventure164.SCENE,None)
    edge[adventure164.ENDING_RECEIPT]=ending_id
    edge["_decisionProse163"]=full
    edge["notice"]=full
    expedition.record(char,story["title"],{"narrative":full})
    if terminal:
        await core.finish(db,char,raw,edge,True,city_loss=terminal)

def set_stage(edge,saved,stage,story):
    from app.domains.world import survival as core
    core.check(any(s["id"]==stage for s in story["scenes"]),"Путь в городе пока недоступен")
    saved["stage"]=stage
    edge["adventure164"]["stage"]=stage

async def apply_loss(db,char,raw,edge,items,story,saved,scene,prose):
    from app.domains.world import life153, survival as core, wisdom266
    if char.hp>0:return False,prose
    step=len(saved.get("decisions",()))
    result=life153.city_loss(char,raw,attempt=saved["attempt268"],step=step,cause=scene["title"])
    core.check(result.get("applied"),"Этот исход уже записан")
    wisdom266.mark(raw,"city_loss268")
    saved["flags"]=sorted(set(saved.get("flags",()))|{"FLAG_268_GHOST"})
    prose+=" Одна искра погасла. "+("Дорога оборвалась." if result["terminal"] else "Тебе удалось подняться в городе, но след встречи останется.")
    if result["terminal"]:
        await finish_ending(db,char,raw,edge,items,story,saved,LOST,prose,terminal=(saved["attempt268"],step))
        return True,prose
    return False,prose

def battle_present(char,edge,saved,scene,story):
    from app.domains.world import tikhovodie268_combat as combat
    result=combat.present(char,saved,edge)
    prefix=f"side164:{ID}:{scene['id']}:citybattle:"
    choices=[{**c,"id":prefix+c["id"]} for c in result["choices"]]
    from app.domains.world import tikhovodie273_npc
    meta=dict(title=story["title"],storyId=ID,stage=scene["id"],stageNumber=len(saved.get("decisions",()))+1,art=ART,city268=True,battle268=result.get("meta"))
    if witnessed:=tikhovodie273_npc.illustration(ID,scene["id"],saved):
        meta["art165"]={"src":witnessed,"effects":[],"roadScene":True}
    return dict(id=ID+":"+scene["id"],title=result["title"],description=result["description"],art=ART,choices=choices),meta

async def battle_choice(db,char,raw,edge,items,story,saved,scene,action):
    from app.domains.world import tikhovodie268_combat as combat, survival as core, expedition
    prefix=f"side164:{ID}:{scene['id']}:citybattle:"
    core.check(action.startswith(prefix),"Сначала закончи схватку")
    act=action[len(prefix):]
    public=combat.present(char,saved,edge,items)
    row=next((c for c in public["choices"] if c["id"]==act),None)
    core.check(row is not None,"Такого действия в схватке нет")
    try:result=await combat.advance(db,char,raw,edge,saved,items,act)
    except ValueError as exc:core.check(False,str(exc))
    prose=result["text"];decision_row(saved,scene,"citybattle:"+act,row["label"],prose)
    terminal,prose=await apply_loss(db,char,raw,edge,items,story,saved,scene,prose)
    if terminal:return
    if result["status"]!="active":
        if result["status"]=="victory":
            saved["flags"]=sorted(set(saved.get("flags",()))|set(saved.pop("battleFlags268",[])))
        else:saved.pop("battleFlags268",None)
        # Helpers clear native state only once; no independent encounter result.
        saved.pop("battle268",None);saved.pop("battleNext268",None)
        target=result.get("next_scene")
        if target in {e["id"] for e in story["endings"]}:
            await finish_ending(db,char,raw,edge,items,story,saved,target,prose)
            return
        set_stage(edge,saved,target,story)
    saved["decisions"][-1]["result"]=prose
    edge["_decisionProse163"]=edge["notice"]=prose;edge["noticeWithinEvent153"]=True
    expedition.refresh(items,edge,char)

async def choose(db,char,raw,edge,items,story,saved,scene,action):
    from app.domains.world import survival as core, expedition, adventure164, wisdom266
    if saved.get("battle268"):
        return await battle_choice(db,char,raw,edge,items,story,saved,scene,action)
    prep=action.endswith(PREP)
    base=action.removesuffix(PREP)
    choice=next((c for c in scene["choices"] if adventure164.action_id(story,scene,c)==base),None)
    core.check(choice is not None,"Такого решения нет")
    expedition.refresh(items,edge,char)
    core.check(not adventure164.requirement(char,edge,saved,choice),"Условие действия не выполнено")
    meta=choice.get("city268") or {}
    paid=dict(meta.get("cost") or {})
    if prep:
        code=prep_code(edge,choice);core.check(code is not None,"Припасы недоступны")
        paid[code]=paid.get(code,0)+1
    await debit(db,char,edge,items,paid)
    if encounter:=meta.get("fight"):
        # One native battle, not a second dice check or scripted damage.
        from app.domains.world import tikhovodie268_combat as combat
        success=meta.get("fightVictory") or choice.get("next_scene") or "heart"
        failure=meta.get("fightDefeat") or ("cage" if encounter=="measurer" else "rest")
        try:combat.start(char,saved,edge,items,encounter,victory_scene=success,defeat_scene=failure,attempt=saved["attempt268"])
        except ValueError as exc:core.check(False,str(exc))
        saved["battleFlags268"]=list(meta.get("victoryFlags",choice.get("set_flags",())))
        prose="Ты вступил в схватку. "
        decision_row(saved,scene,choice["id"],choice["label"],prose)
        edge["_decisionProse163"]=edge["notice"]=prose
        return
    hp_before=char.hp
    tier=check_result(char,edge,saved,scene,choice,prep)
    good=tier in (None,"critical_success","success","partial")
    rule=meta.get("check") or {}
    resolved_target=variant(saved,meta.get("dynamic"))
    text=(meta.get("dynamicResult",{}).get(resolved_target) or choice["result_text"]) if good else (rule.get("failureText") or rule.get("hint") or "Попытка сорвалась; ты сохранил путь назад, но не достиг цели.")
    notes=[]
    if prep:notes.append("Припас использован: "+PREP_NAMES[code]+".")
    if tier=="partial":notes.append("Дело поддалось не сразу; пришлось приложить больше усилий.")
    elif tier in ("failure","critical_failure"):
        if hint:=rule.get("hint"):
            if hint!=text:notes.append(hint)
        wisdom266.mark(raw,"checks")
    # Actual costs and damage, no fabricated state or speculative narrative.
    # Checks consume one effort, failed hard work consumes more; zero stamina
    # has a safe retreat/failure path instead of an unclickable city.
    if tier:
        char.stamina=max(0,min(char.max_stamina,char.stamina+curse202.stamina(char,-(1 if good else 3))))
        if not good:
            damage=max(0,min(60,int(rule.get("damage",0))))
            if tier=="critical_failure":damage=min(60,damage+4)
            if prep:damage=max(0,damage-3)
            _,armor,_,_=mastery.benefits([i for i in items if i.equipped_slot and i.durability>0])
            damage=max(0,round(damage*(1-min(.35,armor))))
            char.hp-=curse202.damage(char,damage)
        elif tier=="partial":
            char.stamina=max(0,char.stamina-2)
    # Existing normalized effects, only for actual successful branch.
    if meta.get("hurt"):
        char.hp-=curse202.damage(char,max(0,min(60,int(meta["hurt"]))))
        notes.append("Не обошлось без ранения.")
    if good:
        notes.extend(await adventure164._effects(db,char,raw,edge,items,saved,story,choice["id"],choice.get("effects",[])))
        saved["flags"]=sorted(set(saved.get("flags",()))|set(choice.get("set_flags",())))
        notes.extend(await gain(db,char,edge,items,saved,f"{scene['id']}:{choice['id']}",meta.get("gain") or {}))
    elif meta.get("failFlags"):
        saved["flags"]=sorted(set(saved.get("flags",()))|set(meta["failFlags"]))
    if meta.get("weaponUse"):
        working=next((i for i in items if cudgel266.exact(i) and cudgel266.owned(char,i) and i.equipped_slot=="MAIN_HAND" and i.durability>0 and not curse202.no_weapon(char)),None)
        if working:
            # Only a witnessed successful contribution; carrying a spare has no credit.
            if good:
                if choice.get("ending_id") in GOOD and choice["ending_id"] not in saved.get("endings",()) and char.hp>0:
                    category="unique"
                elif meta.get("contribution")=="rescue":category="rescue"
                elif tier is not None and hp_before<=max(1,char.max_hp//5) and char.hp>0:category="critical"
                else:category="adventure"
                cudgel266.record_use(char,f"city268:{saved['attempt268']}:{scene['id']}:{choice['id']}",
                  scene["title"],item=working,category=category,location="Тиховодье",outcome="Успех" if tier!="partial" else "Частичный успех")
            before=working.durability
            expedition.wear([working],char=char,weapon=True,edge=edge)
            cudgel266.record_break(working,before,working.durability,source="Тиховодье")
    if scene["id"]=="v3" and not felix_absent(raw):
        relation=felix212.read(raw)
        if "city268_stove" not in relation["seen"]:
            relation["seen"].append("city268_stove")
            relation["lastAt"]=raw.get("journeys",0)
            raw[felix212.KEY]=relation
        if good:felix212.apply_raw(raw,meta.get("felixOnLive",[]))
    prose=" ".join(filter(None,[text,*notes]))
    decision_row(saved,scene,choice["id"],choice["label"],prose)
    terminal,prose=await apply_loss(db,char,raw,edge,items,story,saved,scene,prose)
    if terminal:return
    nxt=resolved_target or choice.get("next_scene")
    end=choice.get("ending_id")
    if not good:
        if rule.get("failEnding"):end=rule["failEnding"];nxt=None
        elif rule.get("failScene"):nxt=rule["failScene"];end=None
        elif end in GOOD: end={"END_268_MILL":"END_268_HOLLOW","END_268_NAMES":"END_268_DEBT","END_268_DRY":"END_268_BARGE"}[end];nxt=None
    # No positive final on the same action that consumed a life.
    if "Одна искра погасла" in prose and end in GOOD:
        end={"END_268_MILL":"END_268_HOLLOW","END_268_NAMES":"END_268_DEBT","END_268_DRY":"END_268_BARGE"}[end];nxt=None
    saved["decisions"][-1]["result"]=prose
    if end:
        await finish_ending(db,char,raw,edge,items,story,saved,end,prose)
        if raw.get("edge"):expedition.refresh(items,edge,char)
        return
    else:set_stage(edge,saved,nxt,story)
    if raw.get("edge"):
        edge["_decisionProse163"]=edge["notice"]=prose
        edge["noticeWithinEvent153"]=True
        expedition.refresh(items,edge,char)

async def emergency_exit(db,char,raw,edge,items,*,home=False):
    from app.domains.world import survival as core, expedition, adventure164
    saved=progress(raw)
    story=data()
    # Outside combat/captivity, pause naturally on the approach. Preserve
    # stage, consumed items, route facts, and actual biography across return.
    core.check(not saved.get("battle268"),"Сначала выбери отступление среди боевых действий")
    captive=saved.get("stage") in {"cage","guard_cell","guard_bargain"}
    if captive:
        # Voluntary abandonment is a distinct adverse final and never awards
        # a gift or life loss. The city exit is not a second battle.
        scene=next(s for s in story["scenes"] if s["id"]==saved["stage"])
        text="Ты отказался от дальнейшего сопротивления и искал возможность выбраться. Дело в городе осталось неоконченным."
        decision_row(saved,scene,"voluntary_exit","Покинуть город",text)
        await finish_ending(db,char,raw,edge,items,story,saved,ESCAPE,text)
    else:
        edge.pop(adventure164.SCENE,None)
        edge["notice"]="Путь к городу запомнен. Возврат к этой встрече не отменяет сделанных поступков."
    if home:
        await core.finish(db,char,raw,edge)
