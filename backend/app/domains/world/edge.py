from copy import deepcopy
import json
import random
import time
from fastapi import HTTPException
from sqlalchemy import select
from app.core.config import settings
from app.models.game import Item
from app.domains.combat.service import grant_item_to_character
from app.domains.narrative import bestiary084
from app.domains.world import decision_memory196 as memory196, decision_receipt163, edge_result230, first_evening224

events=json.loads((settings.game_data_dir/"edge.json").read_text())["events"]
tables=json.loads((settings.game_data_dir/"drops.json").read_text())["tables"]
_CHOICE_LABELS = frozenset(c["label"] for event in events for c in event["choices"])
places=["starosta_cart","fallen_birch","abandoned_well","boundary_stone","return_trail"]


def present(char):
    edge=(char.narrative or {}).get("edge")
    if not edge:
        return None
    event=next((e for e in events if e["id"]==edge.get("event")),None)
    visible = {**{k:v for k,v in edge.items() if k != "bestiary084"},"event":event,"hp":char.hp,"energy":char.stamina}
    visible["exhausted"] = not event and not edge.get("enemy") and (
        all(place in edge.get("visited", ()) for place in places) or char.stamina < 3)
    if event:
        # The authoritative event definitions contain outcomes, loot tables,
        # HP and trait deltas. Only currently actionable text/availability is public.
        visible["event"] = {k: event[k] for k in ("id", "title", "description") if k in event}
        visible["event"].setdefault("title", edge_result230.PLACE_TITLES[event["poi"]])
        visible["event"]["choices"] = [
            {"id": c["id"], "label": c["label"], "stamina_cost": c["stamina_cost"]}
            for c in event["choices"]
        ]
    if event and not edge.get("enemy"):
        visible["notice"] = ""
    elif edge.get("notice") in _CHOICE_LABELS:
        # In-flight saves from before 230 may contain only the pressed label.
        # Do not reconstruct a fictional past receipt or display that as an outcome.
        visible["notice"] = "Итог прошлого действия не сохранился. Можно сверить походную сумку."
    return visible


async def advance(db,char,action,first):
    raw=deepcopy(char.narrative or {})
    edge=dict(raw.get("edge") or {})
    event_before = next((e for e in events if e["id"] == edge.get("event")), None)
    # Same native receipt as the resident road resolver: a single accepted
    # action, observed under the existing character lock, independent of
    # optional Chronicle memory. Loading the page never executes the choice.
    context = decision_receipt163.locate(present(char), action) if edge else None
    if context and event_before:
        context.update(title=edge_result230.PLACE_TITLES[event_before["poi"]], eventId=event_before["id"])
    if context:
        from app.domains.world.survival import inventory
        items = await inventory(db, char)
    else:
        items = []
    def observed(rows):
        state = decision_receipt163.capture(char, edge, rows)
        # This is a story key, not a manufactured inventory row. Show the
        # observed one-time acquisition as a bag fact, not a second grant.
        if edge.get("key") or (first and raw.get("key")):
            state["bag"]["starosta_key"] = ("Ключ старосты", 1)
        return state
    before = observed(items) if context else None
    edge.pop(decision_receipt163.KEY, None)
    choice_result = None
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
        require(action in {"depart","gather_materials224"} and char.status.value=="IDLE")
        if first and first_evening224.marked(raw):
            # The router has already settled genuinely earned home time under
            # this lock; never invent an extra interval on departure/return.
            from app.domains.world import state223
            state223.reset_anchor(raw,int(time.time()))
            stage=(raw.get("narrative") or {}).get("active_stage")
            purpose={3:"materials" if raw.get("key") else "key",5:"materials",6:"outing"}.get(stage)
            require(purpose is not None)
        else:
            elapsed=int(time.time()-raw.get("rest",time.time()-30))
            char.hp=min(char.max_hp,char.hp+max(0,elapsed//30))
            char.stamina=min(char.max_stamina,char.stamina+max(0,elapsed//10))
            raw["rest"]=int(time.time())
            purpose=None
        require(char.stamina>=3,"Отдохни у печи. Одна сила восстанавливается за 10 секунд.")
        edge=dict(visited=[],bag={},key=False,notice="Сквозь туман виднеется телега старосты.")
        if purpose:
            edge["purpose224"]=purpose
            edge["notice"]=("Собери видимые припасы и вернись к дыму над избой." if purpose!="key" else edge["notice"])
    elif action=="home":
        for code,item in edge["bag"].items():
            await grant_item_to_character(db,char.id,char.hut_id,code,item["category"],item["qty"],item["name"])
        from app.domains.world import state223
        state223.reset_anchor(raw,int(time.time()))
        raw["visits"]=raw.get("visits",0)+1
        # A first-chapter key is a unique story fact, not a return reward.
        # It must have been acquired on the road by an actual chosen action.
        # An already granted historical key stays valid (no save backfill or loss).
        raw["key"]=bool(edge["key"] or (first and raw.get("key")))
        listed=", ".join(x["name"]+" × "+str(x["qty"]) for x in edge["bag"].values())
        if edge.get("purpose224") in ("materials","outing"):
            if edge.get("purpose224")=="outing" and edge.get("gathered224"):
                first_evening224.mark_outing(raw)
            raw["receipt"]=("Принесено с опушки: "+listed+".") if listed else "Возвращение без находок."
            record=raw["receipt"]
        elif first:
            key_receipt=("Ключ старосты принесён в избу." if edge["key"] else
                         "Ключ старосты уже при тебе." if raw["key"] else
                         "Ключ старосты ещё не найден.")
            count=sum(x["qty"] for x in edge["bag"].values())
            raw["receipt"]=key_receipt+(f" Других находок: {count}." if count else " Других находок нет.")
            # Keep the detailed list for reading without putting a long inventory
            # into the transient on-screen notice. Never call the key raw loot.
            record=raw["receipt"]+(" Находки: "+listed+"." if listed else "")
        else:
            raw["receipt"]="На бересте: "+(listed or "поход без находок")
            record=raw["receipt"]
        char.biography_log=[*char.biography_log,{"ts":str(int(time.time())),"text":record}]
        edge=None
    elif action=="retreat":
        require(edge.get("event"))
        if edge.get("enemy"):
            bestiary084.observe(char, "shishiga", edge)
            from app.domains.crafting import cudgel266
            if cudgel266.enabled():
                item=await db.scalar(select(Item).where(Item.owner_char_id==char.id,Item.equipped_slot=="MAIN_HAND").limit(1).with_for_update())
                encounter=((char.bestiary084 or {}).get("shishiga") or {}).get("encounters",0)
                cudgel266.record_result(char,item,f"shishiga:{encounter}","retreated",opponent="Шишига")
            if first:
                edge["shishigaOutcome143"]="retreat"
        edge.update(event=None,enemy=0,retreated=True,
                    notice=("Путь назад открыт. Ключ при тебе." if edge["key"] else
                            "Путь назад открыт. Ключ пока не найден.") if first else
                            "Удалось отойти на тропу.")
    elif edge.get("enemy"):
        require(action=="strike")
        spend(2)
        weapon=await db.scalar(select(Item).where(Item.owner_char_id==char.id,Item.equipped_slot=="MAIN_HAND",Item.durability>0).limit(1).with_for_update())
        damage=random.randint(6,10)+(5 if weapon else 0)
        if weapon:
            from app.domains.crafting import cudgel266
            encounter=((char.bestiary084 or {}).get("shishiga") or {}).get("encounters",0)
            cudgel266.record_use(char,f"shishiga:{encounter}","shishiga",item=weapon,category="dangerous",location="Опушка",opponent="Шишига")
            before_wear=weapon.durability
            weapon.durability-=1
            cudgel266.record_break(weapon,before_wear,weapon.durability,source="Шишига")
            if first:
                edge["shishigaWear143"]={"code":weapon.template_code,"condition":weapon.durability}
        edge["enemy"]=max(0,edge["enemy"]-damage)
        bestiary084.observe(char, "shishiga", edge, won=not edge["enemy"])
        if not edge["enemy"]:
            if weapon:
                cudgel266.record_result(char,weapon,f"shishiga:{encounter}","victory",opponent="Шишига")
            reward("shishiga_cart_key_loot")
            if first:
                edge["shishigaOutcome143"]="victory"
            edge.update(event=None,notice="Шишига отпрянула в чащу. Ключ старосты теперь при тебе.")
        else:
            char.hp=max(1,char.hp-9)
            edge["notice"]="Удар достиг цели, но Шишига успела оцарапать руку."
            if char.hp==1:
                if weapon:
                    cudgel266.record_result(char,weapon,f"shishiga:{encounter}","retreated",opponent="Шишига")
                if first:
                    edge["shishigaOutcome143"]="escape"
                edge.update(event=None,enemy=0,retreated=True,
                            notice=("Едва удалось вырваться на тропу. Ключ при тебе." if edge["key"] else
                                    "Едва удалось вырваться на тропу. Ключ остался у места стычки.") if first else
                                    "Едва удалось вырваться на тропу.")
    elif edge.get("event"):
        event=next(e for e in events if e["id"]==edge["event"])
        choice=next((c for c in event["choices"] if c["id"]==action),None)
        require(choice)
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
            if edge.get("purpose224") and event["id"]=="fallen_birch_hollow" and action=="pry_bark_with_tool_or_hand":
                first_evening224.guarantee_gather(edge)
            if first and event["id"]=="boundary_stone_carvings":
                # Existing guaranteed peaceful fallback: available before and after
                # any encounter, but only when the player actually examines it.
                edge["key"]=True
            edge.update(event=None)
        choice_result = action
    else:
        require(action in places and action not in edge["visited"])
        spend(3)
        pool=[e for e in events if e["poi"]==action]
        # On the key hunt the stone is the guaranteed *examined* fallback.
        # Its canonical carvings event offers two real inspection actions.
        # Don't award a key for unrelated random events such as warming hands.
        canonical_key_event=first and (action=="starosta_cart" or action=="boundary_stone" and not edge["key"])
        canonical_gather = edge.get("purpose224") and action=="fallen_birch"
        event=pool[0] if canonical_key_event or canonical_gather else random.choices(pool,weights=[e["weight"] for e in pool])[0]
        edge.update(visited=[*edge["visited"],action],event=event["id"],notice="")
    recording = None
    revision = raw.get("revision", 0) + 1
    if context and before is not None and edge is not None:
        after = observed(decision_receipt163.rows_after(db, char, items))
        changes = decision_receipt163.changes(before, after)
        if choice_result:
            prose = edge_result230.prose(choice_result, event_before["poi"], changes)
        else:
            # Real Shishiga exchanges/retreats retain their actual outcome.
            # The victory/escape notice already states the key fact; avoid
            # appending it twice. Loot/gear/vitals remain measured rows.
            prose = edge["notice"]
        recording = decision_receipt163.create(revision, context, before, after, prose, scope="prologue_edge")
        if recording:
            edge[decision_receipt163.KEY] = recording
            edge["notice"] = recording["text"]  # compatible older readers
    raw.update(edge=edge,revision=revision,resident=not first)
    char.narrative=raw
    if recording and event_before and memory196.enabled():
        await memory196.receipt(db, char, scope="prologue_edge", location_id="overgrown_edge",
            location_label="Заросшая опушка", story_id="prologue_edge", story_label="Первый выход",
            stage_id=event_before["id"], decision_id=action, result=recording,
            source=f"prologue_edge:{revision-1}:{event_before['id']}")
    await db.commit()
