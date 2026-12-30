"""Story-specific sequential exposure in the existing 045 strike transaction.
No second fight engine, inventory, XP reward, or arbitrary offline consequence."""
from app.domains.world import pack261,fate200
from app.models.game import ItemCategory
STORY="ADV_350_CARGO"
MARK="cargo350Battle"
THREATS={"C350_02.2":("leech","Пиявочник",16,"C350_03"),"C350_03.2":("guard","Утоплый сторож",22,"C350_04")}
COST={"C350_01.2":"rope261","C350_02.1":"trail_ration"}
def name(edge):
    return (edge.get(MARK) or {}).get("name")
def cost(action):return COST.get(action)
def refresh(items,edge):
    edge["cargo350Stock"]={k:sum(i.quantity for i in pack261.items_available(edge,items) if i.template_code==k and i.category in (ItemCategory.CONSUMABLE,ItemCategory.RESOURCE) and not fate200.protected(i)) for k in set(COST.values())}
def allowed(saved,edge,req):
    return edge.get("cargo350Stock",{}).get(req.removeprefix("CARGO350_"),0)>0
def begin(edge,saved,action):
    key,title,hp,after=THREATS[action]
    if edge.get(MARK) or saved.get("cargo350",{}).get(key):raise ValueError("Эта угроза уже разрешена")
    saved.setdefault("cargo350",{})[key]="active"
    edge[MARK]={"id":key,"name":title,"after":after}
    edge["foe"]=hp
def settle(raw,edge,outcome):
    marker=edge.pop(MARK,None)
    if not marker:return
    row=(raw.get("roadStories164") or {}).get(STORY)
    if not row or row.get("cargo350",{}).get(marker["id"])!="active":return
    row["cargo350"][marker["id"]]=outcome
    if outcome=="victory":
        row["flags"]=sorted(set(row.get("flags",()))|{"FLAG_C350_"+marker["id"].upper()})
        row["stage"]=marker["after"]
        edge["adventure164"]={"id":STORY,"stage":row["stage"]}
    else:
        row["stage"]="C350_STOP"
        if outcome=="retreat":edge["adventure164"]={"id":STORY,"stage":row["stage"]}
        else:edge.pop("adventure164",None)

def record_strike(char,edge,items,damage):
    marker=edge.get(MARK)
    if not marker or damage<=0:return
    from app.domains.crafting import cudgel266
    stick=next((i for i in items if cudgel266.exact(i) and cudgel266.owned(char,i) and i.equipped_slot=="MAIN_HAND" and i.durability>0),None)
    if not stick:return
    context=f"cargo350:{marker['id']}"
    cudgel266.record_use(char,context,"road",stick,category="dangerous",location="Гнилая Топь",opponent=marker["name"])
    if edge.get("foe",0)<=0:cudgel266.record_result(char,stick,context,"victory",opponent=marker["name"])

WITNESSES={"EVT_045_R1A_RM_06":"Выше воды зацепился мокрый обрывок лыка; на нём двойная метка возчика.","EVT_045_R1A_RM_10":"На камне у брода видна та же двойная метка; свежий след колеса ведёт к настилу."}
def witnessed(raw):
    return set((raw or {}).get("cargo350Witness",()))>=set(WITNESSES)
def observe(raw,event,choice,alive):
    from app.core.config import settings
    if not settings.enable_author350t or not alive or event not in WITNESSES:return ""
    # A real encountered/accepted resolution, not a map read or a rng overwrite.
    facts=raw.setdefault("cargo350Witness",[])
    if event in facts:return ""
    facts.append(event)
    return WITNESSES[event]
