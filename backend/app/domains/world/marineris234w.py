"""Native road164 adapter for the supplied Marineris/ Zola manuscript.
State is per character generation in its existing narrative transaction.
No separate API, wallet, menu, RNG endpoint or client graph.
"""
from __future__ import annotations
import hashlib
import json
from functools import lru_cache
from app.core.config import settings

STATE="npc_marineris_v1"
PREFIX="ADV_232_MAR_"
EDGE="overgrown_edge"
WOODS="REG_045_BLACKWOODS"
MIRE="REG_045_ROTTEN_MIRE"
ROOTS=("meet","cat","bell","sleep","rain","cart","yard","sea","after","again","visit","peace","noon","fair")
REGIONS={r:WOODS for r in ROOTS}|{"meet":EDGE,"sea":MIRE,"noon":MIRE}
GIFTS={"spool":"Веретено с седой прядью","thread":"Вощёная нить","fur":"Заячий пух","flower":"Белый цветок","brooch":"Бронзовая лошадка","saltgift":"Морская соль"}
STATS={"Сила":"strength","Ловкость":"dexterity","Выносливость":"endurance","Разум":"intellect","Воля":"will","Обаяние":"charisma"}
GEAR={"Сила":"EQUIP_TOOL","Ловкость":"CONTENT232_BOOTS","Выносливость":"EQUIP_ARMOR","Разум":"EQUIP_LIGHT_SOURCE","Воля":"EQUIP_WARD","Обаяние":"EQUIP_MEDICINE"}
@lru_cache(maxsize=1)
def source():
    return json.loads((settings.game_data_dir/"marineris_234w.json").read_text(encoding="utf-8"))

def key(root): return PREFIX+root
def is_story(s): return s.startswith(PREFIX)
def read(raw):
    state=(raw or {}).get(STATE) or {}
    return {**state,"trust":max(-2,min(6,int(state.get("trust",0)))),"flags":list(state.get("flags",[])),"gifts":list(state.get("gifts",[])),"bruise":max(0,min(2,int(state.get("bruise",0))))}

def _body(n): return n["body"].replace("¶","\n\n")
def _nodeart(node):
    return "/assets/marineris234w/"+source()[node].get("art","portrait")+".webp"
def extend(stories):
    d=source()
    for root in ROOTS:
        seen=set();todo=[root];scenes=[];ends=[]
        while todo:
            node=todo.pop(0)
            if node in seen:continue
            seen.add(node);data=d[node];choices=[]
            for i,c in enumerate(data["choices"],1):
                cid=f"{node}_{i}";dest=c["to"];body=c["text"].replace("¶","\n\n")
                gift=any(tag in GIFTS for tag in c["tags"])
                chosen=dict(id=cid,label=c["label"],result_text="" if c.get("test") or gift else body,
                    requirements=["CONTENT232:MAR_"+tag[1:] for tag in c["tags"] if tag.startswith("?")],
                    effects=[dict(type="marineris234w",tags=[t for t in c["tags"] if not t.startswith("?")],test=c.get("test"),root=root,node=node,**({"testBody239":body} if c.get("test") else {}),
                                  **({"giftBody239":body} if gift else {}))],
                    set_flags=[],next_scene=None if dest=="." else dest,ending_id="E_"+cid if dest=="." else None)
                if dest!=".":todo.append(dest)
                else:
                    # Native XP once per root; quarrel/peace/revisits never grant.
                    quality="escape" if root in ("peace","after","again","visit") or "hurt" in c["tags"] or node=="fight" else "good" if root in ("yard","sea","fair") else "bittersweet"
                    ends.append(dict(id="E_"+cid,title=data["title"],description="",chronicle_text=body,outcome_type=quality,effects=[],reward={},facts232=[]))
                choices.append(chosen)
            scenes.append(dict(id=node,title=data["title"],text=_body(data),choices=choices,art232=_nodeart(node)))
        stories[key(root)]=dict(id=key(root),title=d[root]["title"],description=_body(d[root]).split("\n")[0],
            region=REGIONS[root],start_scene=root,scenes=scenes,endings=ends,art=_nodeart(root),
            cue232="Подойти ближе" if root=="meet" else "Окликнуть Маринерис",marineris234w=True)
    return stories

def repeatable(story,saved):
    return story["id"] in {key("peace"),key("visit"),key("after"),key("again")} and bool(saved.get("lastEnding"))

def eligible(raw,story,edge=None):
    if not settings.enable_marineris234w:return False
    root=story["id"].removeprefix(PREFIX);state=read(raw);flags=set(state["flags"])
    ledger=(raw or {}).get("roadStories164",{})
    finished=lambda r:bool(ledger.get(key(r),{}).get("endings"))
    if root=="meet":return not finished("meet")
    if not finished("meet"):return False
    # Two complete journeys between fresh encounters; existing pending stories drain unconditionally.
    turn=int((raw or {}).get("journeys",0))
    if turn-int(state.get("lastAt",-100))<2:return False
    if "hurt" in flags:return root=="peace"
    if root=="peace":return False
    if root=="yard":return state["trust"]>=2 and sum(finished(r) for r in ROOTS)>=2
    if root=="sea":return finished("yard") and state["trust"]>=3
    if root=="noon":return finished("sea") and "holiday" in flags
    if root=="fair":
        from app.domains.world import felix212
        f=felix212.read(raw)
        return bool(f["seen"] or f["appliedFlags"]) and not f["dead"] and state["trust"]>=2
    if root=="rain" and edge is not None:
        return (edge.get("adventureAir164") or {}).get("weather")=="rain"
    return True

def requirement(char,gate):
    return gate.startswith("MAR_") and gate[4:] in read(getattr(char,"narrative",{}))["flags"]

def challenge_probability(char,edge,state,name,node,held):
    """Small story-local benefits from actual gear, origin and retained gifts."""
    from app.domains.world import curse202,fate201,fate199
    from app.domains.crafting import mastery
    stat=STATS[name]
    try:
        p=fate201.profile(char);value=curse202.effective_stat(stat,fate199.BASE+p["allocated"][stat],curse202.active_codes(char));level=fate199.level_for(p["xp"])
    except (KeyError,TypeError,AttributeError,ValueError):value=3;level=1
    jobs={"Сила":("carpenter","smith"),"Ловкость":("tanner","carpenter","hunter"),"Выносливость":("tanner","hunter"),"Разум":("herbalist","carpenter"),"Воля":("herbalist",),"Обаяние":()}
    origins={"Сила":{"craftsman","rogue_guardsman","fisherman"},"Ловкость":{"craftsman","hunter"},"Выносливость":{"hunter","fisherman"},"Разум":{"craftsman","herbalist"},"Воля":{"herbalist"},"Обаяние":set()}
    profession=(getattr(char,"appearance",None) or {}).get("origin") in origins[name] or any(mastery.level(mastery.experience(char,job))>=2 for job in jobs[name])
    weather=(edge.get("adventureAir164") or {}).get("weather")
    wet=weather in {"rain","storm"} and node in {"rain","wheel","song","tide","pup"}
    useful_gift=(.04 if node in {"bell","roll","bill","pup"} and "story_marineris_thread" in held else 0)+(.04 if node in {"song","tide","pup"} and "story_marineris_saltgift" in held else 0)
    return min(.95,max(.05,(.04 if profession else 0)+.43+.08*(value-3)+min(.2,level*.02)+(.12 if GEAR[name] in edge.get("adventureGear164",[]) else 0)+(.05 if "story_marineris_flower" in held else 0)+useful_gift-(.06 if wet else 0)-(.18 if state["bruise"] else 0)))

def effect(char,raw,edge,saved,effect,items):
    from app.domains.world import survival,curse202,fate201,fate199
    state=read(raw);flags=set(state["flags"]);gifts=set(state["gifts"]);notes=[];delta=0
    was_trust=state["trust"];was_hurt="hurt" in flags;repeated_gift=False
    held={i.template_code for i in items if i.quantity>0}|{k for k,v in edge.get("bag",{}).items() if v.get("qty",0)>0}
    for tag in effect["tags"]:
        if tag=="hurt":flags.add("hurt");state["trust"]=-2
        elif tag=="forgive":flags.discard("hurt");flags.add(tag);state["trust"]=0
        elif tag=="kind":state["trust"]=min(6,state["trust"]+1)
        elif tag=="warm":
            delta+=6+int("shelter" in flags)+2*int("story_marineris_brooch" in held)
            if "story_marineris_fur" in held and (edge.get("adventureAir164") or {}).get("weather") in {"rain","storm"}:delta+=1
        elif tag=="tired":delta-=4
        elif tag=="bruise":state["bruise"]=2;notes.append("Ушиб плеча: два испытания.")
        elif tag in GIFTS:
            if tag not in gifts:
                gifts.add(tag)
                survival.add_material(edge,"story_marineris_"+tag,1)
                notes.append("Подарок остаётся в походной сумке: "+GIFTS[tag]+".")
            else:
                repeated_gift=True
                notes.append("Такой подарок уже был на твою долю. Второго не прибавилось.")
        else:flags.add(tag)
    if test:=effect.get("test"):
        name,ok,bad=test
        chance=challenge_probability(char,edge,state,name,effect["node"],held)
        # Stable server challenge tied to native encounter and actor: reconnect cannot reroll.
        seed=f'{getattr(char,"id","")}:{saved.get("firstSeenAt")}:{effect["root"]}:{effect["node"]}:{len(saved.get("decisions",[]))}'
        success=int(hashlib.sha256(seed.encode()).hexdigest()[:12],16)/(16**12)<chance
        outcome=ok if success else bad
        from app.domains.world.prose239 import marineris_test
        notes.insert(0,marineris_test(effect.get("testBody239",""),effect["node"],outcome).strip())
        if not success:
            if "story_marineris_spool" in held and "spoolUsed" not in flags:
                flags.add("spoolUsed");notes.append("Прядь Золы приняла усталость.")
            else:delta-=4
        if state["bruise"]:state["bruise"]-=1
    if gift_body:=effect.get("giftBody239"):
        from app.domains.world.prose239 import marineris_gift
        notes.insert(0,marineris_gift(gift_body,effect["node"],repeated_gift))
    if was_hurt and "hurt" not in flags:
        notes.append("Вы помирились; прежняя обида больше не разделяет вас.")
    elif state["trust"]<was_trust:
        notes.append("Маринерис отвернулась. Между вами осталась обида.")
    elif state["trust"]>was_trust:
        notes.append("Маринерис стала доверять тебе чуть больше.")
    # A repeat visit should be friendly, not a free energy generator: two
    # ordinary completed trips cost at least 4 movement energy. The original
    # one-time warm encounters retain their full authored comfort.
    if saved.get("lastEnding") and effect["root"] in {"after","again","visit","peace"} and delta>0:
        delta=min(3,delta)
    char.stamina=max(0,min(char.max_stamina,char.stamina+curse202.stamina(char,delta)))
    state.update(flags=sorted(flags),gifts=sorted(gifts),lastAt=int(raw.get("journeys",0)))
    raw[STATE]=state
    return notes

@lru_cache(maxsize=1)
def echoes():
    return json.loads((settings.game_data_dir/"marineris_234w_echoes.json").read_text(encoding="utf-8"))

def describe(char,node,description):
    raw=getattr(char,"narrative",None) or {};state=read(raw);flags=set(state["flags"])
    lines=[r["text"] for r in echoes() if r["node"]==node and (r["flag"] in flags)!=r["neg"]]
    if node=="fair":
        from app.domains.world import felix212
        if felix212.read(raw)["betrayals"]:lines.insert(0,"Феликс заметил тебя и машинально спрятал кошель. С вашей прошлой встречи у него остались привычки.")
    if node=="sea":
        lines.append("В одном детском башмаке под седлом деловито шуршит мышь." if "dawn" in flags else "У навеса теперь ночуют трое путников и очень длинная такса." if "shelter" in flags else "Сегодня среда. Дворовой ловит в колодце рыбу." if "keeperend" in flags else "У её сердца тихо постукивает деревянная бирка.")
    return "\n\n".join([*lines,description])

def art(char,node,default):
    flags=set(read(getattr(char,"narrative",{}))["flags"])
    selected="keeper" if node=="well" and "keeper" in flags else "token" if node=="visit" and "holiday" in flags else "guard" if node=="visit" and "forgive" in flags else "shadows" if node=="roll" and "freed" in flags else None
    return "/assets/marineris234w/"+selected+".webp" if selected else default

def admission(char,raw,candidates):
    """One deterministic admission draw per eligible completed free road.
    Guarantee sixth eligible trip, while leaving mandatory/pending slots to 164.
    """
    pool=[s for s in candidates if s.get("marineris234w")]
    if not pool:return candidates
    other=[s for s in candidates if not s.get("marineris234w")]
    state=read(raw);turn=int(raw.get("journeys",0));schedule=state.setdefault("schedule",{})
    if schedule.get("turn")==turn:
        selected=schedule.get("selected")
        return [s for s in pool if s["id"]==selected] or other
    count=int(schedule.get("wait",0))+1
    seed=f'{getattr(char,"id","")}:{turn}:marineris234w'
    admitted=count>=6 or int(hashlib.sha256(seed.encode()).hexdigest()[:8],16)%100<15
    # Prioritize reconciliation and authored dependent encounters; otherwise
    # rotate unvisited before optional repeat conversations.
    ledger=raw.get("roadStories164",{})
    preferred=[s for s in pool if s["id"] in {key("peace"),key("noon"),key("fair"),key("yard"),key("sea")}]
    fresh=[s for s in pool if not ledger.get(s["id"],{}).get("firstSeenAt")]
    selected=(preferred or fresh or pool)[int(hashlib.sha256((seed+":root").encode()).hexdigest()[:8],16)%len(preferred or fresh or pool)] if admitted else None
    schedule.update(turn=turn,wait=0 if selected else count,selected=selected["id"] if selected else None)
    raw[STATE]=state
    return [selected] if selected else other

def interruption(raw,story,saved):
    """If actual Felix death occurs while a joint visit is suspended, close it
    explicitly with no reward rather than displaying a living Felix or leaving
    an unreachable persistent stage. This is a system stop, not an authored end."""
    if story["id"]!=key("fair"):return None
    from app.domains.world import felix212
    if not felix212.read(raw)["dead"]:return None
    result="Маринерис молча убирает приготовленное для Феликса место."
    choice=dict(id="felix_absent",label="Попрощаться",result_text=result,requirements=[],effects=[],set_flags=[],next_scene=None,ending_id="MAR_FELIX_ABSENT")
    ending=dict(id="MAR_FELIX_ABSENT",title="Несостоявшаяся встреча",description="",chronicle_text=result,outcome_type="escape",effects=[],reward={},facts232=[])
    scene=dict(id=saved["stage"],title="Несостоявшаяся встреча",text="Феликса уже нет в живых. Начатая с ним история не может продолжиться.",choices=[choice],art232="/assets/marineris234w/portrait.webp",marineris_interrupted=True)
    return {**story,"endings":[*story["endings"],ending]},saved,scene
