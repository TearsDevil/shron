"""Personal aftermath of the completed village. Reuse its local ledger and road receipts."""
from app.core.config import settings
from app.domains.world import village315,tale_discovery215,wisdom266,life153,fate201

PREFIX="village317:"
ROWS={
 "thanks":dict(title="Посылка с дороги",label="Остановиться у свёртка",
  description="Под навесом лежит свёрток с надписью: «Тому, кто вывел людей». В нём лыко для дороги. Кто передал его, на бирке не сказано."),
 "debt":dict(title="Старое обещание",label="Прочитать записку у ольхи",
  description="На ольхе записка о могиле Луки. Просят оставить два сухих сука для починки ограды. Ни платы, ни угроз."),
 "betrayal":dict(title="Чужая обида",label="Прислушаться к голосу за изгородью",
  description="За изгородью незнакомец требует ответа за предательство в деревне. Он стискивает обломок доски; отойдёшь — не догонит."),
 "exchange":dict(title="Знакомый узел",label="Посмотреть на узел у дороги",
  description="На бирке повторён узел со свадебного шнура. Хозяин узла предлагает поменять кусок лыка на ржавый гвоздь для ремонта.")
}
REGION="REG_045_BLACKWOODS"
def enabled(raw=None):
    from . import village588
    if settings.app_env.strip().lower()=='production':return village588.admitting() if raw is None else village588.pinned(raw)
    return settings.enable_village317 and village315.enabled()
def ledger(raw):
    return (raw.get("village301") or {}).get("village309") or {}
def eligible(raw):
    state=ledger(raw)
    if not state.get("ending") or life153.spirit(raw) or fate201.away(raw):return []
    end=state["ending"]; done=state.get("aftermath317") or {}
    obligations=(raw.get("village301") or {}).get("obligations") or {}

    candidates=[]
    if end=="rescue":candidates.append("thanks")
    if end=="traitor":candidates.append("betrayal")
    if obligations.get("burial",{}).get("status")=="accepted":candidates.append("debt")
    if end not in {"ruin","traitor","forgotten"} and obligations.get("wedding",{}).get("status")=="fulfilled":
        candidates.append("exchange")
    return [k for k in candidates if k not in done]
def safe(raw,edge):
    return enabled(raw) and tale_discovery215._safe(edge) and bool(eligible(raw))
def row(key):return dict(id=PREFIX+key,key=key,region=REGION,**ROWS[key])
def offer(raw,edge,region,char):
    if (region!=REGION or not safe(raw,edge) or edge.get("roadAsideScene129") or edge.get("asideUsed129")
        or not edge.get("limit") or edge["solved"]<edge["limit"] or char is None or char.hp<=0):return None
    options=eligible(raw)
    return row(options[0]) if options else None
def current(raw,edge,region):
    key=str(edge.get("roadAsideScene129","")).removeprefix(PREFIX)
    return row(key) if region==REGION and safe(raw,edge) and key in eligible(raw) else None
def enough(edge,code,n):
    entry=edge.get("bag",{}).get(code,{})
    return entry.get("category")=="RESOURCE" and entry.get("qty",0)>=n
def choices(r,edge):
    key=r["key"]
    opts={"thanks":[("accept","Принять свёрток")],
          "debt":[("pay","Оставить два сухих сука из дорожной добычи")] if enough(edge,"dry_branch",2) else [],
          "betrayal":[("answer","Ответить угрозой")],
          "exchange":[("barter","Обменять одно лыко из дорожной добычи")] if enough(edge,"bast",1) else []}[key]
    # Refusing a passed opportunity keeps the debt unsettled and permits
    # another trip; a resolved event never offers again.
    return [*opts,("leave","Уйти")]
def present(r,edge):
    return dict(id=r["id"],title=r["title"],description=r["description"],choices=[
        dict(id="aside129:"+r["id"]+":"+k,label=label,stamina_cost=0) for k,label in choices(r,edge)])
def consume(edge,code,n):
    item=edge["bag"][code]
    item["qty"]-=n
    if item["qty"]==0:del edge["bag"][code]
def choose(char,raw,edge,r,action):
    from app.domains.world import survival,decision_receipt163
    from app.domains.world.survival import add_material
    key=r["key"];prefix="aside129:"+r["id"]+":"
    pick=action.removeprefix(prefix)
    survival.check(action.startswith(prefix) and pick in dict(choices(r,edge)) and key in eligible(raw),"Это дело недоступно")
    result="Ты оставил это дело на потом."
    if pick!="leave":
        if key=="thanks":
            result="Ты принял свёрток. В нём две полосы лыка. "+add_material(edge,"bast",2)
        elif key=="debt":
            consume(edge,"dry_branch",2)
            raw["village301"]["obligations"]["burial"].update(contribution="road317:debt")
            result="Ты оставил два сухих сука у ограды. Просьба о материалах для её починки исполнена; обещание похорон остаётся в книге."
        elif key=="exchange":
            consume(edge,"bast",1)
            result="Хозяин узла принял лыко и отдал один ржавый гвоздь. "+add_material(edge,"rusty_nails",1)
        elif key=="betrayal":
            damage=min(3,max(0,char.hp-1))
            char.hp-=damage
            result="Незнакомец махнул доской по руке. Ты отступил за изгородь." if damage else "Ты успел отшатнуться от доски. Незнакомец скрылся."
        ledger(raw).setdefault("aftermath317",{})[key]={"decision":pick,"journey":raw.get("journeys",0)}
        wisdom266.mark(raw,"village317")
    edge.pop("roadAsideScene129",None)
    edge["notice"]=edge[decision_receipt163.PROSE]=result
    return result
