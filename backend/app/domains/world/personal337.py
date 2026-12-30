"""Personal read-only book from committed native sources. No new achievements."""
from app.core.config import settings
from app.domains.world import custody201,felix212,adventure164,life153

TITLES={"ADV_325_FELIX_DEBT":"Долг Феликса","ADV_327_LAST_STREET":"Последняя улица",
        "ADV_332_FELIX_WINTER":"Зимний расчёт","ADV_333_CONVOY":"Подготовка обоза",
        "ADV_333_CITY_SERVICE":"Работа после схода","ADV_329_AGLAYA":"Расследование Аглаи","ADV_336_BREAD":"Кому положен хлеб"}
FINALS={"F13":"Взыскание прекращено.","F14":"Принята доля сбора.","F15":"Претензия осталась спорной.","F16":"Варвара получила право возить людей.",
        "E_UP":"Закреплена верхняя улица.","E_DOWN":"Открыт нижний двор.","E_BOTH":"Согласованы два адреса.","E_DRY":"Люди ушли на берег."}
def enabled():return settings.enable_personal337 and settings.app_env in ("development","test","staging")
def project(char,items,held):
    raw=char.narrative or {};rows=raw.get("roadStories164") or {}
    tabs={k:[] for k in ("road","people","things","promises")};seen=set()
    def add(tab,key,kind,title,text,source,**extra):
        if key in seen:return
        seen.add(key);tabs[tab].append(dict(id=key,kind=kind,title=title,text=text,source=source,**extra))
    catalogue=adventure164.catalogue(raw)
    for sid,row in rows.items():
        if not isinstance(row,dict) or sid not in catalogue and sid not in TITLES:continue
        story=catalogue.get(sid) or {}
        title=TITLES.get(sid,story.get("title","Сохранённая встреча"))
        accepted=row.get("decisions") if row.get("stage") else row.get("lastDecisions")
        for i,entry in enumerate(accepted or []):
            if not isinstance(entry,dict) or not entry.get("choiceId") or not entry.get("stageId"):continue
            # Actual operation label only, no raw private narrator prose,
            # probabilities, addresses, hidden flags, or unreached decisions.
            label=entry.get("choice")
            if not isinstance(label,str) or not label:continue
            add("road",f"{sid}:{i}:{entry['choiceId']}","action",title,label,entry.get("stage","Сохранённая встреча"))
        if row.get("lastEnding"):
            end=row["lastEnding"]
            end_title=FINALS.get(end) or next((e.get("title") for e in story.get("endings",[]) if e.get("id")==end),None)
            if end_title:add("road",sid+":end","action",title,end_title,"Подтверждённая развязка")
        elif row.get("stage") and accepted:add("road",sid+":open","question",title,"Встреча не завершена.","Сохранённый ход")
    # Reconstruct only already accepted DV labels from the exact saved edition,
    # never expose replay facts or narrator's hidden conditions/results.
    journal=raw.get("village299") or {}
    path=journal.get("path") or []
    if path and journal.get("version") in (1,2):
        from app.api import village299
        from fastapi import HTTPException
        try:
            node,_,record=village299.replay(path,journal["version"],max(36,int(journal.get("edition",36))))
        except HTTPException:
            add("road","dv:unavailable","question","Деревня, которой не было","Старая запись сохранена; её редакция недоступна.","Личный журнал")
        else:
            for i,(a,r) in enumerate(zip(path,record)):
                add("road",f"dv:{i}:{a}","action","Деревня, которой не было",r["label"],f"Запись {i+1}")
            end=((raw.get("village301") or {}).get("village309") or {}).get("ending")
            if end:
                from app.domains.world import village312
                entry=village312.edition()["ends"].get(end)
                add("road","dv:ending","action","Деревня, которой не было",entry[0] if entry else "Развязка записана.","Личный журнал")
                if end=="forgotten":
                    add("people","dv:forgotten","action","Забвение","В деревне тебя перестали узнавать. Это не запись об окончательной смерти.","Подтверждённая развязка")
            elif node:add("road","dv:open","question","Деревня, которой не было","История не завершена.","Личный журнал")
    if life153.spirit(raw):
        add("road","life153:spirit","action","Пять искр","Герой сейчас в состоянии духа. Прежние записи сохранены.","Состояние героя")
    raid=raw.get("yardRaid335") or {}
    if raid.get("ending"):
        add("road","yard335:ending","action","Вежливые люди","Нападение завершилось. Исход отмечен в предании.","Принятая развязка")
    f=felix212.read(raw)
    if f["dead"]:add("people","felix:dead","action","Феликс","Его гибель подтверждена.","История встреч")
    elif f["seen"] or f["trust"] or f["grudges"]:add("people","felix:seen","action","Феликс","Встречи действительно состоялись.","История встреч")
    felix=rows.get("ADV_325_FELIX_DEBT") or {}
    if felix.get("lastEnding") in FINALS and felix["lastEnding"].startswith("F"):
        add("people","varvara:outcome","action","Варвара",FINALS[felix["lastEnding"]],"Развязка долга Феликса")
    city=rows.get("ADV_327_LAST_STREET",{}).get("world333") or {}
    if city.get("praskovya") in ("rescued","self_rescue"):
        add("people","city:praskovya","action","Прасковья","Выбралась на поверхность.","Принятая развязка")
    if city.get("lavr")=="alive":add("people","city:lavr","action","Лавр","Состояние подтверждено после схода.","Принятая развязка")
    ag=rows.get("ADV_329_AGLAYA") or {}
    flags=set(ag.get("lastFlags227",()))
    if "FLAG_RUMOR" in flags:add("people","aglaya:rumour","rumour","Недостача","Метка обозника: обвинение не доказано.","Весовщик")
    if "FLAG_WITNESS" in flags:add("people","aglaya:witness","heard","Недостача","Весовщик дал показание о месте продажи.","Весовщик")
    if {"FLAG_RUMOR","FLAG_WITNESS"}<=flags:add("people","aglaya:correction","correction","Недостача","К первоначальному обвинению добавлено свидетельство о месте продажи. Слух не стал доказательством.","Весовщик")
    # Only the owner's actual instance. Read-only access does not restore held/lost.
    for i in items:
        uid=str(i.id);g=i.genetics or {};cust=held.get(uid) or {};blocked=cust.get("state") in custody201.BLOCKED
        meta=g.get("cudgel266") or g.get("village315") or g.get("campaign396")
        if not meta and not cust:continue
        name=g.get("custom_name") or i.template_code
        text=("Предмет недоступен по описи." if blocked else "Предмет числится у героя.")
        if meta:
            repairs=meta.get("repairs")
            if type(repairs) is int:text+=f" Подтверждённых ремонтов: {repairs}."
            histories=meta.get("history") or []
            if histories:text+=f" Сохранённых событий: {len(histories)}."
        add("things","item:"+uid,"action",name,text,"Опись экземпляра",itemId=None if blocked else uid,available=not blocked)
    for k,claim in (raw.get("village315") or {}).items():
        uid=claim.get("uuid") if isinstance(claim,dict) else None
        if uid and not any(str(i.id)==uid for i in items):
            add("things","item:"+uid,"question","Памятная вещь","Экземпляр сейчас отсутствует. Его история сохранена.","Личная запись",available=False,itemId=None)
    for k,o in (felix.get("obligations332") or {}).items():
        label={"sister":"Передать сестре сборщика часть заработка","silence":"Не рассказывать о прежнем рейсе"}.get(k)
        if label:add("promises","felix:promise:"+k,"question" if o.get("status")=="accepted" else "action",label,"Исполнено." if o.get("status")=="fulfilled" else "Обещание остаётся открытым.","Принятое слово")
    if "FLAG_PROMISE" in set((rows.get("ADV_336_BREAD") or {}).get("lastFlags227",())):
        add("promises","bread:promise","question","Поручительство за семьи","Записано, исполнение ещё не подтверждено.","Сход")
    cargo=rows.get("ADV_350_CARGO") or {}
    promised={"C350_BOTH":("artel","Помочь второй артели освоить сцепку"),"C350_PERSON":("sleigh","Обсудить восстановление саней"),"C350_LOAD":("help","Проверить помощь хозяину воза"),"C350_DISPUTE":("dispute","Разобрать спор о грузе")}
    if cargo.get("lastEnding") in promised:
        key,label=promised[cargo["lastEnding"]]
        if "ADV_350_CARGO:"+key in (raw.get(adventure164.DEFER) or {}).get("seen",[]):
            add("promises","cargo350:"+key,"question",label,"Событие записано; дальнейшее исполнение пока не подтверждено.","Принятый исход рейса")
    from app.domains.world import campaign396,character358
    p=campaign396.row(raw,353);pf=campaign396.flags(p) if p.get('stage') else campaign396.confirmed(raw,353)
    if 'measure' in pf:add('promises','pot396:measure','action' if p.get('copy396') else 'question','Мерка у печи','Копия обожжена.' if p.get('copy396') else 'Обжиг ещё не выполнен.','Принятое обещание')
    m=campaign396.row(raw,354);mf=campaign396.flags(m) if m.get('stage') else campaign396.confirmed(raw,354)
    for flag,title,detail in [('dry','Сухой отвод','Зафиксированы следы непроходившей воды.'),('pipe','Опыт трубы','Передачу звука проверили.'),('orders','Две записи','Сверены расписки и время приказа.')]:
        if flag in mf:add('people','water396:'+flag,'heard',title,detail,'Личное расследование')
    if 'accused' in mf:add('people','water396:accusation','rumour','Обвинение семьи','Первоначальное обвинение не было доказательством.','Сход')
    if 'corrected' in mf:add('people','water396:correction','correction','Исправление обвинения','Обвинение отозвано, семье возвращён паёк.','Выполненный расчёт')
    h=campaign396.row(raw,355)
    if h.get('lastEnding')=='END_355_DELEGATE':add('promises','house396:visit','action' if raw.get('rooferVisit349',{}).get('completed') else 'question','Смена ученицы','Визит состоялся.' if raw.get('rooferVisit349',{}).get('completed') else 'Договор принят, визит пока не подтверждён.','Личный договор')
    d=campaign396.row(raw,357)
    if d.get('sapling396'):add('things','sapling396:care','action' if len(d.get('care396',[]))>=2 else 'question','Отросток груши',f"Подтверждённых отдельных уходов: {len(d.get('care396',[]))}. Плодов пока нет.",'Настоящие возвращения')
    final=campaign396.row(raw,359).get('world396') or {}
    if final.get('ending'):
        names={'two':'Два ключа','one':'Один ключ','exodus':'Уход','flood':'Вольная вода','dawn':'До рассвета'}
        if final['ending'] in names:add('road','last396:outcome','action',names[final['ending']],'Личная смена завершена; прежние записи и дом сохранены.','Принятая развязка')
    for key,record in (raw.get(character358.KEY) or {}).get("earned",{}).items():
        if key in character358.NAMES and len(record.get("sources",[]))==2:
            add("people","habit358:"+key,"action",character358.NAMES[key],"Основание — два разных подтверждённых дела и принятый разговор.","Личная выучка")
    latest=next((x["title"] for x in tabs["promises"]+tabs["road"] if x["kind"]=="question"),None)
    return {"art348":bool(settings.enable_art346),"enabled":True,"name":char.name,"signature":None,"openQuestion":latest,"sections":tabs}
