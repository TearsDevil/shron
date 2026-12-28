"""Finite individual keepsakes; existing author prizes and penalties win.

Only committed, living, substantive endings receive at most one extra native
material per road root/major tale when no author material has been earned.
No new template, currency, recipe, timer, or life effect. The original rewards
remain on their own established ledgers. Re-reading is not a grant.
"""
# Exact ending-specific flavor preserves the meaning of completed events.
LEGACY = {
    "END_164_01_BITTERSWEET_DEBT":("bast","У порога остался тугой узелок лыка из разорванной верёвки."),
    "END_164_02_BITTERSWEET_ECHO":("scrap_metal","Между брёвнами колодца застрял пригодный обломок железа."),
    "END_164_02_L227_S":("rags","Старик отдаёт лоскут, которым было обёрнуто свидетельство."),
    "END_164_03_BITTERSWEET_SILENCE":("rags","У часовни тебе протягивают чистый лоскут от поминального узла."),
    "END_164_04_L227_S":("bast","Вахтёр оставляет тебе обвязку со старых весов, уже не нужную для описи."),
    "END_164_05_FREE":("dry_branch","Савва оставляет тебе один сухой сук от заготовки маленького креста."),
    "END_164_06_FREE":("raw_firewood","У калитки хозяин оставляет сухое полено в знак окончившейся смены."),
    "END_164_06_CURE":("bast","У двери остаётся моток лыка от распущенных пут."),
    "END_164_09_S":("rags","Мать парня подаёт сухой лоскут — за помощь на мельнице."),
    "END_164_09_G":("iron_strip","На мелководье осталась полоса старого железа от мельничного крепежа."),
    "END_164_09_L227_S":("rags","Вернувшийся парень отдаёт сухой лоскут из уцелевшего мешка."),
    "END_164_10_G":("bast","Рыбачка дарит отрезок лыка, снятый с целой снасти."),
    "END_164_11_G":("hazel_rod","Лесоруб протягивает пригодный ореховый прут из своей последней охапки."),
    "END_164_12_G":("bast","Воротчик отдаёт оставшееся сухое лыко от настила."),
    "END_164_12_L227_S":("rags","Работники оставляют тебе лоскут для перевязки рук."),
    "END_164_13_G":("rags","Женщина развязывает узелок летней ткани и отдаёт один лоскут."),
    "END_164_13_L227_S":("bast","У калитки тебе оставляют остаток вязки, которой больше не нужен зимний счёт."),
}
# 251 already defines the twenty materials. These are literary explanations,
# not a second selection pool or an increase in the earlier finite budget.
ROAD_PROSE = {
    "LIPA":"На краю двора для тебя оставили целый ремешок от старой упряжи.",
    "LAPOT":"У мастерской осталось немного крепкого лыка.",
    "EGG":"Под берестой оказалась свёрнутая в кольцо волчья жила.",
    "SALT":"В сухом месте у гати попался кусок болотного дуба.",
    "SHOES":"В узелке от старых башмаков уцелел сыромятный ремешок.",
    "RING":"На берегу осталась пригодная полоса железа от старого крепежа.",
    "DOG":"На бывшей привязи застрял волчий клык; теперь он никого не удерживает.",
    "WAKE":"У развилки уцелел гибкий ореховый прут, которым подпирали ветку.",
    "PAY":"В стороне от расчётов на земле остались старые гвозди.",
    "STOVE":"У печного угла обнаружился кованый костыль, ещё пригодный для работы.",
    "BOG":"В камышах блеснул кусок болотного янтаря.",
    "MUSH":"У знакомого корня нашлась сухая ветка.",
    "SUN":"У дороги от солнечного просвета заблестел болотный янтарь.",
    "BROOD":"В сухом углу корзины уцелел чистый лоскут.",
    "FLOAT":"На берегу обнаружился костяной крючок от старой снасти.",
    "KNOCK":"У косяка остались гвозди, пригодные ещё для одной щеколды.",
    "CUCKOO":"У дерева оказался гибкий ореховый прут, забытый у старой жерди.",
    "HAY":"Среди сухого сена осталось немного крепкого лыка.",
    "ROOF":"У просохшей стены нашёлся пригодный сухой сук.",
    "MILK":"В корзине у ведра остался чистый лоскут.",
}
EXTRA_ROAD = {
    ("ADV_232_DEVILS236","F07"):("scrap_metal","После расчёта на лавке остаётся мелкий обломок пригодного металла."),
    ("ADV_232_DEVILS236","F08"):("dry_branch","Короткую ножку табурета наконец подправили; один сухой обломок достаётся тебе."),
    ("ADV_232_DEVILS236","F23"):("bast","Митька отдаёт полоску лыка, которой обвязывал заготовку коня."),
    # F26 is a partial escape: no one there to reward the player. Preserve it.
    ("ADV_232_MAR_yard","E_home_1"):("bast","У открытого прохода Маринерис оставляет немного лыка для дороги."),
    ("ADV_232_MAR_yard","E_home_2"):("dry_branch","Дворовой оставляет сухой сук — для следующего очага."),
    ("ADV_232_MAR_yard","E_home_3"):("rawhide_strap","Волька вытягивает из узелка пригодный ремешок. Маринерис разрешает взять его."),
    ("ADV_232_MAR_yard","E_home_4"):("rags","На рассвете Маринерис отдаёт чистый лоскут из дорожной поклажи."),
    ("ADV_232_MAR_sea","E_restday_4"):("bast","На прощание старуха даёт полоску лыка от ярмарочного узла."),
    ("ADV_232_MAR_fair","E_dawn2_1"):("bast","Феликс придерживает повод, а Маринерис оставляет обрывок крепкого лыка для дороги."),
    ("ADV_232_MAR_fair","E_dawn2_2"):("rags","Подкладка старой шляпы дала чистый лоскут, который Маринерис оставляет тебе."),
}
MAJOR = {
    "END_COMPANION_FREE":("bast","Спасённый спутник делится обвязкой от своей поклажи."),
    "END_SHARED_ESCAPE":("rags","За открытой дверью уцелевшие протягивают тебе лоскут для ран."),
    "END_RIOT_SAFE":("iron_strip","На пустом дворе остаётся полоса железа от разбитого замка."),
    "END_PRISONERS_ALONE":("bast","Один из выходящих узников отдаёт тебе обвязку от развязанного мешка."),
    "END_RADOGOR_DRIVEN":("iron_strip","У ступени найден пригодный обломок железа от павших укреплений."),
    "END_VILLAGE_WITNESS":("bast","Люди у переправы оставляют на дорогу немного крепкого лыка."),
    "END_209_01":("bog_oak","Мирон поднимает с гати уцелевший кусок болотного дуба и протягивает тебе."),
    "END_209_02":("rags","Ерофей отделяет чистый лоскут от чехла тетради и отдаёт в дорогу."),
    "END_209_06":("iron_strip","Целая уключина на полу ещё годится для ремонта; ты забираешь её железную полосу."),
    "END_209_25":("scrap_metal","Из остывшего крепежа уцелел один пригодный обломок металла."),
    "END_209_28":("iron_strip","Купец отдаёт тебе железную часть обломков павшего стража."),
    "END_209_17":("bast","Старик делится остатком обвязки со своей смены."),
    "END_209_18":("rags","От поминального узла уцелел чистый лоскут."),
    "END_209_19":("bast","У берега тебе оставляют полоску лыка от старого узла."),
    "END_209_21":("scrap_metal","Мирон оставляет пригодный остаток металла от старых знаков пристани."),
    "END_209_27":("bast","Фома отдаёт сухую обвязку от оставленной снасти."),
    "END_212_F_HALF_TRUTH":("rags","Анна отдаёт чистый лоскут от поминального узла."),
    "END_212_F_JUSTICE":("iron_strip","При свидетелях старую накладку описи отдают тебе: железо ещё пригодится."),
    "END_212_F_ALMS":("bast","Еремей отдаёт остаток лыка от распущенных перевязей."),
    "END_MAP_HOUSE":("bast","Старая хозяйка снимает с ворот лишнюю обвязку и делится крепким лыком."),
    "END_MAP_WARD":("dry_branch","У вышедших людей остался пригодный сухой сук от подпорки ворот."),
    "END_MAP_PROTECT":("rags","Феликс распускает перевязь узла и протягивает тебе целый лоскут."),
    "END_MAP_REDIRECT":("iron_strip","У скобы остаётся не подошедшая к ключам железная полоса."),
}


def road(story, ending, saved):
    if (saved.get("rewarded") or saved.get("endings") or saved.get("stepClaims")
            or saved.get("materialPrize252") or ending.get("reward")):
        return None
    if ending["outcome_type"] not in {"good","bittersweet"}:return None
    if story.get("marineris234w"):
        from app.domains.world import marineris234w as mar
        # Older in-flight paths have no materialPrize252 bit. A recorded choice
        # that could issue an author gift is conservatively treated as paid,
        # without inventing whether that particular gift survived the journey.
        taken={d.get("choiceId") for d in saved.get("decisions",[]) if isinstance(d,dict)}
        if any(c["id"] in taken and any(
                fx.get("type")=="marineris234w" and (set(fx.get("tags",[]))&set(mar.GIFTS))
                for fx in c.get("effects",[]))
                for scene in story["scenes"] for c in scene["choices"]):return None
    if ending["id"] in LEGACY and story["id"].startswith("ADV_164_"):
        return LEGACY[ending["id"]]
    if pair:=EXTRA_ROAD.get((story["id"],ending["id"])):return pair
    from app.domains.world import content232
    if code:=content232.find251(story["id"],ending,saved):
        return code,ROAD_PROSE[story["id"].removeprefix(content232.PREFIX)]
    return None

def major(char,run,end,items,factory):
    """Same native find+UUID and receipt, capped per tale, never special drain.

    Material claims from previous attempts persist; ordinary rewards never create
    a second wallet just because a different ending becomes accessible.
    """
    from app.domains.world import fate200 as rules,life153
    if (not end or end.get("id") not in MAJOR or char.hp<=0 or life153.spirit(char.narrative)
            or run.get("captivity")=="held" or run.get("recoveryOnly252")
            or {"ferry_oath_recovery_only211","felix_recovery_only212","felix_memorial_only212"}&set(run.get("flags",()))
            or any(c.startswith(("find:","spark:")) for c in run.get("claims",()))):
        return None
    ledger=(char.narrative or {}).get("tale251",{}).get(run["story"],{})
    if end["id"] in ledger.get("seen",[]):return None
    code,prose=MAJOR[end["id"]]
    claim="252_completion:"+run["story"]
    if rules.find_item(char,run,items,code,1,claim,factory=factory):
        return code,prose
    return None
