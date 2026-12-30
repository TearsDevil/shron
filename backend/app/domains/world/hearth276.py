"""Personal chapter after the shared seal. Only the locked command writes."""
import json
from copy import deepcopy
from functools import lru_cache

from app.core.config import settings
from app.domains.world import floor172, floor176, floor194, rune193

KEY = "hearth276"
MAIL = "ADV_276_POST"
PREFIX = "floor194:account:"
FOREST = "REG_045_BLACKWOODS"
TITLE = "Вышли за водой"
ROOMS = ("izba","cellar_1","butchery_2","smeltery_3","herbalist_4","sanctum_5")
NAMES = ("Изба","Сырая клеть","Мясницкий погреб","Старая плавильня","Знахарский чулан","Запечатанное капище")
DOWN = ("hatch_stand","rune_door172","lower_hatch174","lower_hatch176","lower_hatch194")
UP = ("stairs","up2","up3","up4","up5")
MOTIVES = {
 "Вернуть близких":"В списке нет твоих близких. Теперь ты знаешь, сколь мало это значит.",
 "Раскрыть тайну Мора":"Первая запись сделана за сутки до вести о Море. Кто-то велел закрыть ворота заранее.",
 "Защитить общину":"В первой строке устава стоит «Беречь людей». Ни слова о том, с какой стороны ворот.",
}
RUNE = {
 "custodian":"По памяти ты ведёшь пальцем вдоль сохранённой метки. На изломе камня ноготь цепляет старый шов.",
 "witness":"Две ладони совпадают с твоим оттиском. Третья черта на копию не попала. Её вырезали на ребре стола.",
 "inquiry":"Там, где в описи не сходился счёт, под слоем сажи обнаруживается ещё одна черта.",
}
MAIL_TEXT = {
 "END_276_WATER":"На дужке остался след взрослой руки. В ту ночь ворота открыли ровно настолько, чтобы прошло ведро.",
 "END_276_HOME":"У рукавицы из леса кривой мизинец. Такой же след остался на камне. Мальчишка дошёл. Его не впустили.",
 "END_276_BIRDS":"Ведомость из сорочьей почты ложится между руками. Последним у ворот был мальчик с ведром.",
 "END_276_KEY":"На рисунке ключ висит со двора. Мальчишка с ведром мог войти, пока его не перевесили.",
 "END_276_TEAR":"Обрывок закрывает только половину строки. Под углём читается «Водонос, малый. Подал голос».",
 "END_276_DUTY":"Ремень снова тянет плечо. Ты помнишь строку наизусть. «Водонос, малый. На стук не отвечать».",
}
STAGES = {
 "hands":("Ладони на камне","Под левой ладонью вырезано «Вышли». Под правой — «Приняты». В последнем ряду слева пять чёрточек, справа четыре. Кто-то стёр пятую до блеска."),
 "watch":("Дежурный по тишине","Из щели выкатывается глиняный свисток. Слышно, как за аркой ставят ведро на пол. Голос из камня спрашивает совсем буднично.\n— За кого принимаешь смену?"),
 "road":("Ведомость водоносов","Внутри свистка свёрнута записка. «Второй список у лесного гонца. Жалованье ему не выдавать. Жалованья нет». Ниже кто-то приписал «И это тоже вручить под расписку»."),
 "reply":("Пятый стук","Из камня отвечает старый караульный.\n— Выбирай слова аккуратно. Напишешь «принят» — в книге он окажется дома. А за дверью тогда кто?"),
 "judgement":("Кому оставить засов","Снизу тянет дымом. За аркой слышен шёпот. Там давно ждут, что кто-нибудь с этой стороны скажет, как теперь будут встречать опоздавших."),
}
ACTIONS = {
 "hands":[
 ("trace","Втереть сажу в стёртую черту","Под чёрной полосой проявилась маленькая ладонь. Мизинец загнут. Пять раз кто-то пробовал поставить её ровно.","watch"),
 ("listen","Прижаться ухом к холодному ребру","Из камня доносится счёт. На «пять» голос срывается. Кто-то раз за разом начинает сначала.","watch")],
 "watch":[
 ("stand","Принять смену от своего имени","Под ладонью теплеет камень. Теперь дежурный знает твоё имя.","road"),
 ("ask","Спросить, сколько смен он уже простоял","— Одну. С осени. Год сказать не возьмусь. Нам календарь выдают по окончании службы.","road")],
 "reply":[
 ("name","Записать, что водонос дошёл до ворот","Пятая зарубка остаётся слева. Под ней проступают два слова — «Был здесь».","judgement"),
 ("accuse","Вписать имя того, кто держал засов","На камне проявляется имя караульного. Поверх него детским почерком выведено «Это мой отец».","judgement"),
 ("both","Свести оттиск с показанием гонца","Две разные ладони ложатся на одну зарубку. Отец с сыном стояли в одном месте по разные стороны двери.","judgement")],
 "judgement":[
 ("lamp","Поставить у ворот свет для отставших","На камне остаётся место для огня.","lamp"),
 ("guard","Сохранить засов и назначить сменщика","Внутри поворачивается тяжёлый ключ.","guard"),
 ("break","Стереть счёт, пока камень ещё тёплый","Черты исчезают одна за другой. На месте последней выступает вода.","break"),
 ("pair","Завести вторую вахту снаружи","Из-за двери в ладонь упирается тёплая ладонь. Впервые слышно два голоса сразу.","pair")],
}
ENDS = {
 "lamp":("Огонь со двора","Утром над крыльцом висит закопчённый фонарь. Снаружи к нему привязан шнурок, чтобы любой, кто дошёл, мог подать знак. Борислав долго смотрит на него.\n— И кто полезет ночью доливать масло?\nПервым лезет сам.","На ветке горит огонёк. Рядом на коре пять аккуратных точек. Дом теперь виден в обе стороны."),
 "guard":("Вахта до рассвета","Старый караульный отходит от двери. Он так и не решился открыть её. Ты оставляешь у засова свисток и вписываешь в устав одну строку. «Услышав стук, разбуди второго».","Издали дважды свистят. Ещё один свист отвечает из-за спины. На этот раз дозор не уснул."),
 "break":("Без счёта","Голоса за аркой смолкают. Удалось избавить мёртвых от переклички. Когда Борислав спрашивает, сколько человек осталось за дверью, ответить уже нечем.","В грязи отпечатались десятки следов. Пытаешься их сосчитать и всякий раз сбиваешься на пятом."),
 "pair":("С той стороны","Один человек принимает у двери, другой выходит встречать. У окна в избе остаются два мокрых ведра. На дне одного лежит глиняный свисток. Из второго кто-то тихонько свистит в ответ.","На дороге два следа рядом. Один взрослый, второй детский. На развилке оба сворачивают к дому."),
}


@lru_cache(maxsize=1)
def story():
    return json.loads((settings.game_data_dir/"road_stories_276.json").read_text(encoding="utf-8"))["stories"][0]


def mail(raw):
    pinned=(raw.get(KEY) or {}).get("testimony")
    return pinned or ((raw.get("roadStories164") or {}).get(MAIL) or {}).get("lastEnding")


def phase(raw):
    step=(raw.get(KEY) or {}).get("stage","hands")
    return "reply" if step=="road" and mail(raw) in MAIL_TEXT else step


def visible(raw):
    return settings.enable_hearth276 or KEY in raw or MAIL in (raw.get("roadStories164") or {})


def admitted(raw):
    from app.domains.world import adventure164
    return bool((settings.enable_hearth276 or KEY in raw) and floor194.enabled()
                and floor194.entitlement(raw) and adventure164.enabled())


def choices(raw):
    s=raw.get(KEY) or {}
    evidence=s.get("hands")=="trace" or mail(raw)=="END_276_KEY"
    together=s.get("reply")=="both" and s.get("watch")=="stand"
    return [x for x in ACTIONS.get(phase(raw),()) if (x[0]!="both" or evidence)
            and (x[0]!="pair" or together)]


def panel(char):
    raw=char.narrative or {}
    s=raw.get(KEY) or {}
    stage=phase(raw)
    if stage in ENDS:
        from app.domains.world import banks281
        if banks281.enabled(raw):
            return banks281.panel(char)
        title,body,_=ENDS[stage]
        from app.domains.world import provisions277
        if settings.enable_craft277:
            body+="\nУ верстака доступен рецепт «"+provisions277.LESSONS[stage][0]+"»."
    else:
        title,body=STAGES[stage]
        if stage=="hands":
            body=RUNE[rune193.saved(raw)["ending"]]+"\n"+body
        if stage=="reply":
            body=MAIL_TEXT[mail(raw)]+"\n"+body
    rows=[dict(id=PREFIX+stage+":"+key,label=label) for key,label,_,_ in choices(raw)]
    return dict(title=title,text=body,previous=s.get("last"),stage=stage,complete=stage in ENDS,
                # The command response carries the destination while the client
                # animates the walk. choose() separately verifies idle + arrival.
                atAltar=floor172.at(char,"wp_altar",floor194.NAV),
                choices=rows,errand="В Чернолесье разыщи гонца и закончи его историю. Затем вернись к алтарю." if stage=="road" else None)


async def choose(db,char,action):
    from app.domains.world import decision_memory196 as memory, wisdom266, xp203, adventure164
    raw=deepcopy(char.narrative or {})
    stage=phase(raw)
    floor172.require(admitted(raw) and raw.get("floor194AltarSeen") is True and
        floor176.at_room(char,floor194.ROOM,"wp_altar",floor194.NAV),"Сначала подойди к каменному алтарю.")
    from app.domains.world import banks281
    if stage in ENDS and banks281.enabled(raw):
        return await banks281.choose(db,char,action)
    picked=next((x for x in choices(raw) if action==PREFIX+stage+":"+x[0]),None)
    floor172.require(bool(picked),"Этого решения здесь нет.")
    key,label,result,dest=picked
    s=raw.setdefault(KEY,{})
    if stage in ("watch","reply") and mail(raw) in MAIL_TEXT:
        s["testimony"]=mail(raw)
    if stage=="hands":
        hint=MOTIVES.get((char.appearance or {}).get("motive"))
        if hint:result+=" "+hint
    s.update({stage:key,"stage":dest,"last":result})
    if dest in ENDS:
        # At home the return counter has already advanced. Deliver on departure.
        raw.setdefault(adventure164.DEFER,{}).setdefault("echoes",{})[KEY]={"due":raw.get("journeys",0),"text":ENDS[dest][2]}
        s["ending"]=dest
    if stage=="watch":
        result+=" "+STAGES["road"][1]
        if mail(raw) in MAIL_TEXT:s["last"]=result
    s.setdefault("history",[]).append(dict(id=stage,title=STAGES[stage][0],choice=label,text=result))
    wisdom266.mark(raw,"account276")
    raw["revision"]=raw.get("revision",0)+1
    char.narrative=raw
    if dest in ENDS:
        await xp203.award(db,char,"chapter",KEY)
    await memory.record(db,char,scope="floor194",location_id=floor194.ROOM,location_label=NAMES[-1],
        story_id="floor194",story_label="Запечатанное капище",stage_id="account_"+stage,
        stage_label=STAGES[stage][0],decision_id=key,decision_label=label,
        result=result+(" "+ENDS[dest][1] if dest in ENDS else ""),source=f"{action}:{raw['revision']}")


def project(raw,view,campaign):
    s=raw.get(KEY) or {}
    if not (settings.enable_hearth276 or s):return
    if view.get("done"):
        campaign["purpose276"]="Узнать, почему в ночь Чёрного Мора заперли Схрон и как вернуть домой тех, кто остался за дверью."
    seal=view.get("sanctum194") or {}
    if not s and not (seal.get("open") and admitted(raw)):return
    stage=phase(raw)
    complete=stage in ENDS
    journal=campaign["steps"]
    for entry in s.get("history",[]):
        journal.append(dict(id=KEY+":"+entry["id"],title=entry["title"],summary=entry["text"],done=True,chapter=10))
        campaign["decisions"].append(dict(title=entry["choice"],text=entry["text"]))
        if entry["id"]=="watch" and mail(raw) in MAIL_TEXT:
            journal.append(dict(id=KEY+":letter",title="Почта из леса",summary=MAIL_TEXT[mail(raw)],done=True,chapter=10))
    previous=campaign["recap"]
    campaign["recap"]=previous+" "+("Пятеро вышли за водой, четверых впустили. На камне сохранилась стёртая черта." if s else "Община сняла печать. У каменного стола видны два отпечатка.")
    campaign["chapter"]=dict(id=KEY,title=TITLE,number=10)
    campaign["progress"]=dict(done={"hands":0,"watch":1,"road":2,"reply":3,"judgement":4}.get(stage,5),total=5)
    campaign.update(complete=complete,goal=None)
    campaign.pop("blocked",None)
    campaign.pop("destination",None)
    if complete:
        name,ending,_=ENDS[stage]
        journal[-1].update(title=name,summary=ending)
        campaign["recap"]=previous+" "+ending
        from app.domains.world import provisions277
        if settings.enable_craft277:
            journal[-1]["summary"]+=" У верстака доступен рецепт «"+provisions277.LESSONS[stage][0]+"»."
        if seal.get("open"):campaign["destination"]=dict(name=NAMES[-1],where="Каменный алтарь",action="Перечитать запись",text="Дальняя арка по-прежнему запечатана.")
        from app.domains.world import banks281
        if banks281.enabled(raw):
            banks281.project(raw,view,campaign)
        return
    if not admitted(raw) or not seal.get("open"):
        campaign["blocked"]="Доступ к капищу приостановлен. Записи сохранены."
        return
    room=view.get("room","izba")
    path=ROOMS.index(room) if room in ROOMS else 0
    reason=("Узнать, кто нёс воду к воротам в ночь Мора." if stage=="road" else
            "Восстановить пропущенную строку на каменном столе.")
    if stage=="road" and path==0:
        campaign["goal"]=dict(id=KEY,kind="map",where="Карта · Чернолесье",mapId=FOREST,
            action="Разыскать лесного гонца",why="На обычном маршруте проверь след почты и доведи встречу до конца.")
    else:
        if stage=="road":
            target=UP[path-1]
            action="Подняться выше · "+NAMES[path-1]
        elif path<5:
            target=DOWN[path]
            action="Спуститься ниже · "+NAMES[path+1]
        else:
            target="altar194"
            action="Осмотреть каменный алтарь" if stage=="hands" else "Продолжить разговор у алтаря"
        campaign["goal"]=dict(id=KEY,kind=("floor172","floor172","floor172","floor174","floor176","floor176")[path],mapId="shelter",target=target,where=NAMES[path],action=action,why=reason)
    if (view.get("sparks153") or {}).get("spirit"):campaign["blocked"]="Вернись к жизни, чтобы продолжить."
    elif view.get("recover",0)>0:campaign["blocked"]="Сначала восстанови силы у очага."
