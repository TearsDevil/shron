"""Per-character story graph. Only called inside the same revision as a road action."""
import json
from fastapi import HTTPException
from app.core.config import settings

data=json.loads((settings.game_data_dir/"stories_047.json").read_text())
chains={c["id"]:c for c in data["chains"]}
scenes={s["id"]:s for s in data["scenes"]}
endings={f["id"]:f for f in data["finals"]}
source={s["event_ref"]:(c,s) for c in chains.values() for s in c["stages"]}


def allowed(g, flags):
    return (set(g.get("required_flags",g.get("requires_flags",[]))) <= flags
            and not set(g.get("forbidden_flags",[])) & flags
            and (not g.get("available_if_any_flags") or bool(set(g["available_if_any_flags"]) & flags)))


def journal(raw):
    return raw.get("fate",{})


def cursor(raw,c):
    record=journal(raw).get("progress",{}).get(c["id"])
    if record is None and c["id"]=="CHN_045_01_SAVED_RETURN" and "FLAG_045_SAVED_MIRE_TRAVELER" in raw.get("road_flags",[]):
        return 1,raw.get("rescue_turn",0)
    return tuple(record or (0,0))


def current(raw,c):
    i,start=cursor(raw,c)
    if i>=len(c["stages"]):
        return None
    return c["stages"][i]


def ready(raw,e,where,phase):
    c,s=source[e["id"]]
    if current(raw,c)!=s or e["region_id"]!=where:
        return False
    index,start=cursor(raw,c)
    cond=e["spawn_conditions"]
    turn=raw.get("road_turn",0)
    flags=set(raw.get("road_flags",[]))
    return (phase in cond["time_of_day"] and turn>=cond.get("min_completed_expeditions",0)
            and turn>=start+s.get("min_expedition_offset",0)
            and allowed(s,flags) and allowed(cond,flags))


def choices(raw,e):
    flags=set(raw.get("road_flags",[]))
    held=set(journal(raw).get("items",[]))
    for choice in e["choices"]:
        if not allowed(choice,flags):
            continue
        quest={k for k in choice.get("required_items",[]) if k in quest_items}
        if not quest<=held:
            continue
        finals=[endings[o["ending_id"]] for o in choice["outcomes"] if o.get("ending_id")]
        if any(f["trigger_choice"]!=choice["id"] or f["trigger_event"]!=e["id"] or not allowed(f,flags) for f in finals):
            continue
        yield choice


quest_items={k for e in scenes.values() for c in e["choices"] for o in c["outcomes"] for k in o.get("grant_items",[])}


def scene_description(raw,event):
    if event["id"]=="EVT_045_R1E_CHN09_S1":
        companion="Ходок Еремей" if journal(raw).get("complete",{}).get("CHN_045_01_SAVED_RETURN")=="END_045_01_ALLY" else "Межевой переписчик Тимофей, укрывшийся здесь от грозы"
        return event["description"].split(" В тени сеней стоит",1)[0]+" В тени сеней стоит "+companion+"."
    return event["description"]


def apply(raw,e,c,outcome):
    chain,stage=source[e["id"]]
    index,start=cursor(raw,chain)
    cid=chain["id"]
    if current(raw,chain)!=stage or c not in list(choices(raw,e)) or outcome not in c["outcomes"]:
        raise HTTPException(409,"История изменилась")
    state=raw.setdefault("fate",{})
    complete=state.setdefault("complete",{})
    if cid in complete:
        raise HTTPException(409,"Эта история уже завершена")
    if cid=="CHN_045_09_ALLY_BETRAYAL" and index==0:
        state.setdefault("actors227",{}).setdefault(cid,
            "eremey" if complete.get("CHN_045_01_SAVED_RETURN")=="END_045_01_ALLY" else "timofey")
    flags=set(raw.get("road_flags",[]))
    flags.update(outcome.get("set_flags",[]))
    held=set(state.get("items",[]))
    held.difference_update(c.get("consume_items",[]))
    held.update(outcome.get("grant_items",[]))
    state["items"]=sorted(held)
    turn=raw.get("road_turn",0)
    state.setdefault("progress",{})[cid]=[index+1,turn if index==0 else start]
    note=chain["title"]
    mods=outcome.get("mods",[])
    if outcome.get("ending_id"):
        f=endings[outcome["ending_id"]]
        if f["chain_id"]!=cid or not set(f.get("assert_after",[]))<=flags:
            raise HTTPException(409,"Не удалось подтвердить исход")
        complete[cid]=f["id"]
        flags.update(f["flags"])
        state["tags"]=sorted(set(state.get("tags",[]))|set(f["tags"]))
        mods=f["mods"]
        note=f["title"]+" · "+f["narrative"]
    raw["road_flags"]=sorted(flags)
    active=state.setdefault("effects",{})
    if cid in complete:
        for key,m in list(active.items()):
            if m["chain"]==cid and m["duration"]=="until_chain_end":
                del active[key]
    for m in mods:
        expiry=m["duration"].split("_")[0]
        key=(outcome.get("ending_id") or e["id"])+":"+m["kind"]
        active[key]={**m,"chain":cid,"until":turn+int(expiry) if expiry.isdigit() else None}
    state["last"]=note
    return note


def bonus(raw,region,kind):
    # The strongest positive and negative effects offset one another.
    state=journal(raw)
    personal_exile=(state.get("actors227",{}).get("CHN_045_09_ALLY_BETRAYAL")=="eremey"
          and state.get("complete",{}).get("CHN_045_09_ALLY_BETRAYAL") in
          {"END_045_09_SEVERED_TIES","END_045_09_BITTER_TRUCE"})
    values=[m["amount"] for key,m in state.get("effects",{}).items()
            if not (personal_exile and key.startswith("END_045_01_ALLY:"))
            and m["kind"]==kind and m["scope"] in ("all_regions",region)
            and (m["until"] is None or raw.get("road_turn",0)<m["until"])]
    cap=.07 if kind=="ambush" else .2
    return max(-cap,min(cap,min([0,*values])+max([0,*values])))


def offer(raw,where,phase):
    for chain in chains.values():
        step=current(raw,chain)
        if not step or step["region_id"]!=where:
            continue
        e=scenes.get(step["event_ref"])
        if e and ready(raw,e,where,phase) and next(choices(raw,e),None):
            yield e


def hint_entries(raw,regions):
    result=[]
    names={r["id"]:r["name"] for r in regions}
    for c in chains.values():
        i,start=cursor(raw,c)
        step=current(raw,c)
        if not i or not step:
            continue
        e=scenes[step["event_ref"]]
        spawn=e["spawn_conditions"]
        turn=max(spawn.get("min_completed_expeditions",0),start+step["min_expedition_offset"])
        wait=max(0,turn-raw.get("road_turn",0))
        phase=spawn["time_of_day"]
        when="ночью" if "day" not in phase else "днём" if "night" not in phase else ""
        result.append((e["region_id"], " · ".join(filter(None,[c["title"],names.get(e["region_id"],"У очага"),when,
                     f"осталось походов {wait}" if wait else ""]))))
    return result


def hints(raw,regions):
    return [label for _,label in hint_entries(raw,regions)]
