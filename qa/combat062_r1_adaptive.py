from itertools import product
from combat062_balance import KITS
from app.domains.combat import gear_062 as gear, sandbox_061 as battle

def run(kit, policy):
 s=battle.advance(battle.initial(),"start",gear.build_loadout(KITS[kit]),enemy_profile="bulwark")
 previous=None
 for i in range(battle.TURN_LIMIT):
  if s["status"]!="active":break
  a=policy(s,previous)
  if battle.reason(s,a):a="guard"
  prev=s["intent"];s=battle.advance(s,a);previous=(prev,a)
 return s["status"],s["round"],s["hp"]

def build(window, opening, counter, threshold):
 def decide(s,previous):
  i=s["intent"]
  if i=="strike": return window if s["stamina"]>=threshold else "guard"
  if i=="heavy":return "dodge" if s["stamina"]>=min(threshold,18) else "guard"
  return opening if previous and previous==("heavy","dodge") and s["stamina"]>=threshold else counter
 return decide

if __name__=="__main__":
 for k in ("light-slash","heavy-blunt","reach-pierce"):
  data={t:run(k,build(*t)) for t in product(("attack","heavy"),("attack","heavy","guard"),("attack","guard"),(12,18,24))}
  assert sum(v[0]=="victory" for v in data.values()) >= {"light-slash":16,"heavy-blunt":9,"reach-pierce":33}[k]
  winners={v for v in data.values() if v[0]=="victory"}
  print(k,sum(v[0]=="victory" for v in data.values()),"/",len(data), "different outcomes",sorted(winners))
  for t in [("attack","heavy","guard",18),("attack","attack","guard",12),("heavy","attack","guard",18),("heavy","guard","guard",18),("attack","attack","attack",12)]:
   print(t,data[t])
