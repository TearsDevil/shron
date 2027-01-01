"""DV 073–084 as native Fate201 scenes. No separate prison or inventory.

Admission is pinned by the existing village300 capture transaction. Native
decisions are mirrored to the personal book; only native settlement releases
the character and the exact custody ledger. Old episodes remain readable.
"""
from copy import deepcopy
from app.core.config import settings

ROOT="DV331_73"
KEY="native331"
EXIT_SUFFIX=".NATIVE331"
FLAG="dv331_"
COST={
    "DV-075.R309-01":4,"DV-075.R309-03":2,"DV-076.R309-03":2,
    "DV-077.R309-01":4,"DV-077.R309-02":3,"DV-079.R309-03":4,
    "DV-081.R309-01":4,"DV-081.R309-02":3,"DV-082.R309-03":5,
    "DV-083.R309-02":3,"DV-083.R309-03":4,"DV-084.R309-02":3,
}
RETURN={"DV-080.R309-01":None,"DV-080.R309-03":1}
def enabled(raw=None):
    from . import village588
    if settings.app_env.strip().lower()=='production':return village588.pinned(raw)
    return settings.enable_village331 and settings.app_env in ("development","test","staging")
def native(mark):return isinstance(mark,dict) and mark.get(KEY) is True
def stage(n,after=False):return f"DV331_{n}"+("_A" if after else "")
def exit_id(n):return f"DV-{n:03}"+EXIT_SUFFIX
def exit_option(n):return {"id":exit_id(n),"label":"Продолжить после настоящего освобождения","need":[],"add":[],"to":85}
def native_id(action,after=False):return "DV331_"+action.replace("DV-","").replace(".","_")+("_A" if after else "")
def original(action):
    if not action.startswith("DV331_") or "_R309-" not in action:return None
    x=action.removeprefix("DV331_").removesuffix("_A")
    n,a=x.split("_",1)
    return "DV-"+n+"."+a

def extend(data,root):
    import json
    j=json.loads((root/"village309_late.json").read_text(encoding="utf8"))
    flags=set()
    new=[]
    for n in range(73,85):
        row=j["nodes"][str(n)]
        for after in ([False,True] if any(o["to"]==n for o in row["opts"]) else [False]):
            choices=[]
            for a in row["opts"]:
                action=a["id"]
                if after and a["to"]==n:continue
                ident=native_id(action,after)
                facts=[FLAG+x for x in a["add"]]
                required=[FLAG+x for x in a["need"]]
                flags.update(facts+required)
                effects=[{"type":"flag","name":x} for x in facts]
                if action in COST:effects.append({"type":"stamina","delta":-COST[action]})
                label=a["label"]
                prose=" ".join(j["notes"].get(x,"") for x in a["add"]).strip() or "Ты продолжаешь путь."
                if action in RETURN:
                    # The native inventory, not a literary prop, is authoritative.
                    label="Сверить опись и вернуть свои вещи" if RETURN[action] is None else "Забрать свою вещь по описи"
                    prose="Писарь сверяет настоящий список изъятого."
                    effect={"type":"return"}
                    if RETURN[action] is not None:effect["limit"]=RETURN[action]
                    effects.append(effect)
                to=a["to"]
                outcome={"id":"O_"+ident,"priority":0,"weight":1,"result_text":prose,"effects":effects,"xp":0}
                if to>=85:
                    outcome["ending_id"]="END_DV331_EXIT"
                    effects.append({"type":"release"})
                else:outcome["next_scene"]=stage(to,to==n)
                c={"id":ident,"label":label,"outcomes":[outcome]}
                if required:c["guard"]={"all":[{"eq":["flag."+x,True]} for x in required]}
                choices.append(c)
            # Actual native transfer, ransom and worked release as alternate
            # paths; they do not start another custody episode or recapture.
            if n==76:
                choices.append({"id":"DV331_TRANSFER"+("_A" if after else ""),"label":"Идти со связкой переводимых",
                    "outcomes":[{"id":"O_DV331_TRANSFER","priority":0,"weight":1,"result_text":"Караул переводит тебя вместе с остальными в другое помещение. Прежняя опись остаётся в силе.",
                      "effects":[{"type":"flag","name":"dv331_transfer"}],"xp":0,"next_scene":"D06"}]})
                flags.add("dv331_transfer")
            if n==78:
                choices.extend([
                    {"id":"DV331_BRIBE","label":"Положить припрятанный янтарь в чашу","guard":{"eq":["item.bog_amber",True]},
                    "outcomes":[{"id":"O_DV331_BRIBE","priority":0,"weight":1,"result_text":"Надзиратель принимает янтарь и разрешает выйти. Изъятое остаётся в описи.",
                      "effects":[{"type":"consume","code":"bog_amber"},{"type":"release"}],"xp":0,"ending_id":"END_DV331_DEAL"}]},
                    {"id":"DV331_WORK","label":"Отработать наказание у дровяного навеса","guard":{"gte":["state.stamina",8]},
                    "outcomes":[{"id":"O_DV331_WORK","priority":0,"weight":1,"result_text":"Работа принята. Писарь закрывает наказание и сверяет опись.",
                      "effects":[{"type":"stamina","delta":-8},{"type":"return"},{"type":"release"}],"xp":0,"ending_id":"END_DV331_WORK"}]}
                ])
            # An exhausted prisoner can still read the scene; risky physical
            # escape can wound through native Five Sparks, never a second debit.
            if n==81:
                choices.append({"id":"DV331_RISK","label":"Рвануться сквозь давку","outcomes":[
                    {"id":"O_DV331_RISK_OK","priority":50,"weight":1,"when":{"gte":["state.stamina",12]},"result_text":"Ты удержался на ногах и добрался до бокового хода.","effects":[{"type":"stamina","delta":-8},{"type":"hp","delta":-8}],"xp":0,"next_scene":stage(83)},
                    {"id":"O_DV331_RISK_BAD","priority":0,"weight":1,"result_text":"Толпа прижимает к ступеням. Дорога обрывается.","effects":[{"type":"death","encounter":"story"}],"xp":0,"ending_id":"END_CAUGHT"}
                ]})
            if not any(c.get("guard") is None for c in choices):
                raise ValueError("native DV needs free choice")
            new.append({"id":stage(n,after),"title":row["title"],"text":row["text"],
                        "location":"Подземный острог","art":"ART204_04_STOCKADE.jpg","choices":choices})
    endings=[
     {"id":"END_DV331_EXIT","title":"Выход из подземного острога","description":"Ты покинул острог. Судьба изъятых вещей отмечена в настоящей описи.","success":False,"category":"escape","xpEligible":False},
     {"id":"END_DV331_DEAL","title":"Сделка с надзирателем","description":"Договор выполнен. Незабранное имущество осталось у охраны.","success":False,"category":"escape","xpEligible":False},
     {"id":"END_DV331_WORK","title":"Наказание завершено","description":"Писарь закрыл наказание. Возвращённое имущество перечислено в описи.","success":False,"category":"survival","xpEligible":False}]
    return {**data,"dv331_root":ROOT,"flags":list(dict.fromkeys([*data["flags"],*sorted(flags)])),
        "scenes":[*data["scenes"],*new],"endings":[*data["endings"],*endings]}

def seed(run,facts,cat):
    supported=set(cat["flags"])
    run["stage"]=ROOT
    run["flags"]=sorted(set(run.get("flags",()))|{FLAG+x for x in facts if FLAG+x in supported})

async def accepted(db,char,run,choice,result,revision):
    from app.api import village299
    from app.domains.world import village300,village301,village312,village315
    raw=deepcopy(char.narrative or {})
    mark=raw.get(village300.KEY)
    origin=run.get("custodyOrigin286") or {}
    if not native(mark) or origin.get("story")!="DV" or origin.get("revision")!=mark.get("revision"):return
    evidence=mark.setdefault("history331",[])
    # Revision is native operation sequence; never count a replay twice.
    if any(x["revision"]==revision for x in evidence):return
    evidence.append({"revision":revision,"stage":run["decisions"][-1]["stage"],"choice":choice["label"],
        "result":run["decisions"][-1]["result"],"ending":run.get("ending")})
    a=original(choice["id"])
    if a:
        saved=raw[village299.KEY];path=saved["path"]
        n,facts,_=village299.replay(path,saved["version"],max(84,saved.get("edition",36)))
        pick=next((o for o in village299.options(n,facts,saved["version"],84) if o["id"]==a),None)
        if pick is None:raise RuntimeError("native DV path diverged")
        path.append(a);saved["edition"]=max(84,saved.get("edition",36))
        # Existing journal stores measured API receipt, not a second action.
        ledger=raw.setdefault(village301.KEY,{"receipts":{},"obligations":{}})
        village312.record(raw,ledger,a)
        ledger["receipts"][a]={"selected":None,"prose":evidence[-1]["result"],
          "hp":0,"stamina":0,"xp":0,"items":[],"wear":[],"injury":""}
        for row in (result or {}).get("changes",()):
            if row.get("kind")=="hp":ledger["receipts"][a]["hp"]=row.get("delta",0)
            if row.get("kind")=="stamina":ledger["receipts"][a]["stamina"]=row.get("delta",0)
    char.narrative=raw
    # Existing protected keepsake, earned only by actual native choice.
    if a and village315.enabled(char.narrative) and (a in village315.SOURCE.values() or a in village315.USE):
        await village315.apply(db,char,a,char.narrative[village299.KEY]["path"])
