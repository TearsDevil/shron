"""Major-tale candidate domain, isolated opt-in using native character/item rows.

No mass save backfill or fabricated retroactive XP. The existing achievements
award a bounded, separate attribute allowance once per verified fact; current
and pre-candidate players have the same rule and previously noted facts persist.
"""
from copy import deepcopy
from functools import lru_cache
import hashlib, hmac, json, time, uuid
from sqlalchemy import select, text
from fastapi import HTTPException
from app.core.config import settings
from app.domains.world import fate199 as base, fate200 as rules, decision_memory196 as memory, decision_receipt163 as receipts, life153, sparks153
from app.domains.crafting import mastery

KEY="fate090"; VERSION="201.candidate.1"; PRESENCE="fate201Presence"; CONDITIONS="fate201Conditions"
STORY="ADV_200_WOLFSKINS"; FERRY="ADV_209_FERRY"; ARCHIVES="_taleArchive209"; OATH="ferry209Oath"; STATS=base.STATS; NAMES=base.NAMES
FUNERAL="ADV_212_FUNERAL"; FELIX_MAP="ADV_212_MAP"
FELIX_STORIES=(FUNERAL,FELIX_MAP)
STORIES=(STORY,FERRY,*FELIX_STORIES)
CATEGORIES={"victory","partial_success","survival","voluntary_refusal","escape","defeat","death","special"}
BONUS={"victory":30,"partial_success":12}
MILESTONE_LABELS={
 "prologue":"Пройденная первая ночь","resident":"Подтверждённое старое право на избу",
 "mire":"Завершённое расследование гати","ridge":"Завершённый поход на Кряж",
 "grave":"Личное расследование погоста","memory":"Чужая память",
 "starosta":"Завершённое расследование старосты","shrine":"Завершённое расследование Капища",
 "leshy":"Личная победа над Лешим","rune":"Поверка Рунного ключа",
 **{"mastery:"+j:"Мастерство · "+name for j,name in mastery.rules["names"].items()}}
# Prologue and legacy resident are mutually exclusive pathways to same point.
RuleError=base.RuleError

def secret():
    value=settings.fate201_secret
    if not isinstance(value,str) or len(value)<32:
        raise HTTPException(503,"Продолжение временно недоступно")
    return value.encode("utf-8")

def enabled():return bool(settings.enable_fate201)
def ferry_enabled():return enabled() and bool(settings.enable_fate209)
def felix_enabled():return enabled() and bool(settings.enable_fate212)
def scribe_enabled():return felix_enabled() and bool(settings.enable_fate213)
def story_enabled(story):
    return ferry_enabled() if story==FERRY else felix_enabled() if story in FELIX_STORIES else enabled()
def new_tales_enabled(story=STORY):
    return bool(settings.enable_fate201_new_tales and story_enabled(story))
def story_id(run):return (run or {}).get("story",STORY)
def active(run):return bool(run and (run.get("stage") or run.get("captivity")=="held"))
def known_story(value):
    if value not in STORIES:raise RuleError("unknown tale")
    return value
def saved_tale(raw):
    p=(raw or {}).get(PRESENCE) or {}
    return p.get("story") in STORIES or bool(p.get("saved"))
def tale_title(value):
    return {STORY:"Люди в волчьих шкурах",FERRY:"Обратный перевоз",FUNERAL:"Покойник по найму",FELIX_MAP:"Я только посмотреть"}[known_story(value)]
def region_id(value):
    return {STORY:"REG_045_BLACKWOODS",FERRY:"REG_045_ROTTEN_MIRE",FUNERAL:"REG_045_ABANDONED_GRAVEYARD",FELIX_MAP:"REG_045_BLACKWOODS"}[known_story(value)]
def region_name(value):
    return {STORY:"Чернолесье",FERRY:"Гнилая Топь",FUNERAL:"Заброшенный погост",FELIX_MAP:"Чернолесье"}[known_story(value)]
def away(raw):return bool(((raw or {}).get(PRESENCE) or {}).get("active"))
def accessible(char):return enabled() or away(char.narrative) or bool(condition_state(char)["curses"])
def require_awake251(char):
    if (char.narrative or {}).get("bed_sleep_until"):
        raise HTTPException(409,"Герой спит. Открой лежанку, чтобы узнать время пробуждения.")

def ensure_not_away(char):
    if away(char.narrative):raise HTTPException(409,"Сначала заверши предание")
def fail(message="Действие недоступно",status=409):raise HTTPException(status,message)

@lru_cache(maxsize=4)
def catalogue(story=STORY):
    known_story(story)
    path={STORY:"wolfskins_201.json",FERRY:"ferryman_209.json",FUNERAL:"felix_funeral_212.json",FELIX_MAP:"felix_map_212.json"}[story]
    data=json.loads((settings.game_data_dir/"pilots"/path).read_text(encoding="utf-8"))
    if story==STORY:
        from app.domains.world import fate203_prison
        data=fate203_prison.extend_catalogue(data,settings.game_data_dir)
        # A frozen release projection may omit unpublished authored graphs.
        # Full closed development keeps every continuation and its data.
        if not (settings.game_data_dir/"release096_profile.json").is_file():
            from app.domains.world import village331
            data=village331.extend(data,settings.game_data_dir)
            from app.domains.world import bread336
            data=bread336.extend(data)
            from app.domains.world import raid340
            data=raid340.extend(data)
            from app.domains.world import raid367
            data=raid367.extend(data)
        else:
            from . import village588
            if village588.data_ready():
                from . import village331
                data=village331.extend(data,settings.game_data_dir)
    rules.validate(data,rules_version=VERSION)
    for e in data["endings"]:
        if e.get("category") not in CATEGORIES or type(e.get("xpEligible")) is not bool:
            raise RuleError("ending category")
        if e["xpEligible"] != (e["category"] in BONUS):raise RuleError("XP eligibility")
    # Native resource contract: wire is prototype-only alias, not persisted as
    # a real item. The 201 adapter below maps it to existing iron_strip.
    return data

def verified_milestones(char):
    from app.domains.narrative.repository_030 import restore
    from app.domains.world import campaign171,mire063,ridge067,grave173,memory175,starosta177,shrine178,leshy179,rune193
    raw=char.narrative or {}; out=set()
    st=restore(char)
    flags=st.server_flags
    if "first_night_survived" in flags:out.add("prologue")
    elif "legacy_prologue_access171" in flags:out.add("resident")
    if campaign171._mire_done(raw.get(mire063.KEY) or {}):out.add("mire")
    if campaign171._ridge_done(raw.get(ridge067.KEY) or {}):out.add("ridge")
    for code,domain in (("grave",grave173),("memory",memory175),("starosta",starosta177),("shrine",shrine178),("leshy",leshy179),("rune",rune193)):
        if domain.complete(raw.get(domain.KEY) or {}):out.add(code)
    for j in mastery.rules["names"]:
        # Native accumulated experience is authoritative; never trust a
        # hand-edited display level or manufacture character XP from mastery.
        if mastery.level(mastery.experience(char,j))>=4:out.add("mastery:"+j)
    return out

def profile(char):
    saved=(char.skills or {}).get(KEY)
    if saved is None:p={"schema":2,"rules_version":VERSION,"xp":0,"allocated":{s:0 for s in STATS},"milestones":[]}
    else:
        if not isinstance(saved,dict):raise RuleError("profile")
        if saved.get("schema")==1 and saved.get("rules_version")==base.RULES:
            prior=base.profile(char)
            p={"schema":2,"rules_version":VERSION,"xp":prior["xp"],"allocated":prior["allocated"],"milestones":[]}
        elif saved.get("schema")==2 and saved.get("rules_version")==VERSION:p=deepcopy(saved)
        else:raise RuleError("profile version")
    xp=base.integer(p.get("xp"),0,base.MAX_XP,"XP")
    alloc=p.get("allocated")
    if not isinstance(alloc,dict) or set(alloc)!=set(STATS):raise RuleError("allocation")
    alloc={s:base.integer(n,0,base.MAX_STAT-base.BASE,s) for s,n in alloc.items()}
    old=p.get("milestones")
    if not isinstance(old,list) or not all(isinstance(x,str) and x in MILESTONE_LABELS for x in old):raise RuleError("milestones")
    seen=set(old)|verified_milestones(char)
    if {"resident","prologue"}<=seen:seen.remove("resident")
    # Distinct signed native facts are not XP and not reset on disconnect.
    credits=len(seen)
    earned=(base.level_for(xp)-1)*base.POINTS_PER_LEVEL+credits
    if sum(alloc.values())>earned:raise RuleError("points")
    return {"schema":2,"rules_version":VERSION,"xp":xp,"allocated":alloc,"milestones":sorted(seen)}

def set_profile(char,p):char.skills={**(char.skills or {}),KEY:deepcopy(p)}
def condition_state(char,now=None):
    raw=deepcopy((char.narrative or {}).get(CONDITIONS) or {})
    epoch=int(time.time() if now is None else now)
    step=raw.get("step",0)
    if type(step) is not int or step<0:raise RuleError("condition clock")
    out={"step":step,"now":epoch,"curses":raw.get("curses",{}),"cooldowns":raw.get("cooldowns",{})}
    if not isinstance(out["curses"],dict) or not isinstance(out["cooldowns"],dict):raise RuleError("conditions")
    out["curses"]=rules.active_curses(out)
    # A specific accepted ferry oath is not erased by ordinary curse expiry.
    # Overlay only the canonical constraint; do not overwrite a real curse.
    if (char.narrative or {}).get(OATH) and "dead_grip" not in out["curses"]:
        out["curses"]["dead_grip"]={"until_step":step+2,"until_at":epoch+3600,"ferry_oath209":True}
    # Omit expired cooldowns; no rerolls and no unbounded instance registry.
    out["cooldowns"]={str(k):v for k,v in out["cooldowns"].items() if type(v) is int and v>step}
    return out

def save_condition_state(char,run):
    selected={"step":run.get("step",0),"curses":{k:deepcopy(v) for k,v in rules.active_curses(run).items() if not v.get("ferry_oath209")},
             "cooldowns":{str(k):v for k,v in (run.get("cooldowns") or {}).items() if type(v) is int and v>run.get("step",0)}}
    char.narrative={**(char.narrative or {}),CONDITIONS:selected}

GUIDE230 = "attributeGuide230"

def progress230(char,p=None):
    """Minimal private projection; use the canonical point ledger, never write or predict."""
    p=p or profile(char); level=base.level_for(p["xp"])
    earned=(level-1)*base.POINTS_PER_LEVEL+len(p["milestones"])
    return dict(level=level,xp=p["xp"],earned=earned,
                unspent=earned-sum(p["allocated"].values()),
                guideSeen=(char.narrative or {}).get(GUIDE230) is True)

def public_profile(char,revision,p=None,*,run=None,items=None):
    from app.domains.world import curse202, last_ferry210, relic252
    ferry=last_ferry210.public(char,items)
    p=p or profile(char); progress=progress230(char,p);level=progress["level"];earned=progress["earned"];cs=condition_state(char)
    conditions=[]
    if (char.narrative or {}).get("poison"):conditions.append({"code":"poison","name":"Отравление"})
    if (run or {}).get("wounds"):conditions.append({"code":"tale_wounds","name":"Раны предания: "+str(run["wounds"])})
    from app.domains.world import attributes203
    home_benefits={"craftQuality":attributes203.craft_bonus(char),"staminaRestSeconds":attributes203.rest_period(char,int(time.time()))} if getattr(settings,"enable_cudgel266",False) else None
    return dict(**({"homeBenefits266":home_benefits} if home_benefits is not None else {}),revision=revision,level=level,xp=p["xp"],nextXp=base.THRESHOLDS[level] if level<base.MAX_LEVEL else None,
       levelBaseXp=base.THRESHOLDS[level-1],maxLevel=base.MAX_LEVEL,maxStat=base.MAX_STAT,
       earned=earned,unspent=progress["unspent"],
       legacyCredit={"points":len(p["milestones"]),"labels":[MILESTONE_LABELS[k] for k in p["milestones"]]},
       stats=[dict(id=s,name=NAMES[s],value=base.BASE+p["allocated"][s],allocated=p["allocated"][s],effective=curse202.effective_stat(s,base.BASE+p["allocated"][s],set(cs["curses"]) | relic252.local_codes(char,items,global_codes=cs["curses"]))) for s in STATS],
       curses=curse202.public_curses(char,items),conditions=conditions,
       appearance=rules.effective_appearance(char,cs),weaponDisabled="dead_grip" in cs["curses"],
       magic=curse202.public_magic(char,items,cs), **({"lastFerry210":ferry} if ferry is not None else {}))

def proposed(char,delta):
    p=profile(char)
    if not isinstance(delta,dict) or not delta or not set(delta)<=set(STATS):raise RuleError("allocation")
    for name,n in delta.items():
        base.integer(n,1,base.MAX_STAT-base.BASE,name)
        p["allocated"][name]+=n;base.integer(p["allocated"][name],0,base.MAX_STAT-base.BASE,name)
    available=(base.level_for(p["xp"])-1)*base.POINTS_PER_LEVEL+len(p["milestones"])
    if sum(p["allocated"].values())>available:raise RuleError("points")
    return p

def quote_for(char,revision,delta,deadline=None):
    if deadline is None:deadline=int(time.time())+120
    msg=memory.canonical([str(char.id),revision,profile(char),delta,deadline]).encode()
    return str(deadline)+"."+hmac.new(secret(),msg,hashlib.sha256).hexdigest()

def validate_quote(char,revision,delta,quote):
    if not isinstance(quote,str) or len(quote)>128:raise RuleError("quote")
    try:deadline=int(quote.split(".",1)[0])
    except ValueError:raise RuleError("quote") from None
    now=int(time.time())
    if not now<=deadline<=now+120 or not hmac.compare_digest(quote_for(char,revision,delta,deadline),quote):
        raise RuleError("quote")
    return proposed(char,delta)

async def grant_once(db,char,key,target):
    # Character row lock serializes all grants; use a monotonically capped
    # semantic target so a partial victory can be improved, never farmed.
    base.integer(target,0,base.MAX_XP,"grant")
    if target==0:return 0
    existing=await db.scalar(text("SELECT amount FROM public.shron_fate201_grant WHERE character_id=:c AND grant_key=:k FOR UPDATE"),dict(c=char.id,k=key))
    if existing is not None and existing>=target:return 0
    await db.execute(text("""INSERT INTO public.shron_fate201_grant(character_id,grant_key,amount)
         VALUES(:c,:k,:a) ON CONFLICT(character_id,grant_key) DO UPDATE SET amount=GREATEST(shron_fate201_grant.amount,excluded.amount)"""),
          dict(c=char.id,k=key,a=target))
    p=profile(char);old=p["xp"];p["xp"]=min(base.MAX_XP,old+target-(existing or 0));set_profile(char,p)
    return p["xp"]-old

async def read_state(db,char,*,lock=False):
    stmt="SELECT revision,state FROM public.shron_fate201_run WHERE character_id=:c"+(" FOR UPDATE" if lock else "")
    row=(await db.execute(text(stmt),dict(c=char.id))).mappings().first()
    if not row:return {"revision":0,"run":None,"archives":{}}
    run=deepcopy(row["state"]);archives={}
    if isinstance(run,dict):archives=run.pop(ARCHIVES,{})
    if not isinstance(archives,dict) or not set(archives)<=set(STORIES):raise RuleError("tale archive")
    if any(not isinstance(v,dict) or story_id(v)!=k or active(v) for k,v in archives.items()):raise RuleError("archived active tale")
    return {"revision":row["revision"],"run":run,"archives":archives}

def select_story(state,value=None):
    """One active tale globally; inactive records are preserved in the same row.
    GET may project a saved tale without committing. No schema or migration."""
    current=state.get("run")
    target=known_story(value or story_id(current))
    archive=deepcopy(state.get("archives",{}))
    if current and story_id(current)==target:return state,target
    if active(current):fail("Сначала заверши текущее предание")
    if current:archive[story_id(current)]=stored_run(current)
    selected=archive.pop(target,None)
    return {**state,"run":selected,"archives":archive},target

def _historical_claims254(raw,story,run):
    """The native completion ledger is monotonic. A stale/older run DTO may
    lack a previously accepted claim, including a spent physical find.
    Merge proven claims from this exact story, never across story archives.
    GET may use the merged view but only an accepted command persists it."""
    record=(raw or {}).get("tale251",{}).get(story,{})
    old=record.get("claims",[])
    current=list(run.get("claims",[]))
    return current+sorted({k for k in old if isinstance(k,str)}-set(current))

def hydrate(char,state,custody,now=None):
    if not state.get("run"):return None
    run={**deepcopy(state["run"]),**condition_state(char,now),"custody":deepcopy(custody),
            "poison":bool((char.narrative or {}).get("poison",state["run"].get("poison",False)))}
    run["claims"]=_historical_claims254(char.narrative,story_id(run),run)
    return run

def stored_run(run):
    if run is None:return None
    # Canonical curse/cooldown and custody records persist in independent native
    # stores, not duplicated in the tale run JSON.
    return {k:deepcopy(v) for k,v in run.items() if k not in {"curses","cooldowns","custody","now","_pending_defeat",ARCHIVES}}
async def save_state(db,char,state,run):
    if run:
        save_condition_state(char,run)
    is_active=active(run)
    raw=deepcopy(char.narrative or {})
    from app.domains.world import bread336
    if run:
        from app.domains.world import raid340
        raid340.collect(raw,run)
        bread336.collect(raw,run)
        from app.domains.world import raid367
        raid367.collect(raw,run)
    # For a DV-origin custody bridge, keep the previously completed Wolf
    # record intact. Continue to use the same native run/revision/receipts
    # while held; restore the prior terminal snapshot once custody ends.
    origin=(run or {}).get("custodyOrigin286") or {}
    prior_wolf=origin.get("savedWolf321") if origin.get("story") in ("DV","ADV_325_FELIX_DEBT","ADV_336_BREAD","ADV_366_RAID") else None
    restore_wolf=(prior_wolf and not is_active and not active(prior_wolf)
                  and story_id(prior_wolf)==STORY and prior_wolf.get("ending"))
    if restore_wolf:
        # A native prison reward may have a Wolf claim identifier. Keep the
        # monotonic claim fence without substituting the old ending/decisions.
        prior_wolf=deepcopy(prior_wolf)
        prior_claims=list(prior_wolf.get("claims",[]))
        earned=[key for key in (run or {}).get("claims",[]) if key not in prior_claims]
        if earned:prior_wolf["claims"]=[*prior_claims,*dict.fromkeys(earned)]
    if run or PRESENCE in raw:
        raw[PRESENCE]={"active":is_active,"story":story_id(run),"saved":sorted(set(state.get("archives",{}))|({story_id(run)} if run else set()))}
        if is_active and (run or {}).get("custodyOrigin286"):
            raw[PRESENCE]["custody286"]=True
            if run["custodyOrigin286"].get("story")=="DV":raw[PRESENCE]["village300"]=True
        origin=(run or {}).get("custodyOrigin286",{})
        mark=raw.get("village300")
        if mark and origin.get("story")=="DV" and origin.get("choice")==mark.get("choice") and origin.get("revision")==mark.get("revision") and not is_active:
            raw["village300"]={**mark,"ending":run.get("ending"),"released":run.get("captivity")!="held"}
        if run:
            # Native survival poison is authoritative beyond the tale. Only
            # the accepted effect can create/clear it; preserve native duration.
            if run.get("poison"):raw["poison"]=max(1,int(raw.get("poison",0) or 0))
            elif raw.get("poison"):raw["poison"]=0
        # Bounded read-model of actual outcomes, persisted in this existing
        # accepted transaction for synchronous personal NPC dialogue.
        from app.domains.narrative import npc_reactions215
        memory_run=prior_wolf if prior_wolf else run
        npc_reactions215.record_tales(raw,state,memory_run)
        repair_tale_history252(raw,{**state,"run":memory_run})
        char.narrative=raw
    data=stored_run(prior_wolf if restore_wolf else run)
    archived=state.get("archives",{})
    if archived:
        if data is None:raise RuleError("archive without current tale")
        data[ARCHIVES]=deepcopy(archived)
    await db.execute(text("""INSERT INTO public.shron_fate201_run(character_id,revision,state)
         VALUES(:c,:r,CAST(:s AS jsonb)) ON CONFLICT(character_id) DO UPDATE SET revision=excluded.revision,state=excluded.state"""),
        dict(c=char.id,r=state["revision"],s=memory.canonical(data)))
def payload_digest(kind,body):
    data=body.model_dump(mode="json")
    # Old receipts retain exact digest when story selector was omitted.
    if data.get("story")==None:data.pop("story",None)
    return memory.digest([kind,data])
async def replay(db,char,state,body,digest):
    row=(await db.execute(text("""SELECT digest,response FROM public.shron_fate201_operation WHERE character_id=:c AND operation=:op"""),
           dict(c=char.id,op=body.operation))).mappings().first()
    if row:
        if row["digest"]!=digest:fail("Команда не совпадает")
        return row["response"]
    if body.revision!=state["revision"]:fail("Состояние изменилось")
    return None
async def finish_operation(db,char,state,run,body,digest,projector):
    state["revision"]+=1
    await save_state(db,char,state,run)
    response=projector()
    await db.execute(text("""INSERT INTO public.shron_fate201_operation(character_id,operation,digest,response)
         VALUES(:c,:op,:d,CAST(:r AS jsonb))"""),dict(c=char.id,op=body.operation,d=digest,r=memory.canonical(response)))
    await db.commit()
    return response

def felix_flags(raw):
    from app.domains.world import felix212
    history=felix212.read(raw)
    return {"felix_saved":history["rescues"]>0,"felix_betrayed":history["betrayals"]>0,
            "felix_debt":history["debts"]>0,"felix_crime":history["crimes"]>0,
            "felix_trusted":history["trust"]>0,"felix_dead":history["dead"],"felix_grudge":history["grudges"]>0}
def context(char,run,items):
    facts=rules.context(char,run,items,secret(),profile_reader=profile)
    if story_id(run) in FELIX_STORIES:
        for key,value in felix_flags(char.narrative).items():facts.values["flag."+key]=value
        if story_id(run)==FELIX_MAP:
            facts.values["flag.scribe_battle_available213"]=bool(scribe_enabled() and char.hp>1 and char.stamina>0 and not run.get("scribeWin213") and not run.get("scribeAttempt213"))
    # The source wire prop is mapped exclusively to the real catalogue item.
    facts.values["item.wire"]=facts.values.get("item.iron_strip",False)
    return facts
def adapt_outcome(outcome):
    """No synthetic 'wire' leaves the author graph; use actual iron_strip.
    Existing narrative may mention an improvised wire from the strip."""
    o=deepcopy(outcome)
    for e in o.get("effects",[]):
        if e.get("type") in ("find","consume") and e.get("code")=="wire":
            if e["type"]=="find":
                e.setdefault("claim",o["id"]+":wire");o["_concealed_wire_find"]=True
            e["code"]="iron_strip"
    return o

def oath_recovery_only211(run):
    return bool(run and story_id(run)==FERRY and "ferry_oath_recovery_only211" in run.get("flags",()))

def can_drain_oath211(char,prior,story):
    # The kill switch closes new adventures, but not a committed player debt.
    # The prior saved ferry run and the actual server oath are both required.
    return bool(story==FERRY and not new_tales_enabled(FERRY) and (char.narrative or {}).get(OATH) is True
                and prior and story_id(prior)==FERRY and not active(prior))

def visible_choices211(char,run,items,scene):
    visible=rules.visible_choices(catalogue(story_id(run)),run,context(char,run,items))
    if not oath_recovery_only211(run):return visible
    allowed={"S01":{"V3_S01_6"},"S21":{"V3_S21_4"},"R210_1":{"C210_R01_A"}}
    return [c for c in visible if c["id"] in allowed.get(scene["id"],set())]

def present(char,run,items):
    if not run:return None
    s=rules.scene(catalogue(story_id(run)),run.get("stage"))
    if not s:return None
    from app.domains.world import adventure164 as adv
    from app.domains.world import fate203_prison
    returning=s["id"]=="P01" and fate203_prison.RETURN_GATE in run.get("flags",())
    description=("Ты узнаёшь зарубку на дереве. Отсюда ведёт дорога к острогу, где тебя держали. "
                 "Старый тракт уходит в другую сторону." if returning else s["text"])
    if story_id(run)==FERRY and (char.narrative or {}).get(OATH) is True:
        if s["id"]=="S01":description+=" Мирон замечает пустые ножны: «Ерофей ещё на острове забытых. Дорогу помнишь?»"
        elif s["id"]=="S21":description+=" Ерофей смотрит на твой пустой пояс и ждёт, пока ты расскажешь о данном слове."
    from app.domains.narrative import npc_reactions215
    if reaction:=npc_reactions215.tale_text(char.narrative or {},run,s,char=char,items=items):
        description+=" "+reaction
    appearance={"art":s.get("art"),"portrait":s.get("portrait")}
    if story_id(run) in FELIX_STORIES:
        from app.domains.world import felix214_art
        appearance=felix214_art.tale(s,char.narrative,run)
    return dict(id=story_id(run)+":"+s["id"],title="Знакомая развилка" if returning else s["title"],
        description=description,location=s.get("location"),
        choices=[dict(id=adv.action_id(catalogue(story_id(run)),s,c),label=c["label"]) for c in visible_choices211(char,run,items,s)],
        **appearance,speaker=s.get("speaker"))

def without_claimed_jackpots(choice,run):
    """A repeat visit may repeat an action but not report a unique earned jackpot.
    The grant ledger still independently prevents re-award. Preserve all normal
    branches; never expose this author-side condition to the player.
    """
    claims=set(run.get("claims",()))
    if not claims:return choice
    def eligible(o):
        for e in o.get("effects",()):
            if e.get("type")=="spark" and "spark:"+e.get("claim","one_survivor_echo") in claims:return False
            if e.get("type")=="find" and (e.get("claim")=="200_rescued_villager_amber" or (story_id(run) in FELIX_STORIES and e.get("claim","").startswith("212_jackpot"))) and "find:"+e["claim"] in claims:return False
        return True
    outcomes=[o for o in choice["outcomes"] if eligible(o)]
    if not any(o.get("when") is None for o in outcomes):raise RuleError("missing repeated fallback")
    return {**choice,"outcomes":outcomes}

def resolve(char,run,items,action,revision):
    from app.domains.world import adventure164 as adv
    s=rules.scene(catalogue(story_id(run)),run.get("stage"))
    if not s:raise RuleError("unavailable")
    c=next((x for x in visible_choices211(char,run,items,s) if adv.action_id(catalogue(story_id(run)),s,x)==action),None)
    if not c:raise RuleError("unavailable")
    return s,c,adapt_outcome(rules.resolve(without_claimed_jackpots(c,run),context(char,run,items),secret(),char.id,run["id"],revision))

def can_recover_felix(char,prior,story):
    # A missing NPC must not trap property in an already committed custody
    # ledger. Re-entry reaches only the existing abandoned-cache continuation;
    # neither fresh tale start nor living NPC encounter is resurrected.
    if story not in FELIX_STORIES or not prior or active(prior):return False
    holder=rules.custody_holder({"story":story})
    if not any(row.get("state")=="left" and row.get("holder")==holder for row in prior.get("custody",{}).values()):return False
    from app.domains.world import felix212
    return felix212.read(char.narrative)["dead"] or not new_tales_enabled(story)
def can_memorial_felix(char,prior,story):
    if story!=FUNERAL or active(prior) or not new_tales_enabled(story):return False
    if (prior or {}).get("felixMemorial212") or "felix_memorial_visited" in (prior or {}).get("flags",()):return False
    from app.domains.world import felix212
    return felix212.read(char.narrative)["dead"]
# Ordinary rediscovery is separate from required debt/custody recovery.
# A catalogue GET is never a new attempt.
def repair_tale_history252(raw,state):
    """Import only actual ending IDs from native current/archive snapshots and
    the older committed NPC reaction ledger. Never synthesize missing endings.
    Start the cooldown from the first observed accepted return for legacy
    saves whose original completion route count was not stored.
    """
    from app.domains.narrative import npc_reactions215 as reactions
    for run in (state.get("run"), *state.get("archives",{}).values()):
        if run and run.get("ending") and not active(run):
            mark_end251(raw,run)
    recorded=raw.get("tale251",{})
    facts=reactions.saved(raw)
    for story, mapping in reactions.ENDINGS.items():
        seen={ending for ending,fact in mapping.items() if fact in facts}
        if seen and story in recorded:
            row=recorded[story]
            row["seen"]=sorted(set(row.get("seen",[]))|seen)

def replay_locked251(char,run,story):
    if not run or not run.get("ending") or active(run):return False
    raw=char.narrative or {}
    if story==FERRY and raw.get(OATH):return False
    if can_recover_felix(char,run,story) or can_memorial_felix(char,run,story):return False
    holder=rules.custody_holder({"story":story})
    if any(x.get("state")=="left" and x.get("holder","stockade")==holder for x in run.get("custody",{}).values()):return False
    record=raw.get("tale251",{}).get(story,{})
    return not record.get("heard") or record.get("run")!=run.get("id") or not remaining251(story,record,run["ending"],raw=raw)

_ORDINARY_EXCLUDED252={
    "END_COLLAPSE","END_DEATH","END_209_30","END_209_40",
    # Custody/memorial-only routes have their own recovery gate. Do not
    # perpetually invite an otherwise completed player to run a lost-item path.
    "END_R2_PROPERTY_HOME","END_R2_PROPERTY_EMPTY","END_R2_PROPERTY_TAKEN",
    "END_RETURNED_LATE","END_PERMANENT_LOSS",
    "END_212_F_RECOVERY","END_212_F_MEMORIAL","END_MAP_RECOVER",
}
@lru_cache(maxsize=4)
def reachable_ordinary252(story):
    cat=catalogue(story); by_id={s["id"]:s for s in cat["scenes"]}
    visited=set(); pending=[cat["start_scene"]]; ends=set()
    while pending:
        stage=pending.pop()
        if stage in visited or stage not in by_id:continue
        visited.add(stage)
        for choice in by_id[stage]["choices"]:
            for outcome in choice["outcomes"]:
                if outcome.get("next_scene"):pending.append(outcome["next_scene"])
                end=outcome.get("ending") or outcome.get("ending_id")
                if end:ends.add(end)
    return frozenset(ends-_ORDINARY_EXCLUDED252)

def remaining251(story,record,last,*,raw=None):
    raw=raw or {}
    if story in FELIX_STORIES:
        from app.domains.world import felix212
        if felix212.read(raw)["dead"]:return False
    seen=set(record.get("seen",[]))|{last}
    # Once-only author jackpot paths can become genuinely unreachable when
    # their claim is already earned. Only exact documented identities qualify.
    claims=set(record.get("claims",[]))
    if "spark:one_survivor_echo" in claims:seen.add("END_SPARK_VOW")
    if "spark:212_funeral_true_name" in claims:seen.add("END_212_F_JACKPOT")
    # Refusals and fatal endings are not reasons to retry everything else.
    # Other meaningful adverse alternatives remain exploreable by living heroes.
    valid={e["id"] for e in catalogue(story)["endings"]
           if e.get("category") not in {"death","voluntary_refusal"}}
    if story==FELIX_MAP and not scribe_enabled():
        valid-={"END_SCRIBE_BATTLE_WIN","END_SCRIBE_RETREAT"}
    return bool((reachable_ordinary252(story)&valid)-seen)

def mark_end251(raw,run):
    if not run or not run.get("ending") or active(run):return
    key=story_id(run)
    row=raw.setdefault("tale251",{}).setdefault(key,{})
    if row.get("run")==run["id"]:
        # Existing 251 saves may lack claims; never reset an earned invitation.
        row["seen"]=sorted(set(row.get("seen",[]))|{run["ending"]})
        row["claims"]=sorted(set(row.get("claims",[])) | set(run.get("claims",[])))
        return
    row.update(run=run["id"],seen=sorted(set(row.get("seen",[]))|{run["ending"]}),
               claims=sorted(set(row.get("claims",[]))|set(run.get("claims",[]))),
               after=raw.get("road_count",0)+5,heard=False)

def admission(char,run,story=None):
    from app.models.game import CharacterStatus
    from app.domains.hut.service import resident_location
    from app.domains.world import expedition,survival,grave173,memory175,starosta177,shrine178,leshy179,rune193,mire063,ridge067,hunt087
    story=story or story_id(run)
    if (char.narrative or {}).get("bed_sleep_until") or replay_locked251(char,run,story):return False
    if run and run.get("captivity")=="held" and story==STORY:return not life153.spirit(char.narrative)
    raw=char.narrative or {}
    if story in FELIX_STORIES:
        from app.domains.world import felix212
        if felix212.read(raw)["dead"] and not can_recover_felix(char,run,story) and not can_memorial_felix(char,run,story):return False
    return bool((new_tales_enabled(story) or can_drain_oath211(char,run,story) or can_recover_felix(char,run,story)) and char.onboarding_step>=5 and char.status==CharacterStatus.IDLE and char.hp>1
        and not life153.spirit(raw) and not survival.recovery(raw) and resident_location(char)[1] and resident_location(char)[0]=="izba"
        and not raw.get("edge") and (raw.get("_combat061") or {}).get("status")!="active" and not any(d.away(raw) for d in (grave173,memory175,starosta177,shrine178,leshy179,rune193,mire063,ridge067,hunt087))
        and not expedition.lock(raw,next(r for r in expedition.regions if r["id"]==region_id(story))))
def wolf_history(run):
    if not run:return {}
    past=run.get("past") or {}
    h=dict(run.get("wolfHistory209") or {})
    oldflags=set(run.get("flags",()))
    observed=run.get("decisions",())
    # 209 used saved_onisim as a legacy alias for a generic released
    # companion. Neither past.helped_onisim nor companion_saved proves that
    # the freed captive was specifically Onisim. Keep only the generic fact.
    legacy_companion=bool(h.pop("saved_onisim",False) or past.get("helped_onisim"))
    facts={"seen":bool(observed),
        "betrayed_onisim":bool(past.get("betrayed_onisim") or any(d.get("stageId")=="S04" and d.get("choiceId")=="C04_C" for d in observed)),
        "betrayed_fedot":bool(past.get("betrayed_prison") or "prison_betrayed_fedot" in oldflags),
        "rescued":bool((run.get("metrics") or {}).get("rescued")),
        # Facts below must come from committed outcomes, never merely a visible
        # option or guessed NPC survival. An unnamed freed companion is not the
        # same thing as claiming that Onisim personally survived.
        "companion_saved":legacy_companion or "companion_saved" in oldflags,
        "witness_saved":"witness_saved" in oldflags,
        "villagers_betrayed":"villagers_betrayed" in oldflags}
    return {k:True for k,v in {**h,**{k:True for k,v in facts.items() if v}}.items() if v}
def init_run(char,prior,custody,story=None,*,other=None):
    from app.domains.world import weather130
    from app.domains.world import fate203_recovery
    previous=dict(prior or {}); air=weather130.conditions(); now=int(time.time())
    story=story or story_id(prior)
    claims=_historical_claims254(char.narrative,story,previous)
    if claims:previous["claims"]=claims
    if story==FERRY:
        raw=char.narrative or {}
        cs=condition_state(char,now)
        spec={"weather":air.weather,"part":air.part,"wounds":fate203_recovery.carried_wounds(char,previous,now),"poison":bool(raw.get("poison"))}
        run=rules.init_run(spec,catalogue(FERRY),now=now,prior={**previous,**cs,"custody":custody})
        run.update(cs,rules_version=VERSION,custody=deepcopy(custody))
        flags=set()
        history=wolf_history(other)
        flags|={"prior_wolf_"+k for k,v in history.items() if v}
        if history.get("companion_saved"):flags.add("prior_wolf_helped209")
        if any(x.get("holder","stockade")=="stockade" and x.get("state")=="left" for x in custody.values()):flags.add("prior_wolf_left_goods")
        if raw.get(OATH):flags.add("ferry_oath_no_weapon")
        if can_drain_oath211(char,previous,story):flags.add("ferry_oath_recovery_only211")
        if "spark:209_ferry_oath" in run.get("claims",()):flags.add("ferry_recovery_claimed209")
        # Only declared private facts are persisted.
        run["flags"]=sorted(flags&set(catalogue(FERRY)["flags"]))
        return run
    if story in FELIX_STORIES:
        from app.domains.world import felix212
        raw=char.narrative or {}; cs=condition_state(char,now)
        history=felix212.read(raw)
        spec={"weather":air.weather,"part":air.part,"wounds":fate203_recovery.carried_wounds(char,previous,now),"poison":bool(raw.get("poison"))}
        run=rules.init_run(spec,catalogue(story),now=now,prior={**previous,**cs,"custody":custody})
        run.update(cs,rules_version=VERSION,custody=deepcopy(custody))
        flags=felix_flags(raw)
        run["flags"]=sorted(k for k,v in flags.items() if v and k in catalogue(story)["flags"])
        run["trust"]=max(-3,min(3,history["trust"]))
        run["felixMemorial212"]=bool(previous.get("felixMemorial212") or "felix_memorial_visited" in previous.get("flags",()))
        if can_recover_felix(char,{**previous,"custody":custody},story):
            run["stage"]="R01";run["flags"]=sorted(set(run["flags"])|{"felix_recovery_only212"})
        elif can_memorial_felix(char,previous,story):
            run["stage"]="F23";run["flags"]=sorted(set(run["flags"])|{"felix_memorial_only212"})
        return run
    recuperation=fate203_recovery.captive_rest(char,previous,now)
    raw=char.narrative or {}
    # Only actual past choices/native current state. No fabricated prior Onisim
    # aid for old characters which never encountered the new story.
    past=previous.get("past") or {}
    seen=any(d.get("stageId") in {"S04","D09"} for d in previous.get("decisions",())) or bool(past.get("known_onisim"))
    helped=bool(past.get("helped_onisim") or "companion_saved" in previous.get("flags",()))
    betrayed=bool(past.get("betrayed_onisim") or any(d.get("stageId")=="S04" and d.get("choiceId")=="C04_C" for d in previous.get("decisions",())))
    spec={"wounds":fate203_recovery.carried_wounds(char,previous,now),"poison":bool(raw.get("poison",previous.get("poison",False))),
          "weather":air.weather,"part":air.part,"known":seen,"helped":helped,"betrayed":betrayed}
    source={**previous,**condition_state(char),"custody":custody}
    run=rules.init_run(spec,catalogue(),now=source["now"],prior=source)
    run.update(condition_state(char),rules_version=VERSION,custody=deepcopy(custody),wolfHistory209=wolf_history(previous))
    # Distinguish Onisim from Fedot: actually denouncing Fedot in D10
    # survives an ordinary released/restarted tale, but a failed or merely
    # available action does not manufacture another person’s relation.
    betrayed_prison=bool(past.get("betrayed_prison") or "prison_betrayed_fedot" in previous.get("flags",()))
    if betrayed_prison:
        run["past"]["betrayed_prison"]=True
        run["flags"]=sorted(set(run["flags"])|{"prison_betrayed_fedot","prison_prior_betrayal"})
    from app.domains.world import fate203_prison
    if fate203_prison.known_captivity(source):
        run["past"]["captured_stockade"]=True
        if previous.get("captivity")!="held":
            run["flags"]=sorted(set(run["flags"])|{fate203_prison.RETURN_GATE})
    if previous.get("captivity")=="held":
        fate203_prison.resume(run,previous,catalogue())
        if "custodyOrigin286" in previous:run["custodyOrigin286"]=deepcopy(previous["custodyOrigin286"])
        from app.domains.world import raid367
        raid367.resume(run,previous)
        run["observed"]=recuperation
    return run

async def native_defeat(db,char,run,items,observed,revision):
    """Delegate actual loss, sparks, wear, legacy and chronicle to life153."""
    pending=run.pop("_pending_defeat",None)
    if not pending:return None
    from app.models.game import CharacterStatus
    from app.domains.world import survival
    raw=deepcopy(char.narrative or {})
    key=f"fate201:{run['id']}:{revision}"
    roll=base.stable_number(secret(),"death201",char.id,run["id"],revision,pending["outcome"])%100
    loot_roll=base.stable_number(secret(),"death-loot201",char.id,run["id"],revision,pending["outcome"])%100
    result=await life153.defeat(db,char,raw,{life153.MARK:True},key=key,
       encounter=pending["encounter"],place=region_name(story_id(run)),cause=tale_title(story_id(run)),
       event_id=story_id(run)+":"+pending["outcome"],items=rules.worn_items(char,run,items),bag=run.get("bag",{}),
       location155="road:"+region_id(story_id(run)),deep_wound=pending["deep_wound"],
       roll_override=roll,loot_roll_override=loot_roll)
    if not result:raise RuleError("defeat")
    raw["recover_until"]=life153.now()+survival.rules["recovery_seconds"];raw["rest"]=life153.now()
    char.narrative=raw;char.hp=1;char.stamina=max(0,char.stamina)
    if result["lost_spark"]:
        rules.bump(run,"deaths");rules.bump(run,"sparks_spent")
        run["wounds"]=max(2,run.get("wounds",0));run["captivity"]="released";rules.leave_items(run)
        ending=rules.ENDING_DEATH
        if story_id(run)==FERRY:
            run["deathLastSpark209"]=bool(life153.spirit(char.narrative))
            intended=pending.get("intended_ending")
            ending=intended if intended in {"END_209_30","END_209_36","END_209_40"} and not life153.spirit(char.narrative) else "END_209_40"
        if story_id(run) in FELIX_STORIES:
            run["felixLastSpark212"]=bool(life153.spirit(char.narrative))
        observed.append({"label":"Искры","text":"Последняя искра угасла" if run.get("felixLastSpark212") else "Одна искра угасла"})
    else:
        run["wounds"]=max(2 if result["severity"]=="heavy_wound" else 1,run.get("wounds",0))
        ending="END_209_26" if story_id(run)==FERRY else rules.ENDING_COLLAPSE
        if run.get("captivity")=="held" and story_id(run) not in FELIX_STORIES:
            if not (run.get("custodyOrigin286") or {}).get("native331"):rules.capture_items(char,run,items)
        # Native nonlethal defeat outside prison returns safely, not a fictional
        # capture. Existing held situation remains captive.
        else:run["captivity"]="released";rules.leave_items(run)
        observed.append({"label":"Последствие","text":"Тяжёлая рана" if result["severity"]=="heavy_wound" else "Ранение"})
    run["stage"]=None;run["ending"]=ending
    char.status=CharacterStatus.EXPEDITION if run["captivity"]=="held" else CharacterStatus.IDLE
    return ending
