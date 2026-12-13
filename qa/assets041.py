"""Verify the packaged 0.4.1 artwork against the game catalog and source cuts."""
import json
from zipfile import ZipFile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
docs = root / 'docs/041'
public = root / 'frontend/public/assets/041'
manifest = json.loads((docs / 'manifest.json').read_text())
sources = manifest['sources']
sprites = manifest['sprites']
assert len(sources) == len({s['sha256'] for s in sources}) == 39
assert manifest['items'] == json.loads((root / 'frontend/src/ui/items041.json').read_text())
catalog = set()
def collect(obj):
    if isinstance(obj, dict):
        catalog.update(obj.get('materials', {}))
        catalog.update(obj.get('recipes', {}))
        if 'template_code' in obj:
            catalog.add(obj['template_code'])
        for child in obj.values():
            collect(child)
    elif isinstance(obj, list):
        for child in obj:
            collect(child)

for path in (root / 'game_data').glob('*.json'):
    collect(json.loads(path.read_text()))
assert set(manifest['items']) <= catalog
assert set(manifest['items']) <= {k for k, v in sprites.items() if v['live']}
for i, src in enumerate(sources):
    cuts = [v for v in sprites.values() if v['source'] == i]
    assert src['used'] == any(v['live'] for v in cuts)
    if src['file'].startswith('item_atlas_'):
        assert len(cuts) == 16
reserve = ZipFile(docs / "reserve.zip")
for key, entry in sprites.items():
    width, height = sources[entry['source']]['size']
    x, y, right, bottom = entry['xyxy']
    assert 0 <= x < right <= width and 0 <= y < bottom <= height
    name = key + '.webp'
    blob = (public / name).read_bytes() if entry['live'] else reserve.read(name)
    assert blob[8:12] == b'WEBP', name
reserve.close()
assert {p.stem for p in public.glob('*.webp')} == {k for k,v in sprites.items() if v['live']}
print(len(sprites), 'cuts,', len(manifest['items']), 'IDs,', sum(v['live'] for v in sprites.values()), 'live')
