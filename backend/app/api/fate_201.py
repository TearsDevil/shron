"""Authenticated 0.9.0 candidate endpoints. All mutating commands lock the
native character, revision and item rows; no test-only fixture endpoint."""
import time, uuid
from copy import deepcopy
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, StrictInt
from sqlalchemy import select,text
from app.api.hut import Database, UserId, load_character
from app.domains.world import fate201 as f, fate200 as rules, custody201 as custody, curse202, decision_memory196 as memory, decision_receipt163 as receipts, life153, tale_discovery215
from app.domains.hut.service import publish_resident, resident_location
from app.models.game import Character,Hut,Item,ItemCategory,ItemRarity,CharacterStatus

router=APIRouter(prefix="/v201",tags=["Цена судьбы"])
class Body(BaseModel):model_config=ConfigDict(extra="forbid")
class Preview(Body):
    revision:StrictInt=Field(ge=0)
    delta:dict[str,StrictInt]
class Command(Body):
    revision:StrictInt=Field(ge=0)
    operation:uuid.UUID
class Allocate(Command):
    delta:dict[str,StrictInt]
    quote:str=Field(max_length=128)
class Cleanse(Command):
    curse:str=Field(max_length=32)
    method:str=Field(pattern="^(npc|rite)$")
class LastFerry210(Command):
    action:str=Field(pattern="^(arm|cancel|pay)$")
class TaleCommand(Command):
    story:str|None=Field(default=None,max_length=40)
class Choose(TaleCommand):action:str=Field(min_length=1,max_length=180)

async def normal_items(db,char,*,lock=False):
    stmt=select(Item).where(Item.owner_char_id==char.id,Item.hut_id==char.hut_id,Item.quantity>0).order_by(Item.id)
    if lock:stmt=stmt.with_for_update()
    return list((await db.scalars(stmt)).all())

def no_cache(response):response.headers["Cache-Control"]="private, no-store"
def check_access(char,*,existing_tale=False,existing_curse=False):
    # During a compatible rollback, a committed ending may have cleared
    # active presence before the HTTP response reached the client. Permit
    # only existing tale reads/replays under the account's server marker.
    prior=f.saved_tale(char.narrative)
    if not f.accessible(char) and not (existing_tale and prior) and not (existing_curse and f.CONDITIONS in (char.narrative or {})):
        f.fail("Продолжение временно недоступно",404)
    f.secret()
def allocation_allowed(char):
    if not f.enabled() or f.away(char.narrative) or char.status!=CharacterStatus.IDLE or not resident_location(char)[1]:
        f.fail("Распредели очки у очага")
async def char_read(db,user,*,existing_tale=False):
    char=await load_character(db,user)
    check_access(char,existing_tale=existing_tale);return char
async def char_write(db,user,*,hut_lock=False,existing_tale=False,existing_curse=False,allow_sleep251=False):
    if hut_lock:
        h_id=await db.scalar(select(Character.hut_id).where(Character.user_id==user))
        if h_id is None:f.fail("Персонаж не найден",404)
        house=await db.get(Hut,h_id,with_for_update=True,populate_existing=True)
        if house is None:f.fail("Изба недоступна")
    char=await load_character(db,user,lock=True,allow_fate201=True,allow_sleep251=allow_sleep251)
    if hut_lock and char.hut_id!=house.id:f.fail("Состав избы изменился")
    check_access(char,existing_tale=existing_tale,existing_curse=existing_curse);return char
def generic(exc):
    if isinstance(exc,(f.RuleError,custody.CustodyError)):f.fail()
    raise exc
def item_name(i):
    from app.core.game_data import game_data_manager
    g=i.genetics or {}
    name=g.get("custom_name") or g.get("name")
    if name and name!=i.template_code:return name
    cfg=game_data_manager.current
    mat=cfg.get_material(i.template_code)
    recipe=cfg.recipes_riddles.recipes.get(i.template_code)
    return mat.name if mat else recipe.name if recipe else i.template_code

def localize_tale_observed(observed,items):
    """Use actual native catalogue names for measured new tale details."""
    from app.domains.world import survival
    import re
    names={code:row.get("name",code) for code,row in survival.materials.items()}
    for item in items:names[item.template_code]=item_name(item)
    for row in observed:
        if row.get("label") not in {"Находка","Снаряжение"}:continue
        row["text"]=re.sub(r"\b[a-z][a-z0-9_]+\b",lambda m:names.get(m.group(0),m.group(0)),row["text"])

def compose_ending_prose(receipt, description):
    """Keep the observed choice and authored ending, without a repeated paragraph."""
    receipt, description = receipt.strip(), description.strip()
    r, d = " ".join(receipt.split()).casefold(), " ".join(description.split()).casefold()
    if not r or d.startswith(r): return description
    if not d or r.endswith(d): return receipt
    return receipt + " " + description

def ending_view(run,char=None):
    key=(run or {}).get("ending")
    if not key:return None
    e=next((x for x in f.catalogue(f.story_id(run))["endings"] if x["id"]==key),None)
    if not e:return None
    out={k:e[k] for k in ("id","title","description","category")}
    if f.story_id(run)==f.FERRY and key=="END_209_40" and not run.get("deathLastSpark209",False):
        out.update(title="Искра в тёмной воде",description="Одна искра угасла, но остальные ещё связывают тебя с очагом.")
    if key=="END_209_15" and (run or {}).get("relicAward209"):
        out["art"]="relic209/discovery.webp"
    if key=="END_209_15" and (run or {}).get("relicRepeat209"):
        out.update(description="Ты снова у последнего берега. Нового весла не осталось.")
    if key=="END_209_35":
        flags=set((run or {}).get("flags",()))
        who="Фома" if "betrayed_foma_209" in flags else "купец" if "betrayed_merchant_209" in flags else None
        if who:out.update(description="Долг, переданный тобой другому, остался с ним. Твой спутник — "+who+".")
    return out
def public_tale(char,state,run,items,story=None):
    story=story or f.story_id(run)
    discovery=tale_discovery215.enabled()
    known=tale_discovery215.known_ids(char.narrative,state,run) if discovery else None
    if discovery and story not in known:story=None
    active=f.active(run)
    stage=f.present(char,run,items)
    battle=(run or {}).get("scribe213") or (run or {}).get("keeper209")
    battle_view=None
    if battle:
        if (run or {}).get("scribe213"):
            from app.domains.world import scribe213 as adapter
        else:
            from app.domains.world import keeper209 as adapter
        battle_view=adapter.view(char,battle,items,run=run)
        if battle.get("status")=="active" and stage:stage={**stage,"choices":[]}
    all_saved={**state.get("archives",{}),**({story:run} if run else {})}
    choices=known if discovery else [f.STORY]+[k for k in f.STORIES[1:] if f.story_enabled(k) or k in all_saved or story==k]
    tales=[dict(id=k,title=f.tale_title(k),saved=k in all_saved,active=k==story and active,
                available=(not active or k==story)) for k in choices]
    state_custody=(run or {}).get("custody",{})
    public_items={str(i.id):item_name(i) for i in items}
    can_start=bool(story and not (run and run.get("stage")) and f.admission(char,run,story))
    hint={}
    if discovery:
        hint={"discovery215":True}
        if story and not active:
            hint.update(region215=f.region_name(story),summary215=tale_discovery215.summary(char.narrative,story),
                        startHint215=None if can_start else tale_discovery215.start_hint(char,run,story))
        elif not story:hint["startHint215"]="По дороге прислушивайся к путникам. Встреченные предания останутся здесь."
    if story and f.replay_locked251(char,run,story):
        hint["startHint215"]=None
    return dict(revision=state["revision"],story=story,title=f.tale_title(story) if story else "Большие предания",tales=tales,battle=battle_view,started=bool(run),active=active,canStart=can_start,**hint,
        stage=stage,result=(run or {}).get("receipt"),observed=(run or {}).get("observed",[]),
        ending=ending_view(run,char),hp=char.hp,stamina=char.stamina,sparks=life153.public(char.narrative).get("sparks"),
        location=(stage or {}).get("location"),
        curses=curse202.public_curses(char),
        wounds=(run or {}).get("wounds",0),poison=bool((run or {}).get("poison")),
        custody=[dict(code=e["code"],name=public_items.get(k,e["code"]),state=e["state"],quantity=e["quantity"])
                 for k,e in sorted(state_custody.items()) if e["state"]!="returned"],
        availableItems=[dict(code=i.template_code,name=item_name(i),quantity=i.quantity) for i in sorted(rules.available_items(char,run or {},items),key=lambda i:str(i.id))])
async def load_run(db,char,state,*,lock=False):
    items=await custody.owned_items_for_custody(db,char,lock=lock)
    held=await custody.load_custody(db,char,lock=lock)
    if not state.get("run") and not state.get("archives") and any(e["state"] in custody.BLOCKED for e in held.values()):
        raise custody.CustodyError("missing tale for protected inventory")
    return f.hydrate(char,state,held),items,held

@router.get("/character")
async def profile(response:Response,user_id:uuid.UUID=UserId,db=Database):
    no_cache(response)
    try:
        char=await char_read(db,user_id);st=await f.read_state(db,char)
        return f.public_profile(char,st["revision"],run=st.get("run"),items=await normal_items(db,char))
    except f.RuleError as e:generic(e)
@router.post("/character/guide")
async def acknowledge_guide230(body:Body,response:Response,user_id:uuid.UUID=UserId,db=Database):
    """Reading the character lesson has no XP, items, revision or quest effects.
    Lock the hero and keep the acknowledgement across devices and retries.
    """
    no_cache(response)
    try:
        char=await char_write(db,user_id,allow_sleep251=True)
        progress=f.progress230(char)
        if not progress["guideSeen"]:
            if not f.enabled() or char.onboarding_step<5 or progress["earned"]<=0:
                f.fail("Сначала продолжи свой путь")
            char.narrative={**(char.narrative or {}),f.GUIDE230:True}
            await db.commit()
        return {"guideSeen":True}
    except f.RuleError as e:generic(e)

@router.post("/character/preview")
async def preview(body:Preview,response:Response,user_id:uuid.UUID=UserId,db=Database):
    no_cache(response)
    try:
        char=await char_read(db,user_id);allocation_allowed(char)
        st=await f.read_state(db,char)
        if body.revision!=st["revision"]:f.fail("Состояние изменилось")
        p=f.proposed(char,body.delta)
        return {**f.public_profile(char,st["revision"],p,run=st.get("run"),items=await normal_items(db,char)),"delta":body.delta,"quote":f.quote_for(char,st["revision"],body.delta)}
    except f.RuleError as e:generic(e)
@router.post("/character/allocate")
async def allocate(body:Allocate,response:Response,user_id:uuid.UUID=UserId,db=Database):
    no_cache(response)
    try:
        char=await char_write(db,user_id,allow_sleep251=True);state=await f.read_state(db,char,lock=True)
        d=f.payload_digest("allocate",body)
        if (prior:=await f.replay(db,char,state,body,d)) is not None:return prior
        allocation_allowed(char)
        p=f.validate_quote(char,body.revision,body.delta,body.quote);f.set_profile(char,p)
        # Preserve, but don't duplicate, custody/condition state when no tale
        # active. Intermediate profile commands only update native skills.
        run=f.hydrate(char,state,await custody.load_custody(db,char,lock=False))
        items=await normal_items(db,char)
        return await f.finish_operation(db,char,state,run,body,d,lambda:f.public_profile(char,state["revision"],run=run,items=items))
    except (f.RuleError,custody.CustodyError) as e:generic(e)
@router.post("/character/cleanse")
async def cleanse(body:Cleanse,response:Response,user_id:uuid.UUID=UserId,db=Database):
    no_cache(response)
    try:
        char=await char_write(db,user_id,hut_lock=True,existing_curse=True);st=await f.read_state(db,char,lock=True)
        digest=f.payload_digest("cleanse",body)
        if (prior:=await f.replay(db,char,st,body,digest)) is not None:return prior
        items=await normal_items(db,char,lock=True)
        menu=next((x for x in curse202.public_curses(char,items) if x["code"]==body.curse),None)
        if not menu or not any(m["id"]==body.method and m["available"] for m in menu["cureMethods"]):
            f.fail("Сейчас обряд недоступен")
        cs=f.condition_state(char)
        if body.method=="rite":
            for code,count in rules.CURE_PRICE.items():
                for item in items:
                    if item.template_code!=code or item.quantity<=0 or rules.protected(item):continue
                    take=min(count,item.quantity);item.quantity-=take;count-=take
                    if item.quantity==0:await db.delete(item)
                    if count==0:break
                if count:f.fail("Не хватает припасов")
        cs["curses"].pop(body.curse)
        from app.domains.world import xp203
        await xp203.award(db,char,"cleanse",body.curse)
        f.save_condition_state(char,cs)
        run=f.hydrate(char,st,await custody.load_custody(db,char,lock=False))
        out=await f.finish_operation(db,char,st,run,body,digest,
            lambda:f.public_profile(char,st["revision"],run=run,items=items))
        await publish_resident(db,char)
        return out
    except (f.RuleError,custody.CustodyError) as e:generic(e)

@router.post("/character/last_ferry")
async def last_ferry(body:LastFerry210,response:Response,user_id:uuid.UUID=UserId,db=Database):
    """Explicit preparation/payment at hearth; native locked replay ledger."""
    no_cache(response)
    from app.domains.world import last_ferry210 as lf
    try:
        char=await char_write(db,user_id,hut_lock=True);st=await f.read_state(db,char,lock=True)
        digest=f.payload_digest("last_ferry210",body)
        if (prior:=await f.replay(db,char,st,body,digest)) is not None:return prior
        items=await normal_items(db,char,lock=True)
        try:await lf.command(db,char,items,body.action,now=life153.now())
        except ValueError as exc:f.fail(str(exc))
        run=f.hydrate(char,st,await custody.load_custody(db,char,lock=False))
        out=await f.finish_operation(db,char,st,run,body,digest,
            lambda:f.public_profile(char,st["revision"],run=run,items=items))
        await publish_resident(db,char)
        return out
    except (f.RuleError,custody.CustodyError) as e:generic(e)

@router.get("/tale")
async def tale_view(response:Response,story:str|None=None,resume:bool=False,user_id:uuid.UUID=UserId,db=Database):
    no_cache(response)
    try:
        char=await char_read(db,user_id,existing_tale=True);state=await f.read_state(db,char)
        requested=tale_discovery215.selected_story(char.narrative,state,story)
        if tale_discovery215.enabled() and requested is None:
            run,items,held=await load_run(db,char,state)
            return public_tale(char,state,run,items)
        state,target=f.select_story(state,requested)
        run,items,held=await load_run(db,char,state)
        if not tale_discovery215.enabled() and not f.story_enabled(target) and not run:f.fail("Продолжение временно недоступно",404)
        view=public_tale(char,state,run,items,target)
        if resume and view.get("active"):
            from app.domains.world import tale_context215
            if reminder:=tale_context215.resume_context(run,view.get("stage")):
                view={**view,"resumeContext":reminder}
        return view
    except (f.RuleError,custody.CustodyError) as e:generic(e)
@router.post("/tale/start")
async def tale_start(body:TaleCommand,response:Response,user_id:uuid.UUID=UserId,db=Database):
    no_cache(response)
    try:
        char=await char_write(db,user_id,hut_lock=True,existing_tale=True);state=await f.read_state(db,char,lock=True)
        d=f.payload_digest("start",body)
        if (prior:=await f.replay(db,char,state,body,d)) is not None:return prior
        requested=tale_discovery215.selected_story(char.narrative,state,body.story)
        if tale_discovery215.enabled() and requested is None:f.fail("Предание пока не встречалось",404)
        state,target=f.select_story(state,requested)
        prior,items,held=await load_run(db,char,state,lock=True)
        # No fresh adventure under the kill switch. A stage-less captive
        # ending remains active and may start its required recovery route.
        if not f.new_tales_enabled(target) and not (prior and f.away(char.narrative) and prior.get("captivity")=="held") and not f.can_drain_oath211(char,prior,target) and not f.can_recover_felix(char,prior,target):
            f.fail("Продолжение временно недоступно",404)
        if prior and prior.get("stage"):f.fail("Предание уже начато")
        from app.domains.world import state223, survival
        await state223.settle_home(db, char, force=True)
        if not f.admission(char,prior,target):f.fail("Сначала заверши текущее дело")
        # Actor/session reservations are native even before status changes.
        # Pair invitations lock character rows before inserting actors.
        from app.domains.world import coop156
        from app.domains.combat import coop_battle157
        if await db.scalar(text("SELECT to_regclass('public.shron_coop_actor156') IS NOT NULL")):
            actor=await coop156.actor_live(db,char.id)
            if actor and actor["expires_at"]>int(time.time()):f.fail("Сначала заверши совместную историю")
        if await db.scalar(text("SELECT to_regclass('public.shron_coop_battle_actor157') IS NOT NULL")):
            actor=await coop_battle157.actor_live(db,char.id)
            if actor and actor["expires_at"]>int(time.time()):f.fail("Сначала заверши совместный бой")
        life153.ensure_alive(char.narrative or {})
        raw = dict(char.narrative or {})
        recovery_only252=bool(prior and prior.get("ending")
            and not prior.get("stage") and not (raw.get("tale251",{}).get(target,{}).get("heard")))
        if prior and prior.get("ending"):
            f.repair_tale_history252(raw,{**state,"run":prior})
            row=raw.setdefault("tale251",{}).setdefault(target,{})
            row["seen"]=sorted(set(row.get("seen",[]))|{prior["ending"]})
            row["heard"]=False
        char.narrative = raw
        run=f.init_run(char,prior,held,target,other=state.get("archives",{}).get(f.STORY))
        if recovery_only252:run["recoveryOnly252"]=True
        f.set_profile(char,f.profile(char))  # freeze only verified current milestones
        char.status=CharacterStatus.EXPEDITION
        out=await f.finish_operation(db,char,state,run,body,d,lambda:public_tale(char,state,run,items,f.story_id(run)))
        # Broadcast local character presence after commit, never hidden facts.
        await publish_resident(db,char)
        return out
    except (f.RuleError,custody.CustodyError) as e:generic(e)
@router.post("/tale/choice")
async def tale_choice(body:Choose,response:Response,user_id:uuid.UUID=UserId,db=Database):
    no_cache(response)
    try:
        char=await char_write(db,user_id,hut_lock=True,existing_tale=True);state=await f.read_state(db,char,lock=True)
        d=f.payload_digest("choice",body)
        if (prior:=await f.replay(db,char,state,body,d)) is not None:return prior
        if not f.enabled() and not f.away(char.narrative):
            f.fail("Продолжение временно недоступно",404)
        run,items,held=await load_run(db,char,state,lock=True)
        if not run or not run.get("stage") or run.get("rules_version")!=f.VERSION or char.status!=CharacterStatus.EXPEDITION:f.fail()
        if body.story is not None and body.story!=f.story_id(run):f.fail("Команда другого предания")
        if any((run.get(key) or {}).get("status")=="active" for key in ("keeper209","scribe213")):f.fail("Сначала заверши столкновение")
        run.pop("keeper209",None);run.pop("scribe213",None)
        story=f.story_id(run); cat=f.catalogue(story)
        life153.ensure_alive(char.narrative or {})
        s,c,o=f.resolve(char,run,items,body.action,state["revision"])
        visible=f.present(char,run,items)
        event=receipts.locate({"event":visible},body.action)
        before=receipts.capture(char,rules.receipt_state(run),rules.available_items(char,run,items))
        raw_before=deepcopy(char.narrative or {})
        def factory(ch,code,n,item_id):
            row=rules.make_item(ch,code,n,item_id)
            mapped=Item(id=row.id,owner_char_id=row.owner_char_id,hut_id=row.hut_id,template_code=row.template_code,
                        category=ItemCategory(row.category),quantity=row.quantity,genetics=row.genetics,
                        durability=row.durability,max_durability=row.max_durability,rarity=ItemRarity.COMMON)
            if code=="iron_strip" and o.get("_concealed_wire_find"):
                mapped.genetics={**mapped.genetics,"concealed":True}
            db.add(mapped);return mapped
        old_rescues=set((run.get("metrics") or {}).get("rescued",()))
        old_cures=set((run.get("metrics") or {}).get("cures",()))
        observed,ending=rules.apply(char,run,items,o,secret=f.secret(),choice=c,factory=factory,defer_defeat=True)
        had_defeat=bool(run.get("_pending_defeat"))
        if had_defeat:
            ending=await f.native_defeat(db,char,run,items,observed,state["revision"]+1)
        if story in f.FELIX_STORIES:
            from app.domains.world import felix212
            # Semantic markers are persisted in the same character transaction,
            # independent of retry/run UUID. Historical seeded flags are not events.
            markers=[e["name"]+":"+story+":"+o["id"] for e in o.get("effects",())
                     if e.get("type")=="flag" and e.get("name") in {"felix_saved","felix_betrayed","felix_debt","felix_crime","felix_dead","felix_trusted","felix_grudge","felix_debt_paid"}]
            felix212.apply_flags(char,markers)
            if "felix_memorial_visited" in run.get("flags",()):run["felixMemorial212"]=True
            if story==f.FELIX_MAP and not ending and s["id"]=="M21" and c["id"]=="C213M_M21_BATTLE":
                if not f.scribe_enabled() or run.get("scribeAttempt213") or run.get("stage")!="M213_BATTLE":f.fail()
                from app.domains.world import scribe213
                try:run["scribe213"]=scribe213.begin(char,run,items,revision=state["revision"]+1)
                except ValueError as exc:f.fail(str(exc))
                run["scribeAttempt213"]=True
        if story==f.FERRY:
            # The contract is actual: restriction remains until Erofey's
            # committed deed, not until arbitrary clock passage or ordinary rite.
            if ending=="END_209_22":
                char.narrative={**(char.narrative or {}),f.OATH:True}
            if s["id"]=="S21" and c["id"]=="V3_S21_4" and "ferry_oath_cleared209" in run.get("flags",()):
                raw=dict(char.narrative or {});raw.pop(f.OATH,None);char.narrative=raw
                run["flags"]=[x for x in run.get("flags",()) if x!="ferry_oath_no_weapon"]
            if not ending and s["id"]=="S36" and any(e.get("name")=="keeper_request209" for e in o.get("effects",())):
                from app.domains.world import keeper209
                try:run["keeper209"]=keeper209.begin(char,run,items,revision=state["revision"]+1)
                except ValueError as exc:f.fail(str(exc))
        if ending:
            char.status=CharacterStatus.EXPEDITION if run.get("captivity")=="held" else CharacterStatus.IDLE
            char.narrative={**(char.narrative or {}),"rest":life153.now(),"rest_s":0,"rest_h":0}
        end=next((e for e in cat["endings"] if e["id"]==ending),None)
        if ending and end is None:raise f.RuleError("ending")
        # Exact custody ledger transitions are flushed atomically before ordinary
        # consumers can see the newly returned slots. New items have UUIDs.
        await custody.sync_custody(db,char,items,run["custody"])
        blocked={k for k,e in run["custody"].items() if e["state"] in custody.BLOCKED}
        for item in list(items):
            if item.quantity<=0 and str(item.id) not in blocked:
                await db.delete(item);items.remove(item)
        await db.flush()
        relic_repeat=False
        if story==f.FERRY and end and end.get("relic209") is True:
            from app.domains.world import relic209
            relic=await relic209.settle(db,char,run,end,items)
            if relic is not None:observed.append({"label":"Реликвия","text":"Весло последнего берега."});run["relicAward209"]=True
            else:relic_repeat=True;run["relicRepeat209"]=True
        if story==f.FELIX_MAP and end and ending=="END_SCRIBE_BATTLE_WIN":
            from app.domains.world import scribe_relic213
            if not scribe_relic213.confirmed_victory(run):f.fail("Победа в схватке не подтверждена")
            relic=await scribe_relic213.settle(db,char,run,items)
            if relic is not None:
                observed.append({"label":"Реликвия","text":"Перо вычеркнутых имён."})
                run["scribeAward213"]=True
            else:
                run["scribeRepeat213"]=True
        # No terminal XP for refusal, death or defeat. Only observed semantic
        # actions may yield XP once. Better ending raises the completion target,
        # not a second completion award on repeated starts.
        amount=0 if had_defeat or f.oath_recovery_only211(run) or bool({"felix_recovery_only212","felix_memorial_only212"}&set(run.get("flags",()))) or end and end["category"] in {"voluntary_refusal","death","defeat"} else o.get("xp",0)
        xp=await f.grant_once(db,char,story+":decision:"+s["id"]+":"+c["id"],amount)
        if end and end["xpEligible"] and not f.oath_recovery_only211(run) and not bool({"felix_recovery_only212","felix_memorial_only212"}&set(run.get("flags",()))):
            xp+=await f.grant_once(db,char,story+":completion",f.BONUS[end["category"]])
        from app.domains.world import xp203
        if not had_defeat and not f.oath_recovery_only211(run) and not bool({"felix_recovery_only212","felix_memorial_only212"}&set(run.get("flags",()))) and not (end and end["category"] in {"voluntary_refusal","death","defeat"}):
            for ident in set((run.get("metrics") or {}).get("rescued",()))-old_rescues:
                xp+=await xp203.award(db,char,"rescue",story+":"+ident)
            for ident in set((run.get("metrics") or {}).get("cures",()))-old_cures:
                xp+=await xp203.award(db,char,"cleanse",ident)
        # Supplemental individualized prize is placed in actual inventory by
        # the same server factory and captured by the same native receipt.
        from app.domains.world import story_rewards252
        gift252=None
        if not had_defeat and not relic_repeat:
            gift252=story_rewards252.major(char,run,end,items,factory)
        if gift252:
            await db.flush()
            observed.append({"label":"Находка","text":gift252[0]+" ×1"})
        after=receipts.capture(char,rules.receipt_state(run),rules.available_items(char,run,items))
        prose=o["result_text"]
        if ending==rules.ENDING_DEATH:
            prose=("Последняя искра угасла. Теперь ты в Нави; очаг остаётся твоей связью с миром живых."
                   if story in f.FELIX_STORIES and life153.spirit(char.narrative)
                   else "Последнее, что помнишь — тёмная земля под щекой. Одна искра угасла.")
        elif ending==rules.ENDING_COLLAPSE:prose="Боль помешала выполнить задуманное. Сознание померкло."
        if story==f.FERRY and ending=="END_209_40":
            prose=("Последняя искра угасла. Теперь ты в Нави; путь возвращения открыт только у очага." if life153.spirit(char.narrative)
                   else "Одна искра угасла. Река не удержала тебя навсегда: очаг ещё удерживает тебя.")
        if relic_repeat:prose="Ты снова у последнего берега. Весло уже выбрало владельца; нового не осталось."
        if story==f.FELIX_MAP and ending=="END_SCRIBE_BATTLE_WIN" and run.get("scribeRepeat213"):
            prose="Писарь пал снова. Перо уже оказалось у того, кто первым вынес его из круга; нового пера нет."
        if end and not relic_repeat and not (story==f.FELIX_MAP and ending=="END_SCRIBE_BATTLE_WIN" and run.get("scribeRepeat213")) and not (story==f.FERRY and ending=="END_209_40" and not life153.spirit(char.narrative)):
            # Authored endings with actual death status; partial spark loss
            # must not print a literary last-life obituary.
            if story==f.FERRY and ending=="END_209_35":
                who="Фома" if "betrayed_foma_209" in run["flags"] else "купец" if "betrayed_merchant_209" in run["flags"] else None
                if who:prose+=" Твой спутник — "+who+" — остался с долгом."
            else:prose=compose_ending_prose(prose,end["description"])
        if gift252:prose+=" "+gift252[1]
        result=receipts.create(state["revision"]+1,event,before,after,text=prose,scope="side201")
        if xp and not any(row["kind"]=="xp" and row["name"]=="Опыт героя" for row in (result or {}).get("changes",[])):
            observed.append(dict(label="Опыт",text=f"+{xp}"))
        if result:result["changes"]+=memory.sparks_delta(raw_before,char.narrative or {})
        # Present only catalogue names for actual, already applied wear/finds.
        # Do not rewrite prior receipts or modify replay, item IDs, effects or costs.
        localize_tale_observed(observed,items)
        run["receipt"]=result;run["observed"]=observed
        run["decisions"].append(dict(stage=s["title"],stageId=s["id"],choiceId=c["id"],choice=c["label"],result=prose))
        from app.domains.world import village331
        await village331.accepted(db,char,run,c,result,state["revision"]+1)
        await memory.receipt(db,char,scope="side201",location_id=cat["region"],location_label=s.get("location") or f.region_name(story),
            story_id=story,story_label=cat["title"],stage_id=s["id"],decision_id=body.action,result=result,
            source=f"{run['id']}:{state['revision']}:{c['id']}",outcome_id=o["id"]+(":"+ending if ending else ""),extra_effects=observed)
        out=await f.finish_operation(db,char,state,run,body,d,lambda:public_tale(char,state,run,items,f.story_id(run)))
        if ending:await publish_resident(db,char)
        return out
    except (f.RuleError,custody.CustodyError) as e:generic(e)
@router.post("/tale/battle")
async def tale_battle(body:Choose,response:Response,user_id:uuid.UUID=UserId,db=Database):
    no_cache(response)
    try:
        # Keep the existing operation digest across both native tale foes.
        # The story and action are part of the signed body; global revision
        # and a single active tale serialize the accepted transaction.
        char=await char_write(db,user_id,hut_lock=True,existing_tale=True);state=await f.read_state(db,char,lock=True)
        digest=f.payload_digest("battle209",body)
        if (prior:=await f.replay(db,char,state,body,digest)) is not None:return prior
        run,items,held=await load_run(db,char,state,lock=True)
        if not run or char.status!=CharacterStatus.EXPEDITION:f.fail()
        story=f.story_id(run)
        if body.story not in (None,story):f.fail("Команда другого предания")
        scribe=story==f.FELIX_MAP and run.get("stage")=="M213_BATTLE"
        if scribe:
            from app.domains.world import scribe213 as adapter
            battle_key="scribe213";battle_title="Старый Писарь";stage="M213_BATTLE";scope="battle213"
            location="Чернолесье: круг у корней"
        elif story==f.FERRY and run.get("stage")=="S36":
            from app.domains.world import keeper209 as adapter
            battle_key="keeper209";battle_title="Держатель Весла";stage="S36";scope="battle209"
            location="Переправа"
        else:f.fail()
        battle=run.get(battle_key)
        if not battle or battle.get("status")!="active":f.fail("Схватка уже закончилась")
        life153.ensure_alive(char.narrative or {})
        view=adapter.view(char,battle,items,run=run)
        selected=next((x for x in view["actions"] if x["id"]==body.action and x.get("enabled",True)),None)
        if not selected:f.fail()
        before=receipts.capture(char,rules.receipt_state(run),rules.available_items(char,run,items))
        raw_before=deepcopy(char.narrative or {})
        try:b=await adapter.advance(db,char,run,items,battle,body.action,revision=state["revision"]+1)
        except ValueError as exc:f.fail(str(exc))
        run[battle_key]=b
        status=b["status"];observed=[];end=None
        if scribe:
            if b.get("felixOutcome") in {"flee","betrayal","sacrifice"}:
                run["flags"]=sorted(set(run.get("flags",()))|{"scribe_felix_absent213"})
            if body.action=="felix_call" and (receipt:=b.get("felixReceipt")) and receipt.get("message"):
                observed.append({"label":"Феликс","text":receipt["message"]})
        if status=="victory":
            flag="scribe_victory213" if scribe else "keeper_victory209"
            run["flags"]=sorted(set(run.get("flags",()))|{flag})
            if scribe:
                run["scribeWin213"]={"battle":battle_key,"startRevision":battle["startRevision"],"wonRevision":state["revision"]+1}
                run["scribe213Result"]={k:b.get(k) for k in ("foe","status","enemyHp","revision","startRevision")}
                prose="Перо сломалось. Писарь лишился власти над книгой; теперь можно решить судьбу записи."
            else:prose="Держатель лишился опоры. Теперь можно решить судьбу договора."
        elif status=="retreated":
            flag="scribe_retreat213" if scribe else "keeper_retreat209"
            run["flags"]=sorted(set(run.get("flags",()))|{flag})
            prose="Круг остался позади. Книга остаётся у Писаря." if scribe else "Переправа осталась позади. Договор ещё не расторгнут."
        elif status=="defeat":
            loss=bool((b.get("deathReceipt") or {}).get("lost_spark"))
            ending=(rules.ENDING_DEATH if loss else rules.ENDING_COLLAPSE) if scribe else ("END_209_40" if loss else "END_209_26")
            run["stage"]=None;run["ending"]=ending;run["captivity"]="released"
            run["felixLastSpark212" if scribe else "deathLastSpark209"]=bool(life153.spirit(char.narrative))
            rules.leave_items(run);char.status=CharacterStatus.IDLE
            prose=("Последняя искра угасла. Теперь ты в Нави." if life153.spirit(char.narrative) else
                   "Одна искра угасла. Очаг ещё удерживает тебя." if loss else
                   "Тебе удалось пережить падение у древнего камня." if scribe else "Тебе удалось пережить падение у переправы.")
        else:prose=b.get("lastEvent") or ("Перо скребёт камень." if scribe else "Холодная вода бьётся о древко.")
        # Companion actions must be already committed by the adapter inside
        # this same transaction. Their actual account effects enter Memory196.
        if scribe and b.get("lastEvent") and status in ("victory","defeat","retreated"):
            prose=b["lastEvent"]+" "+prose
        await custody.sync_custody(db,char,items,run["custody"])
        await db.flush()
        after=receipts.capture(char,rules.receipt_state(run),receipts.rows_after(db,char,rules.available_items(char,run,items)))
        event=dict(title=battle_title,choice=selected["label"],eventId=story+":"+stage,category="event")
        result=receipts.create(state["revision"]+1,event,before,after,prose,scope=scope)
        if result:result["changes"]+=memory.sparks_delta(raw_before,char.narrative or {})
        run["receipt"]=result;run["observed"]=observed
        await memory.receipt(db,char,scope=scope,location_id=f.region_id(story),location_label=location,
            story_id=story,story_label=f.tale_title(story),stage_id=stage,decision_id=body.action,result=result,
            source=f"{run['id']}:{state['revision']}:battle",outcome_id=status,extra_effects=observed)
        out=await f.finish_operation(db,char,state,run,body,digest,lambda:public_tale(char,state,run,items,story))
        if status=="defeat":await publish_resident(db,char)
        return out
    except (f.RuleError,custody.CustodyError) as e:generic(e)

@router.get("/tale/memory")
async def tale_memory(response:Response,before:int|None=None,limit:int=20,story:str|None=None,user_id:uuid.UUID=UserId,db=Database):
    no_cache(response)
    if not 1<=limit<=50 or before is not None and before<1:f.fail("Неверная страница",422)
    char=await char_read(db,user_id,existing_tale=True)
    state=await f.read_state(db,char)
    target=f.known_story(story or f.story_id(state.get("run")))
    return await memory.page(db,char,before=before,limit=limit,story=target)
