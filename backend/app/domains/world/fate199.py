"""Pure opt-in v2 resolver for the isolated adventure164 extension.

No live catalogue, routes, schema or battle formula changes. Existing
Character.skills and native mastery remain authoritative. Curse, capture,
magic are explicitly trial context adapters.
"""
from copy import deepcopy
from dataclasses import dataclass
import hashlib, hmac, json
from pathlib import Path

from app.domains.crafting import mastery

KEY = "fate090"
RULES = "199.pilot.1"
STORY = "ADV_199_WOLFSKINS_PILOT"
STATS = ("strength", "dexterity", "endurance", "intellect", "will", "charisma")
NAMES = dict(zip(STATS, ("Сила", "Ловкость", "Выносливость", "Разум", "Воля", "Обаяние")))
MAX_LEVEL, BASE, POINTS_PER_LEVEL, MAX_STAT = 50, 3, 2, 24
# Test parameters only, not proposed production curve.
THRESHOLDS = tuple(10*n*(n+1) for n in range(MAX_LEVEL))
MAX_XP = THRESHOLDS[-1]
JOBS = tuple(mastery.rules["names"])
ENDING_COLLAPSE = "END_COLLAPSE"
CAPTIVE_ENDINGS = {ENDING_COLLAPSE,"END_SENTENCE","END_CAUGHT","END_BETRAYED"}

class RuleError(ValueError): pass

def integer(value,low,high,name):
    if type(value) is not int or not low<=value<=high: raise RuleError(name)
    return value

def level_for(xp):
    xp=integer(xp,0,MAX_XP,"experience")
    return sum(xp>=t for t in THRESHOLDS)

def profile(char):
    """Old profiles read lazily and never change just by viewing."""
    stored=(char.skills or {}).get(KEY)
    if stored is None:
        return dict(schema=1,rules_version=RULES,xp=0,allocated={s:0 for s in STATS})
    if not isinstance(stored,dict) or stored.get("schema")!=1 or stored.get("rules_version")!=RULES:
        raise RuleError("unsupported profile")
    xp=integer(stored.get("xp"),0,MAX_XP,"experience"); raw=stored.get("allocated")
    if not isinstance(raw,dict) or set(raw)!=set(STATS):raise RuleError("allocation")
    allocated={s:integer(raw[s],0,MAX_STAT-BASE,s) for s in STATS}
    if sum(allocated.values())>(level_for(xp)-1)*POINTS_PER_LEVEL:raise RuleError("balance")
    return dict(schema=1,rules_version=RULES,xp=xp,allocated=allocated)

def public_profile(char):
    p=profile(char); level=level_for(p["xp"]); points=(level-1)*POINTS_PER_LEVEL
    return dict(level=level,xp=p["xp"],nextXp=THRESHOLDS[level] if level<50 else None,maxLevel=50,
                earned=points,unspent=points-sum(p["allocated"].values()),
                stats=[dict(id=s,name=NAMES[s],value=BASE+p["allocated"][s]) for s in STATS])

def set_profile(char,p):char.skills={**(char.skills or {}),KEY:deepcopy(p)}

def allocate(char,delta):
    p=profile(char)
    if not isinstance(delta,dict) or not delta or not set(delta)<=set(STATS):raise RuleError("allocation")
    for name,n in delta.items():
        integer(n,1,MAX_STAT-BASE,name);p["allocated"][name]+=n
        integer(p["allocated"][name],0,MAX_STAT-BASE,name)
    if sum(p["allocated"].values())>(level_for(p["xp"])-1)*POINTS_PER_LEVEL:raise RuleError("balance")
    set_profile(char,p)

def grant_xp(char,amount):
    """Caller must claim unique semantic key transactionally before grant."""
    integer(amount,1,MAX_XP,"grant");p=profile(char);old=p["xp"]
    p["xp"]=min(MAX_XP,old+amount)
    if p["xp"]!=old:set_profile(char,p)
    return p["xp"]-old

def stable_number(secret,domain,*parts):
    if len(secret)<16:raise RuleError("server secret")
    msg=json.dumps([domain,*map(str,parts)],separators=(",",":"),ensure_ascii=False).encode()
    return int.from_bytes(hmac.new(secret,msg,hashlib.sha256).digest()[:8],"big")

def sealed_luck(secret,char_id):return stable_number(secret,"luck",char_id)%5-2

@dataclass(frozen=True)
class Facts:
    values:dict
    luck:int

def _category(i):return getattr(i.category,"value",i.category)
def _owned(char,i):return str(i.owner_char_id)==str(char.id) and i.quantity>0
def available_items(char,run,items):
    blocked={k for k,v in run.get("custody",{}).items() if v["state"] in ("held","left")}
    return [i for i in items if _owned(char,i) and str(i.id) not in blocked]
def worn_items(char,run,items):
    rows={}
    for i in sorted(available_items(char,run,items),key=lambda r:str(r.id)):
        if i.equipped_slot and i.durability>0:rows.setdefault(i.equipped_slot,i)
    return list(rows.values())

def context(char,run,items,secret,*,profile_reader=profile):
    p=profile_reader(char);v={f"stat.{s}":BASE+p["allocated"][s] for s in STATS}
    v.update({f"profession.{j}":mastery.level(mastery.experience(char,j)) for j in JOBS})
    available=available_items(char,run,items);worn=worn_items(char,run,items)
    weapon=next((i for i in worn if i.equipped_slot=="MAIN_HAND" and _category(i)=="WEAPON"),None)
    armor=next((i for i in worn if i.equipped_slot=="BODY" and _category(i)=="ARMOR"),None)
    v.update({"gear.weapon":bool(weapon),"gear.armor":bool(armor),
              "gear.tool":any(_category(i)=="TOOL" for i in worn),
              "gear.weapon_worn":bool(weapon and weapon.durability*3>=weapon.max_durability),
              "gear.armor_worn":bool(armor and armor.durability*3>=armor.max_durability)})
    for code in ("wire","tonic","antivenom","hearth_torch"):
        v[f"item.{code}"]=any(i.template_code==code for i in available)
    magic=bool(weapon and (weapon.genetics or {}).get("active_skill")=="pilot199_brace")
    raw=char.narrative or {};past=run.get("past",{})
    old=(raw.get("roadStories164") or {}).get("ADV_164_01_EXTRA_SEAT",{})
    v.update({f"flag.{f}":True for f in run.get("flags",())})
    v.update({"state.hp":char.hp,"state.stamina":char.stamina,"state.wounds":int(run.get("wounds",0)),
              "state.poison":bool(run.get("poison")),"state.curse":bool(run.get("curse")),
              "state.weather":run["weather"],"state.part":run["part"],"state.custody":run["captivity"],
              "state.magic":magic,"state.trust":int(run.get("trust",0)),"state.known":bool(past.get("known_onisim")),
              "past.helped":bool(past.get("helped_onisim")),"past.betrayed":bool(past.get("betrayed_onisim")),
              "past.old_adventure":bool(old.get("endings"))})
    v["custody.held"]=any(x["state"]=="held" for x in run.get("custody",{}).values())
    v["custody.returned"]=any(x["state"]=="returned" for x in run.get("custody",{}).values())
    return Facts(v,sealed_luck(secret,char.id))

ALLOWED_KEYS={f"stat.{s}" for s in STATS}|{f"profession.{j}" for j in JOBS}|{
    "gear.weapon","gear.armor","gear.tool","gear.weapon_worn","gear.armor_worn",
    "item.wire","item.tonic","item.antivenom","item.hearth_torch","past.helped","past.betrayed",
    "past.old_adventure","custody.held","custody.returned"}|{f"state.{s}" for s in
    ("hp","stamina","wounds","poison","curse","weather","part","custody","magic","trust","known")}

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
        name,value=arg
        if not isinstance(name,str) or (name not in ALLOWED_KEYS and not (name.startswith("flag.") and name[5:] in flags)):
            raise RuleError("unknown fact:"+str(name))
        if op in ("gte","lte") and type(value) is not int:raise RuleError("comparison")
        if op=="in" and (not isinstance(value,list) or not value):raise RuleError("in")
    else:raise RuleError("operator")

def matches(expr,facts):
    if expr is None:return True
    op,arg=next(iter(expr.items()))
    if op=="all":return all(matches(p,facts) for p in arg)
    if op=="any":return any(matches(p,facts) for p in arg)
    if op=="not":return not matches(arg,facts)
    key,value=arg;a=facts.values.get(key,False)
    if op=="eq":return type(a)==type(value) and a==value
    if op=="gte":return type(a) is int and a>=value
    if op=="lte":return type(a) is int and a<=value
    if op=="in":return a in value
    raise RuleError("operator")

def scene(story,sid):return next((s for s in story["scenes"] if s["id"]==sid),None)
def visible_choices(story,run,facts):
    s=scene(story,run.get("stage"))
    return [c for c in s["choices"] if matches(c.get("guard"),facts)] if s else []

def resolve(choice,facts,secret,char_id,run_id,revision,*,roll_override=None):
    if not matches(choice.get("guard"),facts):raise RuleError("unavailable")
    eligible=[o for o in choice["outcomes"] if matches(o.get("when"),facts)]
    if not eligible:raise RuleError("no fallback")
    priority=max(o["priority"] for o in eligible)
    tier=[o for o in eligible if o["priority"]==priority]
    if len(tier)==1:return tier[0]
    if any(o.get("weight",0)<=0 for o in tier):raise RuleError("ambiguous factual tier")
    weights=[max(1,o["weight"]+facts.luck*o.get("luck",0)) for o in tier]
    value=stable_number(secret,"outcome",char_id,run_id,revision,choice["id"]) if roll_override is None else roll_override
    pick=value%sum(weights)
    for o,w in zip(tier,weights):
        if pick<w:return o
        pick-=w
    raise AssertionError("unreachable")

def validate(story):
    if story.get("id")!=STORY or story.get("version")!=2 or story.get("rules_version")!=RULES:raise RuleError("version")
    scenes={s["id"]:s for s in story["scenes"]};ends={e["id"]:e for e in story["endings"]}
    if len(scenes)!=len(story["scenes"]) or len(ends)!=len(story["endings"]) or story["start_scene"] not in scenes or ENDING_COLLAPSE not in ends:raise RuleError("graph")
    flags=set(story["flags"]);unique=set();edges={}
    for sid,s in scenes.items():
        if not any(c.get("guard") is None for c in s["choices"]):raise RuleError("hidden-only stage")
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
                    if e["type"] not in {"hp","stamina","wound","trust","flag","capture","return","leave","wear","consume","poison"}:raise RuleError("effect")
                    if e["type"]=="flag" and e["name"] not in flags:raise RuleError("flag")
        edges[sid]=dest
    seen=set();active=set()
    def visit(sid):
        if sid in active:raise RuleError("cycle")
        if sid in seen:return
        active.add(sid)
        for d in edges[sid]:visit(d)
        active.remove(sid);seen.add(sid)
    visit(story["start_scene"])
    if len(seen)!=len(scenes):raise RuleError("unreachable")
    return story

def catalogue_pilot(path):return validate(json.loads(Path(path).read_text(encoding="utf-8")))

def capture_items(char,run,items):
    # Trial only; a live custody system requires universal availability guards.
    held=run.setdefault("custody",{});n=0
    for i in available_items(char,run,items):
        if _category(i) not in {"WEAPON","ARMOR","TOOL"}:continue
        if i.template_code in {"rune_key","starosta_key"} or (i.genetics or {}).get("unique"):continue
        if str(i.id) in held and held[str(i.id)]["state"]!="returned":continue
        held[str(i.id)]={"state":"held","slot":i.equipped_slot};i.equipped_slot=None;n+=1
    run["captivity"]="held";return n

def return_items(char,run,items):
    held=run.get("custody",{});occupied={i.equipped_slot for i in available_items(char,run,items) if i.equipped_slot};n=0
    for i in items:
        e=held.get(str(i.id))
        if not _owned(char,i) or not e or e["state"]!="held":continue
        slot=e["slot"]
        if slot and slot not in occupied and i.durability>0:i.equipped_slot=slot;occupied.add(slot)
        e["state"]="returned";n+=1
    return n

def leave_items(run):
    n=0
    for row in run.get("custody",{}).values():
        if row["state"]=="held":row["state"]="left";n+=1
    return n

def apply(char,run,items,outcome):
    """One accepted outcome. Nonlethal pilot: collapse is not Five Sparks death."""
    observed=list(outcome.get("observed",[]));collapse=False
    for e in outcome.get("effects",[]):
        t=e["type"]
        if t=="hp":
            target=char.hp+e["delta"];collapse=collapse or target<=0
            char.hp=max(1,min(char.max_hp,target))
        elif t=="stamina":char.stamina=max(0,min(char.max_stamina,char.stamina+e["delta"]))
        elif t=="wound":run["wounds"]=min(8,run.get("wounds",0)+e["delta"])
        elif t=="trust":run["trust"]=max(-3,min(3,run.get("trust",0)+e["delta"]))
        elif t=="flag":run["flags"]=sorted(set(run.get("flags",()))|{e["name"]})
        elif t=="poison":run["poison"]=bool(e["value"])
        elif t=="capture":
            n=capture_items(char,run,items)
            if n:observed.append({"label":"Вещи","text":f"Изъято: {n} (недоступны)"})
        elif t=="return":
            n=return_items(char,run,items)
            if n:observed.append({"label":"Вещи","text":f"Возвращено: {n}"})
        elif t=="leave":
            n=leave_items(run)
            if n:observed.append({"label":"Вещи","text":f"Осталось в остроге: {n}"})
        elif t=="wear":
            slot={"weapon":"MAIN_HAND","armor":"BODY"}.get(e["slot"],e["slot"])
            target=next((i for i in worn_items(char,run,items) if i.equipped_slot==slot),None)
            if target:
                old=target.durability;target.durability=max(0,old-e["amount"])
                if target.durability!=old:observed.append({"label":"Прочность оружия" if slot=="MAIN_HAND" else "Прочность снаряжения","text":f"{target.durability-old:+d}"})
        elif t=="consume":
            target=next((i for i in available_items(char,run,items) if i.template_code==e["code"]),None)
            if target is None:raise RuleError("item unavailable")
            target.quantity-=1
    if collapse:
        ending=ENDING_COLLAPSE;n=capture_items(char,run,items)
        if n:observed.append({"label":"Вещи","text":f"Изъято: {n} (недоступны)"})
        observed.append({"label":"Последствие","text":"Потеря сознания; тяжёлая рана"})
        run["wounds"]=max(run.get("wounds",0),2)
    else:ending=outcome.get("ending_id")
    if ending:
        run["stage"]=None;run["ending"]=ending
        if ending in CAPTIVE_ENDINGS:run["captivity"]="held"
        else:
            run["captivity"]="released";n=leave_items(run)
            if n:observed.append({"label":"Вещи","text":f"Осталось в остроге: {n}"})
    else:run["stage"]=outcome["next_scene"]
    return observed,ending

def receipt_state(run):
    return dict(bag={},wounds=run.get("wounds",0),sick=run.get("poison",False),
                curse=run.get("curse",False),bleed=False,fever=False)
