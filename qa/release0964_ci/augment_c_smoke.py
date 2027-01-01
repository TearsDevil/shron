"""Add exact four verified runtime derivative HTTP checks to the existing synthetic Docker smoke, not to the deployed runtime."""
from pathlib import Path
p=Path('qa/release096/container_smoke.py'); s=p.read_text()
needle="        for bad in ('relic-story257-private/master.jpg'"
assert s.count(needle)==1
extra='''        assert health.get('village588') is False
        village_files = ('clasp.webp','flute.webp','steed.webp','discs.webp')
        for name in village_files:
            local = ROOT/'frontend/public/assets/village315-private'/name
            asset = client.get(url+'/assets/village315-private/'+name)
            assert asset.status_code == 200 and asset.headers['content-type'].startswith('image/webp')
            assert hashlib.sha256(asset.content).digest() == hashlib.sha256(local.read_bytes()).digest()
        assert client.get(url+'/assets/village315-private/original.png').status_code == 404
'''
s=s.replace(needle,extra+needle).replace("'new_assets':len(rows)","'new_assets':len(rows)+len(village_files)")
p.write_text(s)
