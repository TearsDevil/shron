"""SHR-DEV-167, memory-only policy exercise. No DB connection. Actual game domain calls.
From repo: APP_ENV=development GAME_DATA_DIR=$PWD/game_data PYTHONPATH=backend:qa
  python qa/economy167_model.py --runs 16 --out docs/SHRON_167_MODEL_BEFORE.json
The paired candidate command is identical with its checkout and --out ...AFTER.json.
"""
from __future__ import annotations
import argparse, asyncio, copy, json, random, statistics, uuid
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
from sqlalchemy.engine import make_url
from fastapi import HTTPException
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.crafting import service, mastery, workshop125, equipment160
from app.api import crafting as craft_api
from app.core.event_bus import CraftFailed, ItemCrafted, ItemSalvaged
from app.domains.narrative import handlers
from app.models.game import Item, ItemCategory as Cat, ItemRarity as Rarity, CharacterStatus
from app.domains.hut.service import compute_msk_cycle
from app.domains.world import survival as surv, expedition as expd, hunt087 as hunt, hunt_trophies088 as trophy
from app.domains.world import mire063, ridge067, sparks153, life153, legacy155, chronicle158, adventure164, mire146
from app.domains.combat import gear_062 as gear, sandbox_061 as mire, ridge_067 as ridge, gatekeeper_063 as boss, supplies_062
from hunt087_balance import decision, MIRE, RIDGE
from ridge153_balance import DEFENSE

CUTS=(10,30,60,100)
URL=make_url("postgresql+asyncpg://postgres:synthetic@127.0.0.1/shron_mire063_ridge067")
GEAR={Cat.WEAPON, Cat.ARMOR, Cat.TOOL}
START=1765702800  # deterministic historical clock; real MSK phase and rest formulas.
# Repair threshold, minimum health to retreat (road), carried bandages target,
# road cadence, deep roads, story approach every N outings, hunts cadence.
@dataclass(frozen=True)
class Policy:
    repair:float
    retreat:int
    bandage:int
    road_each:int
    deep:bool
    story_each:int
    hunt_each:int
POLICIES={
    "novice":Policy(.20,12,0,4,False,5,4),
    "cautious":Policy(.55,32,2,5,False,5,5),
    "hunter":Policy(.65,25,3,3,False,4,2),
    "crafter":Policy(.60,25,2,4,True,5,5),
    "explorer":Policy(.45,25,2,1,True,5,4),
    "ignore_repair":Policy(-1,18,1,5,False,5,4),
    "optimal":Policy(.65,30,3,3,True,4,3),
}
CURRENT=None
class Result:
    def __init__(self, item): self.item=item
    def scalar_one_or_none(self): return self.item
class MemoryDB:
    """Only the small persistence adapter used by pure domain contracts. No SQL execution."""
    def __init__(self,h): self.h=h; self.seq=0; self.deleted=set()
    def get_bind(self): return NS(url=URL)
    def add(self,item):
        self.seq+=1
        for k,v in dict(id=uuid.UUID(int=self.seq),quantity=1,durability=50,max_durability=50,quality_score=50,rarity=Rarity.COMMON,genetics={}).items():
            if getattr(item,k,None) is None: setattr(item,k,v)
        if item not in self.h.char.items: self.h.char.items.append(item)
    async def delete(self,it):
        self.deleted.add(it.id)
    async def flush(self): await self.commit()
    async def commit(self):
        self.h.char.items[:]=[x for x in self.h.char.items if x.id not in self.deleted and x.quantity>0]
        self.deleted.clear()
    async def refresh(self,it): pass
    async def scalar(self,stmt):
        params=stmt.compile().params
        codes=[v for k,v in params.items() if k.startswith("template_code")]
        if not codes: return self.h.room
        cats=[v for k,v in params.items() if k.startswith("category")]
        return next((i for i in self.h.char.items if i.template_code in codes and i.quantity>0 and (not cats or i.category in cats)),None)
    async def scalars(self,stmt):
        return NS(all=lambda:self.h.char.items)
    async def execute(self,stmt): return Result(await self.scalar(stmt))

class Hero:
    def __init__(self,style,seed):
        self.style=style; self.p=POLICIES[style]; self.seed=seed;self.now=START
        # Exact post-training grant from shron_030_router.py, not artificial starter resources.
        self.raw={"room":"izba"}
        self.char=NS(id=uuid.UUID(int=seed),hut_id=uuid.UUID(int=2),user_id=uuid.UUID(int=seed),hp=100,max_hp=100,stamina=100,max_stamina=100,
            items=[],skills=copy.deepcopy(game_data_manager.current.onboarding.starter_character.initial_skills),traits={"CAUTIOUS":1},
            narrative=self.raw, biography_log=[],unlocked_recipes=["knotted_cudgel"],onboarding_step=5,status=CharacterStatus.IDLE,
            room_location="izba",expedition_ends_at=None,has_chill=False)
        self.db=MemoryDB(self)
        self.room=NS(is_unlocked=True,stations={"workbench":1})
        self.db.add(Item(owner_char_id=self.char.id,hut_id=self.char.hut_id,template_code="knotted_cudgel",category=Cat.WEAPON,
            equipped_slot="MAIN_HAND",durability=35,max_durability=35,genetics={"custom_name":"Суковатая дубина"}))
        self.cfg=game_data_manager.current
        self.count=Counter();self.craft_cost=Counter();self.repair_cost=Counter();self.field_cost=Counter();self.gained=Counter()
        self.crafted=Counter();self.foundgear=Counter();self.n=0;self.chapter=0;self.next_story=0;self.prepare_trip=0
        self.hunting=False;self.mire_boss_trip=None;self.ridge_boss_trip=None
    def stock(self): return workshop125.counted(self.char.items)
    def consumables(self): return Counter(i.template_code for i in self.char.items if i.category==Cat.CONSUMABLE and i.quantity>0)
    def slot(self,slot): return next((x for x in self.char.items if x.equipped_slot==slot and x.quantity>0),None)
    def needed(self,code):
        if code.startswith("160_"):
            e=equipment160.rows(self.cfg).get(code)
            return Counter(e.craft.cost) if e and e.craft else Counter()
        rec=self.cfg.recipes_riddles.recipes[code]
        return Counter(x for x in [rec.slots.base, rec.slots.binding, rec.slots.working_part] if x)
    def ready(self,code):
        held=self.stock(); level=self.room.stations["workbench"]
        if code.startswith("160_"):
            e=equipment160.rows(self.cfg)[code]
            if not e.craft:return False
            if level<e.craft.level or mastery.level(mastery.experience(self.char,e.craft.profession))<e.craft.rank: return False
            if e.unique and equipment160._already_claimed(self.char,e): return False
            if not equipment160._view_allowed(e,hunt.availability(self.raw,URL),held):return False
        else:
            r=self.cfg.recipes_riddles.recipes[code]
            _,rank,need,_=mastery.mastery(self.char,code)
            if level<r.required_workbench_level or r.requires_altar or (rank<need and code not in self.char.unlocked_recipes):return False
        return self.needed(code)<=held
    async def craft(self,code,wear=True):
        if not self.ready(code):return False
        stok=self.stock()
        if code.startswith("160_"):
            item=await equipment160.make(self.db,self.char,self.cfg,self.room.stations["workbench"],code)
            self.raw.update(self.char.narrative);self.char.narrative=self.raw
        else:
            rec=self.cfg.recipes_riddles.recipes[code]
            ids=[next((i.id for i in self.char.items if i.template_code==k and i.quantity>0 and i.category==Cat.RESOURCE),None) if k else None for k in (rec.slots.base,rec.slots.binding,rec.slots.working_part)]
            if ids[0] is None:return False
            r=await service.CraftingService.craft_item(self.db,self.char.user_id,*ids)
            assert r["outcome"]=="SUCCESS"
            item=next(i for i in self.char.items if str(i.id)==r["item"]["id"])
        await self.db.commit()
        self.craft_cost.update(stok-self.stock());self.count["crafted"]+=1;self.crafted[code]+=1
        if item.category in GEAR and wear:
            await service.CraftingService.toggle_equip_item(self.db,self.char.user_id,item.id,True)
        return True
    async def maintain(self,item=None,level=None,patching=False):
        inv=self.stock()
        old_d=item.durability if item else None
        old_g=copy.deepcopy(item.genetics) if item else None
        try:
            await craft_api.maintain(craft_api.WorkshopRequest(item_id=item.id if item else None,level=level or 0,patch=patching,version=service.inventory_version(self.char)),self.char.user_id,self.db)
        except HTTPException as err:
            # Transaction rollback for in-memory adapter: API may plan mutation before an insufficient-resource failure.
            if item: item.durability=old_d;item.genetics=old_g
            else:self.room.stations["workbench"]=level
            assert self.stock()==inv, ("partial failure",err.detail)
            return False
        if item: self.repair_cost.update(inv-self.stock());self.count["repairs"]+=1
        else:self.craft_cost.update(inv-self.stock());self.count["bench_upgrades"]+=1
        return True
    async def make_wrap(self):
        if await self.craft("field_wrap",False):return True
        # Native alternative recipes; if insufficient no action.
        for row in ("washed_rag_wrap","sinew_wrap"):
            rec=workshop125.RECIPES[row]
            if Counter(rec["cost"])<=self.stock() and not workshop125.unlocked(self.char,rec,self.room.stations["workbench"]):
                before=self.stock()
                await workshop125.make(self.db,self.char,self.cfg,self.room.stations["workbench"],row)
                await self.db.commit();self.craft_cost.update(before-self.stock());self.crafted[row]+=1;self.count["crafted"]+=1
                return True
        return False
    async def preparation(self,for_boss=False):
        p=self.p; style=self.style
        # Obtain boots and hunter practice tools before progressing.
        for slot,code in (("BOOTS","bast_lapti"),("TRAP","forest_snare")):
            if (slot!="TRAP" or style not in {"novice","cautious","ignore_repair"}) and not self.slot(slot):
                await self.craft(code)
        if self.slot("MAIN_HAND") is None or self.slot("MAIN_HAND").durability<=0:
            if not any(i.category==Cat.WEAPON and i.durability>0 and i.quantity>0 for i in self.char.items):
                await self.craft("knotted_cudgel")
            else:
                await service.CraftingService.toggle_equip_item(self.db,self.char.user_id,next(i for i in self.char.items if i.category==Cat.WEAPON and i.durability>0).id,True)
        rich=style in {"crafter","hunter","explorer","optimal"}
        if (rich or style=="cautious") and self.room.stations["workbench"]==1:
            if self.stock()["dry_branch"]>=2 and self.stock()["rusty_nails"]>=1:await self.maintain(level=1)
        # All genuinely unlocked gear. Ordinary recipes available before bosses.
        for slot,codes in (("MAIN_HAND",["160_leech_spear","hunter_spear","spiked_club","160_grip_club"]),("BODY",["160_road_coat","hide_coat"]),("OFF_HAND",["160_hunter_buckler","bark_buckler"]),("BOOTS",["160_firm_lapti"])):
            if style in {"novice","ignore_repair"} and slot!="BODY":continue
            for code in codes:
                existing=self.slot(slot)
                if existing and existing.durability>0 and (existing.template_code==code or (existing.genetics or {}).get(equipment160.KEY)==code):break
                # Do not downgrade or spend materials to replace superior gear.
                if existing and existing.durability>0 and existing.category==Cat.WEAPON and code in {"spiked_club","160_grip_club"} and existing.template_code not in {"knotted_cudgel"}:break
                if slot=="BOOTS" and not rich:break
                if slot in {"BODY","OFF_HAND"} and existing and existing.durability>0 and code in {"hide_coat","bark_buckler"}:break
                if code.startswith("160_") and not rich:continue
                if await self.craft(code):break
        for i in list(self.char.items):
            if i.equipped_slot and i.durability<i.max_durability*p.repair:
                ok=await self.maintain(item=i)
                if not ok:
                    if i.template_code=="bast_lapti" and i.durability<=max(4,0 if style=="novice" else i.max_durability//3):
                        # A replacement can be a better economic choice only when supplies permit.
                        await self.craft("bast_lapti")
                    elif i.durability==0 and i.template_code in self.cfg.recipes_riddles.recipes:await self.craft(i.template_code)
                    else:self.count["blocked_repair"]+=1
        for _ in range(3):
            if self.consumables()["field_wrap"]>=p.bandage:break
            if not await self.make_wrap():break
        if rich:
            # Use only actual existing recipes, spare gear, and valid provenance.
            old=next((i for i in self.char.items if i.category in GEAR and not i.equipped_slot and i.durability==0 and i.quantity==1 and not equipment160.is_protected(i)),None)
            if old:
                inv=self.stock()
                try:
                    await service.CraftingService.salvage_item(self.db,self.char.user_id,old.id)
                except HTTPException:
                    pass
                else:
                    self.gained.update(self.stock()-inv);self.count["salvages"]+=1
        if for_boss:self.prepare_trip+=1
    def weights(self):
        held=self.stock()
        if self.style=="novice":return {}
        # Preference for materials needed by intended next kit, no probability modifications.
        goal={"dry_branch":5,"bast":10,"rawhide_strap":2,"wolf_sinew":2,"rusty_nails":2,"bog_oak":1,"rags":2,"hazel_rod":2,"wolf_fang":1}
        return {k: (1+3*int(held[k]<n)) for k,n in goal.items()}
    def score(self,event,choice,edge,road=False):
        if self.style=="novice":return random.random()
        weights=self.weights()
        risk=0.12 if self.style in {"crafter","hunter","ignore_repair"} else 0.24
        if road:
            rows=choice["outcomes"]; probs=[r["probability"] for r in rows]
            def val(o):
                return sum(weights.get(expd.cfg["loot"][x],1) for x in o.get("loot_gain",[]))-risk*expd.cfg["wounds"].get(o.get("injury"),0)-0.1*o.get("stamina_cost",0)-2*o.get("loot_loss_fraction",0)
            cost=sum(expd.price(choice).values())
        else:
            rows=choice["possible_outcomes"];probs=surv.odds(self.char,edge,choice,self.char.items,self.raw.get("trail_flags",[]))
            def val(o):
                return sum(weights.get(x,1) for x in o.get("loot_gain",[]))-risk*o.get("wound",{}).get("hp_loss",0)-2*o.get("loot_loss_ratio",0)
            cost=sum(choice["action_cost"].get("supplies",{}).values())
        return sum(w*val(o) for w,o in zip(probs,rows))/sum(probs)-cost
    def edge(self):
        phase=compute_msk_cycle(datetime.fromtimestamp(self.now,tz=timezone.utc))[0].value.lower()
        e=dict(area="overgrown_edge",phase=phase,visited=[],bag={},event=None,stock=surv.stock(self.char.items),sick=bool(self.raw.get("poison")),
            journey094={"hpLost":0,"staminaSpent":0,"spent":{}})
        if self.raw.get("fever"):e["fever"]=self.raw["fever"]
        surv.life153.start_marker(e);self.raw["edge"]=e
        return e
    async def shallow(self):
        e=self.edge()
        # Pending delayed shallow flags become eligible exactly as in survival.advance.
        flags=set(self.raw.get("trail_flags",[])); pending=dict(self.raw.get("pending",{}))
        for flag,t in list(pending.items()):
            if self.raw.get("journeys",0)>=t:
                if flag in surv.effects:self.raw.setdefault("trail_due",{})[surv.effects[flag]["effect_id"]]=t
                else:flags.add(flag)
                del pending[flag]
        self.raw.update(trail_flags=sorted(flags),pending=pending)
        self.count["shallow"]+=1
        for _ in range(5):
            if self.char.hp<=self.p.retreat or self.char.stamina<3:break
            available=surv.pool(self.raw,e,self.char.stamina-3)
            if not available:break
            self.char.stamina-=3
            event=random.choices(available,weights=[x["weight"]*(2 if x["id"] in surv.stages else 1) for x in available])[0]
            e["event"]=event["id"];e["visited"].append(event["id"])
            valid=[c for c in event["choices"] if surv.cost(e,c)<=self.char.stamina and all(e["stock"].get(k,0)>=v for k,v in c["action_cost"].get("supplies",{}).items())]
            if not valid:break
            c=max(valid,key=lambda x:self.score(event,x,e));self.char.stamina-=surv.cost(e,c)
            await surv.resolve(self.db,self.char,self.raw,e,c,items=self.char.items)
            await self.db.commit()
            if not self.raw.get("edge"):break
        if self.raw.get("edge"):await surv.finish(self.db,self.char,self.raw,e)
        await self.db.commit()
        self.finish_metrics()
    def finish_metrics(self):
        receipt=self.raw.get("return_summary") or {}
        self.count["defeat"]+=int(receipt.get("defeated",False)); self.count["loot_lost_on_return"]+=receipt.get("lostOnReturn",0)
        for row in receipt.get("loot",[]):
            self.gained[row["code"]]+=row["quantity"]
        if not receipt.get("loot"):self.count["empty"]+=1
        self.raw["revision"]=self.raw.get("revision",0)+1
    async def road(self):
        self.count["roads"]+=1
        routes=[n for n,r in enumerate(expd.regions) if not expd.lock(self.raw,r) and expd.prepared(self.char.items,r["tier"])]
        if not routes:return await self.shallow()
        e=self.edge()
        if self.p.deep:
            # Every second road targets the highest legal tier; other trips fill actual region shortages.
            wanted=self.weights()
            routes=sorted(routes,key=lambda n:(expd.regions[n]["tier"],sum(wanted.get(k,1) for k in expd.map_loot[expd.regions[n]["id"]]),n),reverse=True)
        else:routes=routes[::-1] if self.raw.get("road_count",0)==1 and self.n%2 else routes
        for n in routes:
            try:
                expd.start(self.raw,e,f"road:{n}:0",self.char.items);break
            except HTTPException:continue
        else:
            self.raw.pop("edge",None);self.count["roads"]-=1;return await self.shallow()
        self.count[f"tier_{expd.regions[e['region']]['tier']}"]+=1
        adventure164.arrive_deferred(self.char,self.raw,e)
        for _ in range(45):
            if not self.raw.get("edge"):break
            if self.char.hp<=self.p.retreat or self.char.stamina<=1:break
            if self.char.hp<65:
                it=next((x for x in self.char.items if x.template_code=="field_wrap" and x.quantity==1),None)
                if it and self.style not in {"novice","ignore_repair"}:
                    await expd.advance(self.db,self.char,self.raw,e,"use:"+str(it.id),items=self.char.items);self.count["med_used"]+=1
                    await self.db.commit();continue
            if e.get("foe"):
                # Actual server evasion costs when available; otherwise fight/retreat policy.
                options=expd.ambush_choices122(self.char,e)
                a=next((x["id"] for x in options if x["staminaCost"]<=self.char.stamina),None)
                if self.style in {"optimal","cautious","explorer","crafter"} and a:
                    move=a
                elif self.style=="cautious" and self.char.hp<70:move="retreat"
                else:move="strike"
            elif e.get("encounter"):
                event=expd.saga.scenes.get(e["encounter"]) or expd.events[e["encounter"]]
                valid=[c for c in expd.options(self.raw,e,event) if expd.price(c)<=expd.resources(self.char.items) and (expd.effort122(event,c) or 0)<=self.char.stamina]
                move=max(valid,key=lambda c:self.score(event,c,e,True))["id"] if valid else "retreat"
            elif e.get(adventure164.SCENE):
                story,saved,scene=adventure164.current(self.raw,e,expd.regions[e["region"]]["id"])
                valid=[c for c in scene["choices"] if not adventure164.requirement(self.char,e,saved,c)]
                endings={x["id"]:x for x in story["endings"]}
                def rank(c):
                    end=endings.get(c["ending_id"],{})
                    fatal=end.get("outcome_type") in adventure164.FATAL
                    return -100*int(fatal)-10*int(bool(c.get("warning")))-sum(x.get("amount",0) for x in c["effects"] if x["type"]=="gear_damage")+len(c["set_flags"])+random.random()
                move=adventure164.action_id(story,scene,max(valid,key=rank)) if valid else "retreat"
            else:
                # Explore optional one-time stories for explorer only. Actual hash/availability.
                if self.style=="explorer" and (offered:=adventure164.offer(self.char,self.raw,e,expd.regions[e["region"]]["id"])):
                    self.count["stories_opened"]+=1;move=adventure164.OPEN+offered["id"]
                else:
                    valid=expd.destinations(self.raw,e)
                    if not valid or expd.step_cost(e)>self.char.stamina:break
                    move=f"path:{valid[0]}"
            try:
                await expd.advance(self.db,self.char,self.raw,e,move,items=self.char.items)
            except HTTPException as err:
                # Legal UI-visible options are selected; if stale or disabled by next state, retreat safely.
                self.count["unavailable"]+=1
                break
            await self.db.commit()
        if self.raw.get("edge"):await expd.advance(self.db,self.char,self.raw,e,"home",items=self.char.items)
        await self.db.commit()
        self.finish_metrics()
    async def battle(self,foe,real_hunt):
        self.count["hunts" if real_hunt else "story_battles"]+=1
        self.count["fight_attempts"]+=1
        char=self.char;load=gear.build_loadout(char.items,gear160=True,preparation166=True);load["hp"]=100
        raw=next((i.durability for i in char.items if i.category==Cat.WEAPON and i.equipped_slot),0)
        style={"pierce":"quick","slash":"heavy"}.get(load["damageType"],"balanced")
        is_mire=foe in MIRE or foe==boss.ID
        engine=mire if is_mire else ridge
        carries=min(3,self.consumables()["field_wrap"])
        initial_stamina=min(char.stamina,load["stamina"]) if is_mire else char.stamina
        seed=random.getrandbits(64)
        if real_hunt:
            approach="quick" if self.style=="novice" else "ambush" if self.style=="hunter" else "cautious"
            fee=hunt.APPROACHES[approach].stamina
            char.stamina=max(0,char.stamina-fee)
            result=hunt.trail(approach,random.randrange(100))
            if result in {"found","lost"}:
                await self.reward_hunt(foe,result);return result
            s=hunt.combat_initial(foe,approach,result,hp=char.hp,stamina=char.stamina,max_hp=100,max_stamina=100,
                mire_loadout=load,ridge_kit={"field_wrap":carries},style=style,condition=raw,seed=seed)
        elif is_mire:
            s=mire.advance(mire.initial(),"start",load,foe,enemy_seed=seed);s.update(hp=char.hp,stamina=initial_stamina)
        else:
            s=ridge.start(foe,hp=char.hp,stamina=char.stamina,route="shelter",seed=seed,style=style,supplies={"field_wrap":carries},
                weapon_condition=raw,combat_balance=153,gear_loadout=load);s["maxHp"]=100;s["maxStamina"]=100
        used=0
        for _ in range(90):
            if s["status"]!="active":break
            board=engine.view(s);allowed={a["id"] for a in board["actions"] if a["enabled"]}
            intent=board["enemy"]["intent"]["id"];opened=bool(s.get("opening"))
            if s["hp"]<=self.p.retreat and used>=carries and s["enemyHp"]>20:
                action="retreat"
            elif self.style=="ignore_repair" or self.style=="novice":
                action="attack" if "attack" in allowed else "guard"
            elif is_mire:
                if s["hp"]<=55 and (intent=="brace" or opened) and used<carries and not supplies_062.reason(s,"field_wrap"):
                    s=mire.advance(s,"use",consumable="field_wrap",debit={"before":carries-used,"after":carries-used-1});used+=1;continue
                if foe==boss.ID:
                    phase=boss.number(s["enemyHp"]);action="dodge" if intent=="heavy" else "guard" if s["stamina"]<16 or (phase==2 and intent=="brace" and load["damageType"]!="pierce") else "heavy" if phase==3 and intent=="brace" else "attack"
                else:action=decision(foe,s,board,adaptive=True)
            else:
                if s["hp"]<=55 and (opened or intent=="rest") and "field_wrap" in allowed:action="field_wrap";used+=1
                elif real_hunt:action=decision(foe,s,board,adaptive=True)
                elif opened or intent=="rest":action="heavy" if "heavy" in allowed else "attack"
                else:action=DEFENSE[intent]
            if action not in allowed:action="guard"
            s=engine.advance(s,action)
        assert s["status"]!="active"
        self.count["med_used"]+=used
        for i in [x for x in char.items if x.template_code=="field_wrap" and x.quantity>0][:used]:await self.db.delete(i)
        cond=s.get("condition",s.get("gearCondition",{}))
        wp=self.slot("MAIN_HAND")
        if wp and cond.get("weapon") is not None:
            new=min(wp.durability,(wp.max_durability*cond["weapon"]+99)//100)
            wp.durability=new
        for p in load["armor"]:
            i=self.slot(p["slot"])
            if i and p["protection"]:
                pct=cond.get("armorPieces",{}).get(p["slot"],p["condition"])
                i.durability=min(i.durability,(i.max_durability*pct+99)//100)
        char.hp=max(1,s["hp"]);char.stamina=s["stamina"]
        if s["status"]=="defeat":
            mark={life153.MARK:True}
            await life153.defeat(self.db,char,self.raw,mark,key=f"sim:fight:{self.n}",encounter=life153.foe_class(foe,boss.ID if is_mire else ridge.BOSS),place="model",cause=foe,items=char.items)
            self.count["defeat"]+=1;self.raw["recover_until"]=self.now+surv.rules["recovery_seconds"]
        if s["status"]=="retreated":self.count["battle_retreat"]+=1
        if real_hunt:await self.reward_hunt(foe,s["status"])
        else:
            if s["status"]=="victory":
                self.count["story_wins"]+=1
                if foe in mire063.VICTORY_LOOT:
                    code=mire063.VICTORY_LOOT[foe]
                    await surv.grant_item_to_character(self.db,char.id,char.hut_id,code,"RESOURCE",1)
                    self.gained[code]+=1
        await self.db.commit()
        return s["status"]
    async def reward_hunt(self,foe,status):
        for row in hunt.cap_receipt(foe,status):
            await surv.grant_item_to_character(self.db,self.char.id,self.char.hut_id,row["code"],"RESOURCE",row["quantity"],row["name"]);self.gained[row["code"]]+=row["quantity"]
        if status=="victory":
            self.count["hunt_wins"]+=1
            attempt={"enemy":foe,equipment160.KEY:True}
            drop=await trophy.settle(self.db,self.char,self.raw,attempt,status)
            if drop:
                self.gained[drop["code"]]+=1;self.count["trophies"]+=1
                if earned:=await equipment160.settle_hunt(self.db,self.char,self.raw,attempt,drop):
                    self.foundgear[earned["variant"]]+=1
                    if self.style in {"hunter","optimal","explorer","crafter"}:
                        new=next(i for i in self.char.items if (i.genetics or {}).get(equipment160.KEY)==earned["variant"])
                        await service.CraftingService.toggle_equip_item(self.db,self.char.user_id,new.id,True)
        if status not in {"found","victory"}:self.count["empty"]+=1
        await self.db.commit()
    async def story(self):
        # Conditional encounter track, NOT full story API: prerequisite first legal road,
        # real mandatory fight wins. Assume intervening narrative choices/report complete.
        foes=[MIRE[0],boss.ID,"slope_wolf",ridge.BOSS]
        foe=foes[self.chapter]
        if self.chapter==0:foe="bog_wraith"
        if await self.battle(foe,False)!="victory":return
        self.chapter+=1
        if self.chapter==2:
            self.raw[mire063.KEY]={"status":"complete","atHut":True,"rewardStatus":"granted","readyForNext":True,"defeated":[mire063.BOSS],"decision":"restore"}
            self.mire_boss_trip=self.n
            await surv.grant_item_to_character(self.db,self.char.id,self.char.hut_id,mire063.TROPHY["code"],"QUEST",1,mire063.TROPHY["name"])
            self.gained[mire063.TROPHY["code"]]+=1
        elif self.chapter==4:
            self.raw[ridge067.KEY]={"step":"complete","bossDefeated":True,"rewardGranted":True,"away":False,"choice":"beacon"}
            self.ridge_boss_trip=self.n
            await surv.grant_item_to_character(self.db,self.char.id,self.char.hut_id,ridge067.TROPHY["code"],"QUEST",1,ridge067.TROPHY["name"])
            self.gained[ridge067.TROPHY["code"]]+=1
    def snapshot(self):
        held=self.stock()
        return {"count":dict(self.count),"stock":dict(held),"crafted":dict(self.crafted),"foundgear":dict(self.foundgear),"gained":dict(self.gained),
            "craft_cost":dict(self.craft_cost),"repair_cost":dict(self.repair_cost),"field_cost":dict(self.field_cost),
            "boss_trip":self.mire_boss_trip,"ridge_trip":self.ridge_boss_trip,"road_count":self.raw.get("road_count",0),
            "unlocked_tiers":max([r["tier"] for r in expd.regions if not expd.lock(self.raw,r) and expd.prepared(self.char.items,r["tier"])],default=0),
            "usable_gear":sum(i.category in GEAR and i.durability>0 for i in self.char.items),
            "sparks":sparks153.public(self.raw,now=self.now)["sparks"],
            "time_seconds":self.now-START}
    async def run(self):
        results={}
        for self.n in range(1,101):
            random.seed(self.seed*1000003+self.n)
            self.now+=21600
            if sparks153.public(self.raw,now=self.now)["spirit"]:
                due=sparks153.public(self.raw,now=self.now)["returnAt"]
                self.now=max(self.now,due)
                updated,res=sparks153.resurrect(self.raw,now=self.now)
                self.raw.update(updated)
                self.count["resurrect"]+=int(res["applied"])
            self.char.hp=max(1,self.char.hp)
            surv.rest(self.char,self.raw,self.now)
            if self.char.status==CharacterStatus.INFIRMARY:self.char.status=CharacterStatus.IDLE
            self.char.room_location="izba"
            before_ids={i.id:i.durability for i in self.char.items if i.durability>0 and i.category in GEAR}
            pre=self.stock()
            await self.preparation()
            await self.db.commit()
            # Only compare combat durability after preparation and count new breakages.
            active={i.id:i.durability for i in self.char.items if i.durability>0 and i.category in GEAR}
            self.raw.pop("return_summary",None)
            inv=self.stock()
            gate=self.raw.get("road_count",0)>0 and self.n>=8 and self.chapter<4 and self.n%self.p.story_each==0
            # Prioritize prepared chapter attempts for cautious/expert; other characters may gamble.
            if gate and self.style not in {"novice","ignore_repair"}:
                w=self.slot("MAIN_HAND")
                gate=bool(w and w.durability>=min(20,w.max_durability)) and (self.chapter not in (1,3) or (self.slot("BODY") and self.slot("BODY").durability>=10 and self.consumables()["field_wrap"]>=2))
                if not gate:self.count["blocked_prepare"]+=1
            allowed=hunt.availability(self.raw,URL)
            foes=[f for f,region in hunt.REGIONS.items() if allowed[region]]
            if gate:
                await self.story()
            elif foes and self.n%self.p.hunt_each==0:
                # Choose a real enemy known to be open; target a material in demand when possible.
                weights=self.weights()
                f=foes[(self.n//2)%len(foes)] if self.style=="hunter" else max(foes,key=lambda f:weights.get(hunt.REWARDS[f][0],1)+random.random())
                await self.battle(f,True)
            elif self.n%self.p.road_each==0 or self.raw.get("road_count",0)==0:
                await self.road()
            else:await self.shallow()
            self.count["broken"]+=sum(i.id in active and i.durability<=0 for i in self.char.items)
            self.count["wear"]+=sum(active[i.id]-i.durability for i in self.char.items if i.id in active and active[i.id]>i.durability)
            # Actual paid costs inside the outing, net of grants; also record journey-specific spends separately.
            # Exact field costs are captured by the actual domain debit wrappers.
            self.raw["rest"]=self.now;self.raw["rest_s"]=0;self.raw["rest_h"]=0
            if self.n in CUTS:results[self.n]=self.snapshot()
        return results

async def mock_load(*args,**kwargs):return CURRENT.char,{"cellar_1":CURRENT.room}
async def mock_sync(*args,**kwargs):return args[2] if len(args)>2 else {}
async def noop(*args,**kwargs):pass
native_spend=expd.spend
native_consume=surv.consume
native_lose=surv.lose
async def field_spend(db,items,costs,**kwargs):
    before=workshop125.counted(items)
    res=await native_spend(db,items,costs,**kwargs)
    CURRENT.field_cost.update(before-workshop125.counted(items))
    return res
async def field_consume(db,items,supplies,optional=False,**kwargs):
    before=workshop125.counted(items)
    res=await native_consume(db,items,supplies,optional,**kwargs)
    delta=before-workshop125.counted(items)
    CURRENT.field_cost.update(delta)
    if optional:CURRENT.count["supply_loss"]+=sum(delta.values())
    return res
def field_lose(bag,ratio):
    n=native_lose(bag,ratio)
    CURRENT.count["loot_lost_choices"]+=n
    return n
async def publish(event):
    c=CURRENT.char
    gain=0;cfg=game_data_manager.current.balance
    ex=cfg.crafting.skill_exp
    if isinstance(event,ItemCrafted):gain=ex.craft_success_base+ex.recipe_discovered_bonus*event.is_new_discovery
    elif isinstance(event,CraftFailed):gain=ex.craft_fail_base
    elif isinstance(event,ItemSalvaged):gain=ex.salvage_base+ex.recipe_discovered_bonus*bool(event.discovered_recipe)
    if gain:
        old=c.skills.get("crafting",{}).get("exp",0)
        n=old+gain;c.skills["crafting"]={"exp":n,"level":handlers._compute_level_from_exp(n,cfg.character.min_skill_level,cfg.character.max_skill_level)}

def summarize(data):
    rows=[]
    for style,snapshots in data.items():
        for horizon in CUTS:
            samples=[v[horizon] for v in snapshots]
            def stat(values):
                v=sorted(values);n=len(v);return {"median":statistics.median(v),"p10":v[int(.1*(n-1))],"p90":v[int(.9*(n-1))],"min":v[0],"max":v[-1]}
            def fields(k):
                keys=set().union(*(s[k] for s in samples))
                return {i:stat([s[k].get(i,0) for s in samples]) for i in sorted(keys)}
            totals={k:stat([sum(s[k].values()) for s in samples]) for k in ("stock","crafted","foundgear","gained","craft_cost","repair_cost","field_cost")}
            row=dict(style=style,horizon=horizon,samples=len(samples),counts=fields("count"),totals=totals,
                residual=fields("stock"),crafted=fields("crafted"),acquired=fields("gained"),spentCraft=fields("craft_cost"),spentRepair=fields("repair_cost"),
                progression={k:stat([s[k] for s in samples]) for k in ("road_count","unlocked_tiers","usable_gear","sparks","time_seconds")})
            for k in ("boss_trip","ridge_trip"):
                wins=[s[k] for s in samples if s[k] is not None]
                row["progression"][k]={"completed":len(wins),"when_completed":stat(wins) if wins else None}
            rows.append(row)
    return rows

async def main():
    global CURRENT
    p=argparse.ArgumentParser();p.add_argument("--runs",type=int,default=12);p.add_argument("--out",required=True,type=Path);p.add_argument("--styles",nargs="*",choices=list(POLICIES));a=p.parse_args()
    for key,value in dict(app_env="development",mire063_mode="on",enable_ridge067=True,enable_gear160=True,enable_equipment160=True,enable_preparation166=True,five_sparks153_enabled=True,enable_adventure164=True).items():setattr(settings,key,value)
    await game_data_manager.reload(trigger="economy167-model")
    data={}
    with patch.object(service.CraftingService,"_load_char_with_rooms",mock_load),patch.object(craft_api,"_with_hut_sync",mock_sync),patch.object(service.event_bus,"publish",publish),patch.object(life153.time,"time",lambda:CURRENT.now if CURRENT else START),patch.object(life153,"randbelow",random.randrange),patch.object(equipment160,"randbelow",random.randrange),patch.object(trophy,"roll_percent",lambda:random.randrange(100)),patch.object(legacy155,"publish_death",noop),patch.object(chronicle158,"record",noop),patch.object(mire146,"RNG",random),patch.object(expd,"spend",field_spend),patch.object(surv,"consume",field_consume),patch.object(surv,"lose",field_lose):
        for style in a.styles or POLICIES:
            data[style]=[]
            for seed in range(167001,167001+a.runs):
                CURRENT=Hero(style,seed)
                data[style].append(await CURRENT.run())
            print(style,"ok",flush=True)
    a.out.write_text(json.dumps({"schema":1,"source":"native-domain-memory-adapter","seeds":list(range(167001,167001+a.runs)),"horizons":CUTS,"rows":summarize(data)},ensure_ascii=False,separators=(",",":"))+"\n")
if __name__=="__main__":asyncio.run(main())
