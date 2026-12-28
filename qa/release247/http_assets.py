"""Direct/immutable local HTTP asset proof; never touches Production."""
import asyncio, json, os
from pathlib import Path
import httpx
from policy import *
ROOT=Path(__file__).resolve().parents[2]
assert os.environ.get("APP_ENV")=="development"
from app.main import app,static_dist

async def main():
    assert static_dist is not None
    manifests={n:(ROOT/n).read_bytes() for n in ART_MANIFESTS}
    new=art_rows(manifests)
    rows=[dict(path=ASSET_ROOT+r["file"], bytes=r["bytes"],sha256=r["sha256"],kind="image")
          for n in ("qa/road233/packaging.json","qa/night234t/manifest.json","qa/release234w/private_assets.json")
          for r in json.loads((ROOT/n).read_text())["files"]]
    rows.extend(new.values())
    refs=json.loads((static_dist/".vite/content-assets147.json").read_text())
    assert len({r["path"] for r in rows})==len(rows)
    aliases=0;new_aliases=0
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://local.invalid",trust_env=False) as client:
        assert (await client.get("/")).status_code==200
        for row in rows:
            path=row["path"].removeprefix("frontend/public/")
            r=await client.get("/"+path)
            assert r.status_code==200 and len(r.content)==row["bytes"] and sha(r.content)==row["sha256"],path
            assert r.headers["content-type"].startswith("application/json" if row["kind"]=="layout" else "image/webp")
            if digest:=refs.get(path):
                r=await client.get(f"/assets/by-content/{digest}/{path}")
                assert r.status_code==200 and r.headers["cache-control"]=="public, max-age=31536000, immutable" and sha(r.content)==row["sha256"]
                aliases+=1
                if row["path"] in new:new_aliases+=1
            if row["path"] in new and row["kind"]=="image":assert path in refs,path
        for bad in ("/assets/buffy245/master.png","/assets/buffy246/master.png","/assets/buffy246/BM_walk.svg",
                    "/assets/buffy246/preview.patch","/assets/buffy246/unknown.webp",
                    "/assets/by-content/"+("0"*24)+"/assets/buffy246/sprite.webp"):
            assert (await client.get(bad)).status_code==404,bad
    print(json.dumps({"directExact":len(rows),"newDirectExact":len(new),
                      "immutableExact":aliases,"newImmutableExact":new_aliases,
                      "privateOriginalsAbsent":True}))
if __name__=="__main__":asyncio.run(main())
