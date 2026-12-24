"""Disposable signed actors; completed pre-existing quests/open rooms only,
never production data. All route/combat/outfit commands use the real API.
"""
import asyncio,json,sys,time
from uuid import UUID
from sqlalchemy import select,delete
from app.core.config import settings
from app.core.database import AsyncSessionLocal,engine
from app.domains.world import mire063,ridge067,floor172,grave173,floor174,memory175,floor176,survival
from app.domains.world.navigation_030 import LIVING_IZBA_NAVMESH
from app.models.game import Character,CharacterGender,CharacterStatus,Hut,HutRoom,Item,ItemCategory,ItemRarity,User
from app.domains.hut.service import DEFAULT_ROOMS_ORDER,compute_msk_cycle

assert settings.app_env=="development" and settings.bot_token=="123456:LOCAL_TEST_BOT"
assert engine.url.host=="127.0.0.1" and engine.url.database=="shron_mire063_ridge067" and not engine.url.query
mode=sys.argv[1]
assert mode in {"travel","room","baseline"}
actors=json.loads(sys.argv[2]);assert 1<=len(actors)<=3
presets={"preset_m_wanderer_0","preset_f_scout_0","preset_m_hunter_0","preset_f_fisher_0","preset_f_herbalist_0","preset_f_craftsman_0","preset_m_guardsman_0","preset_m_fisherman_0","preset_f_leatherworker_0"}
async def main():
    async with AsyncSessionLocal() as db:
        phase,day,_=compute_msk_cycle()
        house=Hut(name="Изба QA182",phase=phase,day_number=day,season_chapter=1,door_hp=100,
                 door_max_hp=250,tunnel_level=1,shared_storage={},peddler_stock={},world_flags={})
        db.add(house);await db.flush()
        for code in DEFAULT_ROOMS_ORDER:
            stations={"workbench":2} if code=="cellar_1" else {"forge174_restored":True} if code=="smeltery_3" else {}
            db.add(HutRoom(hut_id=house.id,room_code=code,is_unlocked=code in {"cellar_1","butchery_2","smeltery_3","herbalist_4"},unlock_progress={},stations=stations))
        result=[]
        recipes=json.loads((settings.game_data_dir/"recipes_riddles.json").read_text())["recipes"]
        for i,a in enumerate(actors):
            assert 1825000000<=a["tg"]<1826000000 and a["preset"] in presets
            c=await db.scalar(select(Character).join(User,User.id==Character.user_id).where(Character.id==UUID(a["id"]),User.tg_id==a["tg"]))
            assert c and c.onboarding_step==0
            c.hut_id=house.id;c.onboarding_step=5;c.customization_completed=True
            c.gender=CharacterGender.FEMALE if a["preset"].startswith("preset_f") else CharacterGender.MALE
            c.name=["Яромир","Ива","Велина"][i]
            c.appearance={**(c.appearance or {}),"preset":a["preset"]}
            c.avatar_variant=3
            c.hp=c.max_hp;c.stamina=c.max_stamina;c.traits={};c.has_chill=False;c.status=CharacterStatus.IDLE
            p=((241,712),(416,753),(185,765))[i]
            assert LIVING_IZBA_NAVMESH.is_point_walkable(p)
            c.room_location="izba";c.pos_x=p[0]/540;c.pos_y=p[1]/960
            raw={"version":"0.3.0","resident":True,"room":"izba","position":list(p),"road_count":8,
                "revision":0,"rest":int(time.time()),"narrative":{"chapter_completed":True,"active_stage":8,
                "completed_stages":list(range(1,9)),"server_flags":["first_night_survived","hatch_unlocked"]}}
            if mode!="travel":
                decision="restore" if i==0 else "burn"
                ridge=ridge067.initial(decision);ridge.update(step="complete",choice="silent",bossDefeated=True,rewardGranted=True,revision=68)
                raw.update({"mire060":{"state":"goal","attempt":1,"clue":True,"outcome":"A_FULL","receipt":{"mireOutcome":"A_FULL"}},
                    mire063.KEY:{**mire063.initial(),"readyForNext":True,"atHut":True,"status":"complete",
                    "decision":decision,"defeated":[mire063.BOSS],"rewardStatus":"granted","clues":list(mire063.REQUIRED)},
                    ridge067.KEY:ridge,floor172.KEY:{"briefed":True,"marked":True,"visited":True,"ledger":True,"decision":"preserve","reported":True}})
                grave=grave173.initial(raw);grave.update(step="complete",rewarded=True,smelteryRight=True,ending="open",completedStages=list(grave173.scenes()),revision=15)
                raw[grave173.KEY]=grave
                raw[floor174.KEY]={**{k:True for k in floor174.FLAGS},"decision":"keep"}
                mem=memory175.initial(raw);mem.update(step="complete",ending="share",rewarded=True,herbalistRight=True,away=False,completedStages=list(memory175.scenes()))
                raw[memory175.KEY]=mem
                raw[floor176.KEY]={**{k:True for k in floor176.FLAGS},"decision":"trust"}
            else:
                event="PROP_042_EVT_OE_01"
                others=[k for k,e in survival.catalog.items() if e["location"]=="overgrown_edge" and k!=event]
                raw["recent"]=[others,others,others]
            c.narrative=raw
            await db.execute(delete(Item).where(Item.owner_char_id==c.id))
            worn={"ember_brand":"MAIN_HAND","hide_coat":"BODY","bark_buckler":"OFF_HAND","marsh_boots":"BOOTS",
                "ridge_wind_cloak":"CLOAK","rawhide_satchel":"BACK","smith_hammer":"BELT","amber_ward_talisman":"NECK","forest_snare":"TRAP"}
            for code,slot in worn.items():
                rec=recipes.get(code,{"name":"Ветровая накидка","category":"ARMOR","base_durability":100,"base_stats":{}})
                genes={"custom_name":rec["name"],"stats":rec["base_stats"]}
                if code=="ridge_wind_cloak":genes["ridgeCraft"]=True
                db.add(Item(hut_id=c.hut_id,owner_char_id=c.id,template_code=code,category=ItemCategory(rec["category"]),
                      rarity=ItemRarity.COMMON,quantity=1,durability=rec["base_durability"],max_durability=rec["base_durability"],
                      quality_score=80,genetics=genes,equipped_slot=slot))
            # Bag only and broken equipped row must not render as if worn.
            rec=recipes["hunter_spear"]
            db.add(Item(hut_id=c.hut_id,owner_char_id=c.id,template_code="hunter_spear",category=ItemCategory.WEAPON,
                  quantity=1,durability=rec["base_durability"],max_durability=rec["base_durability"],quality_score=80,
                  rarity=ItemRarity.COMMON,genetics={"custom_name":rec["name"],"stats":rec["base_stats"]}))
            result.append({"id":str(c.id),"preset":a["preset"],"name":c.name})
        await db.commit()
    await engine.dispose()
    print(json.dumps(result,ensure_ascii=False))
asyncio.run(main())
