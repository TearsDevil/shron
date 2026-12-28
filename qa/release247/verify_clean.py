"""Exact clean release proof. No publish, deploy, registry, secrets or live DB."""
import json, subprocess
from pathlib import Path
from policy import *
ROOT=Path(__file__).resolve().parents[2]

def git(*a):
    return subprocess.check_output(["git","-C",str(ROOT),*a])

def main():
    m=json.loads((ROOT/MANIFEST).read_bytes())
    assert m["version"]=="0.9.4" and m["public_parent"]==BASE and m["public_parent_tree"]==BASE_TREE
    assert m["approvedForPublic"] is False and m["publicationPerformed"] is False and m["campaignReset"] is False
    assert git("rev-parse",BASE+"^{tree}").decode().strip()==BASE_TREE
    # In shallow checkout ensure parent object is fetched before verifying this.
    assert git("rev-list","--parents","-1","HEAD").decode().split()[1:]==[BASE]
    rows={r["path"]:r for r in m["changed_files"]}
    assert len(rows)==len(m["changed_files"])
    actual=set(git("diff","--name-only",BASE,"HEAD").decode().splitlines())
    assert actual==set(rows)|{MANIFEST}
    assert WORKFLOW in rows
    assert not any(protected(path) or is_private(path) or not allowed_runtime(path) for path in rows)
    mappings=art_rows({name:(ROOT/name).read_bytes() for name in ART_MANIFESTS})
    assert sorted(mappings.values(),key=lambda r:r["path"])==m["derivatives"]
    assert m["newWebp"]==sum(r["kind"]=="image" for r in mappings.values())==NEW_ART_COUNT
    assert m["newLayoutJson"]==sum(r["kind"]=="layout" for r in mappings.values())==NEW_LAYOUT_COUNT
    assert m["newWebpBytes"]==sum(r["bytes"] for r in mappings.values() if r["kind"]=="image")
    assert m["newLayoutBytes"]==sum(r["bytes"] for r in mappings.values() if r["kind"]=="layout")
    assert set(mappings)=={p for p in rows if p.startswith(ASSET_ROOT)}
    for path,r in rows.items():
        p=ROOT/path
        assert p.is_file() and not p.is_symlink()
        b=p.read_bytes()
        assert len(b)==r["bytes"] and sha(b)==r["sha256"],path
        mode=git("ls-tree","HEAD","--",path).decode().split()[0]
        assert mode==r["mode"] and mode in {"100644","100755"},path
        if path in mappings:
            check_art(mappings[path],b)
        else:
            validate_text(path,b)
    # Index must not have modifications, including in otherwise unchanged files.
    assert not git("status","--porcelain","--untracked-files=no")
    print(f"0.9.4 exact parent/tree, {len(rows)} reviewed paths, {NEW_ART_COUNT} WebP + {NEW_LAYOUT_COUNT} JSON layout, protected paths unchanged.")
if __name__=="__main__":main()
