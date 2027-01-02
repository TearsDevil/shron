"""Author-comparable isolated, deterministic card combat. No live rewards."""
from __future__ import annotations
import json,hashlib
from pathlib import Path

from app.core.config import settings
from . import cards454_rules as rules454, cards468_rules as tempo, traits489_rules as memory489, cards500_rules as prototype, cards530_rules as finite
RULES=json.loads((settings.game_data_dir/"cards389_author.json").read_text())
C=RULES["cards"];PARTS=RULES["parts"];B=RULES["boss"]
VERSION="389-author-v1:"+hashlib.sha256(json.dumps(RULES,ensure_ascii=False,sort_keys=True).encode()).hexdigest()[:16]
C={**C,"jab":["Удар рукой",1,"3 урона."],"duck":["Пригнуться",1,"4 защиты."],"spell_force":["Наговор",2,"Учебный магический удар: 13 урона."],"spell_guard":["Наговор",2,"Учебная защита: 14."],"breath439":["Перевести дух",0,"2 защиты и 1 усилие (до потолка). Тратит розыгрыш."],"tonic440":["Горький настой",1,"Разовое восстановление здоровья в учебном расчёте."]}
PIERCE={"spell_force","stab","thrust","hex","blood","spark","frost"};HEAVY={"chop","finish","club"}
BLOCK={"spell_guard":14,"hex":3,"rush":3,"club":3,"knock":4,"aim":4,"ward":8,"rip":5,"frost":16,"sidestep":20,"counter":3,"parry":7,"guard":5,"duck":4,"breath439":2}
C.update(rules454.C)
BLOCK.update(rules454.BLOCK)
C.update(memory489.C);BLOCK.update(memory489.BLOCK)
HEAVY.update(rules454.HEAVY)
MARK={"aim","nick","hex"}

class RuleError(ValueError):pass

def deck(p):return [k for i,j in enumerate(p) for k in PARTS[i][j][1].split()]
def rng(s):
 x=s["seed"];x^=(x<<13)&0xffffffff;x^=x>>17;x^=(x<<5)&0xffffffff
 s["seed"]=x&0xffffffff
 return s["seed"]/4294967296

def config(s):
 if s["enemyKind"]=="gatekeeper":return B[str(s["phase"])]
 return s["enemyRules"]

def deal(s):
 p=(3 if s["enemy"]<=44 else 2 if s["enemy"]<=92 else 1) if s["enemyKind"]=="gatekeeper" else 1
 if p!=s["phase"] or not s["seq"]:
  rule=B[str(p)] if s["enemyKind"]=="gatekeeper" else s["enemyRules"]
  pool=[i for i in range(len(rule[3])) if p!=s["phase"] or i!=s["last"]]
  if not pool:pool=list(range(len(rule[3])))
  k=pool[int(rng(s)*len(pool))];s["last"]=k;s["seq"]=list(rule[3][k])
 from .cards439 import retained
 s["phase"]=p;s["intent"]=s["seq"].pop(0);s["hand"]=s.get("hand",[]) if retained(s) else [];s["block"]=0
 penalty=int(s.pop("nextPowerPenalty",0))
 if "rhythm" in s:
  from .cards414 import next_power
  s["power"]=next_power(s,penalty)
  from .cards415_ai import react
  react(s)
 else:s["power"]=max(0,s["powerEach"]-penalty)
 s["guard"]=True;s["recoil"]=0
 if s.get("six439"):
  from . import cards439
  cards439.deal(s);return
 while len(s["hand"])<4:
  if not s["draw"]:
   s["draw"]=s["discard"];s["discard"]=[]
   for i in range(len(s["draw"])-1,0,-1):
    j=int(rng(s)*(i+1));s["draw"][i],s["draw"][j]=s["draw"][j],s["draw"][i]
  if not s["draw"]:break
  s["hand"].append(s["draw"].pop())

def start(p,seed,*,card_codes=None,max_hp=62,power=3,enemy_kind="gatekeeper",enemy_hp=138,enemy_rules=None,mods=None,sources=None,six=None):
 codes=list(card_codes if card_codes is not None else deck(p))
 if not codes or any(x in memory489.RULES or x not in C or x=="guard" or (x in ("breath439","tonic440") and six is None) or (x in rules454.RULES and (not six or six.get("rule") not in (rules454.VERSION,*tempo.VERSIONS))) for x in codes):raise RuleError("invalid deck")
 if enemy_kind!="gatekeeper" and enemy_rules is None:raise RuleError("invalid opponent")
 s={"version":VERSION,"seed":seed&0xffffffff or 1,"maxHp":max_hp,"hp":max_hp,"enemy":enemy_hp,"enemyMax":enemy_hp,
    "enemyKind":enemy_kind,"enemyRules":enemy_rules,"powerEach":power,"turn":1,"mark":0,"draw":[],"discard":list(range(len(codes))),
    "cards":codes,"phase":0,"seq":[],"last":None,"used":[],"result":"","bloodBuild":p[1]==1,
    "mods":mods or {},"sources":sources or [],"damage":0,"received":0,"healed":0,"played":0,"dealt":0}
 if six is not None:
  from . import cards439
  cards439.init(s,six,seed)
 if rules454.compatible(s) and enemy_kind=="group":
  a=enemy_hp*42//76;s["targets"]=[{"id":"front","name":"Первый сторож","hp":a,"maxHp":a,"mark":0},{"id":"rear","name":"Второй сторож","hp":enemy_hp-a,"maxHp":enemy_hp-a,"mark":0}]
 deal(s);s["dealt"]=len(s["hand"]);return s

def code(s,k):return "guard" if k=="guard" else s["cards"][k]
def legal(s,k,target=None):
 if s["result"]:return False
 if s.get("six439"):
  from . import cards439
  if not cards439.legal_slot(s,k):return False
 if k=="guard":
  if not s["guard"]:return False
 elif type(k) is not int or k not in s["hand"]:return False
 c=code(s,k)
 if not rules454.gate(s,k,c,target):return False
 if finite.active(s) and not finite.can_pay(s,c):return False
 magic=s.get("magic")
 return s["power"]>=C[c][1] and (c!="blood" or s["hp"]>3) and (not c.startswith("spell_") or
         bool(magic and not magic.get("spent") and s["hp"]>magic["hp"] and s.get("weaponWear",0)>magic["wear"] and (not s.get("six439") or magic.get("staminaAvailable",0)>=magic["stamina"])))

def incoming(s):
 amount=s["recoil"]+(0 if s["intent"]=="brace" else config(s)[1 if s["intent"]=="strike" else 2])
 if rules454.compatible(s):
  amount=rules454.incoming(s,amount)
  return tempo.adjust_incoming(s,amount) if tempo.active(s) else amount
 if s.get("tactics"):
  from .cards399_tactics import reduce_incoming
  if s.get("targets"):amount*=sum(row["hp"]>0 for row in s["targets"])
  amount=reduce_incoming(s,amount)
 return amount
def play(s,k,target=None):
 if not legal(s,k,target):raise RuleError("Карта недоступна")
 from .cards398 import target as target_row,before,cost
 prior=before(s)
 row=target_row(s,target)
 cid=code(s,k);m=(row["mark"] if row else s["mark"])>0;b=s["block"]>0
 if finite.active(s):finite.spend(s,cid)
 if k=="guard":s["guard"]=False
 else:s["hand"].remove(k);s["used" if cid in ("band","tonic440") or (s.get("six439") and cid.startswith("spell_")) or (rules454.compatible(s) and (cid=="memory457_stone" or cid in memory489.RULES)) else "discard"].append(k)
 s["power"]-=C[cid][1]
 if s.get("six439"):
  from . import cards439
  cards439.on_play(s,cid)
 dmg={"cut":12 if m else 7,"chop":17,"nick":4,"club":14,"knock":4,"oak":10 if b else 5,"stab":6,"thrust":22 if m else 13,
      "rip":8 if b else 0,"blood":15,"hex":5,"frost":4,"spark":6,"counter":8 if b else 0,"rush":8,"finish":23 if (row["hp"] if row else s["enemy"])<=44 else 15,"jab":3,"spell_force":13}.get(cid,0)
 if rules454.compatible(s):
  dmg=rules454.DAMAGE.get(cid,dmg);rules454.applied(s,k,cid,row)
  if cid in memory489.RULES:memory489.consume(s,k,cid)
 mods=s["mods"];block=BLOCK.get(cid,0)
 if dmg:dmg=max(0,dmg+mods.get("spell" if cid.startswith("spell_") else "attack",0))
 if block:block=max(0,block+mods.get("block",0))
 if s.get("tactics"):
  from .cards399_tactics import weapon_modifier
  dmg=weapon_modifier(s,cid,k,dmg)
 if "rhythm" in s:
  from .cards414 import before_card
  block=before_card(s,cid,block)
 s["block"]+=block
 from . import gear663
 dmg=gear663.damage(s,k,dmg)
 if tempo.active(s):
  dmg=tempo.attack(s,cid,dmg,row,PIERCE,HEAVY);tempo.after_play(s,memory489.behavior(cid),row)
 from . import gear586,gear603,gear631
 dmg=gear631.damage(s,k,gear603.damage(s,k,gear586.damage(s,k,dmg)))
 if cid in MARK:
  if row:row["mark"]=2
  else:s["mark"]=2
 if cid in ("band","tonic440"):
  old=s["hp"];s["hp"]=min(s["maxHp"],old+(s["six439"].get("heals",{}).get(str(k),9) if s.get("six439") and s["six439"].get("build")=="native" else 17 if s["bloodBuild"] else 9));s["healed"]+=s["hp"]-old
 if cid=="blood":s["hp"]-=3;s["received"]+=3
 if cid.startswith("spell_"):
  magic=s["magic"];magic["spent"]=True;s["hp"]-=magic["hp"];s["received"]+=magic["hp"]
  s["weaponWear"]-=magic["wear"]
  if s.get("six439"):
   magic["staminaAvailable"]-=magic["stamina"]
  else:s["cards"][k]="jab"  # legacy consumed cast
 elif type(k) is int and (k<4 if not s.get("six439") else s["six439"]["roles"][k]=="weapon") and "weaponWear" in s and s["weaponWear"]>0 and dmg and not (rules454.compatible(s) and not tempo.active(s) and s["intent"]=="brace" and s["phase"]!=3 and cid not in PIERCE and dmg//2==0):
  wear=1+mods.get("rust",0)
  if s.get("tactics"):
   t=s["tactics"];t["wearCredit"]+=t["wearReduction"]
   if t["wearCredit"]>=100:wear=max(0,wear-1);t["wearCredit"]-=100
  wear=memory489.wear(s,cid,wear)
  if tempo.uses_prototype(s):wear=prototype.weapon_wear(s,cid,wear)
  s["weaponWear"]=max(0,s["weaponWear"]-wear)
  if s.get("tactics"):
   s["tactics"]["condition"]=100*s["weaponWear"]//max(1,(s.get("sources",{}).get("weapon") or {}).get("maxDurability",s.get("initialWear",1)))
 if "weaponWear" in s and s["weaponWear"]<=0:
  if s.get("six439"):
   for idx,role in enumerate(s["six439"]["roles"]):
    if role=="weapon" and idx not in s["used"]:s["cards"][idx]="jab"
  else:s["cards"][:4]=["jab","jab","duck","jab"][:min(4,len(s["cards"]))]
 if finite.active(s):finite.retag_broken(s)
 if cid=="spark" and m:s["power"]+=1
 if s.get("six439"):
  from . import cards439
  cards439.after_play(s,k,cid,block)
 if "rhythm" in s:
  from .cards415_ai import modifier
  dmg=modifier(s,cid,dmg)
 if s["intent"]=="brace" and not tempo.active(s):
  if s["phase"]==3:dmg+=3 if dmg else 0
  elif cid not in PIERCE:dmg//=2
  if s["phase"]==2 and cid in HEAVY:s["recoil"]=23
 old=s["enemy"]
 if row:
  row["hp"]=max(0,row["hp"]-dmg);s["enemy"]=sum(x["hp"] for x in s["targets"])
 else:s["enemy"]=max(0,old-dmg)
 s["damage"]+=old-s["enemy"];s["played"]+=1
 if s.get("tactics"):
  from .cards399_tactics import after_attack
  after_attack(s,cid,k,old-s["enemy"],block)
 if "rhythm" in s:
  from .cards414 import after_card
  after_card(s,cid,old-s["enemy"],block)
 if not s["enemy"]:s["result"]="win"
 cost(s,prior,cid)
 return {"card":cid,"damage":old-s["enemy"],"block":block}
def end(s, *, incoming_override=None, mire_armor_points=None, mire_guard_reduction=0):
 if s["result"]:raise RuleError("Бой завершён")
 from .cards398 import before,cost
 prior=before(s)
 effective_block=s["block"]
 if s["enemyKind"]=="magic" and s["intent"]=="heavy":effective_block=effective_block*2//3
 if "rhythm" in s:
  from .cards415_ai import effective_block as react_block
  effective_block=react_block(s,effective_block)
 if tempo.active(s):effective_block=tempo.effective_block(s,effective_block)
 incoming_damage=incoming(s) if incoming_override is None else incoming_override;loss=max(0,incoming_damage-effective_block)
 from . import gear631,gear663
 quality_adjustment=gear631.correction(s,loss)
 loss=max(0,loss+quality_adjustment)
 armor_adjustment=(max(1, loss-mire_armor_points) if loss else 0)-loss if mire_armor_points is not None else gear663.residual(s,loss)-loss
 loss+=armor_adjustment
 native_guard=min(loss,mire_guard_reduction);loss-=native_guard
 if loss:
  mods=s["mods"]
  if gear663.active(s) and mods.get("cold",0):
   from app.domains.world.curse202 import combat_damage
   loss=combat_damage({"cold_blood"},loss)
  else:loss+=mods.get("cold",0)
  if s["enemyKind"]=="magic":loss=max(0,loss-mods.get("will",0))
  if s["enemyKind"]=="control":
   loss=max(0,loss-mods.get("parley",0))
   if loss and s["intent"]=="heavy":s["nextPowerPenalty"]=1
  if not s.get("luckUsed"):
   loss=max(0,loss-mods.get("luck",0));s["luckUsed"]=True
 if s.get("tactics"):
  from .cards399_tactics import after_end
  after_end(s,loss,min(incoming_damage,effective_block))
 if s.get("six439"):
  from . import cards439
  cards439.after_enemy(s,min(incoming_damage,effective_block))
 loss=min(s["hp"],loss);s["hp"]-=loss;s["received"]+=loss;s["mark"]=0 if rules454.compatible(s) else max(0,s["mark"]-1)
 for row in s.get("targets",[]):row["mark"]=0 if rules454.compatible(s) else max(0,row["mark"]-1)
 if tempo.active(s):tempo.finish_turn(s,incoming_damage,effective_block)
 if "rhythm" in s:
  from .cards414 import finish_turn
  finish_turn(s)
 if not s["hp"]:s["result"]="loss"
 elif s["turn"]==30:s["result"]="draw"
 else:
  from .cards439 import retained
  kept=len(s["hand"]) if retained(s) else 0
  if not retained(s):s["discard"]+=s["hand"]
  s["turn"]+=1;deal(s);s["dealt"]+=len(s["hand"])-kept
 cost(s,prior)
 return {"damageTaken":loss,**({"nativeGuardReduction":native_guard} if mire_guard_reduction else {}),**({"qualityAdjustment":quality_adjustment} if gear631.active(s) else {}),**({"armorAdjustment":armor_adjustment} if gear663.active(s) else {})}

def projection(s):
 cards=[]
 for k in [*s["hand"],"guard"]:
  if k=="guard" and not s["guard"]:continue
  name,cost,desc=C[code(s,k)]
  if tempo.active(s):desc=tempo.description(s,code(s,k),desc)
  if code(s,k).startswith("spell_") and s.get("magic"):
   m=s["magic"];name=m["name"];desc+= " · Учебный расход: "+", ".join(f"{key} ×{n}" for key,n in m["price"].items())+f", износ {m['wear']}, здоровье {m['hp']}."
   if s.get("six439"):desc+=f" Отдельная цена запаса сил: {m['stamina']}; учебная карта одноразовая, реальные вещи не расходуются."
  if s.get("six439") and code(s,k) in ("band","tonic440") and s["six439"].get("build")=="native":desc=f"Восстановить до {s['six439']['heals'].get(str(k),9)} здоровья. Один реальный припас в учебном расчёте; карта не возвращается."
  card={"id":str(k),"name":name,"cost":cost,"description":desc,"enabled":legal(s,k),"code":code(s,k)}
  if finite.active(s):card["staminaCost"]=finite.price(s,code(s,k))
  if rules454.compatible(s):
   role=s["six439"]["roles"][k];card["sourceRole"]=role
   ref=s["six439"]["refs"][k];sources=s["sources"]
   source=next((x for x in sources.get("supplies",[]) if x.get("uuid")==ref),None) if isinstance(sources,dict) and role=="supply" else sources.get(role) if isinstance(sources,dict) else None
   if source:
    card["sourceTemplate"]=source.get("template")
    if source.get("name"):card["sourceName"]=source["name"]
    if role=="magic" and isinstance(sources.get("weapon"),dict) and sources["weapon"].get("name"):
     card["sourceName"]=sources["weapon"]["name"]
   if s.get("targets"):card["availableTargets"]=[r["id"] for r in s["targets"] if r["hp"]>0 and legal(s,k,r["id"])]
  if s.get("six439"):
   from .cards497_preview import projection as preview497
   card["preview"],card["previewReasons"]=preview497(s,k)
  cards.append(card)
 rule=config(s)
 from app.domains.combat.cards392_enemies import PROFILES
 from .cards398 import details
 from .cards414 import details as rhythm_details
 from .cards415_ai import tell
 from .cards417 import public as environment_public
 return {**( __import__("app.domains.combat.cards439",fromlist=["details"]).details(s) if s.get("six439") else {}),**details(s),**rhythm_details(s),**({"environment":environment_public(s)} if "environment417" in s else {}),"enemyName":prototype.PROTOTYPES[prototype.kind(s)][1] if tempo.uses_prototype(s) else PROFILES[s["enemyKind"]][0],"version":s["version"],"turn":s["turn"],"phase":rule[0],"intent":tempo.tell(s,rule[4][s["intent"]]) if tempo.active(s) else tell(s,rule[4][s["intent"]]),
         **({"intentCode":s["intent"]} if s.get("six439") and not s["result"] and s["intent"] in ("strike","heavy","brace") else {}),"health":s["hp"],"maxHealth":s["maxHp"],"enemyHealth":s["enemy"],"enemyMaxHealth":s["enemyMax"],"enemyKind":s["enemyKind"],
         "power":s["power"],"block":tempo.effective_block(s,s["block"]) if tempo.active(s) else s["block"],"marked":bool(s["mark"]),"hand":cards,"outcome":s["result"],
         "canEnd":not s["result"],"canRetreat":not s["result"],"weaponCondition":s.get("weaponWear"),"sources":s["sources"],"conditions":s.get("conditions",[])}

def validate(s):
 zones=s["draw"]+s["discard"]+s["hand"]+s["used"]
 if s.get("targets"):assert sum(x["hp"] for x in s["targets"])==s["enemy"] and all(0<=x["hp"]<=x["maxHp"] for x in s["targets"])
 if s.get("six439"):
  from . import cards439
  cards439.validate(s)
 assert sorted(zones)==list(range(len(s["cards"]))) and 0<=s["hp"]<=s["maxHp"] and 0<=s["enemy"]<=s["enemyMax"] and s["power"]>=0


def native_start(char,items,seed,**kwargs):
 from copy import deepcopy
 from app.domains.combat.cards390_sources import build
 codes,sources=build(char,items)
 from app.domains.combat.cards391_stats import derive
 derived,conditions=derive(char)
 s=start((1,0,0),seed,card_codes=codes,sources=sources,**derived,**kwargs)
 s["conditions"]=conditions
 s["weaponWear"]=(sources["weapon"] or {}).get("durability",0)
 s["magic"]=deepcopy(sources["magic"])
 return s
