"""Native custody source and confirmed evidence for the Bread saga."""
from app.core.config import settings
STORY="ADV_336_BREAD"
ROOT="B336_01"
STATE="roadStories164"
def eligible(raw,story,edge):
    row=(raw.get(STATE) or {}).get("ADV_329_AGLAYA",{})
    return row.get("lastEnding") in {"A_E1","A_E2"}
def extend(data):
    def c(id,label,prose,next=None,end=None,flags=(),effects=()):
        o={"id":"O_"+id,"priority":0,"weight":1,"result_text":prose,
           "effects":[*effects,*({"type":"flag","name":x} for x in flags)],"xp":0}
        o["next_scene" if next else "ending_id"]=next or end
        return {"id":id,"label":label,"outcomes":[o]}
    def s(id,title,text,*choices):return dict(id=id,title=title,text=text,location="Острог: хлебная клетка",art="ART204_04_STOCKADE.jpg",choices=list(choices))
    scenes=[
      s(ROOT,"Хлебная клетка","Ночью тебя взвешивают вместе с кандалами. «Чтоб к утру не убавилось».",
        c("B336_01_A","Спросить зачем","Узник кивает на хлебную ведомость.","B336_02"),
        c("B336_01_B","Запомнить положение гирь","Гири переставляют после взвешивания.","B336_03",flags=["bread336_weight"]),
        c("B336_01_C","Заявить о чужом аресте","Писец требует объяснений.","B336_04")),
      s("B336_02","Доля","На каждого узника выписывают два хлеба. На лавке один.",
        c("B336_02_A","Поделиться хлебом с соседом","Сосед сообщает время вывоза муки.","B336_03",flags=["bread336_loaves"]),
        c("B336_02_B","Спрятать корку и ждать караул","Корка осталась у тебя до следующего допроса.","S03"),
        c("B336_02_C","Потребовать второй хлеб при карауле","Писец зовёт тебя к окошку.","B336_04")),
      s("B336_03","Мера","На дне гири воск и три волокна мешковины.",
        c("B336_03_A","Позвать сокамерника в свидетели","Скол на гире записан со слов очевидца.","B336_04",flags=["bread336_weight"]),
        c("B336_03_B","Запомнить скол и ждать караул","След остался в памяти.","S03",flags=["bread336_weight"])),
      s("B336_04","Окошко","Писец предлагает снять обвинение, если указать, где Аглая.",
        c("B336_04_A","Отработать наказание вместо выдачи адреса","Писец принимает работу и сверяет опись.",end="END_DV331_WORK",effects=[{"type":"stamina","delta":-8},{"type":"return"},{"type":"release"}]),
        c("B336_04_B","Отказаться от сделки","Тебя вернули к действующему караулу.","S03"),
        c("B336_04_C","Сообщить настоящий адрес","Писец подал ходатайство; выход остаётся по правилам острога.","S03",flags=["bread336_betrayal"]))
    ]
    scenes[-1]["choices"][0]["guard"]={"gte":["state.stamina",8]}
    return {**data,"bread336_root":ROOT,"flags":[*data["flags"],"bread336_weight","bread336_loaves","bread336_betrayal"],"scenes":[*data["scenes"],*scenes]}
def collect(raw,run):
    origin=run.get("custodyOrigin286") or {}
    if origin.get("story")!=STORY:return
    saved=(raw.get(STATE) or {}).get(STORY)
    if not saved:return
    flags=set(saved.get("flags",()))
    for name in run.get("flags",()):
        if name.startswith("bread336_"):flags.add("FLAG_"+name.removeprefix("bread336_").upper())
    saved["flags"]=sorted(flags)
