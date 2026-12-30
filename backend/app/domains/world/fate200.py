"""Private 200 extension of the existing 199 v2 story resolver.
Production modules, catalogue, recipes, combat formulas remain untouched.
Works with native Item/Character ORM and pure test rows. All application is
inside caller's isolated transaction, revision/operation checked and locked.
"""
from collections import Counter
from copy import deepcopy
from functools import lru_cache
import hashlib, json, math, time, uuid
from pathlib import Path
from types import SimpleNamespace
from app.core.config import settings
from app.domains.world import fate199 as old, sparks153, life153
from app.domains.world.fate200_catalog import INCANTATIONS, CURSES, CURE_PRICE, CURSE_HOUR_PER_STEP, WEAPON_FAMILIES, FINDABLE

RULES="200.pilot.1"; STORY="ADV_200_WOLFSKINS"; STATE="fate200Trial"
ENDING_COLLAPSE="END_COLLAPSE"; ENDING_DEATH="END_DEATH"
STATS=old.STATS; NAMES=old.NAMES; KEY=old.KEY; MAX_LEVEL=old.MAX_LEVEL; MAX_STAT=old.MAX_STAT
RuleError=old.RuleError; Facts=old.Facts
profile=old.profile; public_profile=old.public_profile; allocate=old.allocate; grant_xp=old.grant_xp
integer=old.integer; stable_number=old.stable_number; sealed_luck=old.sealed_luck
scene=old.scene; visible_choices=old.visible_choices; matches=old.matches; resolve=old.resolve

@lru_cache(maxsize=1)
def equipment():
    root=settings.game_data_dir
    recipes=json.loads((root/"recipes_riddles.json").read_text())["recipes"]
    variants={x["id"]:x for x in json.loads((root/"equipment160.json").read_text())["items"]}
    return recipes,variants

def custody_holder(run):
    return {"ADV_209_FERRY":"ferry","ADV_212_FUNERAL":"felix_funeral","ADV_212_MAP":"felix_map"}.get(run.get("story"),"stockade")
def category(i):return getattr(i.category,"value",i.category)
def owned(char,i):return str(i.owner_char_id)==str(char.id) and i.quantity>0
def protected(i):
    from app.domains.world import relic252
    g=i.genetics or {}
    return bool(relic252.code_of(i)) or category(i) in ("QUEST","RIDDLE") or i.template_code in {"rune_key","starosta_key","ancient_heartwood"} or g.get("unique") or g.get("storyReward") or g.get("protected") or (g.get("equipment160Meta") or {}).get("protected")
def variant(i):
    g=i.genetics or {}
    return next((g[k] for k in ("equipment160_id","equipment160","variant") if isinstance(g.get(k),str)),i.template_code)
def stats(i):
    from app.domains.world import relic252
    exact=relic252.exact_stats(i)
    if exact is not None:return exact
    r,v=equipment(); code=variant(i); base=v.get(code,{}).get("base",i.template_code)
    from app.domains.combat.gear_062 import FIXED_STATS_250A
    values={} if FIXED_STATS_250A.get(code)==i.template_code else dict(r.get(base,{}).get("base_stats") or {})
    values.update(v.get(code,{}).get("stats") or {})
    values.update((i.genetics or {}).get("stats") or {})
    # Actual authored existing stats only; malformed genetics never inflate.
    from app.domains.crafting import cudgel266
    return cudgel266.stats_with_trait(i,{k:x for k,x in values.items() if type(x) in (int,float) and math.isfinite(x)})
def family(i):return WEAPON_FAMILIES.get(variant(i),WEAPON_FAMILIES.get(i.template_code,"none"))
def available_items(char,run,items):
    blocked={k for k,v in run.get("custody",{}).items() if v["state"] in ("held","left","lost")}
    return [i for i in items if owned(char,i) and str(i.id) not in blocked]
def active_curses(run):
    return {k:v for k,v in run.get("curses",{}).items()
            if k in CURSES and (v.get("ferry_oath209") or v["until_step"]>run.get("step",0) and v["until_at"]>run.get("now",0))}
def calculation_codes(char,run,items):
    """Union for calculations only: no copy of local curses into global timers."""
    from app.domains.world import relic252
    global_=active_curses(run)
    return set(global_) | relic252.local_codes(char,available_items(char,run,items),global_codes=global_)

def worn_items(char,run,items):
    from app.domains.world import relic252
    rows={}
    for i in sorted(available_items(char,run,items),key=lambda r:str(r.id)):
        if not i.equipped_slot or i.durability<=0 or i.template_code=="story_buffy_swallow" or relic252.code_of(i) and not relic252.enabled():continue
        if category(i)=="WEAPON" and "dead_grip" in active_curses(run):continue
        rows.setdefault(i.equipped_slot,i)
    return list(rows.values())
def actual_weapon(char,run,items):return next((i for i in worn_items(char,run,items) if i.equipped_slot=="MAIN_HAND" and category(i)=="WEAPON"),None)
def byslot(char,run,items):return {i.equipped_slot:i for i in worn_items(char,run,items)}
def resources(char,run,items):
    c=Counter()
    for i in available_items(char,run,items):c[i.template_code]+=i.quantity
    return c
def spendable_resources(char,run,items):
    # Match the exact debit predicate. A protected relic/quest or held UUID
    # cannot display a paid response and then fail atomically at consumption.
    return resources(char,run,[i for i in items if not protected(i)])
def metric(run):
    if not run.get("metrics"):
        run["metrics"]=dict(rescued=[],magic_used=0,resources_spent={},deaths=0,sparks_spent=0,sparks_restored=0,found={},curses_received=[],cures=[],worn=0,damage_prevented=0,shield_blocks=0)
    return run["metrics"]
def bump(run,k,amount=1):m=metric(run);m[k]=m.get(k,0)+amount
def add_counter(run,k,code,n):
    m=metric(run).setdefault(k,{});m[code]=m.get(code,0)+n
def inflict(run,code):
    if code not in CURSES:raise RuleError("curse")
    curses=run.setdefault("curses",{}); row=CURSES[code]
    # One curse never stacks; do not extend on repeat encounter.
    if code in active_curses(run):return False
    curses[code]={"until_step":run.get("step",0)+row["steps"]+1,"until_at":run.get("now",0)+row["steps"]*CURSE_HOUR_PER_STEP*3600}
    metric(run)["curses_received"].append(code)
    return True
def expire_curses(run):
    old_keys=set(run.get("curses",{})); active=active_curses(run)
    removed=sorted(old_keys-set(active));run["curses"]=active
    return removed
def actual_now(run):return int(run.get("now",time.time()))
def init_run(spec,story,run_id=None,*,now=None,prior=None):
    """Preserve prior custody/curse/claims across story retries; no replenishment."""
    previous=prior or {}; run=dict(id=str(run_id or uuid.uuid4()),story=story["id"],rules_version=RULES,
        stage=story["start_scene"],ending=None,flags=[],wounds=spec.get("wounds",0),
        poison=spec.get("poison",False),weather=spec.get("weather","clear"),part=spec.get("part","dusk"),
        captivity="outside",custody=deepcopy(previous.get("custody",{})),trust=1 if spec.get("helped") else -1 if spec.get("betrayed") else 0,
        past={"known_onisim":bool(spec.get("known")),"helped_onisim":bool(spec.get("helped")),"betrayed_onisim":bool(spec.get("betrayed"))},
        receipt=None,observed=[],decisions=[],step=previous.get("step",0),now=int(now if now is not None else time.time()),
        curses=deepcopy(previous.get("curses",{})),claims=deepcopy(previous.get("claims",[])),
        cooldowns=deepcopy(previous.get("cooldowns",{})),metrics={},bag=deepcopy(previous.get("bag",{})))
    metric(run)
    if not prior:
        for code in spec.get("curses",(["crooked_sight"] if spec.get("curse") else [])):inflict(run,code)
    expire_curses(run)
    return run

def roll_incantation(item,secret,operation,*,force=None):
    """Creation/find only. Old active_skill must remain; explicit fixture force
    is isolated to Python fixture setup, never accepted from an HTTP command."""
    if category(item)!="WEAPON" or family(item)=="none":return None
    genetics=dict(item.genetics or {})
    if genetics.get("active_skill") is not None or "incantation090" in genetics:
        return incantation(item)
    # Caller invokes exactly once within create/find transaction; permanently
    # record a no-magic roll too, independently of repair or equip.
    rarity=getattr(getattr(item,"rarity",None),"value",getattr(item,"rarity","COMMON")) or "COMMON"
    bands={"TRASH":0,"COMMON":8,"FINE":24,"ENCHANTED":64,"MYTHIC":100}
    cap={"TRASH":0,"COMMON":0,"FINE":1,"ENCHANTED":2,"MYTHIC":3}
    order={"COMMON":0,"FINE":1,"ENCHANTED":2,"MYTHIC":3}
    pool=[(k,v) for k,v in INCANTATIONS.items() if not v.get("exclusive") and family(item) in v["family"] and order[v["rarity"]]<=cap.get(rarity,0)]
    candidate=None
    pick=stable_number(secret,"incantation",item.id,operation)
    if force is not None:
        if force not in INCANTATIONS or INCANTATIONS[force].get("exclusive") or family(item) not in INCANTATIONS[force]["family"]:raise RuleError("incompatible magic")
        candidate=force
    elif pool and pick%100<bands.get(rarity,0):
        index=(pick//100)%sum(v["weight"] for _,v in pool)
        for k,v in pool:
            if index<v["weight"]:candidate=k;break
            index-=v["weight"]
    # One explicit versioned extension of native active_skill, no independent slot.
    genetics["incantation090"]={"version":RULES,"definition_id":candidate,"binding":str(item.id),"rolled_at_operation":str(operation)}
    if candidate is not None:
        genetics["active_skill"]={"code":candidate,"name":INCANTATIONS[candidate]["name"],"cooldown":3}
    item.genetics=genetics;return candidate

def incantation(item):
    if item is None:return None
    g=item.genetics or {}; ext=g.get("incantation090")
    if not isinstance(ext,dict) or ext.get("version")!=RULES or ext.get("binding")!=str(item.id):return None
    k=ext.get("definition_id")
    skill=g.get("active_skill")
    # Read the accepted 200 fixture string and native 201 mapping; an old skill
    # without this UUID-bound extension is never recognized as a new incantation.
    skill_id=skill.get("code") if isinstance(skill,dict) else skill
    if k in INCANTATIONS and INCANTATIONS[k].get("exclusive"):
        from app.domains.world.relic209 import authentic
        if not authentic(item):return None
    return k if k in INCANTATIONS and skill_id==k and family(item) in INCANTATIONS[k]["family"] else None

def ready_magic(char,run,items):
    w=actual_weapon(char,run,items); code=incantation(w)
    if not code:return None
    row=INCANTATIONS[code]; inv=spendable_resources(char,run,items)
    # Match the actual paid wear including instance reduction and rust. A
    # ready spell must not overpromise a nearly broken, unaffordable weapon.
    reduction=max(0,min(60,int(stats(w).get("wear_reduction_pct",0))))
    charge=max(1,math.ceil(row["wear"]*(100-reduction)/100))+int("rust_breath" in calculation_codes(char,run,items))
    if char.hp<=row["hp"] or char.stamina<row["stamina"] or w.durability<=charge or getattr(w,"max_durability",0)<=0:return None
    if run.get("cooldowns",{}).get(str(w.id),0)>run.get("step",0):return None
    if any(inv[k]<n for k,n in row["price"].items()):return None
    return code

def context(char,run,items,secret,*,profile_reader=old.profile):
    # Reuse 199 canonical stats, mastery, past choices, stable sealed luck.
    base=old.context(char,{**run,"curse":bool(calculation_codes(char,run,items))},available_items(char,run,items),secret,profile_reader=profile_reader)
    v=base.values; c=calculation_codes(char,run,items); worn=byslot(char,run,items)
    weapon=actual_weapon(char,run,items); armor=worn.get("BODY"); boots=worn.get("BOOTS"); shield=worn.get("OFF_HAND"); ward=worn.get("NECK")
    def rating(i,k):
        if not i:return 0
        value=int(stats(i).get(k,0));return value if i.durability*3>=i.max_durability else value//2
    armor_rating=rating(armor,"armor"); boots_rating=rating(boots,"armor")
    heavy=bool(armor_rating>=7 or weapon and family(weapon) in ("long","blunt") and rating(weapon,"dmg_min")>=12 or shield and rating(shield,"armor")>=6)
    ward_ok=bool(ward and rating(ward,"morok_resist_pct")>0)
    quiet=bool(boots and not heavy and boots.template_code=="bast_lapti")
    ready=ready_magic(char,run,items)
    v.update({"gear.weapon":bool(weapon),"gear.weapon_kind":family(weapon) if weapon else "none",
              "gear.weapon_worn":bool(weapon and weapon.durability*3>=weapon.max_durability),
              "gear.armor":bool(armor),"gear.armor_worn":bool(armor and armor.durability*3>=armor.max_durability),
              "gear.tool":any(category(i)=="TOOL" for i in worn.values()),
              "gear.boots":bool(boots),"gear.shield":bool(shield and rating(shield,"block_chance_pct")>0),
              "gear.ward":ward_ok,"gear.heavy":heavy,"gear.quiet":quiet,
              "gear.armor_rating":armor_rating,"gear.boots_rating":boots_rating,
              "gear.magic_ready":bool(ready),"state.magic":bool(ready),
              "state.sparks":sparks153.public(char.narrative,now=actual_now(run))["sparks"],
              "state.heavy_wound":bool(sparks153.public(char.narrative,now=actual_now(run))["heavyWoundUntil"]),
              "state.curse":bool(c),
              "state.voice": "mute" not in c,
              "state.chased":"hunter_shadow" in c,
              "state.body_changed":"mirror_flesh" in c})
    for code in INCANTATIONS:v["magic."+code]=ready==code
    for code in CURSES:v["curse."+code]=code in c
    for name in ("held","left","lost","returned"):v["custody."+name]=any(x["state"]==name and x.get("holder","stockade")==custody_holder(run) for x in run.get("custody",{}).values())
    inv=spendable_resources(char,run,items)
    for k in FINDABLE|{k for row in INCANTATIONS.values() for k in row["price"]}|set(CURE_PRICE)|{"hearth_torch"}:v["item."+k]=inv[k]>0
    # An impaired sense is an actual temporary effective stat, not a respec.
    from app.domains.world import curse202
    for stat in STATS:
        key="stat."+stat
        v[key]=curse202.effective_stat(stat,v[key],c)
    if "oath_bind" in c:v["state.trust"]=max(-3,v["state.trust"]-1)
    if "hunter_shadow" in c:v["gear.quiet"]=False
    v["state.luck"]=base.luck
    v["item.209_last_bank_oar"]=any(variant(i)=="209_last_bank_oar" or i.template_code=="209_last_bank_oar" for i in available_items(char,run,items))
    v["flag.ferry_recovery_claimed209"]="spark:209_ferry_oath" in run.get("claims",())
    return Facts(v,base.luck)

ALLOWED_KEYS=old.ALLOWED_KEYS|{"gear."+k for k in ["boots","shield","ward","heavy","quiet","armor_rating","boots_rating","weapon_kind","magic_ready"]}|{"state."+k for k in ["sparks","heavy_wound","voice","chased","body_changed"]}|{"custody.left","custody.lost"}|{"magic."+k for k in INCANTATIONS}|{"curse."+k for k in CURSES}|{"item."+k for k in FINDABLE}|{"item."+k for row in INCANTATIONS.values() for k in row["price"]}
ALLOWED_KEYS |= {"state.luck","item.209_last_bank_oar"}
EFFECT_TYPES={"spark_loss209","hp","stamina","wound","trust","flag","capture","return","leave","wear","consume","poison","release","recover","loss","find","curse","cure","magic","death","spark","rescue"}
def valid_predicate(expr,flags):
    if expr is None:return
    if not isinstance(expr,dict) or len(expr)!=1:raise RuleError("predicate")
    op,arg=next(iter(expr.items()))
    if op in ("all","any"):
        if not isinstance(arg,list) or not arg:raise RuleError("children")
        for p in arg:valid_predicate(p,flags)
    elif op=="not":valid_predicate(arg,flags)
    elif op in ("eq","gte","lte","in"):
        if not isinstance(arg,list) or len(arg)!=2:raise RuleError("args")
        name,val=arg
        if name not in ALLOWED_KEYS and not (isinstance(name,str) and name.startswith("flag.") and name[5:] in flags):raise RuleError("unknown fact:"+str(name))
        if op in ("gte","lte") and type(val)is not int:raise RuleError("comparison")
        if op=="in" and (not isinstance(val,list) or not val):raise RuleError("in")
    else:raise RuleError("operator")
def validate(story,*,rules_version=RULES):
    ferry=story.get("id")=="ADV_209_FERRY"
    if story.get("id") not in {STORY,"ADV_209_FERRY","ADV_212_FUNERAL","ADV_212_MAP"} or story.get("version")!=2 or story.get("rules_version")!=rules_version:raise RuleError("version")
    scenes={s["id"]:s for s in story["scenes"]};ends={e["id"]:e for e in story["endings"]}
    if len(scenes)!=len(story["scenes"]) or len(ends)!=len(story["endings"]) or story["start_scene"] not in scenes or not ({"END_209_40","END_209_26"} if ferry else {ENDING_DEATH,ENDING_COLLAPSE})<=set(ends):raise RuleError("graph")
    flags=set(story["flags"]); unique=set(); edges={}
    for sid,s in scenes.items():
        if not any(c.get("guard") is None for c in s["choices"]) and not (ferry and sid=="S36"):raise RuleError("hidden-only stage")
        dest=set()
        for c in s["choices"]:
            if c["id"] in unique:raise RuleError("duplicate choice")
            unique.add(c["id"]);valid_predicate(c.get("guard"),flags)
            if not any(o.get("when") is None for o in c["outcomes"]):raise RuleError("no fallback")
            ids=set()
            for o in c["outcomes"]:
                if o["id"] in ids:raise RuleError("duplicate outcome")
                ids.add(o["id"]);integer(o["priority"],0,100,"priority");valid_predicate(o.get("when"),flags)
                if bool(o.get("next_scene"))==bool(o.get("ending_id")):raise RuleError("one destination")
                if o.get("next_scene"):
                    if o["next_scene"] not in scenes:raise RuleError("missing scene")
                    dest.add(o["next_scene"])
                elif o["ending_id"] not in ends:raise RuleError("missing ending")
                if "weight" in o:integer(o["weight"],1,100,"weight")
                if "luck" in o:integer(o["luck"],-2,2,"luck")
                for e in o.get("effects",[]):
                    t=e["type"]
                    if t not in EFFECT_TYPES or (t=="spark_loss209" and (not ferry or not o.get("ending_id"))):raise RuleError("effect:"+t)
                    if t=="flag" and e["name"] not in flags:raise RuleError("flag")
                    if t=="magic" and e["code"] not in INCANTATIONS:raise RuleError("magic")
                    if t in ("curse","cure") and e["code"] not in CURSES:raise RuleError("curse")
                    if t=="cure" and e["method"] not in CURSES[e["code"]]["methods"]:raise RuleError("cure method")
                    if t=="find":
                        if e["code"] not in FINDABLE:raise RuleError("find code")
                        integer(e.get("quantity",1),1,3,"find count")
                    if t in ("return","recover","loss") and "limit" in e:integer(e["limit"],1,30,"custody limit")
                    if t=="death" and e.get("encounter","boss") not in ("story","boss","elite","normal"):raise RuleError("death type")
        edges[sid]=dest
    seen=set();active=set()
    def visit(sid):
        if sid in active:
            if ferry:return
            raise RuleError("cycle")
        if sid in seen:return
        active.add(sid)
        for d in edges[sid]:visit(d)
        active.remove(sid);seen.add(sid)
    visit(story["start_scene"])
    # Additional roots are private, persisted prison continuations, reached
    # only via a committed held-ending/resume; not arbitrary open graph entries.
    if "continuation_roots" in story:
        if ferry:raise RuleError("second tale cannot use prison continuations")
        from app.domains.world.fate203_prison import ROOTS
        roots=story["continuation_roots"]
        if tuple(roots)!=ROOTS or not set(roots)<=set(scenes):raise RuleError("continuation roots")
        for root in roots:visit(root)
    if story.get("dv331_root"):
        from app.domains.world.village331 import ROOT
        if story.get("id")!=STORY or story["dv331_root"]!=ROOT:raise RuleError("invalid DV root")
        visit(ROOT)
    if story.get("bread336_root"):
        from app.domains.world.bread336 import ROOT
        if story.get("id")!=STORY or story["bread336_root"]!=ROOT:raise RuleError("invalid bread root")
        visit(ROOT)
    if story.get("raid340_root"):
        from app.domains.world.raid340 import ROOT
        if story.get("id")!=STORY or story["raid340_root"]!=ROOT:raise RuleError("invalid raid root")
        visit(ROOT)
    if story.get("raid367_roots"):
        from app.domains.world.raid367 import ROOTS
        if story.get("id")!=STORY or tuple(story["raid367_roots"])!=ROOTS:raise RuleError("invalid raid367 roots")
        for root in ROOTS:visit(root)
    if len(seen)!=len(scenes):raise RuleError("unreachable")
    if ferry or story.get("id") in {"ADV_212_FUNERAL","ADV_212_MAP"}:
        # All authored scenes and all forty endings must have structural paths.
        terminating={sid for sid,sc in scenes.items() if any(o.get("ending_id") for c in sc["choices"] for o in c["outcomes"])}
        reached_end={o["ending_id"] for sc in scenes.values() for c in sc["choices"] for o in c["outcomes"] if o.get("ending_id")}
        if reached_end|({ENDING_DEATH,ENDING_COLLAPSE} if not ferry else set())!=set(ends):raise RuleError("unlinked ending")
        while True:
            expanded=terminating|{sid for sid,to in edges.items() if to&terminating}
            if expanded==terminating:break
            terminating=expanded
        if terminating!=set(scenes):raise RuleError("nonterminating ferry component")
    return story
def catalogue_pilot(path):return validate(json.loads(Path(path).read_text(encoding="utf-8")))

CAPTIVE_ENDINGS={ENDING_COLLAPSE,"END_SENTENCE","END_CAUGHT","END_BETRAYED","END_DEAL_CAPTURE","END_RIOT_CRUSHED","END_WARDEN_BETRAYAL","END_RADOGOR_HELD"}
def capture_items(char,run,items):
    """Exact personal item rows; tombstones never transfer ownership.
    Concealed 199 wire is synthetic; small cached things explicitly marked
    concealed are left available. Community and protected quest/relic excluded."""
    from app.domains.world import relic252
    held=run.setdefault("custody",{}); count=0
    for i in sorted(available_items(char,run,items),key=lambda x:str(x.id)):
        if (protected(i) and relic252.state(i) is None) or (i.genetics or {}).get("concealed") or i.template_code=="wire":continue
        row=held.get(str(i.id))
        if row and row["state"]!="returned":continue
        held[str(i.id)]={"state":"held","slot":i.equipped_slot,"code":i.template_code,"quantity":i.quantity,
                         "capture_step":run.get("step",0),"holder":custody_holder(run)}
        i.equipped_slot=None;count+=1
    run["captivity"]="held"
    if custody_holder(run)=="stockade":run.setdefault("past",{})["captured_stockade"]=True
    return count

def return_items(char,run,items,limit=None,*,recover=False):
    held=run.get("custody",{});occupied={i.equipped_slot for i in available_items(char,run,items) if i.equipped_slot};count=0
    # Prefer equipment before stacks, in stable UUID order.
    for i in sorted(items,key=lambda i:(category(i) not in ("WEAPON","ARMOR","TOOL"),str(i.id))):
        e=held.get(str(i.id))
        if not owned(char,i) or not e or e["state"]!=("left" if recover else "held"):continue
        if e.get("holder","stockade")!=custody_holder(run):continue
        slot=e["slot"]; recipe=equipment()[0].get(i.template_code,{})
        from app.domains.world.relic209 import authentic
        if authentic(i) and "OFF_HAND" in occupied:slot=None
        if slot=="OFF_HAND" and any(authentic(j) and j.equipped_slot=="MAIN_HAND" for j in available_items(char,run,items)):slot=None
        if slot and slot not in occupied and i.durability>0 and recipe.get("equipped_slot")==slot:
            i.equipped_slot=slot;occupied.add(slot)
        e["state"]="returned";e["return_step"]=run.get("step",0);count+=1
        if limit is not None and count>=limit:break
    return count

def leave_items(run):
    count=0
    for row in run.get("custody",{}).values():
        if row["state"]=="held" and row.get("holder","stockade")==custody_holder(run):row["state"]="left";count+=1
    return count
def lose_items(char,run,items,limit=None):
    """Only explicit committed story consequences can mark a held/left UUID
    irrecoverable. Keep exact DB row and properties as a tombstone; no dup."""
    count=0
    for i in sorted(items,key=lambda i:(category(i) not in ("WEAPON","ARMOR","TOOL"),str(i.id))):
        row=run.get("custody",{}).get(str(i.id))
        if not owned(char,i) or protected(i) or not row or row["state"] not in ("held","left"):continue
        if row.get("holder","stockade")!=custody_holder(run):continue
        row["state"]="lost";row["loss_step"]=run.get("step",0);i.equipped_slot=None;count+=1
        if limit is not None and count>=limit:break
    return count

def consume(char,run,items,code,n):
    if n<=0:raise RuleError("consume")
    candidates=[i for i in available_items(char,run,items) if i.template_code==code and not protected(i)]
    if sum(i.quantity for i in candidates)<n:raise RuleError("item unavailable")
    left=n
    for i in sorted(candidates,key=lambda i:str(i.id)):
        take=min(i.quantity,left);i.quantity-=take;left-=take
        if i.quantity==0:i.equipped_slot=None
        if not left:break
    add_counter(run,"resources_spent",code,n)

def wear(run,item,amount,*,char=None,items=None):
    if not item or amount<=0:return 0
    # Existing instance affix/genetics and whetstone effects are respected.
    reduction=max(0,min(60,int(stats(item).get("wear_reduction_pct",0))))
    n=max(1,math.ceil(amount*(100-reduction)/100))
    codes=calculation_codes(char,run,items) if char is not None and items is not None else active_curses(run)
    if "rust_breath" in codes:n+=1
    n=min(item.durability,n);item.durability-=n;bump(run,"worn",n);return n

def damage(char,run,items,amount,observed):
    from app.domains.world import relic252
    if amount<=0:return max(0,amount)
    worn=byslot(char,run,items); body=worn.get("BODY");shield=worn.get("OFF_HAND")
    reduction=0
    shield_trigger=relic252.trigger_snapshot(char,available_items(char,run,items),"250_shield")
    used_shield=False
    if body:
        armor=max(0,min(14,int(stats(body).get("armor",0))))
        if body.durability*3<body.max_durability:armor//=2
        n=min(amount//2,armor)
        if n>0:
            reduction+=n;wear(run,body,1,char=char,items=items);observed.append({"label":"Броня","text":f"Смягчила удар: {n}."})
    if shield and (stats(shield).get("block_chance_pct",0)>0 or relic252.code_of(shield)=="250_shield") and run.get("defensive",False):
        n=min(max(0,amount-reduction-1),max(0,int(stats(shield).get("armor",0))))
        if n:
            used_shield=True;reduction+=n;wear(run,shield,2,char=char,items=items);bump(run,"shield_blocks");observed.append({"label":"Щит","text":f"Часть удара пришлась на щит: {n}."})
    if "cold_blood" in active_curses(run):amount+=2
    bump(run,"damage_prevented",reduction)
    loss=max(1,amount-reduction)
    if "cold_blood" not in active_curses(run) and "cold_blood" in calculation_codes(char,run,items):loss+=max(1,loss//5)
    if used_shield and shield_trigger is not None:run["_relic252ShieldUsed"]=str(shield_trigger.id)
    return loss

def stamina_cost(char,run,items,n):
    if n<=0:return max(0,n)
    worn=byslot(char,run,items);boots=worn.get("BOOTS"); armor=worn.get("BODY")
    savings=sum(int(stats(i).get("stamina_save_pct",0))//(2 if i.durability*3<i.max_durability else 1)
                for i in (boots,armor,actual_weapon(char,run,items)) if i)
    n=max(1,math.ceil(n*(100-min(35,max(0,savings)))/100))
    # Weight is a real tactical cost only on movement/escape explicitly tagged.
    if run.get("movement",False) and armor and int(stats(armor).get("armor",0))>=7:n+=2
    if "ash_thirst" in active_curses(run):n+=2
    elif "ash_thirst" in calculation_codes(char,run,items):n+=1
    if "hunter_shadow" in active_curses(run) and run.get("movement",False):n+=1
    return n

def apply_magic(char,run,items,code,observed,secret=None):
    if ready_magic(char,run,items)!=code:raise RuleError("magic unavailable")
    w=actual_weapon(char,run,items);row=INCANTATIONS[code]
    for k,n in row["price"].items():consume(char,run,items,k,n)
    char.hp-=row["hp"];char.stamina-=row["stamina"]; wear(run,w,row["wear"],char=char,items=items)
    run.setdefault("cooldowns",{})[str(w.id)]=run.get("step",0)+3
    bump(run,"magic_used")
    # Benefits are tangible, finite; story routes may further use this exact
    # activation via an authored outcome. No permanent base-stat increase.
    if row["benefit"] in ("guard","ward"):
        run["magic_guard"]=True
    elif row["benefit"]=="quiet":run["magic_quiet"]=True
    elif row["benefit"] in ("escape","force","break","rally"):run["magic_"+row["benefit"]]=True
    risk=row.get("risk")
    if risk and inflict(run,risk):observed.append({"label":"Проклятие","text":CURSES[risk]["name"]})
    observed.append({"label":row["name"],"text":row["prose"]})
def passive(char,run,items,observed,effects=()):
    """Passive magic means the instance can respond automatically to an actual
    matching accepted action; its real price still applies. Never on read."""
    code=ready_magic(char,run,items)
    if code is None:return
    trigger=INCANTATIONS[code].get("passive")
    if (trigger=="guard" and run.get("defensive") and any(e["type"]=="hp" and e["delta"]<0 for e in effects)
        or trigger=="quiet" and run.get("movement") and any(e["type"]=="stamina" and e["delta"]<0 for e in effects)
        or trigger=="ward" and run.get("supernatural") and any(e["type"]=="curse" for e in effects)):
        apply_magic(char,run,items,code,observed)
def cure(char,run,items,code,method,*,choice=None):
    if code not in active_curses(run):return False
    if code=="dead_grip" and (char.narrative or {}).get("ferry209Oath") and not (run.get("story")=="ADV_209_FERRY" and run.get("stage")=="S21" and method=="deed" and (choice or {}).get("id")=="V3_S21_4"):return False
    if method not in CURSES[code]["methods"]:raise RuleError("cure method")
    if method=="rite":
        inv=spendable_resources(char,run,items)
        if any(inv[k]<n for k,n in CURE_PRICE.items()):raise RuleError("ritual cost")
        for k,n in CURE_PRICE.items():consume(char,run,items,k,n)
    del run["curses"][code];metric(run)["cures"].append(code);return True
def effective_appearance(char,run):
    gender=getattr(getattr(char,"gender",None),"value",getattr(char,"gender","MALE"))
    original=deepcopy(getattr(char,"appearance",None) or {})
    if "mirror_flesh" not in active_curses(run):return {"gender":gender,"appearance":original,"changed":False}
    if not isinstance(original,dict):original={}  # malformed legacy look, never mutate saved identity
    opposite="FEMALE" if gender=="MALE" else "MALE"
    # Exact canonical supported preset, never rewrite original identity.
    return {"gender":opposite,"appearance":{**original,"preset": "preset_f_scout_0" if opposite=="FEMALE" else "preset_m_wanderer_0",
             "presetId":"preset_f_scout_0" if opposite=="FEMALE" else "preset_m_wanderer_0","hairstyle":"braid" if opposite=="FEMALE" else "cropped"},"changed":True}

def grant_claim(run,key):
    claims=run.setdefault("claims",[])
    if key in claims:return False
    claims.append(key);return True
def make_item(char,code,n,item_id):
    category_="CONSUMABLE" if code in ("tonic","antivenom","field_wrap","trail_ration") else "RESOURCE"
    return SimpleNamespace(id=item_id,owner_char_id=char.id,hut_id=char.hut_id,template_code=code,category=category_,
                           quantity=n,equipped_slot=None,durability=50,max_durability=50,genetics={"found200":True},rarity="COMMON")
def find_item(char,run,items,code,n,claim,factory=make_item):
    if code not in FINDABLE:raise RuleError("find code")
    if not grant_claim(run,"find:"+claim):return False
    ident=uuid.uuid5(uuid.NAMESPACE_URL,str(char.id)+":"+claim)
    if any(str(i.id)==str(ident) for i in items):raise RuleError("duplicate find")
    items.append(factory(char,code,n,ident));add_counter(run,"found",code,n);return True

def native_defeat(char,run,items,outcome_id,encounter,secret,observed,*,deep_wound=False,roll_override=None):
    """Use shipped authoritative Five Sparks state machine, native wear and
    loot loss. No second lives system. Native full life153 legacy publication
    remains future production integration, not mounted in this test harness."""
    if roll_override is None:roll_override=stable_number(secret,"death200",char.id,run["id"],outcome_id)%100
    raw,result=sparks153.resolve_defeat(char.narrative,now=actual_now(run),
        outcome_id=("fate200:"+run["id"]+":"+outcome_id)[:144],encounter=encounter,roll=roll_override,deep_wound=deep_wound)
    if not result["applied"]:raise RuleError("defeat unavailable")
    char.narrative=raw
    if result["lost_spark"]:
        bump(run,"deaths");bump(run,"sparks_spent")
        loss_pct=round(100*sparks153.loot_fraction(stable_number(secret,"death-loot200",char.id,outcome_id)%100))
        losses=life153.take_journey_loot(run.get("bag",{}),loss_pct)
        for x in losses:observed.append({"label":"Потерянная добыча","text":x["name"]+" ×"+str(x["quantity"])})
        for i in worn_items(char,run,items):
            n=min(i.durability,max(1,math.ceil(i.max_durability*sparks153.wear_percent()/100)))
            i.durability-=n;bump(run,"worn",n)
        char.hp=1;run["wounds"]=max(2,run.get("wounds",0));run["captivity"]="released"
        from app.domains.world import survival
        recover_delay=survival.rules["recovery_seconds"]
        char.narrative={**char.narrative,"recover_until":actual_now(run)+recover_delay}
        leave_items(run);observed.append({"label":"Искры","text":result["state"]["lastOutcome"]["message"]})
        return ENDING_DEATH
    char.hp=1;run["wounds"]=max(2 if result["severity"]=="heavy_wound" else 1,run.get("wounds",0))
    observed.append({"label":"Последствие","text":result["state"]["lastOutcome"]["message"]})
    return ENDING_COLLAPSE

def apply(char,run,items,outcome,*,secret=b"private-prototype-fate200-sim-key",choice=None,factory=make_item,now=None,defer_defeat=False):
    """Only accepted outcome, mutated ORM object state commits with receipt.
    For pure model callers, errors invalidate whole trial; HTTP rolls back."""
    from app.domains.world import relic252
    run.pop("_relic252ShieldUsed",None)
    worn_available=available_items(char,run,items)
    neck=relic252.trigger_snapshot(char,worn_available,"250_ward")
    boots=relic252.trigger_snapshot(char,worn_available,"250_boots")
    before_stamina=char.stamina
    paid_discount=False
    observed=list(outcome.get("observed",[])); ending=None; encounter=None; explicit_death=False
    if now is not None:run["now"]=int(now)
    run["step"]=run.get("step",0)
    for k in ("defensive","movement","supernatural","magic_guard","magic_quiet","magic_escape","magic_force","magic_break","magic_rally"):
        run.pop(k,None)
    tags=set((choice or {}).get("tags",[]))|set((choice or {}).get("sim_tags",[]))|set(outcome.get("tags",[]))
    run["defensive"]=bool(tags&{"defense","defend","guard","shield","protect","block"})
    run["movement"]=bool(tags&{"stealth","escape","swim","movement","flight","sneak","run"})
    run["supernatural"]=bool(tags&{"magic","supernatural","ward","rite"})
    for code in expire_curses(run):observed.append({"label":"Проклятие","text":CURSES[code]["name"]+" рассеялось."})
    # Explicit magic is paid precisely once by the authored effect. Auto-passive
    # is restricted to matched tagged actions and actual finite price.
    if not any(e["type"] in ("magic","consume","cure") for e in outcome.get("effects",[])):passive(char,run,items,observed,outcome.get("effects",[]))
    for e in outcome.get("effects",[]):
        t=e["type"]
        if t=="hp":
            d=e["delta"]
            if d<0:
                n=damage(char,run,items,-d,observed)
                if run.pop("magic_guard",False):
                    prior_n=n;n=max(1,n-4);bump(run,"damage_prevented",prior_n-n)
                char.hp=max(0,char.hp-n)
                if char.hp==0:encounter=encounter or "story"
            elif encounter is None:char.hp=min(char.max_hp,char.hp+d)
        elif t=="stamina":
            d=e["delta"]
            if d<0:
                price=stamina_cost(char,run,items,-d)
                if boots is not None and price<stamina_cost(char,run,[i for i in items if i is not boots],-d):paid_discount=True
                char.stamina=max(0,char.stamina-price)
            elif "sleepless" in active_curses(run):observed.append({"label":"Проклятие","text":"Сон не вернул силы."})
            elif "sleepless" in calculation_codes(char,run,items) and d>0:char.stamina=min(char.max_stamina,char.stamina+max(1,d//2))
            else:char.stamina=min(char.max_stamina,char.stamina+d)
        elif t=="wound":
            d=e["delta"]
            # Armor selectively mitigates a minor incoming wound, actual armor
            # wear recorded; not immunity to heavy/healed wounds.
            armor=byslot(char,run,items).get("BODY")
            if d==1 and armor and armor.durability*3>=armor.max_durability and stats(armor).get("armor",0)>=7:
                wear(run,armor,2,char=char,items=items);observed.append({"label":"Броня","text":"Мех и кожа удержали краешек лезвия."})
            else:run["wounds"]=max(0,min(8,run.get("wounds",0)+d))
        elif t=="trust":run["trust"]=max(-3,min(3,run.get("trust",0)+e["delta"]))
        elif t=="flag":run["flags"]=sorted(set(run.get("flags",()))|{e["name"]})
        elif t=="poison":run["poison"]=bool(e["value"])
        elif t=="capture":
            n=capture_items(char,run,items)
            if n:observed.append({"label":"Вещи","text":f"Изъято: {n}."})
        elif t in ("return","recover"):
            n=return_items(char,run,items,e.get("limit"),recover=t=="recover")
            if n:observed.append({"label":"Вещи","text":f"Возвращено: {n}."})
        elif t=="leave":
            n=leave_items(run)
            if n:observed.append({"label":"Вещи","text":f"Осталось у захватчиков: {n}."})
        elif t=="release":run["captivity"]="released"
        elif t=="loss":
            n=lose_items(char,run,items,e.get("limit"))
            if n:observed.append({"label":"Вещи","text":f"Утрачено без возврата: {n}."})
        elif t=="wear":
            slot={"weapon":"MAIN_HAND","armor":"BODY","boots":"BOOTS","shield":"OFF_HAND","tool":"BELT","ward":"NECK"}.get(e["slot"],e["slot"])
            target=byslot(char,run,items).get(slot);n=wear(run,target,e["amount"],char=char,items=items)
            if n:observed.append({"label":"Снаряжение","text":f"Износ: {target.template_code} −{n}."})
        elif t=="consume":
            n=e.get("quantity",1);consume(char,run,items,e["code"],n)
        elif t=="find":
            # Meaningful finds are one-time per authored outcome/key, never
            # operation or run ID. Execution stops at defeat before awarding.
            if encounter is None and find_item(char,run,items,e["code"],e.get("quantity",1),e.get("claim",outcome["id"]+":"+e["code"]),factory):
                observed.append({"label":"Находка","text":e["code"]+" ×"+str(e.get("quantity",1))})
        elif t=="curse":
            # Existing ward reduces morok in a deterministic authored threshold,
            # consumes durability when the actual curse is repelled.
            ward=byslot(char,run,items).get("NECK")
            if run.pop("magic_guard",False) and e["code"] in {"crooked_sight","hunter_shadow","mirror_flesh"}:
                observed.append({"label":"Наговор","text":"Отвёл морок."})
            elif ward and stats(ward).get("morok_resist_pct",0)>=18 and ward.durability*3>=ward.max_durability and e["code"] in {"crooked_sight","hunter_shadow","mirror_flesh"}:
                wear(run,ward,4,char=char,items=items);observed.append({"label":"Оберег","text":"Отвёл морок."})
            elif inflict(run,e["code"]):observed.append({"label":"Проклятие","text":CURSES[e["code"]]["name"]})
        elif t=="cure":
            if cure(char,run,items,e["code"],e["method"],choice=choice):observed.append({"label":"Проклятие","text":CURSES[e["code"]]["name"]+" снято."})
        elif t=="magic":apply_magic(char,run,items,e["code"],observed,secret)
        elif t=="spark_loss209":
            if run.get("story")!="ADV_209_FERRY":raise RuleError("spark payment")
            count=sparks153.public(char.narrative,now=actual_now(run))["sparks"]
            if count<=0:raise RuleError("spirit")
            if count==1:
                encounter="boss";explicit_death=True;char.hp=0
            else:
                raw,paid=sparks153.story_pay(char.narrative,now=actual_now(run),
                    outcome_id=f"ferry209:payment:{run['id']}:{run['step']}")
                if not paid.get("lost_spark"):raise RuleError("spark payment failed")
                char.narrative=raw;bump(run,"sparks_spent")
                observed.append({"label":"Искры","text":"Одна искра отдана в уплату. Герой остался жив."})
        elif t=="death":encounter=e.get("encounter","boss");explicit_death=True;char.hp=0
        elif t=="spark":
            if encounter is None and grant_claim(run,"spark:"+e.get("claim","one_survivor_echo")):
                raw,r=sparks153.story_restore(char.narrative,now=actual_now(run))
                if r["applied"]:
                    char.narrative=raw;bump(run,"sparks_restored");observed.append({"label":"Искры","text":"У очага разгорелась ещё одна искра."})
                else:
                    # No reward was earned; actual native condition disallows.
                    run["claims"].remove("spark:"+e.get("claim","one_survivor_echo"))
        elif t=="rescue":
            if e["id"] not in metric(run)["rescued"]:metric(run)["rescued"].append(e["id"])
    if run.get("magic_quiet") and run.get("movement"):char.stamina=min(char.max_stamina,char.stamina+3)
    if encounter is not None:
        deep_wound=explicit_death and encounter=="boss" or run.get("wounds",0)>=2
        if defer_defeat:
            # Candidate caller applies the native async life153 transaction,
            # then finalizes the stage with the actual authoritative severity.
            run["_pending_defeat"]={"encounter":encounter,"outcome":outcome["id"],"deep_wound":deep_wound,"intended_ending":outcome.get("ending_id")}
            run["step"]+=1
            for code in expire_curses(run):observed.append({"label":"Проклятие","text":CURSES[code]["name"]+" рассеялось."})
            return observed,None
        ending=native_defeat(char,run,items,outcome["id"],encounter,secret,observed,
                     deep_wound=deep_wound)
        if run.get("story")=="ADV_209_FERRY":
            lost=ending==ENDING_DEATH
            intended=outcome.get("ending_id")
            ending=(intended if lost and intended in {"END_209_30","END_209_36","END_209_40"} and sparks153.public(char.narrative,now=actual_now(run))["sparks"]>0 else "END_209_40") if lost else "END_209_26"
        if ending==ENDING_COLLAPSE and run["captivity"]=="held" and custody_holder(run)=="stockade":capture_items(char,run,items)
    else:ending=outcome.get("ending_id")
    if ending:
        run["stage"]=None;run["ending"]=ending
        if ending==ENDING_DEATH:run["captivity"]="released";leave_items(run)
        elif ending in CAPTIVE_ENDINGS and custody_holder(run)=="stockade":
            run["captivity"]="held";run.setdefault("past",{})["captured_stockade"]=True
        else:
            run["captivity"]="released";n=leave_items(run)
            if n:observed.append({"label":"Вещи","text":f"Осталось у захватчиков: {n}."})
    else:run["stage"]=outcome["next_scene"]
    run["step"]+=1
    for code in expire_curses(run):observed.append({"label":"Проклятие","text":CURSES[code]["name"]+" рассеялось."})
    shield_used=run.pop("_relic252ShieldUsed",None)
    if shield_used:
        shield=next((i for i in items if str(i.id)==shield_used),None)
        if note:=relic252.trigger(char,shield):observed.append({"label":"Реликвия","text":note})
    if char.stamina<before_stamina:
        for i in (boots if paid_discount else None,neck):
            if note:=relic252.trigger(char,i):observed.append({"label":"Реликвия","text":note})
    return observed,ending

def receipt_state(run):
    return dict(bag=run.get("bag",{}),wounds=run.get("wounds",0),sick=run.get("poison",False),
                curse=bool(active_curses(run)),bleed=False,fever=False)

def present_v2(char,story,run,items,secret):
    from app.domains.world import adventure164 as adv
    s=scene(story,run.get("stage"))
    if not s:return None
    facts=context(char,run,items,secret)
    return dict(id=story["id"]+":"+s["id"],title=s["title"],description=s["text"],
         choices=[dict(id=adv.action_id(story,s,c),label=c["label"],stamina_cost=0) for c in visible_choices(story,run,facts)])
def resolve_v2(char,story,run,items,secret,action,revision,*,roll_override=None):
    from app.domains.world import adventure164 as adv
    s=scene(story,run.get("stage"))
    if s is None:raise RuleError("unavailable")
    c=next((x for x in s["choices"] if adv.action_id(story,s,x)==action),None)
    if c is None:raise RuleError("unavailable")
    return s,c,resolve(c,context(char,run,items,secret),secret,char.id,run["id"],revision,roll_override=roll_override)
