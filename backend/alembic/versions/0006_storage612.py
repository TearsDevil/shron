"""Closed personal storage, exact membership; no backfill or automatic migration."""
from importlib import import_module
from alembic import op
from sqlalchemy import text
revision = "0006_storage612"
down_revision = "0005_fate201"
branch_labels = None
depends_on = None

def upgrade():
    if op.get_bind().scalar(text("SELECT to_regclass('shron_campaign228.world') IS NOT NULL")):
        raise RuntimeError("Bound storage migration requires separately approved operator transaction")
    prior = import_module("importlib.util")
    from pathlib import Path
    desc = prior.spec_from_file_location("storage612_prior",Path(__file__).with_name("0005_fate201.py"))
    mod = prior.module_from_spec(desc)
    desc.loader.exec_module(mod)
    for sql in mod.statements(mod._source("shron612_storage.sql")):
        op.execute(sql)

def downgrade():
    if op.get_bind().scalar(text("SELECT to_regclass('shron_campaign228.world') IS NOT NULL")):
        raise RuntimeError("Bound storage never downgrades; use compatible OFF reader")
    if op.get_bind().scalar(text("""SELECT EXISTS(SELECT 1 FROM public.shron_storage612_chest)
        OR EXISTS(SELECT 1 FROM public.shron_storage612_item)
        OR EXISTS(SELECT 1 FROM public.shron_storage612_receipt)""")):
        raise RuntimeError("Personal storage history exists; retain compatible drain runtime")
    # New 648 room is persisted on native HutRoom/Character. Old runtime does
    # not understand this room or its navigation. Even empty room occupancy
    # is not evidence of compatibility, so never silently drop the schema.
    if op.get_bind().scalar(text("""SELECT EXISTS(SELECT 1 FROM public.hut_rooms WHERE room_code='storage_648')
        OR EXISTS(SELECT 1 FROM public.characters WHERE room_location='storage_648' OR narrative->>'room'='storage_648')""")):
        raise RuntimeError("Separate workshop history exists; retain compatible exit runtime")
    op.execute("DROP TRIGGER shron612_custody_guard ON public.shron_item_custody090")
    op.execute("DROP TRIGGER shron612_item_write_guard ON public.items")
    op.execute("DROP TRIGGER shron612_resident_guard ON public.characters")
    op.execute("DROP TABLE public.shron_storage612_receipt, public.shron_storage612_item, public.shron_storage612_chest")
    for name in ("validate_chest","validate_item","guard_item","guard_resident","guard_custody","guard_receipt"):
        op.execute("DROP FUNCTION public.shron612_" + name + "()")
