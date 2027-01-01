"""Natural admission via the existing road-aside lane, only in the closed build."""
import hashlib
from app.core.config import settings
from app.domains.world import village315, tale_discovery215, wisdom266

KEY="village316"
PREFIX="village316:"
ROWS=(
    dict(id=PREFIX+"tracks", region="REG_045_BLACKWOODS",label="Рассмотреть зарубки на пне",
         title="Дорога без следа",description="На пне вырезаны три крыши. За последней зарубкой тропа исчезает в корнях. От края леса тянет печным дымом.",
         hear="Запомнить зарубки",result="Ты срисовал отметки. У очага можно собраться и проверить этот путь."),
    dict(id=PREFIX+"rumour",region="REG_045_BLACKWOODS",label="Выслушать встречного путника",
         title="Чужой счёт",description="Путник пересчитывает крыши на пальцах. Одну не считает. Куда идти за ней, объясняет с оглядкой на лес.",
         hear="Расспросить о дороге",result="Путник объяснил, где искать пропавший поворот. Ты отметил его в личной записи."),
    dict(id=PREFIX+"reed",region="REG_045_ROTTEN_MIRE",label="Прочитать бирку на камыше",
         title="Бирка без двора",description="На связке камыша болтается деревяшка с зарубкой. На обороте — сбивчивое описание дороги к дворам.",
         hear="Переписать отметку",result="Ты записал дорожную отметку, не трогая чужую связку. У очага можно сверить путь."),
)
BY_ID={r["id"]:r for r in ROWS}

def enabled(raw=None):
    from . import village588
    if settings.app_env.strip().lower()=='production':return village588.admitting() if raw is None else village588.pinned(raw)
    return settings.enable_village316 and village315.enabled()
def known(raw):
    saved=raw.get("village299") or {}
    return bool(saved.get("path") or (raw.get(KEY) or {}).get("heard"))
def available(raw,edge):
    from . import village588
    gate=(village588.admitting() or village588.scene_pinned(edge)) if settings.app_env.strip().lower()=='production' else enabled()
    return gate and not known(raw) and tale_discovery215._safe(edge)
def offer(raw,edge,region,char):
    from . import village588
    if settings.app_env.strip().lower()=='production' and not village588.admitting():return None
    if not available(raw,edge) or char is None or char.hp<=0 or edge.get("roadAsideScene129") or edge.get("asideUsed129"):
        return None
    # A single stable roll per completed route; no GET/retry rerolls. A
    # refused clue may return on another real journey. No mandatory diversion.
    if not edge.get("limit") or edge["solved"]<edge["limit"]:return None
    rows=[r for r in ROWS if r["region"]==region]
    passed=(raw.get(KEY) or {}).get("passed",[])
    rows=[r for r in rows if r["id"] not in passed] or rows
    if not rows:return None
    seed=f"village316:{char.id}:{raw.get('journeys',0)}:{region}"
    n=int.from_bytes(hashlib.sha256(seed.encode()).digest()[:8],"big")
    return rows[(n//100)%len(rows)] if n%100<35 else None
def current(raw,edge,region):
    row=BY_ID.get(edge.get("roadAsideScene129"))
    return row if row and row["region"]==region and available(raw,edge) else None
def present(row):
    return dict(id=row["id"],title=row["title"],description=row["description"],choices=[
        dict(id="aside129:"+row["id"]+":hear",label=row["hear"],stamina_cost=0),
        dict(id="aside129:"+row["id"]+":leave",label="Продолжить путь",stamina_cost=0)])
def choose(raw,edge,row,action):
    from app.domains.world import survival,decision_receipt163
    prefix="aside129:"+row["id"]+":"
    survival.check(action in (prefix+"hear",prefix+"leave") and available(raw,edge),"След уже изучен")
    result="Ты оставил след на потом."
    if action==prefix+"hear":
        raw[KEY]={**(raw.get(KEY) or {}),"heard":row["id"],"journey":raw.get("journeys",0)}
        from . import village588
        village588.heard(raw,edge,row['id'])
        wisdom266.mark(raw,"village316")
        result=row["result"]
    else:
        prior=raw.get(KEY) or {}
        raw[KEY]={**prior,"passed":list(dict.fromkeys([*prior.get("passed",[]),row["id"]]))}
    from . import village588
    edge.pop(village588.KEY,None)
    edge.pop("roadAsideScene129",None)
    edge["notice"]=edge[decision_receipt163.PROSE]=result
    return result
