"""Author endings, local independent epilogues and one canonical road echo."""
import time
from copy import deepcopy
from app.domains.world import fate201
LOCAL={
 "DV-093.R309-02":(2,None,""),"DV-095.R309-01":(4,None,""),"DV-095.R309-04":(4,None,""),
 "DV-098.R309-02":(3,"carpenter",""),"DV-098.R309-03":(2,None,""),"DV-101.R309-01":(3,"smith",""),
 "DV-104.R309-03":(3,None,""),"DV-106.R309-03":(5,None,""),
 "DV-110.R309-01":(5,None,""),"DV-111.R309-02":(5,None,""),"DV-111.R309-03":(5,None,""),
 "DV-112.R309-01":(5,None,""),"DV-112.R309-02":(5,None,""),
 "DV-116.R309-02":(3,None,"")}
REL={"DV-094.R309-01":("savely","sentenced"),"DV-096.R309-01":("darya","apology"),
     "DV-096.R309-02":("darya","consent"),"DV-097.R309-01":("darya","paired_memory"),
     "DV-091.R309-01":("agafya","named_son"),"DV-100.R309-02":("merchant","accepted_bargain"),
     "DV-109.R309-01":("agafya","ransom_right"),"DV-109.R309-02":("eighth","betrayed"),
     "DV-113.R309-01":("keeper","returned"),"DV-117.R309-01":("borislav","confessed"),
     "DV-117.R309-02":("borislav","told"),"DV-118.R309-01":("buffy","inspected_horse")}
def record(state,ledger,action):
    if action in REL:
        npc,event=REL[action];state["relations"].setdefault(npc,[]).append(event)
    if action in {"DV-095.R309-01","DV-095.R309-04"} and ledger["obligations"].get("burial",{}).get("status")=="accepted":
        ledger["obligations"]["burial"].update(status="fulfilled",resolution=action)
    if action in {"DV-110.R309-02","DV-112.R309-03","DV-113.R309-03"}:
        state["obligations"]["one_night"]={"action":action,"status":"accepted"}

def ending(facts):
    from app.domains.world import village312
    ends=village312.edition()["ends"]
    key=next((k for k in ends if k in facts),None)
    if key is None:fate201.fail("Развязка не определена.")
    title,text,echo=ends[key]
    return dict(id=key,title=title,text=text,echo=echo)

def epilogue(f):
    h=f.__contains__;out=[]
    if h("apology"):out.append("Дарья обернула ложку холстиной. «На этот раз я сама отвечу, если кто стукнет».")
    elif h("falseanswer"):out.append("Дарья каждую ночь оставляет за столом вторую миску. Твой стук она приняла за ответ Луки.")
    elif h("lukavoice"):out.append("Дарья переставила лавку к стене. Рядом с собой оставила место. Больше она не торопится доедать ужин за двоих.")
    elif h("remembered"):out.append("На берег вынесло ложку. По краю вырезано «Лука»." if h("ruin") else "Из посылки Дарьи пахнет укропом. Ложка обточена слева. На ручке вырезано «Лука».")
    if h("burial"):out.append("У ольхи теперь есть могила." if h("buried") else "Ты обещал Луке могилу у ольхи. В книге под обещанием осталось пустое место.")
    if h("returned"):out.append("В шве конверта два обрезка одного свадебного шнура. Они всё-таки поженились.")
    elif h("vow"):out.append("Свадебный шнур всё ещё на руке. Невеста ждёт вестей.")
    if h("captive") and not h("belt"):out.append("В местной записи осталась отметка о поясе. Фактические вещи учитываются в штатной описи.")
    if h("owner"):out.append("Ключ от затопленного дома ржавеет в кармане." if h("ruin") else "Среди твоих ключей теперь есть один для следующего гостя.")
    if h("shame"):out.append("Соседка прислала детскую рубашку с обгорелым рукавом. В неё завёрнута книга.")
    if h("companion"):out.append("У двери стоят два левых лаптя. Кто-то всё-таки научился выбирать.")
    if h("opened") and h("promise"):out.append("В дверях стоит парень из стока. «Я сам пришёл. Можешь перестать обещать».")
    if h("keeperhome"):out.append("Утром привратник обнаружил босого старика под орешником. Тот впервые за долгие годы спал лёжа.")
    elif h("pact"):out.append("У сруба сменяют друг друга девять дворов. Старик остался сидеть на нижней ступени. Своих двоих он всё ещё ждёт.")
    if h("sentence"):out.append("За первую неделю Савелий обошёл один двор. На втором крыльце так и сидит, не решаясь постучать.")
    elif h("depose"):out.append("Печать больше не у Савелия. За очередью теперь следят по двое, ключ от сундука у третьего.")
    elif h("surety"):out.append("Твоё поручительство всё ещё в книге суда. Савелию придётся ответить за каждого, кого он не вывел.")
    if h("reunited"):out.append("На одной посылке детской рукой выведено «Семью восемь». Почерком надзирателя снизу «Проверил. Верно».")
    if h("flute") and h("seventh"):out.append("На первый звук дудки с той стороны дороги отвечают семь тонких голосов. Последний громче всех.")
    if h("salt"):out.append("Ерёма передал тебе щепоть соли. «Меня за ней больше не посылают. Боятся, ещё на пять лет».")
    if h("discs"):out.append("Медные кружки нашли в иле. Два уже никогда не разойдутся." if h("ruin") else "У каждого двора свой звон. Кузнец научился узнавать очередь ещё до того, как открывает глаза.")
    if h("vasya") and not h("traitor"):out.append("Агафья зовёт Ваську во двор. Из хлева ей радостно отвечает Василий.")
    if h("archive"):out.append("Береста пришита к переплёту красной нитью.")
    return out

def prose(node,f,text):
    h=f.__contains__
    if node==47 and h("heardson"):text+="\nПарень у стекла прижимает палец к губам. Мать надо слушать до конца."
    if node==56 and h("vow"):text+="\nУ тебя на запястье начинает шевелиться узел с венца. Жених узнаёт плетение."
    if node==68 and h("trial"):text="Судьи молчат. Савелий положил руку на печать. На этот раз Митрофан не закрывает её рукавом."
    if node==85 and h("depose"):text="Савелий накидывает на плечи тулуп. Из девяти старейшин по привычке встают двое. Увидев печать в твоих руках, оба садятся."
    if node==89 and h("order"):text+=" На твоём заказе такой же круг. Внутри имя вписано поверх стёртого."
    if node==99 and not h("letter"):text="Восьмой показывает черновик письма. «Не верь человеку, который назовёт тебя хозяином. Особенно если это я». Дальше твоё имя семью почерками. «Это я себе писал. К вечеру уж верил, что хозяин»."
    if node==115 and h("fled"):text=ending(f)["text"]+"\n"+text
    if node==117:
        text+="\n"+("— Проходи, путник. Как тебя величать?\nОн машинально ставит перед тобой твою кружку." if h("forgotten") else "— Деньги на стол положи. Слышишь? Звенят, а ты по половицам прошёл тихо, как покойник." if h("traitor") else "— Тулуп знатный. А кто вместо тебя стоит, пока ты здесь?" if h("master") else "— Сколько ртов? Да я не ворчу. Мне знать, сколько в котёл сыпать." if h("rescue") else "— Заходи. За дверью разговаривать дурная примета. Особенно когда дверь слушает.")
        if h("forgotten"):text+="\nБаффи ждёт, когда ты отодвинешь скамью. Ты всегда так делал. Она помнит."
    if node==118 and h("ironpin"):text+=" Потом Баффи лапой выкатывает из складки плаща гвоздь. На полу остаётся восьмёрка."
    if node==119:text+="\n"+ending(f)["echo"]
    if node==120:text+="\n\n"+"\n".join(epilogue(f))
    return text

async def finish(db,char,action,facts):
    from app.domains.world import village301,adventure164,wisdom266
    raw=deepcopy(char.narrative or {})
    ledger=raw[village301.KEY]
    state=ledger.setdefault("village309",{"relations":{},"obligations":{}})
    if state.get("ending"):fate201.fail("Развязка уже записана.")
    end=ending(facts)
    xp=await fate201.grant_once(db,char,"village314:finish",0 if end["id"]=="fled" else 10)
    state["ending"]=end["id"]
    state["epilogue"]=epilogue(facts)
    ledger["receipts"][action]["xp"]+=xp
    char.biography_log=[*(char.biography_log or []),{"ts":str(int(time.time())),"text":"Деревня, которой не было — "+end["title"]}]
    # Existing road echo ledger, one committed next-departure notice, no idle penalties.
    raw.setdefault(adventure164.DEFER,{}).setdefault("echoes",{})["village314:"+end["id"]]={"due":raw.get("journeys",0),"text":end["echo"]}
    wisdom266.mark(raw,"village314")
    char.narrative=raw
