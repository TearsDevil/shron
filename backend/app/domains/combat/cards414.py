"""Version-pinned training variants, not the native campaign.
No changes to author v1 or the prior 398-v2 rules. All new flags OFF.
"""
from . import cards389 as e
V414="414-training-v3:"+e.VERSION.split(":")[-1]
V415="415-training-v3:"+e.VERSION.split(":")[-1]
V416="416-training-v3:"+e.VERSION.split(":")[-1]
V416R2="416r2-training-v3:"+e.VERSION.split(":")[-1]
V430="430-training-v4:"+e.VERSION.split(":")[-1]
VERSIONS=(V414,V415,V416,V416R2,V430)

def active(s):return s.get("version") in VERSIONS

def promote(s,version=V414):
    from .cards398 import VERSION
    if s.get("version")!=VERSION or s["turn"]!=1 or s["played"] or version not in VERSIONS:
        raise e.RuleError("Правила уже закреплены")
    s["version"]=version
    s["rhythm"]={"strain":0,"turnSpent":0,"turnPlays":0,"breaths":2,"boost":0,
                 "breathing":False,"blockBuffUsed":False,"attackCount":0,
                 "defenseCount":0,"mobility":False,"lastAttack":0,"lastDefense":0,
                 "lastRepeated":0,"reaction":"","turnCapacity":s["power"]}
    if version==V430:
        from .cards434_ai import open_v4
        open_v4(s)
    return s

def next_power(s, penalty):
    r=s["rhythm"];base=s["powerEach"]
    # Fatigue never takes an exhausted 2-power hero below 2 except a genuine
    # enemy's already-existing next-power penalty.
    boosted=int(r["boost"]>0)
    if r["boost"]:r["boost"]-=1
    power=max(min(2,base),min(3,base+boosted)-int(r["strain"]>=3 and base>=3))
    r.update(turnSpent=0,turnPlays=0,blockBuffUsed=False,attackCount=0,
             defenseCount=0,mobility=False,breathing=False)
    r["turnCapacity"]=max(0,power-penalty)
    return r["turnCapacity"]

def before_card(s,cid,block):
    r=s["rhythm"];r["turnSpent"]+=e.C[cid][1];r["turnPlays"]+=1
    # In 416, a stat contributes at most once to block in a turn; base card
    # block remains. Spear is still useful for distance and piercing.
    if s["version"] in (V416,V416R2,V430) and block:
        if r["blockBuffUsed"]:block=max(0,block-s["mods"].get("block",0))
        else:r["blockBuffUsed"]=True
    return block

def after_card(s,cid,damage,block):
    r=s["rhythm"]
    r["attackCount"]+=int(damage>0)
    r["defenseCount"]+=int(block>0)
    r["mobility"]|=cid in ("sidestep","duck","aim")

def finish_turn(s):
    r=s["rhythm"]
    if r["breathing"]:
        # Existing hostile turn still resolves. Never heal. Finite two charges.
        r["strain"]=max(0,r["strain"]-2)
    elif r["turnSpent"]>=3:
        r["strain"]=min(4,r["strain"]+1)
    elif (s["version"] in (V416R2,V430) and r["turnCapacity"]<=2 and r["turnSpent"]<=2) or r["turnSpent"]<=1:
        r["strain"]=max(0,r["strain"]-1)
    r["lastAttack"]=r["attackCount"];r["lastDefense"]=r["defenseCount"]
    r["lastRepeated"]=r["lastRepeated"]+1 if r["attackCount"]>=2 else 0

def can_breathe(s):
    if not active(s) or s["result"]:return False
    r=s["rhythm"]
    eligible=r["turnPlays"]==0 or (s["version"]==V430 and r["turnSpent"]<=1 and not r["attackCount"] and r["defenseCount"]>0)
    return r["breaths"]>0 and eligible and (s["powerEach"]<3 or r["strain"]>=2)

def breathe(s):
    if not can_breathe(s):raise e.RuleError("Передышка недоступна")
    r=s["rhythm"];r["breaths"]-=1;r["boost"]=max(r["boost"],4 if s["version"]==V430 else 2);r["breathing"]=True
    # Deliberately no free defense, HP, or redraw; resolves the enemy's current
    # intent and forfeits the current hand, exactly like End.
    return {"breathsRemaining":r["breaths"],**e.end(s)}

def details(s):
    if not active(s):return {}
    r=s["rhythm"]
    return {"trainingRules":"native-v4" if s["version"]==V430 else "native-v3","strain":r["strain"],"breaths":r["breaths"],
            "canBreathe":can_breathe(s),"breathDescription":("Передышка под прикрытием: до одной дешёвой защитной карты. Завершает ход под ударом врага; четыре следующих хода дают силы лучше, не лечит." if s["version"]==V430 else "Потрать весь ход, чтобы перевести дух. Враг не ждёт; силы на двух следующих ходах восстановятся лучше. Не лечит раны.")}

def prepare_ration(s,char,items):
    """Explicitly selected real owned ration, only a virtual training quote.
    No direct inventory debit or health benefit in this mode."""
    from app.domains.world import fate200,curse202
    from app.models.game import ItemCategory
    from .cards390_sources import source
    if s.get("version") not in (V416R2,V430) or s["played"] or s["turn"]!=1 or s["powerEach"]>=3 or s["rhythm"].get("prepared"):
        raise e.RuleError("Этот паёк сейчас не нужен или уже учтён")
    i=next((i for i in fate200.available_items(char,curse202.state(char),items)
        if i.template_code=="trail_ration" and i.category==ItemCategory.CONSUMABLE and not fate200.protected(i) and not i.equipped_slot),None)
    if i is None:raise e.RuleError("Нет личного пайка дозорного")
    _apply_preparation(s);s["sources"]["preparation"]=source(i)

def _apply_preparation(s):
    s["rhythm"]["prepared"]=True
    s["power"]=min(3,s["power"]+1);s["rhythm"]["turnCapacity"]=s["power"];s["rhythm"]["boost"]=2
    s["virtualCosts"]["rations"]=1
