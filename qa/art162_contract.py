"""Owner-approved derivatives only, content integrity and legacy mark set."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
folder = root / 'frontend/public/assets/162-chronicle'
manifest = json.loads((folder/'manifest.json').read_text())
expected = {'11_gatekeeper_fall.webp': (640,360),'12_bellringer_silence.webp':(640,360),
            '13_survivor_rescue.webp':(640,360),'21_quill.webp':(256,256),
            '25_wax_seal.webp':(192,192),'30_legend_gold_ornament.webp':(320,320)}
assert manifest['pack'] == 'SHR-ART-067' and set(manifest)=={'pack','version','items'}
assert {entry['file'] for entry in manifest['items']} == set(expected)
assert {p.name for p in folder.iterdir()} == set(expected)|{'manifest.json'}
total = 0
for entry in manifest['items']:
    assert set(entry) == {'id','file','kind','bytes','sha256','width','height'}
    data = (folder/entry['file']).read_bytes()
    assert data[:4] == b'RIFF' and data[8:12] == b'WEBP'
    assert data[12:16] == b'VP8X' and data[20]&0x10
    size=(int.from_bytes(data[24:27],'little')+1,int.from_bytes(data[27:30],'little')+1)
    assert size==expected[entry['file']]==(entry['width'],entry['height'])
    assert len(data)==entry['bytes'] and hashlib.sha256(data).hexdigest()==entry['sha256']
    total+=len(data)
assert total==337158
release=json.loads((root/'RELEASE_MANIFEST.json').read_text())['art162']
assert release['webp']==6 and release['bytes']==total and not release['originals_published'] and not release['migration_required']
assert r'162-chronicle\/' in (root/'frontend/build/contentAssets147.mjs').read_text()
print(f'SHR-ART-067 phase 2: six verified alpha WebP, {total} bytes, no original files')
