"""Personal caravan preparation drawn from actual completed P01–P11 records."""
from app.core.config import settings
from app.models.game import ItemCategory
from app.domains.world import fate200,pack261
ID="ADV_333_CONVOY"
CITY_SERVICE="ADV_333_CITY_SERVICE"
CITY="ADV_327_LAST_STREET"
STATE="roadStories164"

def facts(raw):
    rows=raw.get(STATE) or {}
    return {i:set((rows.get("ADV_326_P%02d"%i) or {}).get("lastFlags227",()))
            for i in range(1,12) if (rows.get("ADV_326_P%02d"%i) or {}).get("lastEnding")}

def plan(raw):
    f=facts(raw)
    def has(i,flag):return "FLAG_"+flag in f.get(i,set())
    return {"records":len(f),"guide":has(4,"WITNESS") or has(5,"FIRE_RECORD"),
            "path":has(8,"UPPER_PATH") or has(7,"PASS_TRACE"),
            "lodging":has(2,"WARM_LODGING") or has(8,"LODGE"),
            "seats":2 if has(3,"TWO_SEATS") else 3,
            "letters":has(9,"SEALED") or has(10,"LETTER") or has(11,"VOLUNTEER"),
            "leader":has(10,"PUPIL") or has(11,"VOLUNTEER"),
            "transfer":has(1,"DATE") and has(2,"PASSENGERS"),
            "witness":has(6,"MEMORIAL")}

def eligible(raw,story,edge):
    if story["id"]==ID:return bool(facts(raw))
    if story["id"]==CITY_SERVICE:
        from app.domains.world import tikhovodie268_region
        prev=(raw.get(STATE) or {}).get(CITY,{})
        return tikhovodie268_region.admitted(raw,edge) and bool(prev.get("world333"))
    return True

def enabled(saved):return bool(saved.get("convoy333") or settings.enable_author333t)

def stock(items,edge):
    edge["convoyStock333"]={code:sum(i.quantity for i in items if i.category==ItemCategory.RESOURCE and i.template_code==code and not fate200.protected(i)) for code in ("scrap_metal","dry_branch","tikh_alder")}

def allowed(char,saved,req,edge):
    if req=="CITY333":return enabled(saved)
    p=saved.get("prep333") or plan(char.narrative or {})
    if req.startswith("CONVOY_"):return bool(p.get(req[7:].lower()))
    if req.startswith("PAY333_"):
        code,n=req[7:].rsplit("_",1);return edge.get("convoyStock333",{}).get(code,0)>=int(n)
    return False

def scene(raw,story,saved,sc):
    if story["id"]==ID and sc["id"]=="C01":
        p=saved.get("prep333") or plan(raw)
        lines=["Записанных переходов: "+str(p["records"])+". Пробелы не мешают собираться."]
        if p["guide"]:lines.append("На дороге есть свидетель, готовый провести людей.")
        if p["path"]:lines.append("Обход или пропуск уже проверен.")
        if p["lodging"]:lines.append("Ночлег обещан.")
        if p["leader"]:lines.append("Есть согласившийся помощник обоза.")
        return {**sc,"text":sc["text"]+" "+ " ".join(lines)}
    if story["id"]==CITY_SERVICE:
        w=((raw.get(STATE) or {}).get(CITY,{}) or {}).get("world333",{})
        return {**sc,"text":sc["text"]+" "+{"E_UP":"Приют ждёт ремонта креплений.","E_DOWN":"Жильцы нижнего двора ищут припасы.","E_BOTH":"Лавр договаривается о ремонте общей лестницы.","E_DRY":"Семьи на берегу ищут работу."}.get(w.get("ending"),"")}
    return sc

async def pay(db,items,edge,saved,fx):
    from app.domains.world import survival as core
    code,n=fx["code"],fx["quantity"]
    rows=[i for i in pack261.items_available(edge,items) if i.category==ItemCategory.RESOURCE and i.template_code==code and not fate200.protected(i) and i.quantity>0]
    core.check(sum(i.quantity for i in rows)>=n,"Не хватает припасов для сметы")
    left=n
    for i in sorted(rows,key=lambda i:str(i.id)):
        take=min(i.quantity,left);i.quantity-=take;left-=take
        if not i.quantity:await db.delete(i)
        if not left:break
    core.journey_spend(edge,code,n)
    spent=saved.setdefault("spent333",{});spent[code]=spent.get(code,0)+n
    return "Смета исполнена: "+str(n)+" ед. материала."

def city_end(saved,end):
    flags=set(saved.get("flags",()))
    alive="rescued" if "FLAG_SAFE" in flags else "self_rescue" if flags&{"FLAG_SUPPORT","FLAG_HELD"} else "unknown"
    saved["world333"]={"ending":end,"praskovya":alive,"lavr":"alive","service":{
        "E_UP":"repair_floats","E_DOWN":"supplies_court","E_BOTH":"repair_stair","E_DRY":"shore_work"}[end]}
