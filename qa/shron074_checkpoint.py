#!/usr/bin/env python3
"""Offline full-database QA checkpoint for an isolated, stopped-game PostgreSQL cluster."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess

DB = "shron_mire063_ridge067"
STAGES = ("onboarding-complete", "first-trip", "gatekeeper-prep", "gatekeeper-won",
          "ridge-open", "bellringer-prep", "bellringer-defeat", "bellringer-retry",
          "bellringer-return", "ridge-trophy")
ROLE = "shron_checkpoint_074"
MARK = "shron-qa074-disposable-postgres"


def checked_socket(directory):
    p = Path(directory).resolve(strict=True)
    s = p.stat()
    if (p.parent != Path("/tmp") or not re.fullmatch(r"shron-qa074-[a-zA-Z0-9_-]+", p.name)
            or s.st_uid != os.getuid() or stat.S_IMODE(s.st_mode) != 0o700
            or not (p / ".s.PGSQL.5432").is_socket()):
        raise ValueError("require private /tmp/shron-qa074-* local test socket, never TCP")
    if (p / "QA_ONLY").read_text().strip() != MARK:
        raise ValueError("missing disposable-cluster marker")
    return str(p)


def local_env():
    return dict(PATH=os.environ["PATH"], LC_ALL="C", PGPASSFILE="/dev/null")


def run(argv):
    return subprocess.check_output(argv, env=local_env(), text=True).strip()


def conn(socket):
    return ["-h", socket, "-p", "5432", "-U", ROLE, "-w"]


def sql(socket, query, db=DB):
    return run(["psql", "-XAt", "-v", "ON_ERROR_STOP=1", "-d", db, *conn(socket), "-c", query])


def fingerprint(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def schema(socket):
    return sql(socket, "SELECT version_num FROM alembic_version ORDER BY version_num").splitlines()


def empty(socket):
    return sql(socket, "SELECT count(*) FROM pg_catalog.pg_class WHERE relnamespace = 'public'::regnamespace") == "0"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("save", "restore"))
    parser.add_argument("socket")
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("stage", choices=STAGES)
    args = parser.parse_args()
    if os.environ.get("SHRON_QA_CHECKPOINT") != MARK:
        raise ValueError("explicit QA opt-in required; stop and disconnect local game and Redis")
    sha = run(["git", "rev-parse", "HEAD"])
    if run(["git", "status", "--porcelain", "--untracked-files=no"]):
        raise ValueError("working tree has tracked changes; use an exact clean checkpoint SHA")
    sock = checked_socket(args.socket)
    if sql(sock, "SELECT inet_server_addr() IS NULL AND session_user = current_user", "postgres") != "t":
        raise ValueError("expected local Unix socket")
    if sql(sock, "SELECT count(*) FROM pg_stat_activity WHERE datname=current_database() AND pid<>pg_backend_pid()") != "0":
        raise ValueError("database has other users; stop game before snapshot or restore")
    folder = args.checkpoint
    os.umask(0o077)
    if args.operation == "save":
        expected = schema(sock)
        if not expected:
            raise ValueError("database must be migrated")
        folder.mkdir(mode=0o700)
        dump = folder / "test.dump"
        run(["pg_dump", "--format=custom", "--no-owner", "--no-acl", "-d", DB, *conn(sock), "-f", str(dump)])
        meta = dict(format=1, db=DB, sha=sha, stage=args.stage, schema=expected, sha256=fingerprint(dump))
        (folder / "manifest.json").write_text(json.dumps(meta, indent=2) + "\n")
    else:
        folder = folder.resolve(strict=True)
        meta = json.loads((folder / "manifest.json").read_text())
        dump = folder / "test.dump"
        if (meta["format"], meta["db"], meta["sha"], meta["stage"], meta["sha256"]) != (1, DB, sha, args.stage, fingerprint(dump)):
            raise ValueError("manifest format/database/SHA/stage/checksum mismatch")
        if not empty(sock):
            raise ValueError("restore target must be an empty expendable database")
        run(["pg_restore", "--single-transaction", "--exit-on-error", "--no-owner", "--no-acl",
             "-d", DB, *conn(sock), str(dump)])
        if schema(sock) != meta["schema"]:
            raise ValueError("restored schema differs; discard this isolated database before use")
    print(args.operation, args.stage, sha, "schema", ",".join(meta["schema"]))


if __name__ == "__main__":
    main()
