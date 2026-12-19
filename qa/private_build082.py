#!/usr/bin/env python3
"""Build a closed, exact Shron 0.7.5 frontend from four approved archives."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

FLAGS = (
    "VITE_WORLD078_PRIVATE_ART", "VITE_INVENTORY080_PRIVATE_ART",
    "VITE_RIDGE078_PRIVATE_ICONS", "VITE_TRAVEL081_PRIVATE_ART",
)


def run(args, cwd=None, env=None, capture=False):
    return subprocess.run(args, cwd=cwd, env=env, check=True, text=True,
                          stdout=subprocess.PIPE if capture else None).stdout


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checked_art(root):
    return {
        path.relative_to(root).as_posix(): digest(path)
        for folder in (root / "assets").glob("*-private")
        for path in folder.rglob("*")
        if path.is_file()
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--sha", required=True, help="exact reviewed commit (40 lowercase hex digits)")
    parser.add_argument("--packs", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    target = args.sha
    if not re.fullmatch(r"[a-f0-9]{40}", target):
        parser.error("use the full candidate SHA, not a branch or an abbreviated SHA")
    repo = args.repo.resolve()
    packs = args.packs.resolve(strict=True)
    output = args.output.resolve()
    actual_repo = Path(run(["git", "rev-parse", "--show-toplevel"], cwd=repo, capture=True).strip())
    if output.is_relative_to(actual_repo) or output.exists() or args.output.is_symlink():
        parser.error("output must be a non-existent path outside the Git checkout")
    if run(["git", "rev-parse", target + "^{commit}"], cwd=repo, capture=True).strip() != target:
        parser.error("candidate commit is not available in Git")
    # Ignore all inherited Vite variables, Node preload and public CI runner config.
    if any(os.environ.get(k, "").lower() not in ("", "false", "0") for k in ("GITHUB_ACTIONS", "CI")):
        parser.error("private build is not allowed in CI")
    env = {k: v for k, v in os.environ.items() if not k.startswith("VITE_") and k != "NODE_OPTIONS"}
    env.update({flag: "1" for flag in FLAGS})
    env["VITE_SHRON_VOICES072"] = "1"
    node = run(["node", "--version"], env=env, capture=True).strip()
    npm = run(["npm", "--version"], env=env, capture=True).strip()
    if not re.fullmatch(r"v22\.\d+\.\d+", node):
        parser.error("use Node.js 22, matching the Render Dockerfile")
    with tempfile.TemporaryDirectory(prefix="shron082-") as workdir:
        cwd = Path(workdir)
        with (cwd / "source.tar").open("xb") as archive:
            subprocess.run(["git", "archive", target, "frontend", "qa/private_art081.py"],
                           cwd=repo, stdout=archive, check=True)
        run(["tar", "-xf", "source.tar"], cwd=cwd)
        run(["python3", "qa/private_art081.py", "--packs", str(packs), "--stage", "frontend"], cwd=cwd)
        fe = cwd / "frontend"
        staged = checked_art(fe / "public")
        if len(staged) != 44 or any(not p.endswith(".webp") for p in staged):
            raise RuntimeError("expected exactly 44 allowlisted WebP")
        run(["npm", "ci", "--no-audit", "--no-fund"], cwd=fe, env=env)
        run(["npm", "run", "build"], cwd=fe, env=env)

        dist = fe / "dist"
        if not (dist / "index.html").is_file() or checked_art(dist) != staged:
            raise RuntimeError("compiled static assets differ from the approved staging")
        files = {path.relative_to(dist).as_posix(): digest(path)
                 for path in sorted(dist.rglob("*")) if path.is_file()}
        output.mkdir(mode=0o700)
        try:
            shutil.copytree(dist, output / "frontend_dist")
            proof = {
                "candidate_sha": target,
                "toolchain": {"node": node, "npm": npm},
                "lock_sha256": digest(fe / "package-lock.json"),
                "private_art_count": len(staged),
                "vite_flags": sorted((*FLAGS, "VITE_SHRON_VOICES072")),
                "frontend_file_sha256": files,
            }
            (output / "BUILD_PROOF.json").write_text(json.dumps(proof, indent=2, sort_keys=True) + "\n")
        except Exception:
            shutil.rmtree(output)
            raise
        print("Verified 44 exact WebP; private frontend_dist and BUILD_PROOF.json available locally.")


if __name__ == "__main__":
    main()
