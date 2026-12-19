import asyncio,os,sys,time
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker,create_async_engine
from app.models.game import Character,CharacterStatus,HutRoom
from app.domains.world import ridge067
from app.domains.world.mire063 import initial,KEY,BOSS,REQUIRED,EPISODES
async def main():
 url=os.environ["DATABASE_URL"]
 parsed=make_url(url)
 if not (parsed.drivername=="postgresql+asyncpg" and parsed.host=="127.0.0.1" and not parsed.query
         and parsed.database=="shron_mire063_ridge067"
         and os.environ.get("APP_ENV")=="development"
         and os.environ.get("ENABLE_VOICES072")=="true"
         and os.environ.get("BOT_TOKEN")=="123456:LOCAL_TEST_BOT"):
  raise SystemExit("Only a fresh signed character in a named disposable loopback database")
 engine=create_async_engine(url)
 async with async_sessionmaker(engine)() as db:
  c=await db.get(Character,UUID(sys.argv[1]))
  if c is None or c.onboarding_step!=0:
   raise SystemExit("Only a freshly created disposable fixture character")
  c.customization_completed=True
  c.onboarding_step=5
  c.appearance={**c.appearance,"preset":"preset_f_herbalist_0"}
  c.narrative={"version":"0.3.0","resident":True,"room":"izba","road_count":2,"rest":int(time.time()),"narrative":{"chapter_completed":True,"active_stage":8,"completed_stages":list(range(1,9)),"server_flags":["first_night_survived","workbench_inspected","first_weapon_equipped"]},"mire060":{"state":"goal","attempt":1,"clue":True,"outcome":"A_FULL","receipt":{"mireOutcome":"A_FULL"}}}
  room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==c.hut_id,HutRoom.room_code=="cellar_1"))
  assert room is not None
  room.is_unlocked=True
  if len(sys.argv)>2:
   mire=initial()
   if sys.argv[2]=="warning":
    c.status=CharacterStatus.EXPEDITION
    mire.update(discovered=True, atHut=False, status="prepare", activeEnemy=BOSS, episode="sluice",
                clues=sorted(REQUIRED), defeated=["bog_wraith"], visited=list(EPISODES))
   elif sys.argv[2]=="return": mire.update(discovered=True,atHut=True,status="complete",defeated=[BOSS])
   elif sys.argv[2]=="witness":
    mire.update(discovered=True,atHut=True,status="complete",defeated=[BOSS],decision="restore",readyForNext=True)
    ridge=ridge067.initial("restore")
    ridge.update(step="complete",clues=["watch_ledger"],bossDefeated=True)
    c.narrative={**c.narrative,ridge067.KEY:ridge}
   else: raise ValueError(sys.argv[2])
   c.narrative={**c.narrative,KEY:mire}
  await db.commit()
 await engine.dispose()
asyncio.run(main())
