"""Private 6×3 tempo successor; decisions and physical draws stay server-side.

No change to the author boss's HP, attack points or sequence RNG. Version-pinned
and deterministic; neither adaptation nor bonuses inspect cards not yet played.
"""
import json
import hashlib
from . import cards483_rules as contact, cards500_rules as prototype, cards514_rules as reach, cards530_rules as finite

# This data is part of the persisted version contract. Do not edit in place.
CONTRACT = {
    "rules": "468-tempo-v1",
    "ordinary_open_guard_ratio": [1, 2],
    "fast_wide_ratio": [1, 2],
    "fast_followup_ratio": [1, 2],
    "fast_first_unset_ratio": [2,3],
    "counter_bonus": 4,
    "gatekeeper_counter_bonus": 14,
    "ordinary_exposed_response": [8,16],
    "fast_exposed_pounce": 9,
    "fast_exposed_followup": [5,10],
    "gatekeeper_pure_guard_bonus": 9,
    "gatekeeper_move_bonus": 12,
    "counter_ttl": 2,
    "counter_block_ratio": [1, 2],
    "reserve_turns": 2,
    "reserve_uses": 2,
    "family": {"blunt": "heavy_weak", "short": "mobile_cut",
               "long": "fast_reach", "staff": "brace_guard"},
}
def fingerprint(contract):
    return contract["rules"] + ":" + hashlib.sha256(json.dumps(contract,sort_keys=True).encode()).hexdigest()[:16]
V468=fingerprint(CONTRACT)
FINAL_CONTRACT={**CONTRACT,"rules":"470-tempo-v2","armed_counter":12,"bare_counter":3,
                "bare_other_counter":2,"plain_move_bonus":5,"plain_guard_bonus":5}
VERSION=fingerprint(FINAL_CONTRACT)
VERSIONS=(V468,VERSION,contact.VERSION,prototype.VERSION,reach.VERSION,finite.VERSION)
WIDE = {"chop", "finish", "club", "c454_002", "c454_022"}
MOBILITY = {"duck", "sidestep", "c454_081"}
BLUNT = {"c454_003"}
SHORT = {"c454_021", "c454_026"}
LONG = {"c454_031", "c454_038", "stab"}
GUARD = {"ward", "c454_053", "parry"}

def active(s):
    return s.get("version") in VERSIONS and bool(s.get("six439"))

def uses_prototype(s):return prototype.active(s) or reach.active(s) or finite.uses_prototype(s)

def uses_contact(s):return contact.active(s) or uses_prototype(s) or finite.active(s)

def corrected(s):return s.get("version")==VERSION or uses_contact(s)

def init(s):
    a=s["six439"]
    a.update(reserve468=CONTRACT["reserve_uses"], boost468=0, counterTTL468=0,
             attacks468=0, mobile468=False, counter468=False, guarded468=False)
    if uses_contact(s):contact.init(s)
    if uses_prototype(s):prototype.init(s)
    if reach.applies(s):reach.init(s)
    if finite.active(s):finite.init(s)

def reset(s):
    """Called after selecting a visible intent, before drawing the real hand."""
    a=s["six439"]
    a["attacks468"]=0
    a["mobile468"]=False
    a["guarded468"]=False
    if corrected(s):a.update(strongMove470=False,strongGuard470=False)
    if a.pop("earnedCounter468",False):a["counterTTL468"]=CONTRACT["counter_ttl"]
    else:a["counterTTL468"]=max(0,a["counterTTL468"]-1)
    a["counter468"]=a["counterTTL468"]>0
    if a["boost468"]>0:
        s["power"]=min(4,s["power"]+1)
        a["boost468"]-=1
    if uses_contact(s):contact.reset(s)
    if uses_prototype(s):prototype.reset(s)

def attack(s,cid,dmg,row,pierce,heavy):
    if not dmg:
        return 0
    a=s["six439"]; kind=s["enemyKind"]; family=a.get("family454")
    marked=bool(row["mark"] if row else s["mark"])
    protected=contact.sufficient(s) if uses_contact(s) and kind=="ordinary" else bool(s["block"])
    # Watchful ordinary opponent responds only to a committed repeat. Guarding,
    # preparation and marks visibly create space; no hidden backhand modifiers.
    if uses_contact(s):dmg=contact.attack(s,cid,dmg,row,marked,protected)
    elif kind=="ordinary" and s["intent"]=="strike" and not protected and not marked:
        n,d=CONTRACT["ordinary_open_guard_ratio"];dmg=dmg*n//d
    # Fast creature avoids wide blows while moving, and crosses the blade after
    # an unprotected repeat. Reach attacks and movement have distinct value.
    if not uses_contact(s) and kind=="fast" and s["intent"]!="brace":
        if cid in WIDE and not a["mobile468"] and not marked:
            n,d=CONTRACT["fast_wide_ratio"];dmg=dmg*n//d
        elif a["attacks468"] and not marked and not a["mobile468"] and cid not in LONG:
            n,d=CONTRACT["fast_followup_ratio"];dmg=dmg*n//d
        elif not marked and not a["mobile468"] and cid not in LONG:
            n,d=CONTRACT["fast_first_unset_ratio"];dmg=dmg*n//d
        if cid in LONG and family=="long":dmg+=2
    if cid in SHORT and family=="short" and a["mobile468"] and a["attacks468"]==0:
        dmg+=3
    if cid=="oak" and family=="staff" and protected and a["attacks468"]==0:
        dmg+=3
    # Openings are earned on the preceding committed turn, not drawn for free.
    # First actual damaging strike consumes the opportunity; useful on a brace
    # because the prior defense has physically pulled the opponent off balance.
    counter=bool(a["counter468"])
    if counter and dmg:
        a["counter468"]=False
        a["counterTTL468"]=0
        bonus=CONTRACT["gatekeeper_counter_bonus"] if kind=="gatekeeper" else CONTRACT["counter_bonus"]
        if corrected(s):
            # Bare hands (also the fallback after a broken weapon) cannot
            # inherit the large leverage of an equipped weapon. The card's
            # actual code matters, not merely the family originally pinned.
            bare=cid=="jab" or family=="none"
            if kind=="gatekeeper":bonus=FINAL_CONTRACT["bare_counter"] if bare else FINAL_CONTRACT["armed_counter"]
            elif bare:bonus=FINAL_CONTRACT["bare_other_counter"]
        dmg+=bonus
    a["attacks468"]+=1
    if s["intent"]=="brace":
        if s["phase"]==3:dmg+=3 if dmg else 0
        elif cid not in pierce and not counter:dmg//=2
        if s["phase"]==2 and cid in heavy and not counter:s["recoil"]=23
    return prototype.attack(s,cid,dmg,marked,counter) if uses_prototype(s) else dmg

def after_play(s,cid,row):
    a=s["six439"]
    if cid in MOBILITY:a["mobile468"]=True
    if cid in GUARD:a["guarded468"]=True
    if corrected(s):
        if cid in ("c454_081","sidestep"):a["strongMove470"]=True
        if cid in ("ward","c454_053"):a["strongGuard470"]=True
    if cid in BLUNT and a.get("family454")=="blunt" and s["intent"]=="heavy":
        # actual conditional interruption, not additional damage
        key=row["id"] if row else "single"
        a["weak454"][key]=min(4,a["weak454"].get(key,0)+2)
    if (cid=="c454_101" and (s["intent"]=="brace" or s["block"]>=8) and 0<s["powerEach"]<4
            and a["reserve468"] and not a["boost468"]):
        a["reserve468"]-=1
        a["boost468"]=CONTRACT["reserve_turns"]
    if uses_prototype(s):prototype.after_play(s,cid)

def adjust_incoming(s,base):
    """Visible conditional responses, only to the player's committed actions."""
    a=s["six439"];kind=s["enemyKind"]
    if uses_contact(s):
        amount=contact.adjust_incoming(s,base)
        return prototype.incoming(s,amount) if uses_prototype(s) else amount
    if s["intent"]=="brace":return base
    if kind=="ordinary" and s["intent"]=="strike" and not s["block"]:
        per,cap=CONTRACT["ordinary_exposed_response"]
        return base+min(cap,per*a["attacks468"])
    if kind=="fast" and not a["mobile468"]:
        if s["intent"]=="heavy":return base+CONTRACT["fast_exposed_pounce"]
        per,cap=CONTRACT["fast_exposed_followup"]
        return base+min(cap,per*a["attacks468"])
    return base

def effective_block(s,block):
    a=s["six439"]
    # Bracing or moving while the giant commits to a heavy swing has a real
    # situational payoff; no benefit without an actual defense card.
    if s["enemyKind"]=="gatekeeper" and s["intent"]=="heavy" and block:
        extra=max(CONTRACT["gatekeeper_pure_guard_bonus"] if a["guarded468"] else 0,
                  CONTRACT["gatekeeper_move_bonus"] if a["mobile468"] else 0)
        if corrected(s):
            extra=max((CONTRACT["gatekeeper_pure_guard_bonus"] if a["strongGuard470"] else FINAL_CONTRACT["plain_guard_bonus"]) if a["guarded468"] else 0,
                      (CONTRACT["gatekeeper_move_bonus"] if a["strongMove470"] else FINAL_CONTRACT["plain_move_bonus"]) if a["mobile468"] else 0)
        return block+extra
    return block

def finish_turn(s,incoming,effective_block):
    a=s["six439"]
    # One opening on a successfully contested heavy swing. Partial protection
    # still permits harm; an unprotected strike grants no bonus.
    n,d=CONTRACT["counter_block_ratio"]
    if s["intent"]=="heavy" and incoming>0 and effective_block>=((incoming*n+d-1)//d):
        a["earnedCounter468"]=True
    if uses_contact(s):contact.finish_turn(s,incoming,effective_block)
    if uses_prototype(s):prototype.finish_turn(s,incoming,effective_block)

def tell(s,original):
    a=s["six439"]; parts=[original]
    if s["enemyKind"]=="ordinary" and s["intent"]=="strike":
        parts.append("Ловит открытый замах и отвечает по неприкрытому боку.")
    elif s["enemyKind"]=="fast" and s["intent"]!="brace":
        parts.append("Не стоит на месте: широкий замах проходит мимо, а повтор с места открывает бок для броска.")
    if s["intent"]=="heavy":
        parts.append("Встреченный защитой замах может оставить просвет для ответа.")
        if s["enemyKind"]=="gatekeeper":parts.append("От этого замаха можно укрыться за поставленной защитой или уйти с его пути.")
    if s["intent"]=="brace" and a["reserve468"] and 0<s["powerEach"]<4:
        parts.append("Есть короткая возможность перевести дух.")
    if a["counter468"]:
        parts.append("После отражённого замаха противник потерял опору: открыт следующий удар.")
    if uses_contact(s):parts.append(contact.tell(s))
    base=" ".join(parts)
    if uses_prototype(s):base=prototype.tell(s," ".join(parts[1:]))
    return reach.tell(s,base) if reach.applies(s) else base

def description(s,cid,base):
    if uses_contact(s):base=contact.description(s,cid,base)
    if uses_prototype(s):base=prototype.description(s,cid,base)
    if reach.applies(s):base=reach.description(s,cid,base)
    if cid=="c454_101":
        return base+" При закрытой стойке врага или под собранным прикрытием можно дважды за бой восстановить по одному усилию на двух следующих ходах (если силы ограничены)."
    if cid in BLUNT:return base+" Дубина может сильнее сбить тяжёлый замах."
    if cid in MOBILITY:return base+" Движение помогает против быстрого врага."
    if cid in SHORT:return base+" Первый удар после движения сильнее."
    if cid in LONG:return base+" Длинное оружие надёжнее достаёт быстрого врага."
    if cid=="oak":return base+" Прикрытый первый удар посохом сильнее."
    return base

def details(s):
    a=s["six439"]
    return {"catalogVersion":"468-tempo-v1","counterOpen":a["counter468"],
            "restWindows":a["reserve468"],"restBoostTurns":a["boost468"],**(contact.details(s) if uses_contact(s) else {}),**(prototype.details(s) if uses_prototype(s) else {}),**(reach.details(s) if reach.applies(s) else {}),**(finite.details(s) if finite.active(s) else {})}
