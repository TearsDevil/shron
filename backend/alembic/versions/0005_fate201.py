"""Private 0.9.0 candidate ledger and exact UUID custody, no backfill."""
from pathlib import Path
import re
from alembic import op
from sqlalchemy import text
from app.core.fate201_schema import PERSISTED_SQL
revision="0005_fate201"
down_revision="0004_bestiary084"

def _source(name):
    here=Path(__file__).resolve()
    for root in (here.parents[3],here.parents[2]):
        path=root/"ops"/name
        if path.is_file():return path.read_text(encoding="utf-8")
    raise RuntimeError("Missing versioned migration SQL: "+name)
def statements(sql):
    """Split at SQL delimiters, not quotes/dollar-quoted PLpgSQL blocks.
    Each statement is executed individually through asyncpg."""
    i=0; start=0; quote=None; dollar=None; comment=False
    while i<len(sql):
        if comment:
            if sql[i]=="\n":comment=False
            i+=1;continue
        if dollar:
            if sql.startswith(dollar,i):i+=len(dollar);dollar=None
            else:i+=1
            continue
        if quote:
            if sql[i]==quote:
                if i+1<len(sql) and sql[i+1]==quote:i+=2;continue
                quote=None
            i+=1;continue
        if sql.startswith("--",i):comment=True;i+=2;continue
        if sql[i] in ("'",'"'):quote=sql[i];i+=1;continue
        if sql[i]=="$":
            match=re.match(r"\$[A-Za-z_][A-Za-z_0-9]*\$|\$\$",sql[i:])
            if match:dollar=match.group();i+=len(dollar);continue
        if sql[i]==";":
            piece=sql[start:i].strip()
            if piece:yield piece
            start=i+1
        i+=1
    rest=sql[start:].strip()
    if rest and not all(line.strip().startswith("--") or not line.strip() for line in rest.splitlines()):yield rest

def upgrade():
    for name in ("shron201_custody.sql","shron201_fate.sql"):
        for sql in statements(_source(name)):op.execute(sql)

def downgrade():
    # Keep data/private tables even on a permitted schema rollback. An old
    # renderer is never safe while a live run or blocked Item exists.
    if op.get_bind().scalar(text("SELECT EXISTS(SELECT 1 FROM public.shron_item_custody090 WHERE state IN ('held','left','lost'))")):
        raise RuntimeError("Refuse rollback: protected custody UUIDs remain")
    if op.get_bind().scalar(text("SELECT EXISTS(SELECT 1 FROM public.characters WHERE narrative->'fate201Presence'->>'active'='true')")):
        raise RuntimeError("Refuse rollback: active tale remains")
    if op.get_bind().scalar(text(PERSISTED_SQL)):
        raise RuntimeError("Refuse rollback: saved 0.9.0 progress remains; use compatible drain")
