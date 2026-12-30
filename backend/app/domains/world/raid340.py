"""A separately gated yard entry to the *one* native Fate201 tale and inventory.
All combat damage, wear, defeat, surrender and restitution use Fate200/201.
No road is fabricated and nothing runs as an offline job.
"""
from copy import deepcopy
import time
from sqlalchemy import text
from app.core.config import settings
from app.models.game import CharacterStatus
from app.domains.world import fate201, fate200, custody201, life153, bread336
ROOT="RAID340_01"
WAIT="RAID340_02"
WIN="END_RAID340_WON"
ESCAPE="END_RAID340_ESCAPE"
KEY="yardRaid335"
def enabled():
    return settings.enable_raid340 and settings.enable_yard335 and settings.enable_custody286 and fate201.enabled() and life153.enabled() and settings.app_env in ("development","test","staging")
def extend(data):
    def out(id,txt,fx,*,next=None,end=None,when=None,priority=0):
        o={"id":id,"priority":priority,"weight":1,"result_text":txt,"effects":fx,"xp":0}
        o["next_scene" if next else "ending_id"]=next or end
        if when:o["when"]=when
        return o
    def fx(t,**v):return {"type":t,**v}
    def c(id,label,*outcomes):return {"id":id,"label":label,"outcomes":list(outcomes)}
    def s(id,title,prose,*choices):return {"id":id,"title":title,"text":prose,"location":"Двор Схрона","art":"ART204_01_SMOKE_ROAD.jpg","choices":list(choices)}
    retreat=c("R340_RETREAT","Отойти за ограду",out("O_R340_RETREAT","Ты отступил. Оружие и припасы остались при тебе.",[],end=ESCAPE))
    surrender=c("R340_SURRENDER","Положить оружие и сдаться",out("O_R340_SURRENDER","Тебя связывают и ведут к хлебной клетке. Вещи заносят в опись.",[fx("capture")],next=bread336.ROOT))
    scene=s(ROOT,"Вежливые люди","У подсвеченной калитки двое бросаются вперёд, а третий ждёт у повозки. За спиной слышны шаги тех, кого ещё можно вывести.",c("R340_STAND","Удержать проход",
        out("O_R340_FALL","Ноги подкашиваются от удара. Никто не успевает затянуть верёвку.",[fx("death",encounter="story")],end="END_DEATH",priority=100,when={"any":[{"lte":["state.hp",12]},{"eq":["state.heavy_wound",True]}]}),
        out("O_R340_WIN","Ты сбил оружие ближнего и удержал проход. Остальные подняли раненого и отступили.",[fx("stamina",delta=-9),fx("wear",slot="MAIN_HAND",amount=3)],end=WIN,priority=70,when={"all":[{"eq":["gear.weapon_worn",True]},{"gte":["state.stamina",12]},{"any":[{"gte":["stat.strength",8]},{"eq":["gear.shield",True]},{"gte":["gear.armor_rating",7]}]}]}),
        out("O_R340_PUSH","Тебя оттесняют. Удар приходится по руке; у калитки ещё есть проход.",[fx("hp",delta=-18),fx("stamina",delta=-8),fx("wound",delta=1)],next=WAIT)),surrender,retreat)
    # IDs globally unique across the unchanged native catalogue.
    wait=s(WAIT,"Положение изменилось","Тебя прижали к ограде. Силы на исходе.",c("R340_WAIT_SURRENDER","Сдаться",out("O_R340_WAIT_SURRENDER","Стражи связывают тебя. Вещи заносят в опись.",[fx("capture")],next=bread336.ROOT)),c("R340_WAIT_RETREAT","Уйти, пока дорога свободна",out("O_R340_WAIT_RETREAT","Ты покинул двор с раной, но без нового ареста.",[],end=ESCAPE)))
    ends=[{"id":k,"title":title,"description":desc,"success":False,"category":"survival","xpEligible":False} for k,title,desc in ((WIN,"Двор отстояли","Наёмники ушли; исход внесён в личную запись."),(ESCAPE,"Отступление","Ты вышел из столкновения."))]
    return {**data,"raid340_root":ROOT,"scenes":[*data["scenes"],scene,wait],"endings":[*data["endings"],*ends]}
async def enter(db,char,raw,surrender):
    from app.domains.world import coop156,survival
    from app.domains.combat import coop_battle157
    if not enabled() or char.hp<=0 or char.status!=CharacterStatus.IDLE or raw.get("bed_sleep_until") or raw.get("edge") or life153.spirit(raw) or survival.recovery(raw) or fate201.away(raw):
        fate201.fail("Сначала герой должен быть свободен и в сознании.")
    fate201.secret()
    state=await fate201.read_state(db,char,lock=True)
    if fate201.active(state.get("run")):fate201.fail("Сначала заверши текущее предание")
    for table,lookup in (("shron_coop_actor156",coop156.actor_live),("shron_coop_battle_actor157",coop_battle157.actor_live)):
        if await db.scalar(text(f"SELECT to_regclass('public.{table}') IS NOT NULL")):
            actor=await lookup(db,char.id)
            if actor and actor["expires_at"]>int(time.time()):fate201.fail("Сначала заверши совместное дело")
    state,_=fate201.select_story(state,fate201.STORY)
    held=await custody201.load_custody(db,char,lock=True)
    items=await custody201.owned_items_for_custody(db,char,lock=True)
    run=fate201.init_run(char,state.get("run"),held,fate201.STORY)
    run.update(stage=bread336.ROOT if surrender else ROOT,ending=None,observed=[],bag={})
    run["custodyOrigin286"]={"story":bread336.STORY,"choice":"RAID340","stage":"B08","revision":raw.get("revision",0)+1,"raid340":True}
    prior=state.get("run")
    if prior and prior.get("ending"):run["custodyOrigin286"]["savedWolf321"]=fate201.stored_run(prior)
    if surrender:
        count=fate200.capture_items(char,run,items)
        await custody201.sync_custody(db,char,items,run["custody"])
        run["observed"]=[{"label":"Острог","text":f"Изъято вещей и стопок: {count}."}]
    raw[KEY]["phase"]="native";raw[KEY]["result"]=""
    char.narrative=raw;char.status=CharacterStatus.EXPEDITION
    state["revision"]+=1
    await fate201.save_state(db,char,state,run)
    return "Открой продолжающееся предание." if not surrender else "Тебя ведут в острог. Опись доступна."
def collect(raw,run):
    origin=run.get("custodyOrigin286") or {}
    if not origin.get("raid340"):return
    raid=raw.get(KEY)
    if not raid:return
    # Actual capture creates a continuation only when a distinct story did not
    # previously begin or finish. No retroactive reset of the free route.
    if run.get("captivity")=="held":
        ledger=raw.setdefault(bread336.STATE,{})
        if bread336.STORY not in ledger:
            ledger[bread336.STORY]={"stage":"B08","flags":["FLAG_ARREST"],"decisions":[],"endings":[],"rewarded":False,
                                  "firstSeenAt":int(time.time()),"bread336":True}
    if not fate201.active(run):
        raid["phase"]="done";raid["ending"]=run["ending"]
        raid["result"]="Нападение окончилось. Исход и судьба вещей отмечены в предании."
