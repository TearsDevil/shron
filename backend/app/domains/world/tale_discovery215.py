"""One small roadside invitation through existing asides129 and native receipts.

A heard invitation is a persistent personal fact, never a started adventure.
No travel settlement, rewards, resources, experience, RNG, or new storage.
"""
from app.core.config import settings

KEY = "taleDiscovery215"
PREFIX = "tale215_"
STORY = "big_tale_discovery215"
STORY_LABEL = "Слухи и встречи на дорогах"
WOLF = "ADV_200_WOLFSKINS"
FERRY = "ADV_209_FERRY"
FUNERAL = "ADV_212_FUNERAL"
MAP = "ADV_212_MAP"
ORDER = (WOLF, FERRY, FUNERAL, MAP)


def _row(i, story, region, label, title, description, hear, result, summary):
    return dict(id=PREFIX+i, story=story, region=region, label=label, title=title,
                description=description, choices=[
                    dict(id="hear", label=hear, result=result),
                    dict(id="pass", label="Попрощаться и продолжить дорогу",
                         result="Ты оставляешь разговор на другой раз и продолжаешь путь.")
                ], summary=summary)


ROWS = (
    _row("woods_bell", WOLF, "REG_045_BLACKWOODS", "Остановиться у дыма над просекой",
         "Колокол и дым", "На просеке путник смотрит, как над деревьями стелется дым. "
         "Издалека дважды ударил колокол. «Деревня там, за старым трактом. Не знаю, "
         "кто ещё остался в домах», — говорит он.",
         "Расспросить о деревне за трактом",
         "Путник называет это дело «Люди в волчьих шкурах» и рассказывает, как найти просеку. "
         "Ты запоминаешь дорогу. У очага можно будет подготовиться и отправиться туда отдельно.",
         "За старым трактом горит деревня. Издалека слышен колокол."),
    _row("mire_oar", FERRY, "REG_045_ROTTEN_MIRE", "Окликнуть старика у переправы",
         "Просмолённое весло", "Седой лодочник выносит на тропу просмолённое весло. «Мирон», — "
         "представляется он. В сторону старой пристани тянется мокрый след. "
         "Старик говорит, что обратным ходом по реке теперь редко возвращаются.",
         "Расспросить Мирона о старой пристани",
         "Мирон рассказывает, где причал и откуда начинать «Обратный перевоз». "
         "Ты запоминаешь место: можно снарядиться у очага и вернуться.",
         "Седой лодочник знает старую пристань. Обратный ход по реке вызывает у него тревогу."),
    _row("grave_cart", FUNERAL, "REG_045_ABANDONED_GRAVEYARD", "Присмотреться к повозке у ограды",
         "Гроб на телеге", "У ограды погоста Феликс поднимает закрытую крышку пустого гроба. "
         "«Наняли лежать, — объясняет он, — а по бумагам платить должны больше, чем живому». "
         "Он показывает на дорожку к часовне.",
         "Расспросить Феликса о найме",
         "Феликс смеётся: «Покойник по найму. Если захочешь посмотреть, кто меня нанял, "
         "ищи старую часовню». Ты запоминаешь место для следующего похода.",
         "У старой часовни необычная погребальная служба. Феликс нанялся за плату."),
    _row("woods_map", MAP, "REG_045_BLACKWOODS", "Ответить на оклик из-за ели",
         "Путник и клочок карты", "Из-за ели выглядывает Феликс, прижимая к груди свёрнутый лист. "
         "«Не бойся. Я только посмотрел на карту, а теперь слишком многие хотят посмотреть туда же». "
         "На сырой земле видна протоптанная тропа.",
         "Расспросить Феликса о тропе",
         "Феликс называет дело «Я только посмотреть» и объясняет, как найти ель у развилки. "
         "Ты запоминаешь тропу; к ней можно вернуться после подготовки у очага.",
         "Феликс разыскал некую карту. У лесной развилки его ищут другие люди."),
)

MEMORIAL = _row("grave_memory", FUNERAL, "REG_045_ABANDONED_GRAVEYARD",
                 "Подойти к пустой повозке у ограды", "Старая повозка",
                 "У старой часовни стоит пустая повозка. Посыльный говорит, что прежнего "
                 "наёмника уже нет в живых; среди оставленных вещей видел его расписку.",
                 "Узнать, где можно оставить память о Феликсе",
                 "Посыльный указывает на старую повозку и часовню. Дорогу к месту последней "
                 "встречи остаются в твоей памяти. У очага она будет записана под названием «Покойник по найму».",
                 "Старая часовня и пустая повозка: место памяти о погибшем Феликсе.")
# Repeat invitations are actual encounters, with a choice to walk on. No
# future ending names, and no living Felix shown after his confirmed death.
REPEAT_ROWS = (
    _row("repeat_wolf",WOLF,"REG_045_BLACKWOODS","Прислушаться к путнику со старой дороги",
         "Другой след","У просеки путник поправляет узел на посохе. Дым теперь тянется немного иначе. «С того тракта ещё можно услышать людские голоса. Не все туда ходят одной дорогой».",
         "Расспросить о новой тропе","Ты отмечаешь новую тропу к знакомой просеке. После возвращения к очагу можно снова приготовиться к этому пути.",""),
    _row("repeat_ferry",FERRY,"REG_045_ROTTEN_MIRE","Прислушаться у старых свай",
         "Вода сменила ход","У старого причала шатается вбитая в землю вешка. Лодочник говорит: «Вода нынче другая. На том берегу кое-что осталось недосказанным».",
         "Запомнить новый подход","Ты запоминаешь, где теперь подходит лодка. У очага можно будет приготовиться к следующей переправе.",""),
    _row("repeat_funeral",FUNERAL,"REG_045_ABANDONED_GRAVEYARD","Окликнуть Феликса у знакомой ограды",
         "Снова у часовни","Феликс крутит в руках старую дощечку: «У них опять всё не сходится. А мне-то, знаешь ли, уже хватило одного погребения».",
         "Послушать про новое дело","Ты договариваешься о встрече у часовни после возвращения в избу.",""),
    _row("repeat_map",MAP,"REG_045_BLACKWOODS","Подойти к Феликсу у развилки",
         "Зарубка не на прежнем дереве","Феликс разглядывает старый след и усмехается: «Сколько дорог, столько и долгов. Но туда теперь ведёт иная тропа».",
         "Запомнить новый путь","Ты слушаешь Феликса и запоминаешь тропу. Можно снова собраться в путь после возвращения домой.",""),
)
for _repeat in REPEAT_ROWS:
    _repeat["repeat252"]=True
BY_ID = {s["id"]: s for s in (*ROWS, MEMORIAL,*REPEAT_ROWS)}

def repeat_roll252(char,raw,region):
    # Stable one roll per actual journey, never per GET, event or refresh.
    import hashlib
    seed=f"tale-repeat252:{getattr(char,'id','')}:{raw.get('journeys',0)}:{region}"
    return int.from_bytes(hashlib.sha256(seed.encode()).digest()[:8],"big")%100



def enabled():
    return bool(settings.enable_fate215_discovery)


def known_ids(raw, state=None, run=None):
    """Old committed/archived histories are knowledge, not synthetic meetings."""
    raw = raw or {}
    record = raw.get(KEY)
    stored = record.get("known", ()) if isinstance(record, dict) else ()
    known = {k for k in stored if isinstance(k, str)} if isinstance(stored, (list, tuple)) else set()
    presence = raw.get("fate201Presence")
    if isinstance(presence, dict):
        saved = presence.get("saved")
        if isinstance(saved, (list, tuple, dict)): known.update(k for k in saved if isinstance(k, str))
        if isinstance(presence.get("story"), str): known.add(presence["story"])
    state = state or {}
    for archives in (state.get("archives"),state.get("_taleArchive209"),raw.get("_taleArchive209")):
        if isinstance(archives, dict):
            known.update(k for k,row in archives.items() if isinstance(row,dict) and row.get("story",k)==k)
    for row in (state.get("run"),run):
        if isinstance(row,dict) and row:
            # 200 predates the explicit story key; native story_id uses Wolf.
            name=row.get("story",WOLF)
            if isinstance(name,str):known.add(name)
            nested=row.get("_taleArchive209")
            if isinstance(nested,dict):
                known.update(k for k,v in nested.items() if isinstance(v,dict) and v.get("story",k)==k)
    return [k for k in ORDER if k in known]


def remember(raw, story):
    if story not in ORDER: return False
    known = known_ids(raw)
    if story in known: return False
    known.append(story)
    raw[KEY] = {"version":1,"known":[k for k in ORDER if k in known]}
    return True


def _dead(raw):
    from app.domains.world import felix212
    return felix212.read(raw)["dead"]


def _available(raw, scene):
    from app.domains.world import fate201
    story = scene["story"]
    if not enabled() or not fate201.new_tales_enabled(story):
        return False
    dead = _dead(raw)
    if scene.get("repeat252"):
        row=(raw.get("tale251") or {}).get(story,{})
        return (story in known_ids(raw) and isinstance(row,dict) and bool(row.get("run"))
                and not row.get("heard") and type(row.get("after")) is int
                and raw.get("road_count",0)+1>=row["after"]
                and not ((raw.get(fate201.PRESENCE) or {}).get("active"))
                and not (story==FERRY and raw.get(fate201.OATH))
                and fate201.remaining251(story,row,None,raw=raw))
    if story in known_ids(raw):return False
    if story == MAP and dead: return False
    if story == FUNERAL:
        return dead == (scene["id"] == MEMORIAL["id"])
    return True


def _safe(edge):
    # The existing completed event is over. No additional event, combat,
    # recovery or future arrival is skipped. Existing aside lane owns state.
    return (edge.get("asides129") and edge.get("solved",0)>0
            and not any(edge.get(k) for k in (
                "foe","encounter","scene047","scene122","stop","sideScene123",
                "roadWeatherScene130","roadSecretScene131","mireScene146","adventure164"
            )) and (edge.get("_remains155") or {}).get("status") not in {"offered","full"})


def offer(raw, edge, region, char):
    if not (_safe(edge) and char is not None and getattr(char,"hp",0)>0
            and not edge.get("roadAsideScene129") and not edge.get("asideUsed129")):
        return None
    scenes = [s for s in (*ROWS, MEMORIAL) if s["region"]==region and _available(raw,s)]
    # Rotate through still-unknown same-region encounters by actual journeys,
    # not RNG or GET requests. A refusal cannot starve the other Blackwoods tale.
    turn = raw.get("journeys",0)
    if scenes:return scenes[(turn if type(turn) is int and turn>=0 else 0)%len(scenes)]
    # Only the last safe step on a completed full regional journey qualifies.
    if not edge.get("limit") or edge["solved"]<edge["limit"]:return None
    repeat=[s for s in REPEAT_ROWS if s["region"]==region and _available(raw,s)]
    if not repeat:return None
    roll=repeat_roll252(char,raw,region)
    return repeat[roll%len(repeat)] if roll<15 else None


def current(raw, edge, region):
    scene = BY_ID.get(edge.get("roadAsideScene129"))
    return scene if scene and scene["region"]==region and _safe(edge) and _available(raw,scene) else None


def action_id(scene, choice):
    return "aside129:"+scene["id"]+":"+choice["id"]


def present(scene,raw):
    # Before actual hearing, no title or future contents of the large tale.
    from app.domains.world import felix214_art
    portrait=felix214_art.GREEN if scene["story"] in (FUNERAL,MAP) and scene["id"]!=MEMORIAL["id"] and not _dead(raw) else None
    return dict(id="EVT_215_"+scene["id"].upper(),title=scene["title"],description=scene["description"],
                **({"portrait":portrait} if portrait else {}),
                choices=[dict(id=action_id(scene,c),label=c["label"],stamina_cost=0) for c in scene["choices"]])


def choose(raw, edge, scene, action):
    from app.domains.world import survival,decision_receipt163
    choice=next((c for c in scene["choices"] if action_id(scene,c)==action),None)
    survival.check(choice is not None and _available(raw,scene),"Этот разговор завершён")
    if choice["id"]=="hear":
        if scene.get("repeat252"):
            raw["tale251"][scene["story"]]["heard"]=True
        else:remember(raw,scene["story"])
    edge.pop("roadAsideScene129",None)
    edge["notice"]=choice["result"]
    edge[decision_receipt163.PROSE]=choice["result"]
    return choice["result"]


def selected_story(raw,state,requested=None):
    """Select known title only, prioritizing an actually active/saved run.

    Caller checks existing native active-selection fence and read/replay.
    None when no knowledge; invalid explicit request raises normal 404.
    """
    from app.domains.world import fate201
    if not enabled():return requested
    known=known_ids(raw,state)
    if requested is not None:
        if requested not in known:fate201.fail("Предание пока не встречалось",404)
        return requested
    current=state.get("run") or {}
    if current.get("story") in known:return current["story"]
    return known[0] if known else None


def summary(raw,story):
    if story==FUNERAL and _dead(raw):return MEMORIAL["summary"]
    return next((s["summary"] for s in ROWS if s["story"]==story),"")


def start_hint(char,run,story):
    """Public, non-spoiling rules of access; never expose hidden outcome checks."""
    from app.domains.world import fate201, expedition, survival, life153
    from app.domains.hut.service import resident_location
    raw=char.narrative or {}
    if fate201.admission(char,run,story):return None
    if not fate201.new_tales_enabled(story) and not fate201.can_recover_felix(char,run,story) and not fate201.can_drain_oath211(char,run,story):
        return "Новые входы пока закрыты."
    if char.onboarding_step<5:return "Сначала закончи обучение у очага."
    if life153.spirit(raw):return "Вернись к живым у очага."
    if char.hp<=1 or survival.recovery(raw):return "Отдохни и восстанови здоровье."
    if story in (MAP,FUNERAL) and _dead(raw) and not fate201.can_memorial_felix(char,run,story) and not fate201.can_recover_felix(char,run,story):
        return "Эта живая встреча уже осталась в прошлом."
    region=next(r for r in expedition.regions if r["id"]==fate201.region_id(story))
    if expedition.lock(raw,region):return "Сначала заверши полный поход и вернись."
    if resident_location(char)[0]!="izba" or not resident_location(char)[1]:return "Вернись в избу, чтобы приготовиться к этому пути."
    return "Заверши текущее дело, прежде чем отправляться."
