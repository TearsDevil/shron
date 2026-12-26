"""QA053/227A. A read model of the player's own saga receipts.

No new rewards or global residents. A companion may be seen only by the
character whose recorded ending admits them; a promise is not an arrival.
"""
from app.domains.world import saga

EREMEY = "CHN_045_01_SAVED_RETURN"
BETRAYAL = "CHN_045_09_ALLY_BETRAYAL"
DEMYAN = "CHN_045_07_MISSING_FAMILY"


def facts(raw):
    flags=set(raw.get("road_flags") or ())
    fate=saga.journal(raw)
    endings=fate.get("complete") or {}
    actor=(fate.get("actors227") or {}).get(BETRAYAL)
    rows=[]
    def add(name,text,*,present=None):
        rows.append(dict(name=name,text=text,**({"present":present} if present else {})))
    outcome=endings.get(EREMEY)
    if outcome=="END_045_01_ALLY":
        betrayal=endings.get(BETRAYAL)
        if actor=="eremey" and betrayal=="END_045_09_SEVERED_TIES":
            add("Ходок Еремей","После спора у очага ты изгнал Еремея за межу. В избе его больше нет.")
        elif actor=="eremey" and betrayal=="END_045_09_BITTER_TRUCE":
            add("Ходок Еремей","Еремей передаёт сведения в счёт старого долга; вход в избу для него закрыт.")
        elif actor=="eremey" and "FLAG_045_R1E_CHN09_S1_DONE" in flags and not betrayal:
            add("Ходок Еремей","После пропажи припасов судьба союза ещё не решена. Ищи продолжение начатого разговора.")
        elif not actor and betrayal in {"END_045_09_SEVERED_TIES","END_045_09_BITTER_TRUCE"}:
            # Legacy saves did not record the suspect's identity. Do not
            # invent a living visitor who could have been exiled.
            add("Ходок Еремей","Еремей был твоим проводником. В старой записи о споре не осталось имени спутника; нынешнее место Еремея не подтверждено.")
        else:
            add("Ходок Еремей","Союз подтверждён на развилке Чернолесья. Между походами Еремей возвращается к очагу; его разведка помогает на знакомых лесных тропах.",present="eremey227")
    elif outcome=="END_045_01_DEBT_COLLECTED":
        add("Ходок Еремей","Рассчитавшись с тобой, Еремей ушёл северной тропой. Место в избе за ним не закреплено.")
    elif outcome=="END_045_01_PARTING_WAYS":
        add("Ходок Еремей","Еремей ушёл в дальние земли. На прощание оставил условный знак.")
    elif "FLAG_045_R1A_CHN01_PATH_ALLY" in flags:
        add("Ходок Еремей","Еремей принял приглашение. Он ещё не поселился в избе: встретитесь у развилки Чернолесья, чтобы договориться окончательно.")
    elif "FLAG_045_R1A_CHN01_S4_DONE" in flags:
        add("Ходок Еремей","Последняя встреча у мельничного шлюза. Судьба союза ещё не решена.")
    elif "FLAG_045_R1A_DEBT_DEMANDED_EARLY" in flags:
        add("Ходок Еремей","Еремей расплатился у дуба; никаких обещаний поселиться в избе пока нет.")
    elif "FLAG_045_R1A_CHN01_S3_DONE" in flags:
        add("Ходок Еремей","После встречи у дуба след ведёт к Затопленной мельнице. В избу Еремей пока не пришёл.")
    elif "FLAG_045_R1A_CHN01_S2_DONE" in flags:
        add("Ходок Еремей","Записка на бересте раскрыла имя спасённого путника и место встречи у сухого дуба.")
    elif "FLAG_045_SAVED_MIRE_TRAVELER" in flags:
        add("Путник у гати","Путник выжил и ушёл своей дорогой. Он пока не обещал жить в избе; его дальнейший след ещё не обнаружен.")
    elif "FLAG_045_TRAVELER_LOST" in flags:
        add("Путник у гати","В последний раз путник был виден у трясины. Спасение не подтверждено.")
    elif "FLAG_045_TRAVELER_WEAKENED" in flags:
        add("Путник у гати","Путника удалось вывести к краю топи, но его дальнейшая судьба неизвестна.")

    # Distinguish the saved relatives, the distant watchman, and supernatural
    # guides from an NPC who actually accepted a place in the shelter.
    equivalents={
        "END_045_02_CACHE_FOUND":("Купец Гордей","Гордей вернулся к обозу. Знакомые торговые дороги безопаснее; он не поселялся в избе."),
        "END_045_02_AMBUSHER_PACT":("Купец Гордей","Гордей выжил, но после сделки с разбойниками не считает тебя союзником."),
        "END_045_02_COLD_TRAIL":("Купец Гордей","След обоза остыл. Место пребывания купца неизвестно."),
        "END_045_03_SECRET_WATCHMAN":("Следопыт","Незримый дозорный остался на дальних подступах к срубу, а не поселился у очага."),
        "END_045_03_HOSTILE_INTRUDER":("Следопыт","Следопыт стал недругом; помощи у избы от него больше не ждут."),
        "END_045_03_ANCIENT_PACT_ECHO":("Следопыт","Следопыт ушёл вглубь земель, оставив обрывки старой памяти."),
        "END_045_07_SURVIVORS_FREED_RIFT_STIRS":("Семья Демьяна","Семья спасена и ушла в дальние земли."),
        "END_045_07_WARDEN_OATH_FULFILLED":("Кузнец Демьян","Демьян погиб, закрывая затвор. Его семья уцелела; имя осталось на затворе."),
        "END_045_07_BROKEN_PROMISE_CURSE":("Семья Демьяна","Семья оставлена в Разломе. Спасение не состоялось."),
        "END_045_08_WAYFARER_ALLY":("Путник без следов","Путник стал проводником глубинных троп; его знаки встречаются в Капище и Разломе."),
        "END_045_08_ORIGIN_RESOLVED_PEACE":("Путник без следов","Привязанная к расколу тень отпущена. В избе не появляется."),
        "END_045_08_WALKER_REJECTED":("Путник без следов","Союз не заключён, путник исчез из знакомых земель."),
    }
    for value in endings.values():
        if value in equivalents:
            add(*equivalents[value])
    if endings.get(DEMYAN)=="END_045_07_FAMILY_SAVED_DEBT_TAKEN":
        add("Кузнец Демьян","Семья под защитой схрона; Демьян возвращается к очагу. У верстака он помогает с починкой; сами материалы по-прежнему нужны.",present="demyan227")
    if actor=="timofey" and endings.get(BETRAYAL)=="END_045_09_EXPOSED_SCHEME":
        add("Переписчик Тимофей","Обвинение снято. Тимофей вновь помогает вести дозор на тропах.")
    elif actor=="timofey" and endings.get(BETRAYAL) in {"END_045_09_SEVERED_TIES","END_045_09_BITTER_TRUCE"}:
        add("Переписчик Тимофей","После разбирательства у очага вход в избу для Тимофея закрыт.")
    return rows


def residents(raw):
    return [dict(id=r["present"],name=r["name"],marker=False,relation="Союзник",task="Последняя встреча у очага",
             scene=dict(id=r["present"]+":home",title="Возле очага",speaker=r["name"],text=r["text"],status="completed",choices=[]))
            for r in facts(raw) if r.get("present")]


def investigation(raw,clues,characters,steps,active,biography):
    """Only acknowledged evidence and explicitly recorded saga facts/questions."""
    flags=set(raw.get("road_flags") or ())
    info=[]
    questions=[]
    for title,text,required,missing in (
        ("Медная бирка","Еремей показал медную бирку с клеймом Межи и рассказал о троих наёмниках у мельницы.",
         "FLAG_045_R1A_LEDGER_SEEN","FLAG_045_R1A_CHN01_S4_DONE"),
        ("Имена на камне","Разобранная приписка на камне говорит о второй печати, отданной на хранение мельнику.",
         "FLAG_045_R1E_CHN10_NAMES_COPIED","FLAG_045_R1E_CHN10_S4_DONE"),
        ("Свиток под водой","Синий огонь проявил на камне имена Хранителей и место хранения свитка под водой мельницы.",
         "FLAG_045_R1E_CHN10_RITE_PERFORMED","FLAG_045_R1E_CHN10_S4_DONE"),
        ("Уставная грамота","Старик у очага рассказал о тайнике с грамотой под жерновом Затопленной мельницы.",
         "FLAG_045_R1E_CHN10_ELDER_BLESSING","FLAG_045_R1E_CHN10_S4_DONE"),
        ("Прежний хозяин схрона","По словам старика, хозяин сруба ушёл к Разлому закрывать прорыв, оставив очаг следующему стражу.",
         "FLAG_045_R1E_CHN10_SHELTER_ORIGIN_KNOWN",None),
        ("Медный тубус","Старик указал на медный тубус под шлюзовым колесом.",
         "FLAG_045_R1E_CHN10_GUARDED_STANCE","FLAG_045_R1E_CHN10_S4_DONE"),
        ("Сохранная грамота","Медный тубус с грамотой извлечён из-под воды. Запись не утрачена.",
         "FLAG_045_R1E_CHN10_CHARTER_INTACT",None),
        ("Подмокшая грамота","Грамоту удалось вытащить из-под воды, однако свиток подмок.",
         "FLAG_045_R1E_CHN10_CHARTER_DAMP",None),
        ("Старые дозорные тропы","На бересту нанесены ориентиры, по которым Хранители обходили топь и засады.",
         "FLAG_045_R1E_CHN10_PATHS_MAPPED",None),
        ("Пепельный след","След моровой пыли уходил от каменного круга в сторону Гнилой Топи.",
         "FLAG_045_R1E_CHN12_ASH_CONTAINED",None),
        ("Поседевшая трава","Поседевшая трава тянулась вдоль низины в сторону Гнилой Топи.",
         "FLAG_045_R1E_CHN12_TRAIL_TRACED",None),
        ("Иней у ручьёв","Собранные образцы мха и полыни показали след вдоль старых ручьёв в сторону Погоста.",
         "FLAG_045_R1E_CHN12_MIRE_SAMPLED",None),
    ):
        if required in flags:
            info.append(dict(title=title,text=text))
            if missing and missing not in flags:
                questions.append("Что удастся выяснить у Затопленной мельницы по этой зацепке: «"+title+"»?")
    for flag,title,statement in (
        ("FLAG_045_R1B_CHN04_HYPOTHESIS_WARDEN","Версия о знаках Хранителей","Метки Хранителей могли быть связаны с отголоском расколотого Идола."),
        ("FLAG_045_R1B_CHN04_HYPOTHESIS_BLIGHT","Версия о моровом угаре","Моровый угар мог подменять воспоминания уставшего путника."),
    ):
        if flag in flags:
            info.append(dict(title=title,text=statement,kind="hypothesis"))
            questions.append("Какие наблюдения подтвердят или опровергнут эту версию?")
    if "FLAG_045_IDOL_RIFT_TRUTH" in flags:
        questions.append("Как раскол Идола и подземный Разлом связаны с Чёрным Мором? Раскол сам по себе не доказывает причину.")
    # Preserve the uncertainty classifications, including explicitly refuted
    # hypotheses; never reclassify them as observed facts.
    info=[*clues,*info]
    if not questions and active:
        questions.append(active["why"])
    recent=[dict(title=s["title"],text=s.get("summary") or s["title"]) for s in steps[-3:]]
    # Existing biography_log only stores actual completed choices. Match the
    # trusted saga titles rather than showing inventory/technical rows.
    titles=tuple(c["title"]+" · " for c in saga.chains.values())+tuple(e["title"]+" · " for e in saga.endings.values())
    observed=[]
    for row in reversed(biography or ()):
        if not isinstance(row,dict):continue
        text=row.get("text")
        if isinstance(text,str) and text.startswith(titles) and text not in observed:
            observed.append(text)
        if len(observed)>=3:break
    for value in reversed(observed):
        recent.append(dict(title="Дорожная запись",text=value))
    last=saga.journal(raw).get("last")
    if last and last not in observed:
        recent.append(dict(title="Последняя дорожная запись",text=last))
    return dict(facts=info,characters=[*characters,*[{"name":r["name"],"text":r["text"]} for r in facts(raw)]],
                questions=list(dict.fromkeys(questions)),recent=recent)
