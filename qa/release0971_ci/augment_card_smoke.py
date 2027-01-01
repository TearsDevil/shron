"""Adapt the existing exact-image synthetic HTTP smoke for the new verified release.
Source-only CI harness; does not change deployed runtime or access real players.
"""
from pathlib import Path
import re
p=Path('qa/release096/container_smoke.py'); s=p.read_text()
# New unbound container smoke must migrate from empty to exact new schema.
s=s.replace('0005_fate201','0006_storage612')
old="assert not health['regional363'] and not health['tikhovodie268']"
assert s.count(old)==1
s=s.replace(old,"assert not health['regional363'] and health['tikhovodie268'] and health['depth288'] and not health['village588']")
needle="        for bad in ('relic-story257-private/master.jpg'"
assert s.count(needle)==1
extra="""        # Carry forward precisely approved C plus new workshop production derivatives.
        assert health.get('storage612') is True and health.get('storageRoom648') is True and health.get('card663') is False
        village_files = ('clasp.webp','flute.webp','steed.webp','discs.webp')
        workshop_files = ('chest_closed.webp','chest_open.webp','nameplate_blank.webp','showcase_empty.webp','workshop_clean.webp','workbench.webp','hanging_herbs.webp','floor_lantern.webp')
        card_files = ('band.webp', 'ward.webp', 'stab.webp', 'oak.webp', 'duck.webp', 'jab.webp', 'c454_001.webp', 'c454_002.webp', 'c454_003.webp', 'c454_038.webp', 'c454_053.webp', 'c454_081.webp')
        for directory, filenames in (('village315-private', village_files),('workshop097', workshop_files),('card097', card_files)):
            for name in filenames:
                local = ROOT/'frontend/public/assets'/directory/name
                asset = client.get(url+'/assets/'+directory+'/'+name)
                assert asset.status_code == 200 and asset.headers['content-type'].startswith('image/webp')
                assert hashlib.sha256(asset.content).digest() == hashlib.sha256(local.read_bytes()).digest()
        assert client.get(url+'/assets/village315-private/original.png').status_code == 404
        assert client.get(url+'/assets/workshop097/original.png').status_code == 404
        assert client.get(url+'/assets/workshop097/wood_shelf.webp').status_code == 404
        assert client.get(url+'/assets/card097/master.png').status_code == 404
        assert client.get(url+'/assets/card097/original.zip').status_code == 404
"""
s=s.replace(needle,extra+needle).replace("'new_assets':len(rows)","'new_assets':len(rows)+len(village_files)+len(workshop_files)+len(card_files)")
old="'ENABLE_TALES275':'true'}"
assert s.count(old)==1
s=s.replace(old,"'ENABLE_TALES275':'true','ENABLE_DEPTH288':'true','ENABLE_TIKHOVODIE268':'true','ENABLE_VILLAGE588':'false','ENABLE_PERSONAL_STORAGE612':'true','ENABLE_STORAGE_ROOM648':'true','ENABLE_CARD560_AMBIENT':'false','ENABLE_CARD663_RELEASE':'false'}")
p.write_text(s)
