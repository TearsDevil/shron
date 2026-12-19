import concurrent.futures
import hashlib
import json
import re
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

origin = "https://shron-game.onrender.com"
expected = sys.argv[1]
assert re.fullmatch(r"[a-f0-9]{40}", expected)

def fetch(path, headers=None, size=6_000_000, passes=5):
    for i in range(passes):
        try:
            with urlopen(Request(origin + path, headers=headers or {}), timeout=22) as r:
                assert r.geturl() == origin + path, (path, r.geturl())
                return r.status, r.headers, r.read(size)
        except (HTTPError, URLError, TimeoutError) as e:
            if isinstance(e, HTTPError) and e.code < 500 or i == passes - 1:
                raise
            time.sleep(3 + 2*i)

def json_get(path):
    status, _, data = fetch(path)
    assert status == 200
    return json.loads(data)

for check in range(20):
    try:
        health = json_get("/health")
        if health.get("commit") == expected:
            break
    except (HTTPError, URLError, TimeoutError, ValueError):
        pass
    time.sleep(8)
else:
    raise RuntimeError("The exact Render release did not become available")
ready = json_get("/ready")
launch = json_get("/api/telegram/launch")
assert health["status"] == "ok" and health["version"] == "0.7.6" and health["commit"] == expected, health
assert ready == {"status":"ok","database_revision":"0004_bestiary084"}, ready
assert launch["enabled"] and launch["menu_ready"] and launch["welcome_ready"] and launch["bot_username"] == "ShronGameBot", launch
try:
    json_get("/v084/bestiary")
    raise AssertionError("Private bestiary returned without authentication")
except HTTPError as e:
    assert e.code == 401, e.code
try:
    with urlopen(Request(origin+"/auth/telegram", data=b"{}", headers={"Content-Type":"application/json"}),timeout=15):
        raise AssertionError("Unsigned Telegram login unexpectedly accepted")
except HTTPError as e:
    assert e.code == 401, e.code

home_status, _, home = fetch("/")
assert home_status == 200
client_pattern = re.compile(rb'src="(/assets/[^"]+\.js)"')
js = client_pattern.search(home)
assert js is not None, "Missing Vite client entry"
main_status, _, main = fetch(js.group(1).decode())
assert main_status == 200 and b"0.7.6" in main, "Client release string does not match"

qa = Path("qa")
old, new = (json.loads((qa/f"shron{v}_assets_manifest.json").read_text())["files"] for v in ("083","086"))
assert len(old)==44 and len(new)==26 and not old.keys() & new.keys()
def asset(item):
    path, entry = item
    assert re.fullmatch(r"[a-z0-9_.\-/]+\.webp",path) and ".." not in path.split("/")
    url = "/assets/"+path
    status, h, body=fetch(url, size=entry["bytes"]+1)
    assert status == 200 and h.get_content_type()=="image/webp", (path,status,h.get_content_type())
    assert len(body)==entry["bytes"] and hashlib.sha256(body).hexdigest()==entry["sha256"], path
    assert body[:4]==b"RIFF" and body[8:12]==b"WEBP", path
    status2, part, fragment=fetch(url, headers={"Range":"bytes=0-11"}, size=13)
    assert status2==206 and part.get_content_type()=="image/webp" and part["Content-Range"]==f"bytes 0-11/{entry['bytes']}" and fragment==body[:12], (path,status2,part.get_content_type())
    return len(body)

with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
    size = sum(pool.map(asset,(old|new).items()))
print(json.dumps({"health":health,"ready":ready,"launch":launch,"unsigned_auth":401,"anonymous_bestiary":401,"art_old":44,"art_new":26,"total_bytes":size}, ensure_ascii=False))
