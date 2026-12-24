#!/usr/bin/env python3
"""Read-only private intake and WebP pixel checks for SHR-DEV-190."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image

DONORS = ('hunter', 'leatherworker')
ITEMS = ('160_road_coat', '160_firm_lapti')
SOURCE_FILES = {f'{item}/{model}-{role}.png': (832, 1248)
                for item in ITEMS for model in DONORS for role in ('PREVIEW', 'OVERLAY')}
SOURCE_FILES['160_firm_lapti/ICON.png'] = (1024, 1024)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load_rgba(path, size, fmt, max_bytes):
    require(path.is_file() and not path.is_symlink(), f'missing or symlink: {path.name}')
    require(path.stat().st_size <= max_bytes, f'encoded size limit: {path.name}')
    raw = path.read_bytes()
    with Image.open(path) as src:
        require(src.format == fmt and src.mode == 'RGBA' and src.size == tuple(size), f'format/RGBA/size mismatch: {path.name}')
        require(getattr(src, 'n_frames', 1) == 1, f'animation unsupported: {path.name}')
        src.load()
        image = src.copy()
    lo, hi = image.getchannel('A').getextrema()
    require(lo == 0 and hi >= 128, f'alpha missing/empty: {path.name}')
    return image, {'file': path.name, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
                   'width': image.width, 'height': image.height, 'decodedBytes': image.width * image.height * 4}


def source(root):
    require(root.is_dir() and not root.is_symlink(), 'private source directory unavailable')
    found = {str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() or p.is_symlink()}
    require(found == set(SOURCE_FILES), f'source file set mismatch; missing={sorted(set(SOURCE_FILES)-found)} unexpected={sorted(found-set(SOURCE_FILES))}')
    result = []
    seen = set()
    for rel, size in sorted(SOURCE_FILES.items()):
        p = root / rel
        require(not p.parent.is_symlink(), f'symlink folder: {rel}')
        _, row = load_rgba(p, size, 'PNG', 40 * 1024 * 1024)
        require(row['sha256'] not in seen, f'duplicate source bytes: {rel}')
        seen.add(row['sha256'])
        row['file'] = rel
        result.append(row)
    return {'privateInputs': len(result), 'assets': result, 'artisticAcceptance': False}


def atlas(root, manifest_file, soles):
    d = json.loads(manifest_file.read_text())
    a = d['atlas']
    require(Path(a['src']).name == a['src'], 'atlas path not basename')
    require(d['item'] in ITEMS, 'unexpected item')
    bound = 2 * 1024 * 1024 if d['item'] == ITEMS[0] else 512 * 1024
    image, row = load_rgba(root / a['src'], (a['width'], a['height']), 'WEBP', bound)
    require(row['sha256'] == a['sha256'].lower(), f'checksum mismatch: {a["src"]}')
    alpha = image.getchannel('A')
    for p in d['parts']:
        x,y,w,h = p['rect']
        require(alpha.crop((x,y,x+w,y+h)).getextrema()[1] >= 128, f'empty part: {p["id"]}')
    checked = 0
    if d['item'] == ITEMS[1]:
        # Source-coordinate sole must match visible pixels, not padded atlas bounds.
        for side in ('near','far'):
            name = 'foot_' + side
            sx, sy = soles[name]
            matches = []
            for p in d['parts']:
                if p['parent'] != name:
                    continue
                x,y,w,h = p['rect']; ox,oy = p['origin']; scale = p['scale']
                cell = alpha.crop((x,y,x+w,y+h))
                for px in range(max(0,int((sx-12-ox)*scale)), min(w,int((sx+12-ox)*scale)+2)):
                    for py in range(h):
                        if cell.getpixel((px,py)) >= 100:
                            matches.append(oy+(py+1)/scale)
            require(matches and abs(max(matches)-sy) <= 3,
                    f'{d["model"]}: visible {name} depth differs from exact rig sole')
            checked += 1
    return {**row, 'visibleSolesChecked': checked}



def reference_test():
    """Exercise the real pixel path using existing 187 derivatives, never
    generate stand-ins or write a staged candidate."""
    root = Path(__file__).resolve().parents[2] / 'frontend/public/assets'
    models = ['male','female','hunter','fisher','herbalist','guardsman','fisherman','craftsman','leatherworker']
    checked = rejected = 0
    class InMemoryManifest:
        def __init__(self, value): self.value = value
        def read_text(self): return json.dumps(self.value)
    for model in models:
        b = json.loads((root / 'hero179d' / f'{model}.json').read_text())
        soles = b.get('soles', {'foot_near':[225,1196],'foot_far':[570,1164]})
        d = json.loads((root/'hero179r1-shoes'/f'{model}-160_raven_boots.json').read_text())
        # Exercise only image checking with a test-only identity in RAM.
        d['item'] = '160_firm_lapti'
        checked += atlas(root/'hero179r1-shoes', InMemoryManifest(d), soles)['visibleSolesChecked']
        for field in ('sha256','height'):
            broken = json.loads(json.dumps(d))
            broken['atlas'][field] = '0'*64 if field=='sha256' else d['atlas']['height']+1
            try:
                atlas(root/'hero179r1-shoes', InMemoryManifest(broken), soles)
            except ValueError: rejected += 1
            else: raise AssertionError('bad reference image binding accepted')
    require(checked == 18 and rejected == 18, 'reference coverage mismatch')
    return {'existingRavenVisibleSoles':checked,'badDigestOrDimensionsRejected':rejected,
            'newArtVerified':False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sp = p.add_subparsers(dest='mode', required=True)
    s = sp.add_parser('source'); s.add_argument('directory',type=Path)
    a = sp.add_parser('atlas'); a.add_argument('directory',type=Path); a.add_argument('manifest',type=Path); a.add_argument('soles_json')
    i = sp.add_parser('icon'); i.add_argument('file',type=Path)
    sp.add_parser('reference-test')
    args=p.parse_args()
    try:
        if args.mode == 'source': out = source(args.directory)
        elif args.mode == 'atlas': out = atlas(args.directory,args.manifest,json.loads(args.soles_json))
        elif args.mode == 'reference-test': out = reference_test()
        else: _,out=load_rgba(args.file,(256,256),'WEBP',512*1024)
        print(json.dumps(out, ensure_ascii=False))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        p.exit(2, f'SHR-DEV-190 reject: {exc}\n')

if __name__ == '__main__': main()
