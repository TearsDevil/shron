import json
import random
import time
from fastapi import HTTPException
from sqlalchemy import select
from app.core.config import settings
from app.models.game import Item
from app.domains.combat.service import grant_item_to_character
from app.domains.narrative import bestiary084
from app.domains.world import decision_memory196 as memory196, decision_receipt163

events=json.loads((settings.game_data_dir/"edge.json").read_text())["events"]
tables=json.loads((settings.game_data_dir/"drops.json").read_text())["tables"]
places=["starosta_cart","fallen_birch","abandoned_well","boundary_stone","return_trail"]


def present(char):
    edge=(char.narrative or {}).get("edge")
    if not edge:
        return None
    event=next((e for e in events if e["id"]==edge.get("event")),None)
    visible = {**{k:v for k,v in edge.items() if k != "bestiary084"},"event":event,"hp":char.hp,"energy":char.stamina}
    if event:
        # The authoritative event definitions contain outcomes, loot tables,
        # HP and trait deltas. Only currently actionable text/availability is public.
        visible["event"] = {k: event[k] for k in ("id", "title", "description") if k in event}
        visible["event"]["choices"] = [
            {"id": c["id"], "label": c["label"], "stamina_cost": c["stamina_cost"]}
            for c in event["choices"]
        ]
    if event and not edge.get("enemy"):
        visible["notice"] = ""
    return visible


async def advance(db,char,action,first):
    raw=dict(char.narrative or {})
    edge=dict(raw.get("edge") or {})
    memory_entry = None
    # Read-only presentation receipt for the active prologue outing. Moving
    # onward clears it; a reconnect can show the result without playing a turn.
    edge.pop("shishigaOutcome143", None)
    def require(ok,msg="Путь закрыт"):
        if not ok:
            raise HTTPException(409,msg)
    def spend(n):
        require(char.stamina>=n,"Не хватает сил. Можно вернуться и отдохнуть.")
        char.stamina-=n
    def reward(table):
        for item in tables.get(table,[]):
            if random.random()>item["chance"]:
                continue
            code=item["template_code"]
            if code=="starosta_key":
                edge["key"]=True
                continue
            if code=="riddle_knotted_cudgel":
                code="riddle_cudgel"
            bag=edge["bag"]
            old=bag.get(code,{}).get("qty",0)
            bag[code]=dict(name=item["name"],category=item["category"],qty=old+random.randint(item["min_qty"],item["max_qty"]))
    if not edge:
        require(action=="depart" and char.status.value=="IDLE")
        elapsed=int(time.time()-raw.get("rest",time.time()-30))
        char.hp=min(char.max_hp,char.hp+max(0,elapsed//30))
        char.stamina=min(char.max_stamina,char.stamina+max(0,elapsed//10))
        require(char.stamina>=3,"Отдохни у печи. Одна сила восстанавливается за 10 секунд.")
        raw["rest"]=int(time.time())
        edge=dict(visited=[],bag={},key=False,notice="Сквозь туман виднеется телега старосты.")
    elif action=="home":
        for code,item in edge["bag"].items():
            await grant_item_to_character(db,char.id,char.hut_id,code,item["category"],item["qty"],item["name"])
        if edge["visited"] or "rest" not in raw:
            raw["rest"]=int(time.time())
        raw["visits"]=raw.get("visits",0)+1
        raw["key"]=edge["key"] or (first and bool(edge["visited"]) and (edge.get("retreated") or raw["visits"]>=2))
        raw["receipt"]="На бересте: "+(", ".join(x["name"]+" × "+str(x["qty"]) for x in edge["bag"].values()) or "вернулся с пустыми руками")
        if first and raw["key"]:
            raw["receipt"]+=". Ключ старосты найден в траве у тропы." if not edge["key"] else ". Ключ у тебя."
        char.biography_log=[*char.biography_log,{"ts":str(int(time.time())),"text":raw["receipt"]}]
        edge=None
    elif action=="retreat":
        require(edge.get("event"))
        if edge.get("enemy"):
            bestiary084.observe(char, "shishiga", edge)
            if first:
                edge["shishigaOutcome143"]="retreat"
        edge.update(event=None,enemy=0,retreated=True,notice="Отступив, ты заметил след в траве у тропы.")
    elif edge.get("enemy"):
        require(action=="strike")
        spend(2)
        weapon=await db.scalar(select(Item).where(Item.owner_char_id==char.id,Item.equipped_slot=="MAIN_HAND",Item.durability>0).limit(1).with_for_update())
        damage=random.randint(6,10)+(5 if weapon else 0)
        if weapon:
            weapon.durability-=1
            if first:
                edge["shishigaWear143"]={"code":weapon.template_code,"condition":weapon.durability}
        edge["enemy"]=max(0,edge["enemy"]-damage)
        bestiary084.observe(char, "shishiga", edge, won=not edge["enemy"])
        if not edge["enemy"]:
            reward("shishiga_cart_key_loot")
            if first:
                edge["shishigaOutcome143"]="victory"
            edge.update(event=None,notice="Шишига отпрянула в чащу. Связка ключей твоя.")
        else:
            char.hp=max(1,char.hp-9)
            edge["notice"]=f"Твой удар −{damage}. Шишига царапает руку −9."
            if char.hp==1:
                if first:
                    edge["shishigaOutcome143"]="escape"
                edge.update(event=None,enemy=0,retreated=True,notice="Едва уцелев, ты ушёл на тропу.")
    elif edge.get("event"):
        event=next(e for e in events if e["id"]==edge["event"])
        choice=next((c for c in event["choices"] if c["id"]==action),None)
        require(choice)
        observed_before = decision_receipt163.capture(char, edge, []) if memory196.enabled() else None
        key_before = bool(edge.get("key"))
        spend(choice["stamina_cost"])
        char.hp=max(1,min(char.max_hp,char.hp+choice.get("hp_delta",0)))
        traits=dict(char.traits)
        for k,v in choice.get("trait_delta",{}).items():
            traits[k]=traits.get(k,0)+v
        char.traits=traits
        if action=="fight_shishiga_for_key":
            edge.pop("bestiary084", None)
            edge.update(enemy=45,notice="Из-под телеги метнулась Шишига!")
            bestiary084.observe(char, "shishiga", edge)
        else:
            reward(choice["loot_table"])
            if first and event["poi"]=="boundary_stone":
                edge["key"]=True
            edge.update(event=None,notice=choice["label"])
        if observed_before is not None:
            changes = decision_receipt163.changes(observed_before, decision_receipt163.capture(char, edge, []))
            place = {"starosta_cart":"Телега старосты", "fallen_birch":"Упавшая берёза", "abandoned_well":"Заброшенный колодец",
                     "boundary_stone":"Межевой камень", "return_trail":"Обратная тропа"}.get(event["poi"], "Заросшая опушка")
            result = edge["notice"] if edge.get("enemy") else decision_receipt163.fallback_prose(changes)
            if not key_before and edge.get("key"):
                result += " Ключ старосты найден."
            memory_entry = dict(scope="prologue_edge", location_id="overgrown_edge", location_label="Заросшая опушка",
                story_id="prologue_edge", story_label="Первый выход", stage_id=event["id"], stage_label=place,
                decision_id=choice["id"], decision_label=choice["label"], result=result, changes=changes,
                source=f"prologue_edge:{raw.get('revision',0)}:{event['id']}")
    else:
        require(action in places and action not in edge["visited"])
        spend(3)
        pool=[e for e in events if e["poi"]==action]
        event=pool[0] if first and action=="starosta_cart" else random.choices(pool,weights=[e["weight"] for e in pool])[0]
        edge.update(visited=[*edge["visited"],action],event=event["id"],notice="")
    raw.update(edge=edge,revision=raw.get("revision",0)+1,resident=not first)
    char.narrative=raw
    if memory_entry:
        await memory196.record(db,char,**memory_entry)
    await db.commit()
