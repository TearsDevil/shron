"""Two authorial legends on the transactional 164 engine, no standalone state."""
import json
from functools import lru_cache
from app.core.config import settings

IDS={"ADV_232_VILLAGE235","ADV_232_DEVILS236"}
STATS={"сила":"strength","ловкость":"dexterity","выносливость":"endurance","разум":"intellect","воля":"will","обаяние":"charisma"}
# No currency or ring template exists. Physical metal and actual rare materials
# substitute for exchange/loot explicitly in the player-facing receipt.
COST={"C12_A":1,"C33_B":3}
PRIZES={"Eone":{"bast":2},"Emorn":{"wild_game":1},"Erun":{"scrap_metal":1},"F01":{"scrap_metal":1},"F05":{"wood_chips":2},"F09":{"bast":2},"F10":{"bast":2,"wood_chips":2},"F13":{"iron_strip":1},"F15":{"scrap_metal":1},"F16":{"scrap_metal":6},"F17":{"scrap_metal":3},"F18":{"scrap_metal":2},"F22":{"hazel_rod":1}}
PARTIAL={"Eone","Erun","F13","F18","F22","F26"}
# Native road effects, not a new curse or invented currency. These scenes
# describe a night of delay, physical strain or an unwelcome departure.
END_FATIGUE={"Eload":8,"Eroot":4,"Estay":6,"F02":8,"F03":8,"F12":4,"F19":8,"F20":4,"F21":8,"F25":4}
RISK_INJURY={"C01_C":6,"C08_B":4,"C15_C":6,"C16_A":7,"C18_C":4,"C25_A":7,"C29_A":8,"C58_B":6}
ADVERSE={"Eaway","Eload","Eroot","Estay","Eiron","F02","F03","F04","F06","F11","F12","F14","F19","F20","F21","F24","F25"}

@lru_cache(maxsize=1)
def manuscript():
    return json.loads((settings.game_data_dir/"road_stories_235236_source.json").read_text())

def normalize(stories):
    for sid,title,start,cue in [("ADV_232_VILLAGE235","Не буди деревню","road","Подойти к кровати на лесной дороге"),("ADV_232_DEVILS236","Черти по вызову","S01","Подойти к человеку у вывороченного пня")]:
        d=manuscript(); village=start=="road"
        row=dict(id=sid,title=title,region="REG_045_BLACKWOODS",start_scene=start,description=d[start]["text"].split("¶")[0],art="/assets/road235236/"+d[start]["art"]+".webp",cue232=cue,source232=None,requires232=None,scenes=[],endings=[])
        for key,n in d.items():
            if village == key.startswith(("S","F")):continue
            text=n["text"].replace("¶","\n\n")
            if n["choices"]:
                choices=[]
                for c in n["choices"]:
                    target=c["to"]
                    label=c["label"]
                    if c["id"] in COST:
                        label={ "C12_A":"Предложить за курицу кусок металла","C33_B":"Выкупить душу Митьки за три куска металла"}[c["id"]]
                    choices.append(dict(id=c["id"],label=label,requirements=["CONTENT235236"],set_flags=[],effects=[],result_text=c["out"],next_scene=target if d[target]["choices"] else None,ending_id=None if d[target]["choices"] else target,source235236=c))
                row["scenes"].append(dict(id=key,title=n["title"],text=text,choices=choices,art232="/assets/road235236/"+n["art"]+".webp"))
            else:
                effects=[]
                if key in END_FATIGUE:effects.append(dict(type="stamina",delta=-END_FATIGUE[key]))
                if key=="F02":effects.append(dict(type="gear_damage",slot="ANY",amount=2))
                row["endings"].append(dict(id=key,title=n["title"],description=text,chronicle_text=text,outcome_type="escape" if key in ADVERSE else "bittersweet" if key in PARTIAL else "good",effects=effects,reward={"materials":PRIZES[key]} if key in PRIZES else {},facts232=[]))
        stories[sid]=row
    return stories

def flags_for(char,edge,saved):
    flags=set(saved.get("flags",()))
    if edge.get("stock235236",0)>=1 and "spentBarter235236" not in flags:flags.add("barter")
    if edge.get("stock235236",0)>=3 and "spentSilver235236" not in flags:flags.add("silver")
    return flags

def has(flags,req):
    return all(any((p[1:] not in flags) if p.startswith("!") else p in flags for p in group.split("/")) for group in req.split())

def allowed(char,edge,saved,choice):
    from app.domains.world import felix212
    c=choice["source235236"]; f=flags_for(char,edge,saved)
    if c["id"] in COST and edge.get("stock235236",0)<COST[c["id"]]:return False
    if c["id"]=="C67_C" and "seenClay" in f:return False
    if "felix" in f and felix212.read(char.narrative or {})["dead"]:f.discard("felix")
    return has(f,c.get("req",""))

def check_threshold(char,edge,test):
    """Bounded native stats, actual gear and learned/starting profession.

    Effective penalties below 3 matter; unlike excess(), an affliction on a
    novice may reduce a check. Origins use their actual creation IDs and
    mastery experience, not the obsolete raw display level. No public DTO.
    """
    from app.domains.world import fate199,fate201,curse202
    from app.domains.crafting import mastery
    profile=fate201.profile(char)
    codes=curse202.active_codes(char);gear=set(edge.get("adventureGear164",()))
    origin=(char.appearance or {}).get("origin")
    def stat(k):
        if k in STATS:
            return curse202.effective_stat(STATS[k],fate199.BASE+profile["allocated"][STATS[k]],codes)
        if k=="скрытая удача":return fate199.BASE+fate199.sealed_luck(fate201.secret(),char.id)
        if k=="погода":return 1 if (edge.get("adventureAir164") or {}).get("weather") in {"rain","storm"} else 3
        if k=="профессия":
            # Inspecting the book/ash-circle uses actual practical familiarity.
            rank=max(mastery.level(mastery.experience(char,x)) for x in ("smith","carpenter","tanner","herbalist","hunter"))
            return 3+min(3,max(int(origin in {"craftsman","herbalist","hunter"}),rank-1))
        return 3
    bonuses={"сила":"EQUIP_WEAPON","ловкость":"CONTENT232_BOOTS","выносливость":"EQUIP_ARMOR","разум":"EQUIP_LIGHT_SOURCE","воля":"EQUIP_WARD"}
    scores=[stat(k)-3+int(bonuses.get(k) in gear) for k in test.split("/")]
    return min(90,max(10,56+sum(scores)/len(scores)*6+min(10,fate199.level_for(profile["xp"])-1)))


def resolve(char,edge,saved,choice):
    from app.domains.world import fate199,fate201,felix212
    c=choice["source235236"]; i=c["id"]; f=flags_for(char,edge,saved)
    if felix212.read(char.narrative or {})["dead"]: f.discard("felix")
    ok=True
    if c.get("test"):
        threshold=check_threshold(char,edge,c["test"])
        ok=fate199.stable_number(fate201.secret(),"235236-check",char.id,saved.get("firstSeenAt"),i)%100<threshold
    if i=="C02_C":
        relation=felix212.read(char.narrative or {})
        ok=ok and bool(relation["seen"] or relation["trust"] or relation["debts"]) and not relation["dead"]
    to=(c.get("alt") if c.get("alt") and has(f,c.get("when","")) else c["to"]) if ok else c["fail"]
    out=c["out"] if ok else c["miss"]
    # Temporary affordability facts are never saved; native mutations occur below.
    f.discard("barter")
    if "silver" not in saved.get("flags",()):f.discard("silver")
    if ok or i not in {"C15_A","C58_B"}:
        for p in c.get("fx","").split():
            if p.startswith("-"):f.discard(p[1:])
            else:f.add(p)
    if to=="S81":f.add("seenClay")
    if to=="S67":
        f.add("well")
        if "stones" in f:out+=" Оба камешка падают в воду. Вместо двух всплесков слышно три.";f.discard("stones")
    if i=="C83_B":
        if "spoke" in f:f.update(("proof","voice"));out="«Сам скажу», — говорит внук. Он суёт выписку за пазуху и бежит к пню."
        else:out+=" Ты ждёшь до последнего. Он так и не поднимает глаз."
    if i=="C60_A":
        out="Осип клянётся над углями." if "witness" in f else "Ты разворачиваешь бересту с отпечатком Осипа."
        for flag,line in [("free","Слов детей Осип не читал. А назвал точь-в-точь."),("dog","Прежде чем пёс выскочил, Ерофей уже крикнул сыну.")]:
            if flag in f:out+=" "+line
        out+=" Кузьма зовёт Митьку голосом Ерофея."
        for flag,line in [("repeat","Ты кашляешь за миг до него. Чёрт сбивается."),("track","Ты отворачиваешься и зовёшь Бурана. Слева приминается трава."),("door","У дома раздаётся лай."),("kids","Митька выглядывает из-за сестры. «Ты, дядя, как папка, только трезвее».")]:
            if flag in f:out+=" "+line
    if to=="S63":out="Внук встаёт у пня и показывает лист. «Чужой тут ты, Кузьма. Наши так в трубу не кашляют»." if "voice" in f else "Ты кладёшь рядом свою выписку. "+("В тот день Аксинья уже год была Авдотье дочерью." if "date" in f else "Голос пустил сам Кузьма. В графе свидетелей стоит отпечаток его копыта.")
    if i=="C23_B":out="Авдотьина бирка чернеет, затягивая в огонь и Ерофееву."
    if i in {"C19_B","C18_C"} and ok:f.add("bag")
    if to=="S40" and i=="C65_B":out="Сундучок вязнет в твоём узле. Дуняша поднимает крик."
    if to=="S19" and i=="C11_B":out="Феликс слышит, как ты называешь его цену, и тащит тебя к повитухе. «Вот у кого управа есть!»"
    if i=="C23_A":out="Феликс видит своё имя и кидается за ограду. У старого дуба ты нагоняешь его."
    if to=="S04" and "cross" in f:out+=" При виде курицы в твоей руке Ерофей шепчет «Опять?»"
    if i=="C04_B":out="Ты бредёшь с курицей в чащу. Между соснами снова белеет знакомый пень."
    if i=="C04_C":out="Ерофей раскрывает книгу и сам зажигает свечу."
    if i=="C48_A":out="Ты возвращаешься за книгой. Сажа с курицы давно смыта."
    if i=="C13_C":f.add("coin")
    if i=="C82_A":f.add("date")
    if to=="S65":f.add("comb")
    if to=="S17" and "comb" in f:f.add("returnedComb");f.discard("comb")
    if i=="C82_B":out+=" В книге Кузьмы проступает признание. Ты прижимаешь лист локтем."
    if i=="C78_A":f.add("stones")
    if to=="S06":f.add("felix")
    if to=="elis" and {"q1","q2","q3"}<=f:out+=" Доска ломается. Елисей ловит тебя за ворот и тихо просит в другой раз спрашивать покороче.";f.add("sore");to="wall"
    if to=="gate" and "iron" in f and "wrapped" not in f and i=="news3":out="Назар накрывает железо рукой. «Только сам решай. Я за всех уже раз решил»."
    if to=="strike" and "raised" in f:out="Колокол уже висит над водой. Ты прикладываешь язык к его краю."
    if to=="work" and "measured" in f:out+=" «У Вавилы теперь и сапоги поместятся»."
    if to=="nazar" and {"wait","grusha"}<=f:out+=" Михей решается. «Груша!» Из-под одеяла высовывается рука."
    if to=="Eiron" and "q3" in f:out+=" Ты вспоминаешь слова печника."
    if to=="S24" and i=="C64_A":out="Ты вытаскиваешь детей. Кочерга задевает что-то мягкое."
    if to=="Eload":f.difference_update({"coat","silver"})
    if to in {"Eiron","Emorn"}:f.discard("iron")
    if to in {"Eone","Emorn"} and fate199.stable_number(fate201.secret(),"235-letter",char.id,saved.get("firstSeenAt"))%5==0:f.add("letter")
    if to in {"Erun","Eiron","Eload"} and {"solo","bet"}<=f:f.add("spoon")
    if i=="C30_C":out="Феликс распахивает суму. Кузьма забывает про вас обоих." if "felix" in f else "Авдотья сыплет чеснок на угли. За кашлем уже не слышно, как вы уходите."
    effects=[]
    if i in COST:
        f.add("spentBarter235236" if i=="C12_A" else "spentSilver235236")
        effects.append(dict(type="metal235236",quantity=COST[i]))
        out="Металл пропадает в золе. Сверху опускается куриное перо." if i=="C12_A" else ("Кузьма принимает три куска металла. На этот раз сдачи нет." if saved.get("rewarded") or i in saved.get("stepClaims",()) else "Кузьма принимает три куска металла. Один возвращает в качестве сдачи.")
        if i=="C33_B":effects.append(dict(type="supply_gain",materials={"scrap_metal":1}))
    if not ok and i in RISK_INJURY: effects.append(dict(type="injury232",amount=RISK_INJURY[i]))
    if not ok and i in {"C12_C","C40_A"}:effects.append(dict(type="supply_loss",quantity=2))
    if "sore" in f and "sore" not in saved.get("flags",()):effects.append(dict(type="injury232",amount=3))
    if "dead" in f and "dead" not in saved.get("flags",()):effects.append(dict(type="felix235236",flags=["felix212_betrayed:236","felix212_dead:236"]))
    if to=="F15" and "felix" in f:effects.append(dict(type="felix235236",flags=["felix212_debt_paid:236","felix212_betrayed:236_sold"]))
    if i in {"C06_B","C11_A","C53_B"} and "felix" in f:effects.append(dict(type="felix235236",flags=["felix212_trusted:236_partner"]))
    if i=="C11_B" and "felix" in f:effects.append(dict(type="felix235236",flags=["felix212_betrayed:236_planned"]))
    if "spoon" in f and to.startswith("E"):effects.append(dict(type="memento232",code="spoon235",name="Ложка Семёна"))
    if "letter" in f and to in {"Eone","Emorn"}:effects.append(dict(type="memento232",code="letter235",name="Письмо Устиньи. Двадцать первая годовщина."))
    # The authorial demo omitted this receipt when it showed the next scene
    # immediately. Our transactional game must explain the action separately.
    # A terminal blank is filled only by the committed ending in adventure164.
    from app.domains.world.prose239 import BRIDGES
    if manuscript()[to]["choices"] and not out.strip():
        out=BRIDGES[i]
    return {**choice,"next_scene":to if manuscript()[to]["choices"] else None,"ending_id":None if manuscript()[to]["choices"] else to,"result_text":out.strip(),"effects":effects,"replaceFlags235236":sorted(f)}

def scene_view(scene,saved,char=None):
    f=set(saved.get("flags",())); k=scene["id"]; text=scene["text"];art=scene.get("art232")
    if char is not None:
        from app.domains.world import felix212
        if felix212.read(char.narrative or {})["dead"]:f.discard("felix")
    last=(saved.get("decisions") or [{}])[-1].get("choiceId")
    if k=="S67" and "voice" in f:text="Авдотья сыплет золу в колодец. Внук уже ушёл к пню. Из глубины доносится женский кашель."
    if k=="S67" and "seenClay" in f:text+=" Земля у колодца усыпана мелкими осколками. Собирать уже нечего."
    if k=="S17" and "father" in f:text+="\n\nЕрофей запыхался. «Догнал всё-таки. Вы уж мне помогите, одного они меня не послушают»."
    if k=="S17" and "returnedComb" in f:text+="\n\nДуняша молча берёт материнский гребень. Митька подставляет ей лохматую макушку."
    if k=="S34" and last=="C25_C":text=text.replace("Вы застаёте Авдотью","Вы догоняете Авдотью")
    if k=="S12" and "cached" in f:text="На полях книги уже появился рисунок. Ты бежишь по кругу с белой курицей под мышкой. Чёрт старательно дорисовывает перья."
    if k=="S11" and "felix" in f:text+="\n\nФеликс мнёт шапку. «Я этому Кузьме с прошлой осени три горсти удачи должен. Думал, и моя бумага под шумок сгорит»."
    if k=="S31" and "felix" in f:text+="\n\nФеликс бледнеет. «А если скажу, где серебро, отпустишь?»"
    if k=="S39" and {"felix","hint"}<=f:text="Феликс не соврал. "+text
    if k=="S40":text+=" Феликс уже за поворотом." if "felix" in f else " Рыжая лиса перебегает дорогу."
    if k=="S66" and "felix" in f:text+=" Феликс осторожно подвигает к нему ещё один лист."
    if k=="S72" and "door" in f:text="Дети остаются за засовом. Ты выбираешься через окно. "+text
    if k=="S73":text=("Дуняша отводит брата к поленнице. " if "kids" in f else "")+("«И тебе псиной несёт?» " if "smell" in f else "Осип выжимает подол прямо на твои сапоги. ")+text
    if k in {"S56","S60"}:
        for flag,line in [("contract","У тебя с собой договор."),("mittens","Рукавицы всё ещё пахнут овчиной."),("witness","Осип придвигается к огню.")]:
            if flag in f:text+=" "+line
    if k=="S62" and "proof" in f:text+="\n\nНа второй странице стоит Авдотьино имя."
    if k=="S24" and "father" in f and last=="C64_A":text+=" Митька показывает на шов. Из него торчит клок отцовской рубахи."
    if k=="S41" and last=="C35_B":text="Кузьма пытается сложить печать из двух кусков. На каждом проступает половина слова «Погашено». "+text
    if k=="S41" and "proof" in f:text+=" Ты узнаёшь почерк Кузьмы."
    if k=="S32" and "old" in f:text+=" От имени Авдотьи уже ничего не осталось."
    if k=="news" and "hook" in f and "tower" not in f:text+=" Из щели под порогом торчит крюк Елисея. Ты подбираешь его."
    if k=="gate" and "raised" in f:text+=" Колокол уже над водой."
    return text,art

def ending_view(ending,saved):
    f=set(saved.get("flags",()));k=ending["id"];text=ending["description"]
    if k=="F07":
        text=text.replace("пересчитывает серебро","пересчитывает металл").replace("Под конец отбирает у него лишнюю монету и суёт тебе в ладонь.", "Под конец проверяет, что Кузьма не взял лишнего.")
    if k=="F06" and "old" in f:text+=" На лавке остаётся старушечья шаль. Ерофей долго ищет, кому её вернуть."
    if k=="F09" and "proof" in f:text+=" Ты оставляешь дело Авдотьи открытым."
    if k=="Eone" and {"wait","grusha"}<=f:text+="\n\n«Груша!» — зовёт Михей. Женщина у обрыва протягивает ладонь. Теперь руки встречаются."
    if k=="Emorn":
        text+=("\n\nМать Назара, умытая и перевязанная, просит хлеба. «С тмином. А то опять весь выберете»." if "doctor" in f or {"water","linen"}<=f else "\n\nНазар садится у постели матери и подолгу греет ей руки. Воду выносят нетронутой.")
        if "lights" in f:text+=" При свете ламп повитуха успевает в крайний дом. Из-за занавески доносится первый крик."
        if "family" in f:text+="\n\nУстинья подходит к отцу и развязывает ленту. «Теперь ты попробуй». Старик принимается плести косу."
    if k=="Eone" and "measured" in f:text+=" Под навесом Вавила впервые вытягивает ноги во весь рост."
    if k in {"Erun","Eiron","Eload"} and {"solo","bet"}<=f:text+=" На пне лежит ложка Семёна. Ты подбираешь её, только когда сосна остаётся за спиной."
    if k=="Erun" and "family" in f:text+="\n\nПо дороге до самого леса рассыпан тмин."
    if k in {"Eone","Emorn"} and "letter" in f:
        text+="\n\nДвадцать первая годовщина. На сгибе письма засохла крошка. «У нас теперь всякий год в этот день пекут два пирога. Первый за тех, кого дождались. Второй ставят на подоконник. "+("Сегодня звонарь велел второй сделать побольше. Опять из лесу скрипит.»" if k=="Eone" else "Поутру у окна следы. Маленькие, босые. С тмином у нас по-прежнему худо. Никто не ест».")+"\n\nУстинья. Год двадцать первый от той ночи."
    return {**ending,"description":text,"chronicle_text":text}


def dead_felix_scene(story,scene,raw):
    """An earlier externally confirmed death wins over an interrupted encounter."""
    from app.domains.world import felix212
    if story["id"]!="ADV_232_DEVILS236" or scene["id"] not in {"S06","S45","S53","S58"} or not felix212.read(raw)["dead"]:
        return scene
    return {**scene,"title":"Пустое место у костра","text":"Знакомый свист умолк. Феликса уже нет среди живых. У пня слышен голос Осипа.",
            "choices":[dict(id="resume_dead_felix236",label="Выслушать Осипа",result_text="Ты оставляешь прежний уговор в прошлом и идёшь на голос.",requirements=[],set_flags=[],effects=[],next_scene="S43",ending_id=None)]}
