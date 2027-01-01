"""Exact Item UUID membership, independent of admission. No second inventory."""
from sqlalchemy import (Table, Column, Integer, ForeignKey, ForeignKeyConstraint,
                        UniqueConstraint, CheckConstraint, event, exists, select, text)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Session, with_loader_criteria
from app.core.database import Base
from app.core.config import settings
from fastapi import HTTPException

chests = Table("shron_storage612_chest", Base.metadata,
    Column("hut_id", UUID(as_uuid=True), ForeignKey("huts.id", ondelete="RESTRICT"), primary_key=True),
    Column("slot", Integer, primary_key=True),
    Column("owner_char_id", UUID(as_uuid=True), ForeignKey("characters.id", ondelete="RESTRICT"), nullable=False, unique=True),
    CheckConstraint("slot BETWEEN 1 AND 10", name="storage612_slot"))
membership = Table("shron_storage612_item", Base.metadata,
    Column("item_id", UUID(as_uuid=True), ForeignKey("items.id", ondelete="RESTRICT"), primary_key=True),
    Column("hut_id", UUID(as_uuid=True), nullable=False),
    Column("slot", Integer, nullable=False),
    Column("display_position", Integer, nullable=True),
    ForeignKeyConstraint(["hut_id", "slot"], ["shron_storage612_chest.hut_id", "shron_storage612_chest.slot"], ondelete="RESTRICT"),
    UniqueConstraint("hut_id", "slot", "display_position", name="storage612_display_unique"),
    CheckConstraint("display_position BETWEEN 1 AND 5", name="storage612_display_position"))
receipts = Table("shron_storage612_receipt", Base.metadata,
    Column("owner_char_id", UUID(as_uuid=True), primary_key=True),
    Column("request_id", UUID(as_uuid=True), primary_key=True),
    Column("payload", JSONB, nullable=False),
    CheckConstraint("jsonb_typeof(payload) = 'object'", name="storage612_receipt_payload"))

_TOKEN, _OPTION = object(), "_trusted_storage612_access"
_item_model = None
BRIDGE="0005_fate201"
REVISION="0006_storage612"
TABLES=("shron_storage612_chest","shron_storage612_item","shron_storage612_receipt")
MODE_SQL=text("""SELECT (SELECT array_agg(version_num::text ORDER BY version_num) FROM public.alembic_version) AS revisions,
    (SELECT count(*) FROM pg_class c WHERE c.oid IN (to_regclass('public.shron_storage612_chest'),
       to_regclass('public.shron_storage612_item'),to_regclass('public.shron_storage612_receipt'))
       AND c.relkind='r') AS storage_count,
    (SELECT count(*) FROM pg_class c WHERE c.oid IN (to_regclass('public.shron_storage612_chest'),
       to_regclass('public.shron_storage612_item'),to_regclass('public.shron_storage612_receipt'))) AS storage_objects,
    (SELECT CASE WHEN array_agg(version_num::text)=ARRAY['0005_fate201']::text[] THEN
      EXISTS(SELECT 1 FROM public.hut_rooms WHERE room_code='storage_648')
      OR EXISTS(SELECT 1 FROM public.characters WHERE room_location='storage_648' OR narrative->>'room'='storage_648')
      ELSE false END FROM public.alembic_version) AS bridge_room
    """)

def flags_on():
    return bool(settings.enable_storage_room648 or settings.enable_personal_storage612)

def _classify(row):
    rev=list(row["revisions"] or [])
    count=row["storage_count"]
    if rev==[REVISION] and count==3 and row["storage_objects"]==3:
        return REVISION
    if rev==[BRIDGE] and count==0 and row["storage_objects"]==0 and not row["bridge_room"] and not flags_on():
        return BRIDGE
    raise HTTPException(503,"Защищённая схема личных сундуков не готова")

def schema_mode(session):
    """One check per actual Session transaction, never a process-wide cache.
    Bound engine BEGIN has already acquired the shared campaign lock. The
    exclusive migration therefore cannot race a bridge transaction with no
    inventory predicate against later storage deposits.
    """
    conn=session.connection()
    tx=session.get_transaction()
    cached=session.info.get("storage659_schema")
    if cached is not None and cached[0] is tx:
        mode=cached[1]
        if mode==BRIDGE and flags_on():
            raise HTTPException(503,"Личные сундуки требуют миграцию")
        return mode
    mode=_classify(conn.execute(MODE_SQL).mappings().one())
    session.info["storage659_schema"]=(tx,mode)
    return mode

async def async_mode(db):
    return await db.run_sync(schema_mode)

async def release_mode(connection):
    """Read-only startup/health gate. Bridge cannot contain any new room."""
    if settings.app_env.lower()=="production" and (
        settings.enable_storage_room648 != settings.enable_personal_storage612 or
        (settings.enable_storage_room648 and not settings.enable_wisdom266)):
        raise HTTPException(503,"Несогласованный допуск личной мастерской")
    mode=_classify((await connection.execute(MODE_SQL)).mappings().one())
    if mode==REVISION:
        if not await connection.scalar(text(SCHEMA_CHECK)):
            raise HTTPException(503,"Защита личных сундуков не установлена")
    return mode

def available_item_predicate(cls):
    return ~exists(select(membership.c.item_id).where(membership.c.item_id == cls.id))

def _filter_items(state):
    if state.is_select and state.is_orm_statement and state.execution_options.get(_OPTION) is not _TOKEN:
        if schema_mode(state.session)==BRIDGE:
            return
        state.statement = state.statement.options(with_loader_criteria(
            _item_model, available_item_predicate(_item_model), include_aliases=True))

def install_orm_guard(item_model):
    global _item_model
    if _item_model is None:
        _item_model = item_model
        event.listen(Session, "do_orm_execute", _filter_items)
    elif _item_model is not item_model:
        raise RuntimeError("storage guard model changed")

def _storage_rows_query(hut_id):
    """Only this module's service may scope this bypass to membership in a known hut.
    Other filters (especially custody) remain in effect."""
    Item = _item_model
    return (select(Item, membership.c.slot, membership.c.display_position)
            .join(membership, membership.c.item_id == Item.id)
            .where(membership.c.hut_id == hut_id, Item.hut_id == hut_id)
            .execution_options(populate_existing=True, **{_OPTION: _TOKEN}))


SCHEMA_CHECK = """
SELECT (SELECT count(*) FROM pg_class WHERE relrowsecurity AND oid IN
  (to_regclass('public.shron_storage612_chest'),to_regclass('public.shron_storage612_item'),
   to_regclass('public.shron_storage612_receipt')))=3
 AND (SELECT count(*) FROM pg_trigger WHERE NOT tgisinternal AND tgenabled='A' AND
   ((tgname='shron612_chest_validate' AND tgtype=23 AND tgfoid=to_regprocedure('public.shron612_validate_chest()') AND tgrelid=to_regclass('public.shron_storage612_chest'))
    OR (tgname='shron612_membership_validate' AND tgtype=23 AND tgfoid=to_regprocedure('public.shron612_validate_item()') AND tgrelid=to_regclass('public.shron_storage612_item'))
    OR (tgname='shron612_receipt_guard' AND tgtype=27 AND tgfoid=to_regprocedure('public.shron612_guard_receipt()') AND tgrelid=to_regclass('public.shron_storage612_receipt'))
    OR (tgname='shron612_item_write_guard' AND tgtype=27 AND tgfoid=to_regprocedure('public.shron612_guard_item()') AND tgrelid=to_regclass('public.items'))
    OR (tgname='shron612_resident_guard' AND tgtype=19 AND tgfoid=to_regprocedure('public.shron612_guard_resident()') AND tgrelid=to_regclass('public.characters'))
    OR (tgname='shron612_custody_guard' AND tgtype=23 AND tgfoid=to_regprocedure('public.shron612_guard_custody()') AND tgrelid=to_regclass('public.shron_item_custody090'))))=6
 AND NOT EXISTS(SELECT 1 FROM pg_class c CROSS JOIN pg_roles r WHERE
    c.oid IN (to_regclass('public.shron_storage612_chest'),to_regclass('public.shron_storage612_item'),
              to_regclass('public.shron_storage612_receipt'))
    AND r.rolname IN ('anon','authenticated','service_role','authenticator')
    AND has_table_privilege(r.oid,c.oid,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER'))
 AND NOT EXISTS(SELECT 1 FROM pg_class c CROSS JOIN LATERAL aclexplode(COALESCE(c.relacl,acldefault('r',c.relowner))) x
    WHERE c.oid IN (to_regclass('public.shron_storage612_chest'),to_regclass('public.shron_storage612_item'),
                    to_regclass('public.shron_storage612_receipt')) AND x.grantee=0)
"""
