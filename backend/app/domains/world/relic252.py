"""Four authored 250B relics on canonical Item UUIDs and the native road revision.

The character ledger contains admission counters and immutable issuance claims only.
The relic's uses/phase/branch/revision live exclusively on the bound physical row.
No effect writes to the global 201 curse ledger, and no new DB schema or commit.
"""
import json
import random
import time
import uuid
from app.core.config import settings

DATA = json.loads((settings.game_data_dir / "relics_250b.json").read_text())
KEY = "relic252Admissions"
META = "relic252"
SCENE = "relic252Scene"
PREFIX = "relic252:"
REGIONS = {"250_axe":"REG_045_BLACKWOODS","250_shield":"REG_045_ABANDONED_GRAVEYARD",
           "250_boots":"REG_045_ROTTEN_MIRE","250_ward":"REG_045_BLACKWOODS"}
SHORT_REGIONS={"overgrown_edge":"REG_045_BLACKWOODS","rotting_marsh":"REG_045_ROTTEN_MIRE","burnt_graveyard":"REG_045_ABANDONED_GRAVEYARD"}
REGION_NAMES = {"REG_045_BLACKWOODS":"Чернолесье","REG_045_ABANDONED_GRAVEYARD":"Заброшенный погост",
                "REG_045_ROTTEN_MIRE":"Гнилая Топь"}
STAT = {"250_axe":"intellect","250_shield":"will","250_boots":"charisma","250_ward":"dexterity"}
PHASES = {"quiet", "awake", "scene", "choice", "free", "keep"}
SOURCES = {"250_axe":"У дровяного двора", "250_shield":"У могильных ворот",
           "250_boots":"На болотной гати", "250_ward":"Под выстывшей печью"}
def enabled():
    return bool(settings.enable_relic252)

def item_id(owner, code):
    return uuid.uuid5(uuid.NAMESPACE_URL, f"shron:250B:{owner}:{code}")

def code_of(item):
    g = getattr(item,"genetics",None) or {}
    code=g.get("equipment160")
    return code if isinstance(code,str) and code in DATA else None

def state(item):
    code=code_of(item)
    g=getattr(item,"genetics",None) or {}
    s=g.get(META)
    owner=getattr(item,"owner_char_id",None)
    if not (code and isinstance(s,dict) and owner and
            item.id==item_id(owner,code) and s.get("binding")==str(item.id)
            and s.get("owner")==str(owner) and getattr(item,"quantity",0)==1
            and item.template_code==DATA[code]["base"] and
            s.get("phase") in PHASES and type(s.get("uses")) is int and 0<=s["uses"]<=3
            and type(s.get("seq")) is int and s["uses"]<=s["seq"]<=6):
        return None
    if s["phase"]=="quiet" and s["uses"]>=3 or s["phase"]!="quiet" and s["uses"]!=3:
        return None
    if s["phase"] in {"choice","free","keep"} and s.get("branch") not in DATA[code]["paths"]:
        return None
    return s

def exact_stats(item):
    """None means ordinary item; {} is an inactive/invalid relic, never a base fallback."""
    code=code_of(item)
    if not code:return None
    s=state(item)
    if not s or not enabled():return {}
    return dict(DATA[code]["clean" if s["phase"]=="free" else "power"])

def effect_items(char,items=None):
    if not enabled() or char is None:return []
    if items is None:
        d=vars(char)
        items=d.get("_relic252_items", d.get("items", ()))
    return [i for i in items or () if state(i) is not None and i.owner_char_id==char.id
        and i.hut_id==char.hut_id and i.equipped_slot==DATA[code_of(i)]["slot"] and i.durability>0]

def bind(char, items):
    if char is not None:char._relic252_items=items
    return items

async def load(db,char):
    """Only participants with a previously issued relic need an extra lookup."""
    if not enabled() or not ledger(char.narrative or {}).get("claims"):return
    if "items" in vars(char):
        bind(char,char.items)
        return
    from sqlalchemy import select
    from app.models.game import Item
    candidates=list((await db.scalars(select(Item).where(Item.owner_char_id==char.id,
                        Item.genetics["equipment160"].astext.in_(list(DATA))))).all())
    bind(char,candidates)

def local_codes(char, items=None, *, global_codes=()):
    return frozenset(DATA[code_of(i)]["curse"] for i in effect_items(char,items)
                     if state(i)["phase"] in {"awake","scene","choice","keep"}
                     and not (code_of(i)=="250_axe" and "dead_grip" in global_codes))

def curse_rows(char, items=None, *, global_codes=()):
    from app.domains.world import curse202
    result=[]
    for i in effect_items(char,items):
        code=code_of(i); s=state(i); curse=DATA[code]["curse"]
        if curse not in local_codes(char,[i],global_codes=global_codes):continue
        from app.domains.world.fate200_catalog import CURSES
        result.append(dict(code=curse,name=CURSES[curse]["name"],remainingHours=None,
            description=f"{DATA[code]['name']}: {curse202.TEXT[curse]} Снять вещь или очистить её можно через её собственную историю.",
            recoveryPath="relic252",cureMethods=[]))
    return result

def new_item(char, code, base):
    from app.models.game import Item, ItemCategory, ItemRarity
    d=DATA[code]; ident=item_id(char.id,code)
    genetics={"equipment160":code,"custom_name":d["name"],"stats":dict(d["power"]),
              "equipment160Meta":{"rarity":"RELIC","history":d["origin"],"source":REGION_NAMES[REGIONS[code]],
                                 "unique":True,"protected":False,"repair_cost":{k:2*v for k,v in base.repair_cost.items()}},
              META:{"binding":str(ident),"owner":str(char.id),"uses":0,"phase":"quiet","branch":"","seq":0}}
    return Item(id=ident,owner_char_id=char.id,hut_id=char.hut_id,template_code=d["base"],
                category=ItemCategory(base.category),quantity=1,equipped_slot=None,durability=d["durability"],
                max_durability=d["durability"],quality_score=80,rarity=ItemRarity.MYTHIC,genetics=genetics)

def update(item, **data):
    s=dict(state(item) or {})
    s.update(data);s["seq"]+=1
    g={**item.genetics,META:s}
    d=DATA[code_of(item)]
    g["stats"]=dict(d["clean" if s["phase"]=="free" else "power"])
    item.genetics=g

def card(item):
    s=state(item)
    if not s:return None
    d=DATA[code_of(item)]
    phase=s["phase"]
    labels={"quiet":"Тихая реликвия","awake":"Пробудилась","scene":"История открыта",
            "choice":"Ожидает решения","free":"Очищена","keep":"Проклятие принято"}
    from app.domains.world import curse202
    result={"phase":labels[phase],"uses":s["uses"],"history":d["origin"],"source":REGION_NAMES[REGIONS[code_of(item)]],
            "active":bool(enabled() and item.equipped_slot==d["slot"] and item.durability>0)}
    if phase in {"awake","scene","choice","keep"}:result["price"]=curse202.TEXT[d["curse"]]
    if phase in {"awake","scene","choice"}:result["return"]=f"Вернись: {REGION_NAMES[REGIONS[code_of(item)]]}."
    if phase=="free":result["price"]="Очищена, больше не несёт своей цены."
    return result

def chronicle(char, text):
    char.biography_log=[*(char.biography_log or []),{"ts":str(int(time.time())),"text":text}]

def append_prose(edge, text):
    from app.domains.world.decision_receipt163 import PROSE
    if text:
        edge[PROSE]=" ".join(filter(None,(edge.get(PROSE),text)))
        edge["notice"]=" ".join(filter(None,(edge.get("notice"),text)))

def trigger_snapshot(char,items,code):
    return next((i for i in effect_items(char,items) if code_of(i)==code and state(i)["phase"]=="quiet"),None)

def trigger(char,item,edge=None):
    """Call after a valid action using eligibility from before the action/wear."""
    if not enabled() or item is None:return ""
    s=state(item)
    if not s or s["phase"]!="quiet":return ""
    code=code_of(item)
    n=s["uses"]+1
    update(item, uses=n,phase="awake" if n==3 else "quiet")
    text=DATA[code]["signs"][n-1]
    if n==3:
        from app.domains.world import curse202
        text+=f" Реликвия пробудилась: {DATA[code]['name']}. {curse202.TEXT[DATA[code]['curse']]} Вернись: {REGION_NAMES[REGIONS[code]]}."
    chronicle(char,text)
    if edge is not None:append_prose(edge,text)
    return text

def ledger(raw):
    s=raw.get(KEY)
    return s if isinstance(s,dict) else {}
def mutable(raw):
    return raw.setdefault(KEY,{"counts":{},"misses":{},"seen":[],"decline":{},"claims":{},"pending":{}})

def settle(raw,edge,region):
    # Only a successfully completed, native ordinary long route counts.
    if not enabled() or edge.get("mire"):return
    s=mutable(raw)
    origin=edge.get("relic252Origin") or region
    counts=s["counts"]
    counts[origin]=counts.get(origin,0)+1

def connected(char,raw,edge,region,items):
    """Pin one actual free path (no campaign trace, story or compulsory follow-up displaced).
    A pending story comes before a new roll, and no GET can reroll.
    """
    if not enabled() or char.onboarding_step<5 or edge.get("relic252Used") or edge.get("mire"):
        return False
    s=mutable(raw)
    # A previously awakened/partially resolved owned instance resumes in place.
    for i in items:
        st=state(i); code=code_of(i)
        if st and i.owner_char_id==char.id and i.hut_id==char.hut_id and REGIONS[code]==region and st["phase"] in {"awake","scene","choice"}:
            if st["phase"]=="awake":update(i,phase="scene")
            edge[SCENE]={"code":code,"kind":"story","id":str(i.id)}
            edge["relic252Used"]=True
            return True
    if s["counts"].get(region,0)<2 or edge.get("relic252Rolled"):return False
    candidates=[c for c,r in REGIONS.items() if r==region and c not in s["claims"]
                and s["counts"].get(region,0)>=s["decline"].get(c,0)]
    if not candidates:return False
    edge["relic252Rolled"]=True
    pending=s["pending"].get(region)
    if pending in candidates:
        code=pending
    else:
        missed=s["misses"].get(region,0)
        if missed<8 and random.randrange(20)!=0:
            s["misses"][region]=missed+1
            return False
        code=next((x for x in candidates if x not in s["seen"]),candidates[0])
    s["pending"][region]=code
    if code not in s["seen"]:s["seen"].append(code)
    edge[SCENE]={"code":code,"kind":"offer"}
    edge["relic252Used"]=True
    return True

def witness(char, code):
    from app.domains.world import attributes203, fate199
    return fate199.BASE+attributes203.excess(char,STAT[code])

def current(char,edge,items=None):
    if not enabled():return None
    marker=edge.get(SCENE)
    if not isinstance(marker,dict) or not isinstance(marker.get("code"),str) or marker.get("code") not in DATA:return None
    code=marker["code"]; d=DATA[code]
    if marker.get("kind")=="offer":
        return marker,d,None, [("take","Взять с собой"),("leave","Оставить на месте")], d["origin"]
    rows=items if items is not None else vars(char).get("_relic252_items",vars(char).get("items",[]))
    i=next((i for i in rows if str(i.id)==marker.get("id") and state(i) and i.owner_char_id==char.id and i.hut_id==char.hut_id),None)
    if i is None:return None
    phase=state(i)["phase"]
    if phase=="scene":
        choices=[(x,d["paths"][x][0]) for x in ("a","b","c") if x!="c" or witness(char,code)>=5]
        return marker,d,i,choices,d["scene"]
    if phase=="choice":
        return marker,d,i,list(zip(("free","keep"),d["end"])),d["paths"][state(i)["branch"]][1]
    return None

def present(char,edge):
    opened=current(char,edge)
    if opened is None:return None
    marker,d,item,choices,text=opened
    # The resolver already binds the authoritative inventory for the view.
    # Full bag is a visible physical limitation, not a hidden story condition.
    if marker["kind"]=="offer" and "_relic252_items" in vars(char):
        from app.domains.world.mire063 import CARRY_LIMIT
        if sum(i.quantity>0 and not i.equipped_slot for i in vars(char)["_relic252_items"])>=CARRY_LIMIT:
            choices=[(k,label) for k,label in choices if k!="take"]
            text+=" Сумка полна. Можно оставить находку на месте или вернуться к очагу."
    from app.domains.world import relic_art257
    st=state(item) if item is not None else {}
    art=relic_art257.scene(marker["code"],marker["kind"],st.get("phase"),st.get("branch"))
    return dict(id=marker["code"],title=d["name"],description=text,
                choices=[dict(id=PREFIX+k,label=label,stamina_cost=0,supplies={}) for k,label in choices],
                **({"art165":art} if art else {}))

async def choose(db,char,raw,edge,items,action,region):
    from app.domains.world import survival
    from app.core.game_data import game_data_manager
    from app.domains.world.mire063 import CARRY_LIMIT
    opened=current(char,edge,items)
    survival.check(opened is not None,"Эта история уже закончилась")
    marker,d,item,choices,text=opened; code=marker["code"]
    survival.check(region==REGIONS[code],"Этот след остался в другой области")
    chosen=action.removeprefix(PREFIX)
    survival.check(action.startswith(PREFIX) and chosen in dict(choices),"Этот выбор недоступен")
    s=mutable(raw); final=False
    if marker["kind"]=="offer":
        if chosen=="take":
            survival.check(code not in s["claims"] and not any(i.id==item_id(char.id,code) for i in items),"Реликвия уже получена")
            survival.check(sum(i.quantity>0 and not i.equipped_slot for i in items)<CARRY_LIMIT,
                           "Освободи место в сумке. Находка останется здесь.")
            i=new_item(char,code,game_data_manager.current.recipes_riddles.recipes[d["base"]])
            db.add(i)
            items.append(i)
            s["claims"][code]=str(i.id)
            text=f"{d['name']} теперь в твоём рюкзаке. Находка не надевается сама."
            chronicle(char,f"{d['name']}. {d['origin']} {text}")
        else:
            s["decline"][code]=s["counts"].get(region,0)+3
            text="Ты оставляешь находку на месте. След ещё может встретиться позже."
        s["pending"].pop(region,None);s["misses"][region]=0
        final=True
    elif chosen in ("a","b","c"):
        update(item,phase="choice",branch=chosen)
        text=d["paths"][chosen][1]
        edge["noticeWithinEvent153"]=True
    else:
        branch=state(item)["branch"]
        update(item,phase=chosen)
        text=d["paths"][branch][2 if chosen=="free" else 3]
        text+=" Реликвия очищена: часть силы ушла навсегда." if chosen=="free" else " Реликвия сохраняет силу и цену при ношении."
        chronicle(char,f"{d['name']}. {text}")
        final=True
    append_prose(edge,text)
    if final:
        edge.pop(SCENE,None)
        if "region" in edge:
            edge["solved"]+=1
            if region==edge.get("origin222"):edge["originSolved225"]=edge.get("originSolved225",0)+1
        else:edge["relic252ShortResolved"]=edge.get("relic252ShortResolved",0)+1
    return final

def combat_effect_items(char,items,battle,rows=None):
    """Only the physical relics pinned by this combat can impose a local curse."""
    from app.domains.combat import gear_062
    rows=rows if rows is not None else battle.get("gearRows") or {}
    kit=battle.get("gearKit") or battle.get("loadout") or {}
    condition=battle.get("gearCondition") or battle.get("condition") or {}
    pieces={p["slot"]:p for p in gear_062.armor_pieces(kit,condition)} if kit.get("armor") else {}
    return [i for i in effect_items(char,items) if
            (str(i.id)==(rows.get("weapon") or battle.get("weaponItemId")) and (condition.get("weapon") or 0)>0
             if i.equipped_slot=="MAIN_HAND" else str(i.id)==rows.get(i.equipped_slot) and pieces.get(i.equipped_slot,{}).get("condition",0)>0)]


def combat_snapshot(char,items,battle,rows=None):
    """Match the already-open loadout UUID and positive condition, never a new item."""
    if not enabled():return {}
    from app.domains.world import curse202
    rows=rows or battle.get("gearRows") or {}
    kit=battle.get("gearKit") or battle.get("loadout") or {}
    condition=battle.get("gearCondition") or battle.get("condition") or {}
    out={}
    axe=trigger_snapshot(char,items,"250_axe")
    if axe is not None and not curse202.no_weapon(char) and str(axe.id)==(rows.get("weapon") or battle.get("weaponItemId")) and (condition.get("weapon") or 0)>0:
        out["axe"]=axe
    shield=trigger_snapshot(char,items,"250_shield")
    if shield is not None and str(shield.id)==rows.get("OFF_HAND"):
        from app.domains.combat import gear_062
        if kit.get("armor") and any(x.get("slot")=="OFF_HAND" and x.get("contribution",0)>0 for x in gear_062.armor_pieces(kit,condition)):
            out["shield"]=shield
    return out

def combat_finish(char,snapshot,before,nxt,*,evidence=None,action=None):
    if evidence is None and (events:=nxt.get("turnEvents")) is not None:
        action=(nxt.get("incantationReceipt201") or {}).get("nativeAction",action)
        reply=any(e.get("target")=="player" and (
            e.get("type")=="damage" and e.get("source") in {"enemy","counter","recoil","hunt_counter"}
            or e.get("type")=="block" and e.get("source")=="guard") for e in events)
        prepared=before.get("enemyProfile")=="story_gatekeeper" and (before.get("loadout") or {}).get("preparation166")
        evidence={"axe":action in {"attack","heavy"} and any(e.get("type")=="damage" and e.get("target")=="enemy" and e.get("source")==action for e in events),
                  "shield":reply and (not prepared or action=="guard")}
    notes=[]
    if snapshot.get("axe") and (evidence.get("axe",False) if evidence is not None else action in {"attack","heavy"}) and nxt.get("enemyHp",0)<before.get("enemyHp",0):
        notes.append(trigger(char,snapshot["axe"]))
    if snapshot.get("shield") and (evidence.get("shield",False) if evidence is not None else nxt.get("hp",0)<before.get("hp",0)):
        # Actual enemy retaliation/armor contact, not poison alone.
        events=nxt.get("turnEvents")
        if evidence is not None or not events or any(e.get("type")=="damage" and e.get("source") in {"enemy","counter","recoil","hunt_counter"} for e in events):
            notes.append(trigger(char,snapshot["shield"]))
    if any(notes):
        nxt["lastEvent"]=" ".join(filter(None,[nxt.get("lastEvent"),*notes]))
