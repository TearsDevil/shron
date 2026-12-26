"""Private observed outcomes for the existing chronicle, never a catalogue of futures.

All writes are made by authoritative resolvers inside their accepted-command
transaction. An operation is namespaced by character, scope and native command
id; repeating that operation is a no-op even if the caller retries before or
after reconnecting. Account ownership preserves knowledge after resurrection,
but no gameplay flags or assets are copied out of a save.
"""
import hashlib
import json

from sqlalchemy import text

from app.core.config import settings


def enabled():
    return settings.enable_decision_memory196


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def effects(changes):
    result = []
    for row in changes:
        kind = row.get("kind")
        delta = row.get("delta")
        name = row.get("name")
        if not name or not isinstance(delta, (int,float)) or not delta:
            continue
        value = f"{delta:+g}"
        if kind == "status":
            value = "Появилось" if delta > 0 else "Прошло"
        if kind == "gear":
            name = f"Прочность · {name}"
        if kind == "bag":
            name = f"Добыча · {name}"
        result.append(dict(label=name,text=value))
    return sorted(result, key=lambda x:(x["label"],x["text"]))


async def record(db, char, *, scope, location_id, location_label, story_id, story_label,
                 stage_id, stage_label, decision_id, decision_label, result, changes=(),
                 source, outcome_id=None, extra_effects=()):
    if not enabled():
        return
    # Store only server-authored and observed data.  Results with the same
    # actual consequence are counted together, regardless of starting HP.
    fx = effects(changes) + list(extra_effects)
    result = str(result or "Действие выполнено.").strip()
    fx = sorted(fx,key=lambda x:(x["label"],x["text"]))
    unique = digest([str(char.id), scope, str(source)])
    p = dict(user=char.user_id, operation=unique)
    accepted = await db.scalar(text("""
        INSERT INTO public.shron_memory_operation196(user_id,operation)
        VALUES (:user,:operation) ON CONFLICT DO NOTHING RETURNING operation
    """),p)
    if not accepted:
        return
    p.update(scope=scope,location_id=str(location_id),location_label=location_label,
             story_id=str(story_id),story_label=story_label,stage_id=str(stage_id),
             stage_label=stage_label,decision_id=str(decision_id),decision_label=decision_label,
             variant=digest([outcome_id,result,fx]),result=result,effects=canonical(fx))
    await db.execute(text("""
      INSERT INTO public.shron_memory196(user_id,scope,location_id,location_label,story_id,story_label,
        stage_id,stage_label,decision_id,decision_label,variant,result,effects)
      VALUES (:user,:scope,:location_id,:location_label,:story_id,:story_label,:stage_id,:stage_label,
        :decision_id,:decision_label,:variant,:result,CAST(:effects AS jsonb))
      ON CONFLICT (user_id,scope,location_id,story_id,stage_id,decision_id,variant)
      DO UPDATE SET repeat_count=shron_memory196.repeat_count+1,last_seen=clock_timestamp()
    """),p)


async def receipt(db,char, *, scope, location_id, location_label, story_id, story_label,
                  stage_id, decision_id, result, source, outcome_id=None, extra_effects=()):
    if result:
        await record(db,char,scope=scope,location_id=location_id,location_label=location_label,
            story_id=story_id,story_label=story_label,stage_id=stage_id,stage_label=result["title"],
            decision_id=decision_id,decision_label=result["choice"],result=result["text"],
            changes=result.get("changes",[]),source=source,outcome_id=outcome_id,
            extra_effects=extra_effects)


async def page(db, char, *, before=None, limit=20, story=None):
    """Keyset page; rows are observed variants, grouped without unobserved IDs."""
    filters = ["user_id=:user"]
    if before is not None:
        filters.append("id<:before")
    if story is not None:
        filters.append("story_id=:story")
    rows=(await db.execute(text(f"""
      SELECT id,location_id,location_label,story_id,story_label,stage_id,stage_label,
             decision_id,decision_label,result,effects,repeat_count,variant,first_seen,last_seen
        FROM public.shron_memory196 WHERE {' AND '.join(filters)}
        ORDER BY id DESC LIMIT :limit
    """),dict(user=char.user_id,before=before,story=story,limit=limit+1))).mappings().all()
    grouped = {}
    for row in rows[:limit]:
        key=tuple(row[k] for k in ("location_id","story_id","stage_id","decision_id"))
        item=grouped.setdefault(key,{k:row[k] for k in (
            "location_id","location_label","story_id","story_label","stage_id","stage_label",
            "decision_id","decision_label")})
        item.setdefault("observed",[]).append(dict(id=row["variant"],result=row["result"],
            effects=row["effects"],repeat_count=row["repeat_count"],first_seen=row["first_seen"].isoformat(),
            last_seen=row["last_seen"].isoformat()))
    return dict(items=list(grouped.values()),next_cursor=rows[limit-1]["id"] if len(rows)>limit else None)


def sparks_delta(before, after):
    """After resolver's actual Five Sparks state (not declared chance)."""
    from app.domains.world import life153, sparks153
    if not life153.enabled():
        return []
    now=life153.now()
    a=sparks153.public(before,now=now)
    b=sparks153.public(after,now=now)
    delta=b["sparks"]-a["sparks"]
    return [dict(kind="spark",name="Искры жизни",before=a["sparks"],after=b["sparks"],delta=delta)] if delta else []


def life_effects(outcome):
    severity=(outcome or {}).get("severity")
    return [dict(label="Последствие", text={"death":"Смерть", "heavy_wound":"Тяжёлая рана",
                    "wound":"Ранение"}[severity])] if severity in ("death","heavy_wound","wound") else []


def road_identity(edge, context, action):
    from app.domains.world import expedition, adventure164, survival
    if "region" in edge:
        region=expedition.regions[edge["region"]]
        location_id, location_label=region["id"],region["name"]
    else:
        location_id=edge["area"]
        location_label=survival.areas[location_id]
    stage_id=context.get("eventId") or edge.get("encounter") or edge.get("event") or action
    story_id=stage_id
    story_label=context["title"]
    if action.startswith(adventure164.PREFIX):
        marker=edge.get(adventure164.SCENE) or {}
        prior={adventure164.STATE:{marker["id"]:{"content232":True}}} if marker.get("id","").startswith("ADV_232_") else None
        opened=adventure164.catalogue(prior)
        # Stable action ID is the same one already validated by the resolver.
        parts=action.removeprefix(adventure164.PREFIX).split(":")
        if len(parts)==3 and parts[0] in opened:
            story_id,stage_id,_=parts
            story_label=opened[story_id]["title"]
    elif action.startswith("aside129:tale215_") or str(stage_id).startswith("EVT_215_TALE215_"):
        from app.domains.world import tale_discovery215
        story_id,story_label=tale_discovery215.STORY,tale_discovery215.STORY_LABEL
    elif action.startswith("aside129:felix212_") or str(stage_id).startswith("FELIX212_"):
        from app.domains.world import felix212
        story_id,story_label=felix212.STORY,felix212.STORY_LABEL
    elif stage_id in expedition.saga.source:
        chain,stage=expedition.saga.source[stage_id]
        story_id,story_label=chain["id"],chain["title"]
    elif edge.get("sideScene123") in expedition.choices123.by_id:
        chain=expedition.choices123.by_id[edge["sideScene123"]]
        story_id,story_label=chain["id"],chain["label"]
    elif edge.get("mire"):
        story_id="mire060"
        story_label="Расследование на старой гати"
    elif action.startswith("path:"):
        story_id="travel"
        story_label="Дорога"
        stage_id=location_id
    return dict(location_id=location_id,location_label=location_label,story_id=story_id,
                story_label=story_label,stage_id=stage_id,decision_id=action)


async def known_story(db,char,story_id):
    return bool(await db.scalar(text("""
        SELECT 1 FROM public.shron_memory196 WHERE user_id=:user AND story_id=:story LIMIT 1
    """),dict(user=char.user_id,story=story_id)))
