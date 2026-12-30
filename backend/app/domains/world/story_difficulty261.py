"""Story-specific authored hazards for 261. Uses 260 sealed D20, not another RNG.
No new inventory system; all physical costs are existing adventure effects.
Saved pilot admissions drain with flags off. Only marked scenes receive prose.
"""
from app.core.config import settings
from app.domains.crafting import mastery
from app.domains.world import difficulty260, curse202, fate199, fate201, weather130
from app.models.game import ItemCategory

KEY="storyDifficulty261"
PREP=":prep261"
FAIL_SUFFIX="_261_ESCAPE"
# stat, DC, gear tag, profession, explicit preparation, injury type,
# primary and changed sensory clue, actual failed action prose.
# Not a generic tax on conversation: these are acts with an identifiable source of uncertainty.
ROWS={
"01":("EXTRA_SEAT",[
("S02","C02_B","dexterity",13,"EQUIP_LIGHT_SOURCE","hunter","tonic","fear","Пол у двери просел; с печи видно каждую тень.","Хозяйка то и дело переводит взгляд на щель чулана.","Скрип выдал тебя. Ты выскочил в дверь прежде, чем хозяйка успела задвинуть засов. Журнал остался в чулане."),
]),
"02":("NAMING_WELL",[
("S02","C02_A","will",14,"EQUIP_WARD","herbalist","ritual_salt261","fear","В голосах слышно эхо, отстающее от слов.","На этот раз шёпот торопится и перебивает собственные слова.","Голоса перебили загадку; ларец ушёл под воду. Ты оборвал разговор и отступил от сруба."),
]),
"03":("LIVING_FUNERAL",[
("S05","C05_B","charisma",14,"EQUIP_ARMOR","hunter","tonic","fear","Носильщики переговариваются у крестов, но шагов пока нет.","Человек за крышкой снова замолкает при каждом скрипе сапог.","Приказчик не решился высунуть нож. Пришлось самому перетереть путы о крест и уйти в овраг, оставив гроб общине."),
]),
"04":("EYES_MERCHANT",[
("S04","C04_A","intellect",14,"EQUIP_WARD","carpenter","ritual_salt261","fear","У печати на залоге воск продавливается ногтем.","На свёртке печать уже затвердела; торговец держит палец на строке.","Купец заметил подмену и закрыл свёрток. Чтобы не отдавать ещё одну клятву, ты ушёл без сделки."),
]),
"05":("LAST_FIRE",[
("S06","C06_A","will",15,"EQUIP_WARD","herbalist","ritual_salt261","fear","Ком сажи глухо шипит при каждом ударе деки.","Ком сажи на этот раз подхватывает слова раньше Саввы.","Савва запнулся, чужие голоса заглушили обещание. Ты отошёл от костра прежде, чем сажа успела примерить твоё лицо."),
]),
"06":("HONEY_APIARY",[
("S02","C02_A","intellect",14,"EQUIP_ARMOR","herbalist","smoke261","fear","Под бумагой шуршат тонкие жёлтые крылья.","Лист горячий, с его краёв поднимается густой рой.","Лист слипся, рой закрыл строки. Ты выбрался через окно, так и не прочитав нужную запись."),
]),
"07":("DEAD_DOUBLE",[
("S04","C04_A","strength",13,"EQUIP_TOOL","carpenter","tonic","dislocation","Под свежей землёй виден влажный край досок.","Края ямы осыпаются; под ногами шевелится песок.","Подкоп обрушился. Ты сохранил себе выход из оврага, но содержимое могилы осталось под землёй."),
]),
"08":("GALLOWS_HOARD",[
("S03","C03_A","intellect",14,"EQUIP_TOOL","hunter","rope261","dislocation","В глине у валуна видна щель, куда уходит старый шнур.","Валун на этот раз лежит косо; старый шнур натянут.","Камень съехал, засыпав щель. Ты отступил, не потянув старую петлю; сундук остался под межой."),
("S10","C10_A","strength",13,"EQUIP_BACK","carpenter","rope261","dislocation","Корни сжали край свёртка, под ним попадаются обвязки.","Корни дрожат от прикосновения; свёрток зажат сильнее.","Под корнями осыпалась земля. Ты оставил тяжёлый свёрток, не успев его вынуть."),
("S11","C11_A","strength",13,"EQUIP_BACK","carpenter","rope261","dislocation","Ручки сундука целы, но вес приходится на одну сторону.","Одна ручка рассохлась; сундук при подъёме будет клониться.","Дерево ручки треснуло. Пришлось оставить сундук и уйти, пока путы снова не затянулись."),
("S11","C11_B","dexterity",12,"EQUIP_BACK","hunter","rope261","dislocation","Последние обвязки держат ящик на перекошенной раме.","Рама дрогнула; свободная обвязка почти ушла под клад.","Обвязки провалились в щель. Ты оставил добычу, чтобы не потащило следом."),
]),
"09":("FLOUR",[
("S04","C04_A","dexterity",14,"EQUIP_ARMOR","hunter","rope261","bleeding","Пальцы крутятся в щели, будто ищут опору.","На этот раз рука успела высунуться дальше, костяшки цепляют мешковину.","Мешковина порвалась; парень отдёрнул руки и побежал вдоль канавы. Ты выбрался на берег без находки."),
]),
"10":("REEDS",[
("S04","C04_A","dexterity",14,"EQUIP_TOOL","hunter","rope261","hypothermia","Сырой узел скользит между пальцами.","Верёвка натянулась в сторону дна, узел затягивается.","Снасть сорвалась, узел скрылся под лодкой. Ты вернулся на гать; помочь голосу не удалось."),
]),
"11":("AXE",[
("S04","C04_A","strength",14,"EQUIP_TOOL","carpenter","tonic","dislocation","Из-под корня выглядывает перекошенная щепа.","Пень просел, под корнем скользит сырая земля.","Пень прижало к земле. Ты выскочил из-под корней, не достав спрятанную половину печати."),
]),
"12":("ECHO",[
("S02","C02_A","intellect",14,"EQUIP_TOOL","carpenter","rope261","dislocation","Ось едва держится в гнезде, канат трётся о край.","Нижний барабан дёргается отдельно; ось уже вышла из паза.","Стопор вылетел. Ты отошёл от ворота, пока натянутый канат не захлестнул настил; спуск остался закрыт."),
]),
"13":("THAW",[
("S02","C02_A","dexterity",14,"EQUIP_WARD","tanner","ritual_salt261","hypothermia","Нить хрупка, хотя по ней тянется иней.","Иней движется вдоль нити; последний стежок уже примерз.","Нить оборвалась, имя так и не проступило. Ты отдал варежку и вышел с прилавка на сухую тропу."),
("L227_13_09","L227_13_C09_0","dexterity",13,"EQUIP_TOOL","tanner","rope261","hypothermia","Свободный конец нити дрожит под тяжестью завесы.","Завеса потяжелела от инея, перекладина накренилась.","Завеса упала поперёк веранды. Ты отошёл от перекладины, не успев открыть свет; путь наружу ещё остался."),
]),
}
RULES={("ADV_164_"+num+"_"+suffix,*r[:2]):r[2:] for num,(suffix,rs) in ROWS.items() for r in rs}
STORIES=frozenset(k[0] for k in RULES)
FAIL_ENDINGS=frozenset(s+FAIL_SUFFIX for s in STORIES)
# Use the same seal and admission that 260 supports. Fresh scenes only.
def admits(story):
    return settings.enable_difficulty260 and len(settings.fate201_secret.encode())>=32 and story["id"] in STORIES

def start(char,saved,story):
    # No roll from a request time. New genuine attempts carry a different
    # ordinal; refresh, preparation choice and competing alternatives cannot reroll.
    saved[KEY]={"v":1,"attempt":int(saved.get("retries227",0)), "air":weather130.conditions().public()}
    if difficulty260.admits(story):
        saved[difficulty260.KEY]=1
        difficulty260.snapshot_air(saved)
    else:
        saved.pop(difficulty260.KEY,None)
        saved.pop(difficulty260.AIR,None)

def active(saved):
    return (saved.get(KEY) or {}).get("v")==1

def add_endings(stories):
    return {sid:({**s,"endings":[*s["endings"],dict(id=sid+FAIL_SUFFIX,title="Дорога оборвалась",outcome_type="costly",description="До очага надо добраться другим путём.",chronicle_text="Встреча прервалась до развязки.",effects=[])]} if sid in STORIES else s)
            for sid,s in stories.items()}

def _roll(char,saved,story,scene,domain):
    return difficulty260.stable_d20(settings.fate201_secret, "story261",domain,char.id,story["id"],saved.get("firstSeenAt",0), saved[KEY]["attempt"],scene["id"])

def changed(char,saved,story,scene):
    # This hidden physical circumstance is determined once per admitted scene
    # from immutable server identity, not per click. It is never serialized to DTO.
    return _roll(char,saved,story,scene,"circumstance")<=8

def describe(char,saved,story,scene,description):
    if not active(saved) or len(settings.fate201_secret.encode())<32:return description
    rules=[v for k,v in RULES.items() if k[:2]==(story["id"],scene["id"])]
    if not rules:return description
    index=7 if changed(char,saved,story,scene) else 6
    # Physical alternatives in one scene can share a cue; pick the first
    # authored scene cue rather than displaying a clue next to a button.
    return description+" "+rules[0][index]

def covers(saved,story,scene,choice):
    return active(saved) and (story["id"],scene["id"],choice["id"]) in RULES

def prep_code(saved,story,scene,choice,edge):
    rule=RULES.get((story["id"],scene["id"],choice["id"]))
    if not active(saved) or not rule or len(settings.fate201_secret.encode())<32:return None
    code=rule[4]
    return code if (edge.get("stock261") or {}).get(code,0)>0 else None

PREP_NAMES={"rope261":"закрепить страховочную верёвку","smoke261":"зажечь дымовую смесь","ritual_salt261":"использовать обрядовую соль","tonic":"выпить отвар"}
def prep_label(code):return PREP_NAMES[code]+" (1)"

def _bag(items):
    return any(i.quantity>0 and i.durability>0 and i.equipped_slot=="BACK" and i.category==ItemCategory.ARMOR for i in items)

def stock(items):
    result={}
    for i in items:
        if i.category==ItemCategory.CONSUMABLE and not i.equipped_slot and i.quantity>0:
            result[i.template_code]=result.get(i.template_code,0)+i.quantity
    return result

def evaluate(char,raw,edge,items,story,saved,scene,choice,prepared=False):
    rule=RULES.get((story["id"],scene["id"],choice["id"]))
    if not active(saved) or not rule or edge.get("buffyHut245") or len(settings.fate201_secret.encode())<32:return None
    stat,dc,gear,job,code,injury,cue,changed_cue,failure=rule
    p=fate201.profile(char)
    val=curse202.effective_stat(stat,fate199.BASE+p["allocated"][stat],curse202.active_codes(char))
    score=max(-2,min(5,(val-fate199.BASE)//3))
    gear_ok=_bag(items) if gear=="EQUIP_BACK" else gear in edge.get("adventureGear164",())
    score+=2*int(gear_ok)
    origin=(getattr(char,"appearance",None) or {}).get("origin")
    rank=mastery.level(mastery.experience(char,job))
    score+=min(2,max(int(origin==job),rank//2))
    air=saved[KEY]["air"]
    dc+=2*int(changed(char,saved,story,scene))+int(air.get("weather") in {"rain","storm"})+int(air.get("part")=="night")
    die=_roll(char,saved,story,scene,"decision")
    using=prepared and stock(items).get(code,0)>0
    effects=[{"type":"medicine","code":code}] if using else []
    note=("Подготовка использована: "+prep_label(code).rsplit(" (1)",1)[0]+". " if using else "")
    # Inventory debit is executed inside existing native choice transaction.
    margin=die+score+fate199.sealed_luck(fate201.secret(),char.id)-dc+4*int(using)
    if die==20:tier="critical_success"
    elif die==1:tier="critical_failure"
    elif margin>=0:tier="success"
    elif margin>=-3:tier="partial"
    else:tier="failure"
    substitute=None
    injury_code=None
    if tier in ("failure","critical_failure"):
        # Bounded non-guaranteed harm; no invented direct spark penalty.
        effects.append({"type":"stamina","delta":-5 if tier=="failure" else -8})
        if tier=="critical_failure":effects.append({"type":"injury","severity":"minor"});injury_code=injury
        substitute={**choice,"ending_id":story["id"]+FAIL_SUFFIX,"next_scene":None,"set_flags":[],"effects":[],"result_text":failure}
    elif tier=="partial":
        effects.append({"type":"stamina","delta":-3})
        note+="Потребовалась ещё одна попытка; силы ушли быстрее."
    elif tier=="critical_success":note+="Удалось действовать сразу, без дополнительных потерь."
    # Taking a whole bulky chest without a working bag/rope is physically
    # impossible. Even a natural 20 can only carry the smaller authorized haul.
    if substitute is None and story["id"].endswith("GALLOWS_HOARD") and choice["id"] in {"C10_A","C11_A","C11_B"}:
        if not _bag(items) and not using:
            substitute={**choice,"ending_id":"END_164_08_PARTIAL_LOOT","next_scene":None,"effects":[],"set_flags":[],
                        "result_text":"Без сумы или перевязи тяжёлый клад не унести. Ты выбрал лишь небольшой обломок металла, оставив остальное."}
        elif tier=="partial":
            eid="END_164_08_SOULS_FREED_HAUL" if choice["id"]=="C11_A" else "END_164_08_PARTIAL_LOOT"
            substitute={**choice,"ending_id":eid,"next_scene":None,"effects":[],"set_flags":[],
                        "result_text":"Тяжёлую часть клада пришлось оставить; ты забрал только то, что удалось надёжно закрепить."}
    return dict(tier=tier,effects=effects,prose=note.strip(),choice=substitute,injury=injury_code)
