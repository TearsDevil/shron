"""Offline balance exercise. Run with backend on PYTHONPATH. No game database."""
import asyncio
import random
from types import SimpleNamespace as Obj
from unittest.mock import AsyncMock, patch

from app.domains.world import survival as s


async def run(hp, stamina, equipped, cautious, count=2000, prepared=False):
    random.seed(420)
    defeats = injuries = retreats = turns = rewards = 0
    repairs = 0
    for n in range(count):
        hero = Obj(id=1,hut_id=1,hp=hp,max_hp=100,stamina=stamina,max_stamina=100,
                   biography_log=[],traits={"CAUTIOUS":4,"SEER":3,"DARING":3} if prepared else {})
        items = [Obj(template_code=k,quantity=6 if prepared else 0,category=s.ItemCategory.RESOURCE,
                     equipped_slot=None) for k in ("bast","dry_branch")]
        if equipped:
            items.append(Obj(template_code="knotted_cudgel",category=s.ItemCategory.WEAPON,
                             genetics={"stats":{"dmg_max":15}},durability=35,equipped_slot="WEAPON"))
            items.append(Obj(template_code="hide_coat",category=s.ItemCategory.ARMOR,
                             genetics={"stats":{"armor":5}},durability=38,equipped_slot="BODY"))
        edge = dict(area=list(s.areas)[n%4],phase="night" if n%8<4 else "day",bag={},visited=[],
                    stock=s.stock(items),sick=False)
        raw = {}
        with patch.object(s,"inventory",AsyncMock(return_value=items)):
            for _ in range(5):
                events = s.pool(raw,edge,hero.stamina-3)
                if not events:
                    break
                event = random.choices(events,weights=[e["weight"]*(2 if e["id"] in s.stages else 1) for e in events])[0]
                edge["event"]=event["id"]
                edge["visited"].append(event["id"])
                hero.stamina-=3
                choices=[c for c in event["choices"] if s.cost(edge,c)<=hero.stamina and
                         all(edge["stock"][k]>=v for k,v in c["action_cost"].get("supplies",{}).items())]
                if cautious:
                    choices=[c for c in choices if all(o.get("wound",{}).get("hp_loss",0)<hero.hp for o in c["possible_outcomes"])]
                if not choices:
                    retreats+=1
                    break
                choice=random.choice(choices)
                turns+=1
                hero.stamina-=s.cost(edge,choice)
                before=hero.hp
                await s.resolve(None,hero,raw,edge,choice)
                injuries+=hero.hp<before
                if raw.get("recover_until"):
                    defeats+=1
                    break
        if equipped:
            repairs += 2*(35-items[2].durability)/35 + 2*(38-items[3].durability)/38
        rewards+=sum(i["qty"] for i in edge["bag"].values())
    print(hp,stamina,equipped,prepared,cautious,count,turns,injuries,defeats,retreats,round(rewards/count,2),round(repairs/count,2),round((rewards-repairs)/count,2))
    assert not cautious or not defeats


async def main():
    with patch.object(s,"grant_item_to_character",AsyncMock()):
        for stats in [(20,38,False),(55,65,False),(95,95,False),(95,95,True)]:
            for safe in (False,True):
                await run(*stats,safe)
        for safe in (False, True):
            await run(95,95,True,safe,prepared=True)
    for successes in (0,1,2):
        hero = Obj(skills={})
        ranks = []
        for day in range(1,31):
            s.mastery.train(hero,"carpenter",s.mastery.rules["craft_xp"])
            for _ in range(successes):
                s.mastery.train(hero,"carpenter",s.mastery.rules["trip_xp"])
            if day in (3,7,12,18,24,30):
                ranks.append(s.mastery.level(s.mastery.experience(hero,"carpenter")))
        print("30d", successes, ranks)
        assert ranks == sorted(ranks) and 7 <= ranks[-1] <= 10


if __name__=="__main__":
    asyncio.run(main())
