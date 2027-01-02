"""Isolated P2 proof for the actual initial Mire story fight.

NOT a release admission. Only a numeric-loopback mire063 test database and an
explicit flag can start it. The canonical story shell remains the settlement
authority. No ambient route or old battle can enter this reducer.

Deliberately narrow: a plain admitted cudgel or bare hands, no other equipment,
selected consumables, curses, incantations or co-op. The 5x3 adaptation of evade
and opening is explicit and still requires balance/UX/real route acceptance.
"""
from copy import deepcopy
from hashlib import sha256
import json
import secrets

from fastapi import HTTPException
from app.core.config import settings
from app.models.game import ItemCategory
from app.domains.world import curse202, fate200, mire063
from . import cards389 as e, cards439 as six, cards483, cards454_rules as rules, gear631, gear663, sandbox_061 as classic, wear222, gear_062, supplies_062
from .cards390_sources import source
from . import mire_card714_p4 as p4rules, mire_p4_accessory as accessory

KEY = "cardMire714"
RECEIPT = "cardMire714Receipt"
ENEMY = "bog_wraith"
from .enemies_063 import PROFILES
CANON = PROFILES[ENEMY]
ENEMY_RULES = [
    "Заводь", CANON["strike"], CANON["heavy"], [list(CANON["pattern"])],
    {**classic.TELEGRAPH, **CANON["labels"]},
]
CONTRACT = {
    "rules": "714-mire-bog-wraith-local-p2-v1",
    "enemy": ENEMY, "hp": CANON["hp"], "enemyRules": ENEMY_RULES,
    "enrageAtFraction": 0.4, "enrageFlat": 4,
    "recoveryBonus": 9, "opening": "one actual damaging card next turn after complete evade of heavy",
    "evade": "duck card now true evade, only against imminent strike/heavy, once per turn; normal classic dodge stamina cost",
    "cards": "current 483 / 702 retained; no generic counter award, no supplies or spell in P2",
    "wear": "native wear222 actual units, heavy card=heavy, other damaging armed weapon card=attack",
    "cost": "native card external cost except explicit dodge cost; provisional; no global changes",
    "scope": "isolated mire063 only, no migration",
}
VERSION = CONTRACT["rules"] + ":" + sha256(json.dumps(CONTRACT, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]
CONTRACT2 = {**CONTRACT, "rules": "714-mire-bog-wraith-local-p2-v2",
    "deck": "existing 440 body duck/parry in predetermined slots, before RNG",
    "staminaRecovery": "native surviving turn +5; actual body parry guard +18, endurance bonus on incoming as classic",
    "guardCost": "native classical guard (0 stamina), existing card effort and one play",
}
VERSION2=CONTRACT2["rules"]+":"+sha256(json.dumps(CONTRACT2,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:16]
CONTRACT3={**CONTRACT2, "rules":"714-mire-bog-wraith-local-p3-v1",
    "gear":"canonical gear631/663 exact UUID sources; native 062 protection points once after card block; native armor wear per piece; native 222 weapon units",
    "supplies":"at most four selected distinct single field_wrap UUIDs, native capped 16 HP and covered next turn; no other supplies",
    "deck":"24 fixed physical indices. When gear replaces body defense, keep duck/parry in two existing defense slots before RNG; supplies replace existing skill indices before RNG.",
    "guard":"body or armor parry are one actual guard decision; same 0 stamina cost and once-per-turn native recovery; shield block tactical only",
    "nativeTime":"pinned attributes at admission; one native condition step for each committed enemy response or terminal turn (no spells admitted)",
    "scope":"isolated only, no migration; active curses, magic, bare hands, noncanonical/trait gear and gear broken at entry remain classic"}
VERSION3=CONTRACT3["rules"]+":"+sha256(json.dumps(CONTRACT3,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:16]
CONTRACT4={**CONTRACT3,"rules":"714-mire-bog-wraith-local-p4-v1",
    "magic":"exact UUID ash_edge on one fixed heavy index; knot_guard explicit paid parry on incoming; native quote/debit and cooldown; one card/one response; native force +3 actual strike, native guard residual -4 before cold",
    "curse":"native rust wear once, cold damage once, sleepless recovery once, ash-thirst per paid actual stamina action; unsupported curses and relics classic",
    "traits":"only proven native named cudgel long_service via native wear; true_swing/voids and other properties remain classic; no new journey or relic activation",
    "nativeIntent":"mire-native-intent-v1",
    "intentAdaptation":"one committed response, per-round heavy/strike tags and one next-turn stance; native heavy +6, exposed +4, covered -4, quick strike -2",
    "nativeTime":"current native conditions; clock increments after enemy response or terminal turn, never on individual cast; earlier pins unchanged",
    "scope":"isolated P4 gate; unsupported cases remain classic"}
VERSION4=CONTRACT4["rules"]+":"+sha256(json.dumps(CONTRACT4,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:16]
CONTRACT4A={**CONTRACT4,"rules":"714-mire-bog-wraith-local-p4-accessory-v1",
    "accessories":"exact COMMON canonical smith_hammer BELT, hearth_torch OFF_HAND TOOL, rawhide_satchel BACK, bark_sign NECK; pinned separately; full native weight/traits retained; zero protection; no card or extra wear; no magic, active property or curse in cohort",
    "scope":"isolated accessory gate, supported P4 neutral only; no migration or live"}
VERSION4A=CONTRACT4A["rules"]+":"+sha256(json.dumps(CONTRACT4A,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:16]
CONTRACT4AL={**CONTRACT4A,"rules":"714-mire-bog-wraith-live-p4-accessory-v1",
    "scope":"separate live gate OFF by default, exact two current canonical neutral equipped shapes only, server provenance and pinned drain, no migration"}
VERSION4AL=CONTRACT4AL["rules"]+":"+sha256(json.dumps(CONTRACT4AL,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:16]

ALPHABET = "abcdefghijklmnopqrstuvwx"

def v4a(p):return p.get("version") in (VERSION4A,VERSION4AL)
def v4(p):return p.get("version") in (VERSION4,VERSION4A,VERSION4AL)
def v3(p):return p.get("version") in (VERSION3,VERSION4,VERSION4A,VERSION4AL)
def v2(p):return p.get("version") in (VERSION2,VERSION3,VERSION4,VERSION4A,VERSION4AL)

def fail(message="Закреплённая схватка недоступна"):
    raise HTTPException(409, message)

def allowed(db):
    return mire063.binding_scope(db.get_bind().url) == "isolated"

def make_state(char, rows, seed, legacy, *, successor=False, p3=False, selected=None, p4=False):
    quality=p4rules.profile(char,rows) if p4 else gear663.profile(char,rows)
    if quality is None or quality["contract"]!=gear663.VERSION:return None
    def layout(codes,a,sources):
        # The 440 catalogue otherwise replaces *all* body slots when any
        # armor is equipped. That removes the only complete Mire evade from
        # the spear family. Preserve 2 existing defense slots before dealing;
        # never guarantee a card in the hand or alter the cardinality of deck.
        if not any(role=="body" for role in a["roles"]):
            from collections import Counter
            counts=Counter(a["roles"])
            for card in ("duck","parry"):
                idx=next(i for i,r in reversed(list(enumerate(a["roles"]))) if r in ("armor","boots","shield") and counts[r]>1)
                counts[a["roles"][idx]]-=1;a["roles"][idx]="body";a["refs"][idx]=None;codes[idx]=card
        for idx,item in zip([i for i,r in reversed(list(enumerate(a["roles"]))) if r=="skill"],
                            sorted((selected or ()),key=lambda r:str(r.id))):
            codes[idx]="band";a["roles"][idx]="supply";a["refs"][idx]=str(item.id)
            amount=supplies_062.CATALOG["field_wrap"][2]
            a["heals"][str(idx)]=amount
            quality["supplyQuotes"][str(idx)]={"uuid":str(item.id),"amount":amount,"fingerprint":wrap_fingerprint(item)}
            sources["supplies"].append(source(item))
        sources["wrap"]=next(iter(sources["supplies"]),None)
    b=cards483.start(char,rows,seed,enemy="heavy",enemy_hp=CANON["hp"],
                     enemy_rules=ENEMY_RULES,magic=False,road=True,hand_rules=six.HAND702,
                     _body_parry714=successor, _mire_layout714=layout if p3 else None)
    b["six439"][gear663.KEY]=quality
    if p4:
        # 391 has its own ash effort penalty. P4 uses the real native stamina
        # surcharge, not both; retain the ordinary fatigue effort rule.
        if "ash_thirst" in legacy.get("curse202",()):
            b["powerEach"]=min(4,b["powerEach"]+1);b["power"]=min(b["powerEach"],b["power"]+1)
        b["mods"]["rust"]=0
    b.update(hp=legacy["hp"],maxHp=legacy["loadout"]["hp"])
    return b

def wrap_fingerprint(item):
    return gear631.digest({"uuid":str(item.id),"template":item.template_code,"genetics":item.genetics,
                           "quantity":item.quantity,"quality":item.quality_score,"rarity":item.rarity.value})

def supported_wrap(item):
    return (item is not None and supplies_062.candidate(item) and item.template_code=="field_wrap"
            and item.quantity==1 and not item.equipped_slot and not fate200.protected(item))

def try_start(db, char, s, items):
    from . import mire_release714 as release714, mire_release714_accessory as live_accessory
    live=release714.fresh_live(db.get_bind().url,char,s,items)
    liveA=live_accessory.fresh_live(db.get_bind().url,char,s,items)
    if not ((live or liveA or (settings.enable_card714_mire_local and allowed(db))) and settings.enable_card702_retained
            and settings.enable_card663_release and s.get("status") == "combat"
            and s.get("episode") == "backwater" and s.get("activeEnemy") == ENEMY
            and ENEMY not in s.get("defeated", []) and KEY not in s):
        return False
    legacy = s["battle"]
    p4=live or liveA or bool(settings.enable_card714_mire_v4_local)
    p3=p4 or bool(settings.enable_card714_mire_v3_local)
    if legacy.get("enemyProfile") != ENEMY or legacy.get("rules") != 62 or (not p3 and legacy.get("selectedSupplies")):
        return False
    run = curse202.state(char)
    if ((char.narrative or {}).get("_coopBattle157") or
            (p4 and p4rules.admitted_codes(char,items) is None) or
            (not p4 and (curse202.active_codes(char) or run.get("cooldowns") or fate200.ready_magic(char,run,items)))):
        return False
    worn = [r for r in items if r.quantity > 0 and r.equipped_slot]
    accessories={}
    if p4 and (liveA or (allowed(db) and settings.enable_card714_mire_v4_accessory_local)) and any(w.template_code in accessory.TEMPLATES for w in worn):
        if len({w.equipped_slot for w in worn})!=len(worn) or curse202.active_codes(char) or run.get("cooldowns"):return False
        carried=[w for w in worn if w.template_code in accessory.TEMPLATES]
        for row in carried:
            q=accessory.quote(row)
            if not q:return False
            accessories[row.equipped_slot]=q
        worn=[w for w in worn if w.template_code not in accessory.TEMPLATES]
        if any(not gear631.quote(w) for w in worn) or not accessory.native_shape(legacy,accessories):return False
    if p3:
        chosen = []
        lookup={str(i.id):i for i in items}
        for key,qty in legacy.get("selectedSupplies",{}).items():
            item=lookup.get(key)
            if qty!=1 or not supported_wrap(item):return False
            chosen.append(item)
        if len(chosen)>4 or not gear_062.is_versioned(legacy["loadout"]):return False
        if len(worn)>4 or len({w.equipped_slot for w in worn})!=len(worn):return False
        if any(not w.durability or not (p4rules.quote_item(w) if p4 else gear631.quote(w)) for w in worn):return False
        if p4 and any(p4rules.cudgel266.trait_id(w) and not p4rules.cudgel266.enabled() for w in worn):return False
        if not any(w.category==ItemCategory.WEAPON for w in worn) or wear222.KEY not in legacy:return False
        # Distinct, explicitly pinned real rows selected by the native shell.
        from .fate202_mire_magic import effective
        legacy=effective(char,legacy,items,s.get("gearRows"))
        b=make_state(char,worn,secrets.randbits(32),legacy,successor=True,p3=True,selected=chosen,p4=p4)
        if not b:return False
        rows=b["six439"][gear663.KEY]["rows"]
        actual_gear={role:{"uuid":q["uuid"],"units":next(w.durability for w in worn if str(w.id)==q["uuid"])} for role,q in rows.items()}
        pin={"version":VERSION4AL if liveA else VERSION4A if accessories else VERSION4 if p4 else VERSION3,"attempt":s["attempt"],"enemy":ENEMY,"battle":b,
             "hp":legacy["hp"],"stamina":legacy["stamina"],"opening":False,"dodged":False,
             "guarded":False,"covered":False,"pendingCover":False,"turnStartEnemy":b["enemy"],
             "revision":s["revision"]+1,"weaponUUID":(rows.get("weapon") or {}).get("uuid"),"gear":actual_gear,"spentWraps":[]}
        if p4:
            weapon=next((w for w in worn if str(w.id)==pin["weaponUUID"]),None)
            magic=p4rules.plan(b,weapon)
            if fate200.incantation(weapon) and (not magic or not p4rules.fate201_magic.enabled_for(legacy)):return False
            # A cooldown belongs to its real weapon; don't silently ignore a
            # cooldown for another item or an unsupported known incantation.
            if set(run.get("cooldowns",{}))-{pin["weaponUUID"]}:return False
            from . import mire_p4_intent
            pin.update(magic714=magic,knotGuard714=False,intent714=mire_p4_intent.init())
            if accessories:pin["accessories714"]=accessories
        if len(actual_gear)!=len(worn) or not valid(pin):return False
        if live and not release714.tag_live(pin):return False
        if liveA and not live_accessory.tag_live(pin):return False
        char.stamina=pin["stamina"];s["battle"]=legacy;s[KEY]=pin
        return True
    if len(worn) > 1:
        return False
    if worn:
        w = worn[0]
        if (w.template_code != "knotted_cudgel" or w.category != ItemCategory.WEAPON
                or not w.durability or not wear222.KEY in legacy or not (q := gear631.quote(w))
                or not q["plain"] or fate200.protected(w)):
            return False
    successor=bool(settings.enable_card714_mire_v2_local)
    b = make_state(char, worn, secrets.randbits(32), legacy, successor=successor)
    if not b:
        return False
    pin = {
        "version": VERSION2 if successor else VERSION, "attempt": s["attempt"], "enemy": ENEMY,
        "battle": b, "hp": legacy["hp"], "stamina": legacy["stamina"], "opening": False,
        "dodged": False, "turnStartEnemy": b["enemy"], "revision": s["revision"] + 1,
        "weaponUUID": str(worn[0].id) if worn else None,
    }
    if successor:pin["guarded"]=False
    # Legacy initiation only pins a capacity; start card fight at actual
    # canonical starting stamina limited by the same preparation cap.
    if not valid(pin):
        return False
    char.stamina = pin["stamina"]
    s[KEY] = pin
    return True

def valid(p):
    try:
        b = p["battle"]; a = b["six439"]
        e.validate(b)
        return bool(
            p["version"] in (VERSION,VERSION2,VERSION3,VERSION4,VERSION4A,VERSION4AL) and bool(a.get("bodyParry714"))==v2(p)
            and (type(p.get("guarded")) is bool if v2(p) else "guarded" not in p)
            and p["enemy"] == ENEMY and b["version"] == cards483.VERSION
            and six.retained(b) and b["enemyKind"] == "heavy" and b["enemyMax"] == CANON["hp"]
            and b["enemyRules"] == ENEMY_RULES and b["phase"] == 1
            and b["intent"] == CANON["pattern"][(b["turn"] - 1) % len(CANON["pattern"])]
            and b["turn"] <= classic.TURN_LIMIT and not b.get("targets") and not b.get("magic")
            and p["hp"] == b["hp"] and type(p["stamina"]) is int and p["stamina"] >= 0
            and type(p["attempt"]) is int and p["attempt"] > 0 and type(p["revision"]) is int
            and type(p["opening"]) is bool and type(p["dodged"]) is bool
            and 0 <= b["enemy"] <= p["turnStartEnemy"] <= CANON["hp"]
            and gear663.valid(b) and a[gear663.KEY]["contract"] == gear663.VERSION
            and set(a["roles"]) <= ({"body", "weapon", "skill","armor","shield","boots","supply"} if v3(p) else {"body", "weapon", "skill"}) and len(b["cards"]) == 24
            and not any(k in a for k in ("memory457","memory489","memory515","prototype500","finite530"))
            and p["weaponUUID"] == (b["sources"]["weapon"] or {}).get("uuid")
            and (valid_p3(p) if v3(p) else not any(b["sources"].get(role) for role in ("armor","shield","boots","magic","wrap")))
        )
    except (AttributeError, AssertionError, KeyError, TypeError, ValueError):
        return False

def valid_p3(p):
    b=p["battle"];a=b["six439"];rows=a[gear663.KEY]["rows"]
    return (type(p.get("covered")) is bool and type(p.get("pendingCover")) is bool
            and set(p["gear"])==set(rows)
            and all(set(q)=={"uuid","units"} and q["uuid"]==rows[r]["uuid"]
                and type(q["units"]) is int and 0<=q["units"]<=rows[r]["maxDurability"]
                and q["units"]==gear663.condition(b,r) for r,q in p["gear"].items())
            and all(q["amount"]==supplies_062.CATALOG["field_wrap"][2] for q in a[gear663.KEY]["supplyQuotes"].values())
            and sorted(p["spentWraps"])==sorted(a["refs"][i] for i in b["used"] if a["roles"][i]=="supply")
            and not b["sources"].get("magic") and (valid_p4(p) if v4(p) else "magic714" not in p))

def valid_p4(p):
    from . import mire_p4_intent
    b=p["battle"];a=b["six439"];q=p["magic714"]
    return (mire_p4_intent.valid(p) and type(p.get("knotGuard714")) is bool and
            (accessory.valid(p) and q is None if v4a(p) else "accessories714" not in p) and
            (not q or (set(q)=={"code","uuid","slots"} and q["code"] in p4rules.MAGIC
             and q["uuid"]==p["weaponUUID"] and isinstance(q["slots"],list) and q["slots"]
             and len(set(q["slots"]))==len(q["slots"])
             and all(type(i) is int and 0<=i<len(b["cards"]) for i in q["slots"])
             and (all(a["roles"][i]=="weapon" for i in q["slots"]) and len(q["slots"])==1 if q["code"]=="ash_edge"
                  else all(a["roles"][i] in ("body","armor") for i in q["slots"])))))

def price(p, legacy, idx):
    b=p["battle"]; cid=e.code(b,idx)
    if cid=="duck":return classic.action_cost(legacy,"dodge")
    if v2(p) and cid=="parry" and b["six439"]["roles"][idx] in (("body","armor") if v3(p) else ("body",)):
        return classic.action_cost(legacy,"guard")
    if v3(p):
        cost=gear_062.stamina_cost(legacy["loadout"],legacy["condition"],e.C[cid][1])
        return -curse202.combat_stamina(legacy.get("curse202",()),-cost) if v4(p) else cost
    return e.C[cid][1]

def legal(p, legacy, idx):
    b = p["battle"]
    return (e.legal(b, idx) and (not v3(p) or e.code(b,idx)!="band" or supplies_062.reason({**legacy,"hp":b["hp"]},"field_wrap") is None)
            and p["stamina"] >= price(p,legacy,idx)
            and (e.code(b, idx) != "duck" or (not p["dodged"] and b["intent"] in ("heavy","strike"))))

def card_play(p, legacy, idx, *, spell=None):
    if not legal(p, legacy, idx):
        raise e.RuleError("Карта недоступна")
    b = p["battle"]; a = b["six439"]
    cid = e.code(b,idx); cost = price(p,legacy,idx)
    if spell:
        if not v4(p) or not p["magic714"] or idx not in p["magic714"]["slots"] or spell["cost"]>p["stamina"]:raise e.RuleError("Наговор недоступен")
        cost=spell["cost"]
    # No generic tempo-earned counter: the Bолотник's explicit recovery is
    # the only opening. Retain the current player's card effects.
    a["counter468"] = False; a["counterTTL468"] = 0
    before_enemy = b["enemy"]; before_wear = b["weaponWear"]
    role = a["roles"][idx]
    previous_hp=b["hp"]
    if spell:
        # Native debit already committed to item/character rows in advance;
        # this reducer accounts for the exact same quoted payment once.
        if b["weaponWear"]<=spell["wear"] or b["hp"]<=spell["hp"]:raise e.RuleError("Источник наговора истощён")
        b["hp"]-=spell["hp"];b["weaponWear"]-=spell["wear"]
        legacy[wear222.KEY]=b["weaponWear"]
        legacy["condition"]["weapon"]=wear222.percent(b["weaponWear"],legacy["loadout"]["weaponMaxDurability"])
    result = six.play(b,idx)
    if v4(p):
        from . import mire_p4_intent
        mire_p4_intent.play(p,legacy,cid,role,result)
    if spell and spell["code"]=="ash_edge" and result["damage"]>0:
        # Exact native force addition, after real heavy strike, capped by enemy.
        force=min(3,b["enemy"]);b["enemy"]-=force;b["damage"]+=force
        if not b["enemy"]:b["result"]="win"
    if spell and spell["code"]=="knot_guard":p["knotGuard714"]=True
    extra={}
    if v3(p) and role=="supply":
        # Cross-check the native heal contract without applying a second heal.
        heal_state={**legacy,"hp":previous_hp}
        supplies_062.apply(heal_state,"field_wrap")
        if b["hp"]!=heal_state["hp"]:raise e.RuleError("Лечение не совпало с нативной повязкой")
        p["pendingCover"]=True
        p["spentWraps"].append(a["refs"][idx])
        extra={"supplyUUID":a["refs"][idx],"supplyQuantity":1,"healed":b["hp"]-previous_hp}
    p["stamina"] -= cost
    if cid == "duck":
        p["dodged"] = True
        b["block"] -= result["block"]  # true evade, NOT an additional guard
    if v2(p) and cid=="parry" and role in (("body","armor") if v3(p) else ("body",)):p["guarded"]=True
    if result["damage"] > 0 and p["opening"]:
        p["opening"] = False
        bonus = min(9, b["enemy"])
        b["enemy"] -= bonus; b["damage"] += bonus
        if not b["enemy"]: b["result"] = "win"
    # Preserve real mire wear units, not a percent debit plus card debit.
    if role == "weapon" and before_wear > 0 and result["damage"] > 0 and wear222.KEY in legacy:
        wear222.charge(legacy, "heavy" if cid in e.HEAVY else "attack")
        b["weaponWear"] = legacy[wear222.KEY]
        if not b["weaponWear"]:
            for n,r in enumerate(a["roles"]):
                if r == "weapon": b["cards"][n] = "jab"
    if v3(p) and "weapon" in p["gear"]:p["gear"]["weapon"]["units"]=b["weaponWear"]
    p["hp"] = b["hp"]
    return {**extra,"card": cid, "damage": before_enemy-b["enemy"], "wear": before_wear-b["weaponWear"], "cost": cost}

def raw_incoming(p):
    b = p["battle"]
    if b["intent"] == "brace":
        return 0
    return ENEMY_RULES[1 if b["intent"]=="strike" else 2] + (
        4 if p["turnStartEnemy"] <= b["enemyMax"] * 0.4 else 0)

def card_end(p,legacy=None):
    b = p["battle"]; a=b["six439"]
    previous = b["intent"]
    raw = raw_incoming(p)
    raw_base=raw
    if v4(p):
        from . import mire_p4_intent
        raw=mire_p4_intent.incoming(p,legacy,raw)
    # A real successful evade removes the entire committed opponent blow.
    # Only this path earns the recovery. Block, no matter how large, never does.
    was_dodged = p["dodged"]
    damage = 0 if was_dodged else rules.incoming(b, raw)
    cover_reduction=min(4,damage) if v3(p) and not v4(p) and p["covered"] else 0
    damage-=cover_reduction
    opening = (p["dodged"] and previous == "heavy" and raw > 0)
    native_changes=[]
    if v3(p):
        if legacy is None:raise e.RuleError("Не закреплена подготовка героя")
        armor=gear_062.effective(legacy["loadout"],legacy["condition"])[1]
        # Native Mire wear is authoritative for all protective pieces, not
        # the ambient shield debit + Mire wear. Use the single physical path.
        a["shieldBlock"]=0
        result=e.end(b,incoming_override=damage,mire_armor_points=armor,
                     mire_guard_reduction=4 if v4(p) and p["knotGuard714"] else 0)
        if v4(p):p["knotGuard714"]=False
        if raw and not was_dodged:
            native_changes=apply_native_armor_wear(p,legacy,previous)
        if v4(p):mire_p4_intent.finish(p)
        else:
            p["covered"]=bool(p["pendingCover"] and not b["result"])
            p["pendingCover"]=False
    else:
        result = e.end(b,incoming_override=damage)
    a["counter468"] = False; a["counterTTL468"] = 0
    p["opening"] = bool(opening and not b["result"])
    recovery=0
    if v2(p):
        if legacy is None:raise e.RuleError("Не закреплена подготовка героя")
        if not b["result"]:
            # Exact native ordinary 063 recovery AFTER a surviving nonterminal
            # response; one completed guard decision gives 18 rather than 5.
            # Guard's native endurance term applies only against an incoming
            # attack; curses/gear/magic that could alter this are nonadmitted.
            restore=18 if p["guarded"] else 5
            if p["guarded"] and previous!="brace":
                restore+=min(2,classic.contextual_attributes(legacy).get("endurance",0)//9)
            if v4(p):restore=curse202.combat_recovery(legacy.get("curse202",()),restore)
            after=min(legacy["loadout"]["stamina"],p["stamina"]+restore)
            recovery=after-p["stamina"];p["stamina"]=after
        p["guarded"]=False
    p["dodged"] = False; p["turnStartEnemy"] = b["enemy"]
    p["hp"] = b["hp"]
    return {**result, "rawIncoming": raw, "evaded": raw if was_dodged else 0,
            "opening": p["opening"], **({"staminaRecovered":recovery} if v2(p) else {}), **({"nativeArmorWear":native_changes} if v3(p) else {}), **({"nativeRaw":raw_base,"intentAdjustedRaw":raw} if v4(p) else {"coveredReduction":cover_reduction} if v3(p) else {})}

def apply_native_armor_wear(p,legacy,intent):
    b=p["battle"];a=b["six439"]
    stats=legacy["loadout"];condition=legacy["condition"]
    amount=12 if intent=="heavy" else 7
    if v4(p):amount=curse202.combat_wear(legacy.get("curse202",()),amount)
    changes=gear_062.armor_wear(stats,condition,gear_062.wear_cost(stats,condition,amount))
    for q in changes:
        role=next((r for r,slot in gear631.ROLES.items() if q["slot"]==slot),None)
        if not role or role not in p["gear"]:continue
        item=p["gear"][role];before=item["units"];cap=a[gear663.KEY]["rows"][role]["maxDurability"]
        item["units"]=min(item["units"],(cap*q["after"]+99)//100)
        q.update(uuid=item["uuid"],unitsBefore=before,unitsAfter=item["units"])
        if role=="armor":gear663.sync_armor(b,item["units"])
        elif role=="shield":a["shieldWear"]=item["units"]
        elif role=="boots":b["sources"]["boots"]["durability"]=item["units"]
        if not item["units"]:
            for i,r in enumerate(a["roles"]):
                if r==role:b["cards"][i]="duck"
    return changes

def public(s,char,items=None):
    p=s[KEY]
    if not valid(p):
        return {"blocked":True,"version":"unknown","enemyName":"Болотник"}
    legacy=s["battle"];unsupported=False
    if v4(p) and items is not None:
        p=deepcopy(p);legacy=p4rules.refresh(p,legacy,char,items,s.get("gearRows"))
        if legacy is None or v4a(p) and curse202.active_codes(char):unsupported=True;legacy=s["battle"]
    b=p["battle"];v=e.projection(b)
    from .cards497_preview import row
    for card in v["hand"]:
        i=int(card["id"]); cid=card["code"]
        spell=p4rules.spell_quote(p,legacy,char,items,i) if v4(p) and items is not None and not unsupported else None
        card["staminaCost"]=spell["cost"] if spell else price(p,legacy,i)
        card["enabled"]=not unsupported and legal(p,legacy,i)
        if spell:
            card.update(name=spell["name"],sourceRole="magic",magicCode=spell["code"],
                        sourceUUID=spell["uuid"],sourceName=(b["sources"]["weapon"] or {}).get("name"),
                        sourceTemplate=(b["sources"]["weapon"] or {}).get("template"),
                        castAction="card_mire_cast_"+ALPHABET[i],
                        description=("Наговор на тяжёлом ударе: +3 к урону." if spell["code"]=="ash_edge" else "Наговор при защите: входящий остаточный урон −4 до конца этого хода."))
        if v3(p):
            role=b["six439"]["roles"][i]
            if p["stamina"]<card["staminaCost"]:
                card["previewReasons"]=["Не хватает запаса сил."]
            if cid=="duck" and (p["dodged"] or b["intent"] not in ("heavy","strike")):
                card["previewReasons"]=["Сейчас нет доступного ухода из-под ближайшего удара."]
            if role in p["gear"] and p["gear"][role]["units"]==0:
                # A broken original source stays pinned, but its fallback
                # action is bodily, never a strike/guard by a broken object.
                card["sourceRole"]="body"
                card.pop("sourceName",None);card.pop("sourceTemplate",None)
        previews=[x for x in card["preview"] if x["label"] not in ("Силы (расход)", "Износ оружия")]
        if cid=="duck":
            previews=[x for x in previews if x["label"] not in ("Защита","Дополнительная защита","Смена позиции")]
            card["name"]="Уйти от удара"
            card["description"]="Полный уход от ближайшего удара. После тяжёлого замаха открывается одна брешь до конца следующего хода."
            previews.append(row("Уклонение",condition="От ближайшего удара; только один раз до ответа врага."))
            if b["intent"]=="heavy":previews.append(row("Брешь",condition="Если уход состоится, один следующий повреждающий приём в новом ходу получит +9."))
        if v2(p) and cid=="parry" and b["six439"]["roles"][i] in (("body","armor") if v3(p) else ("body",)):
            card["description"]=(card["description"]+" " if spell else "Защитный приём. ")+"Если бой продолжится после ответа врага, восстанавливает силы как штатная защита вместо обычной передышки, один раз за ход."
            previews.append(row("Передышка",condition="После выжившего хода; восстановление как штатная защита (18 сил, с учётом выносливости и предела)."))
        if v3(p) and cid=="band":
            card["description"]="Лыковая повязка: восстановить до 16 здоровья; настоящий выбранный предмет расходуется. Защита от следующего удара после завершения текущего хода."
            previews=[x for x in previews if x["label"] not in ("Лечение","Здоровье")]
            previews.append(row("Лечение",min(16,b["maxHp"]-b["hp"])))
            previews.append(row("Защита",condition="Следующий ход: входящий удар слабее на 4."))
        if card["enabled"]:
            clone=deepcopy(p); old=deepcopy(legacy)
            actual=card_play(clone,old,i,spell=spell)
            if actual["damage"] or any(x["label"]=="Урон" for x in previews):
                previews=[x for x in previews if x["label"]!="Урон"]+[row("Урон",actual["damage"])]
            if actual["wear"]:
                previews.append(row("Износ оружия",actual["wear"],**({"detail":"Итого, включая наговор."} if spell else {})))
        if spell:
            for code,qty in spell["price"].items():
                from app.core.game_data import game_data_manager
                material=game_data_manager.current.get_material(code)
                previews.append(row("Припас (расход)",qty,detail=material.name if material else code))
            if spell["code"]=="knot_guard":previews.append(row("Наговор",4,condition="До 4 остаточного входящего урона до конца хода."))
            previews.append(row("Наговор: износ",spell["wear"],detail="В составе общего износа."))
        if v4(p):
            from . import mire_p4_intent
            previews.extend(row("Условие",condition=condition) for condition in mire_p4_intent.preview_rows(p,cid,b["six439"]["roles"][i]))
        previews.append(row("Силы (расход)",card["staminaCost"]))
        card["preview"]=previews
    v.update(enemyName=CANON["name"], intent=ENEMY_RULES[4][b["intent"]],
             stamina=p["stamina"], maxStamina=legacy["loadout"]["stamina"] if v3(p) else char.max_stamina, native6x3=True,
             canRedraw=False, version=p["version"], nativeAdapterVersion=p["version"],
             conditions=[*v.get("conditions",[]),*(["Открыта брешь после тяжёлого промаха."] if p["opening"] else []),
                         *(["Герой уходит из-под ближайшего удара."] if p["dodged"] else []),
                         *(["После выжившего хода: восстановление сил как при защите." if p["guarded"] else
                            "После выжившего хода: обычная передышка до 5 сил."] if v2(p) else [])])
    if v3(p):
        v["sources"]=deepcopy(v["sources"])
        for role,q in p["gear"].items():
            v["sources"][role]["durability"]=q["units"]
        from . import mire_presentation714 as ui714
        if items is not None:v.update(ui714.active(char,items))
        if v4(p):
            from . import mire_p4_intent
            v["conditions"]+=mire_p4_intent.describe(p)
            if v4a(p):v["accessories714"]=[{k:x for k,x in q.items() if k!="fingerprint"} for _,q in sorted(p["accessories714"].items())]
        else:
            v["conditions"] += (["Повязка защищает от удара этого хода."] if p["covered"] else
                                ["Повязка защитит на следующем ходу."] if p["pendingCover"] else [])
    if unsupported:v["canEnd"]=False;v["conditions"].append("Новые обстоятельства не поддерживаются этой схваткой. Безопасно отступи.")
    return v

def mirror(p, old):
    """Native terminal bridge. Preserve exact attempt, life and bestiary markers."""
    b=p["battle"]
    status={"win":"victory","loss":"defeat","draw":"retreated","retreat":"retreated","":"active"}[b["result"]]
    return {**old, "status":status, "hp":b["hp"], "stamina":p["stamina"],
            "enemyHp":b["enemy"], "round":b["turn"], "intent":b["intent"],
            "revision":old["revision"]+1, "opening":p["opening"],
            "lastEvent": {"win":"Болотник повержен.","loss":"Болотник остановил героя.",
                          "draw":"Бой оставлен по пределу ходов.","retreat":"Отступление."}.get(b["result"],"Ход принят."),
            "turnEvents":[]}

async def advance(db,char,raw,s,body,items,settle):
    from . import mire_release714 as release714
    if not release714.can_resume(db.get_bind().url,s):fail("Закреплённый карточный бой недоступен в этом режиме")
    p=s[KEY]; b=p["battle"]; legacy=s["battle"]
    if (not valid(p) or p["attempt"]!=s["attempt"] or p["revision"] != s["revision"]
            or s["activeEnemy"]!=ENEMY or p["hp"]!=char.hp or p["stamina"]!=char.stamina
            or b["result"] or body.itemId or body.itemIds):
        fail()
    worn=[r for r in items if r.equipped_slot and r.quantity>0]
    if v3(p):
        by_id={str(r.id):r for r in worn}
        if v4a(p):
            carried=p["accessories714"]
            if not accessory.native_shape(legacy,carried):fail("Снаряжение изменилось")
            for slot,q in carried.items():
                row=by_id.pop(q["uuid"],None)
                if row is None or row.owner_char_id!=char.id or accessory.quote(row)!=q:fail("Снаряжение изменилось")
        if set(by_id)!={q["uuid"] for q in p["gear"].values()}:fail("Снаряжение изменилось")
        quotes=b["six439"][gear663.KEY]
        for role,q in p["gear"].items():
            row=by_id[q["uuid"]]
            if (row.owner_char_id!=char.id or row.durability!=q["units"] or (p4rules.quote_item(row) if v4(p) else gear631.quote(row))!=quotes["rows"][role]):fail("Снаряжение изменилось")
        weapon=by_id.get(p["weaponUUID"])
    elif [str(r.id) for r in worn] != ([p["weaponUUID"]] if p["weaponUUID"] else []):
        fail("Снаряжение изменилось")
    if not v3(p):weapon=worn[0] if worn else None
    if weapon and (weapon.durability!=b["weaponWear"] or weapon.owner_char_id!=char.id
                   or (p4rules.quote_item(weapon) if v4(p) else gear631.quote(weapon))!=b["six439"][gear663.KEY]["rows"]["weapon"]):
        fail("Снаряжение изменилось")
    if v4(p):
        refreshed=p4rules.refresh(p,legacy,char,items,s.get("gearRows"))
        if (refreshed is None or v4a(p) and curse202.active_codes(char)) and body.action!="card_mire_retreat":fail("Состояние боя изменилось; безопасно отступи")
        if refreshed is not None:legacy=refreshed
    old=deepcopy(legacy)
    if v3(p):
        from . import mire_presentation714 as ui714
        before=ui714.capture(char,s,items)
    hp_before=p["hp"]; st_before=p["stamina"]; foe_before=b["enemy"]
    info={}
    try:
        if body.action=="card_mire_end":
            info=card_end(p,legacy)
        elif body.action=="card_mire_retreat":
            six.retreat(b)
        elif (body.action.startswith("card_mire_play_") or body.action.startswith("card_mire_cast_")) and body.action[-1] in tuple(ALPHABET) and body.action[:-1] in ("card_mire_play_","card_mire_cast_"):
            idx=ALPHABET.index(body.action[-1])
            spell=p4rules.spell_quote(p,legacy,char,items,idx) if v4(p) else None
            cast=body.action.startswith("card_mire_cast_")
            if cast!=bool(spell):fail("Сверь карту и стоимость наговора")
            if not legal(p,legacy,idx):fail("Карта недоступна")
            magic_receipt=await p4rules.debit(db,char,raw,p,items,spell) if spell else None
            if v3(p) and b["six439"]["roles"][idx]=="supply":
                quote=b["six439"][gear663.KEY]["supplyQuotes"][str(idx)]
                chosen=next((r for r in items if str(r.id)==quote["uuid"]),None)
                if (not supported_wrap(chosen) or chosen.owner_char_id!=char.id
                        or legacy["selectedSupplies"].get(quote["uuid"])!=1 or wrap_fingerprint(chosen)!=quote["fingerprint"]):
                    fail("Закреплённый припас недоступен")
            else:chosen=None
            info=card_play(p,legacy,idx,spell=spell)
            if magic_receipt:
                info["magicReceipt714"]=magic_receipt;ui714.cast_observed(raw)
            if chosen is not None:
                legacy["selectedSupplies"][str(chosen.id)]=0
                chosen.quantity=0
                await db.delete(chosen)
        else:
            fail("Сначала заверши закреплённый карточный бой")
    except (e.RuleError,ValueError) as err:
        fail(str(err))
    if v3(p):
        for q in p["gear"].values():by_id[q["uuid"]].durability=q["units"]
    if weapon:
        weapon.durability=b["weaponWear"]
        if wear222.CREDIT in legacy:
            weapon.genetics={**(weapon.genetics or {}),wear222.CREDIT:legacy[wear222.CREDIT]}
    char.hp=max(1,p["hp"])
    char.stamina=p["stamina"]
    p["revision"]=s["revision"]+1
    s["battle"]=mirror(p,legacy)
    s[RECEIPT]={"version":p["version"],"attempt":p["attempt"],"revision":p["revision"],
                "action":body.action,"hpBefore":hp_before,"hpAfter":p["hp"],"staminaBefore":st_before,
                "staminaAfter":p["stamina"],"enemyBefore":foe_before,"enemyAfter":b["enemy"],
                "weaponUUID":p["weaponUUID"],"result":b["result"],**info}
    if not valid(p):fail("Не удалось сверить закреплённую схватку")
    if v3(p) and (body.action=="card_mire_end" or b["result"]):
        # The native Mire clock advances on a complete combat response, not
        # on an individual card selection or preview. Terminal win/retreat
        # also completes its last committed turn, just as classic.advance.
        from app.domains.world import fate201
        from . import fate201_magic
        if fate201_magic.enabled_for(legacy) or fate201.CONDITIONS in raw:
            conditions=fate201.condition_state(char)
            conditions["step"]+=1
            fate200.expire_curses(conditions)
            fate201.save_condition_state(char,conditions)
            raw[fate201.CONDITIONS]=deepcopy(char.narrative[fate201.CONDITIONS])
    if b["result"]:
        # Native transactional continuation, exactly once. No ambient result,
        # no separate grant/XP, and no card state remains active on home.
        s.pop(KEY)
        earned=await settle(db,char,raw,s,old,s["battle"],items)
        if v3(p):ui714.finish(char,raw,s,items,before,spent_wraps=len(p["spentWraps"]),experience=earned)
