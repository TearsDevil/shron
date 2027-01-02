#!/usr/bin/env python
"""Classify observed actual runtime selections, not filename guesses alone.
Private art reserve not scanned is never considered technically absent globally."""
import json,csv,pathlib,hashlib,re,os
from collections import Counter
from urllib.parse import urlparse
from PIL import Image
ROOT=pathlib.Path(__file__).resolve().parents[2];QA=ROOT/'qa/703';PUB=ROOT/'frontend/public/assets'
proof=pathlib.Path(os.environ.get('AUDIT703_PROOF','/tmp/SHR-703-proof'))
inp=json.loads((QA/'catalogue-input.json').read_text()); obs=json.loads((proof/'observed.json').read_text())
identity={r['id']:r for r in inp['identities']}
ATLAS={8:'smith_hammer',9:'field_wrap',10:'antivenom',11:'tonic',12:'hide_coat',13:'iron_cleaver',14:'hunter_spear',15:'whetstone_strap',16:'dried_catch',17:'wild_game',18:'bone_hook',19:'wolf_sinew'}
PREP=set('cudgel_binding266 bell277 steam277 splint261 salve261 rope261 ritual_salt261 smoke261 clean_water261'.split())
EXPLICIT={
 'wire':('PROXY_MISMATCH','Selected strip is not wire; visual sheet p3 shows literal flat bars.'),
 '284_bell':('PROXY_MISMATCH','Bell displays amber talisman, same bitmap as amber_ward_talisman; visually unrelated.'),
 '284_blade':('PROXY_MISMATCH','Named relic displays base iron_cleaver cell 13; actual relic art absent from tracked build.'),
 'riddle_bast_lapti':('EXACT_RASTER','Deliberate riddle scroll illustration, not ordinary wearable shoes; label in source catalogue is ambiguous.'),
 'riddle_bone_fishing_rod':('EXACT_RASTER','Deliberate riddle scroll illustration, not ordinary fishing rod; label in source catalogue is ambiguous.'),
}
SEMANTIC={
 'story_dv315_clasp':'Exact author-mapped square artwork; dark ornament background is opaque. Separate crop/presentation review.',
 'story_dv315_discs':'Exact author-mapped square artwork; dark ornament background is opaque. Separate crop/presentation review.',
 'story_dv315_flute':'Exact author-mapped square artwork; dark ornament background is opaque. Separate crop/presentation review.',
 'story_dv315_steed':'Exact author-mapped square artwork; dark ornament background is opaque. Separate crop/presentation review.',
 'marsh_boots':'80×100 legacy standalone; shown wrapped boots; low-res but not a missing image.',
 'glowing_moss':'Branch-like green rendering; specific identity selected, semantic quality should be reviewed.',
 'whetstone_strap':'Stone/block visibly; strap hard to distinguish at small size; known dedicated atlas cell.',
 'wolf_sinew':'Coiled cord silhouette rather than obvious sinew; dedicated atlas cell, semantic check.',
 'ridge_bell_bronze':'Whole decorated bronze bell silhouette; exact authored material image; review if intended material fragment.',
 'marsh_slime':'Simple standalone SVG, specific identity but illustrative placeholder relative to accepted raster standard.',
 'marsh_crusher':'Simple standalone SVG hammer silhouette, specific identity but not comparable to detailed 160 variant.',
 'riddle_night_ward':'Specific standalone SVG parchment, not general category; lower fidelity.',
}
FILES=sorted(x for x in PUB.rglob('*') if x.is_file() and x.suffix.lower() in ['.webp','.png','.svg','.jpg','.jpeg'])
def norm(stem):return re.sub(r'[-_]icon$','',stem.lower())
index={}
for x in FILES:
    index.setdefault(norm(x.stem),[]).append(x)
def source_path(src):
    if src.startswith('data:'):return None
    p=urlparse(src).path
    m=re.match(r'/assets/by-content/[^/]+/assets/(.*)',p)
    if m:return 'frontend/public/assets/'+m.group(1)
    if 'gatekeeper-trophy-' in p:return 'frontend/src/mire063/art/gatekeeper-trophy.webp'
    if 'ridge_trophy_clapper-' in p:return 'frontend/src/ridge067/art/ridge_trophy_clapper.webp'
    if 'marsh_crusher-' in p:return 'frontend/src/combat061/art/gear062/marsh_crusher.webp'
    return 'frontend/public'+p
def fileinfo(f):
    try:
        with Image.open(f) as im: dims=list(im.size);mode=im.mode
    except Exception:dims=None;mode='SVG' if f.suffix=='.svg' else '?'
    return {'path':str(f.relative_to(ROOT)), 'dimensions':dims,'mode':mode,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
def known_candidates(r,selected):
    ids={r['id']}
    if r['id']=='riddle_cudgel':ids.add('riddle_knotted_cudgel')
    if r['id']=='knotted_cudgel':ids.add('base')
    files=[]
    for k in ids:
        for f in index.get(norm(k),[]):
            rel=str(f.relative_to(ROOT))
            if rel==selected:continue
            if 'hero' in rel and not any(z in rel for z in ['items','resources']):continue
            if k=='base' and 'cudgel267-private' not in rel:continue
            files.append(fileinfo(f))
    return files
rows=[]; secondary=[]
for o in obs['rows']:
    key=o['key'].split(':')[0];r=identity[key];path=source_path(o['source']);cell=o['cell']
    if o['context']!='owner':
        secondary.append({'id':key,'context':o['context'],'path':path,'cell':cell,'source':o['source'] if path else 'embedded_svg','dimensions':[o['width'],o['height']],'matchesOwner':False})
        continue
    stem=pathlib.Path(path).stem if path else ''
    if key=='ember_brand' and path and '/hero183/' in path:status,note='WRONG_ASSET_KIND','Rig layer displayed as an inventory item; not a complete illustration.'
    elif key in {"284_bell","284_blade"} and path and path.endswith("/art703-approved/"+key+".webp"):
        status,note="EXACT_RASTER","Explicit owner variant disclosure, exact restored 286 art; public base-only context remains unchanged."
    elif key=="wire" and path and path.endswith("/art707-approved/wire.webp"):
        status,note="EXACT_RASTER","Actual wire coil from reviewed ART707, no iron-strip proxy."
    elif key in EXPLICIT:status,note=EXPLICIT[key]
    elif not path:
        status,note=('SPECIFIC_VECTOR_CONTOUR','Individual temporary embedded vector, not raster art') if key in PREP else ('CATEGORY_PLACEHOLDER','Generic category silhouette, no depiction of actual item')
    elif cell is not None:
        if ATLAS.get(cell)==key:status,note='EXACT_ATLAS_CELL','Dedicated item cell; actual .atlas-cell clips correctly in standard socket'
        else:status,note='PROXY_MISMATCH',f'Cell {cell} belongs to {ATLAS.get(cell)}'
    elif pathlib.Path(path).suffix=='.svg':status,note='SPECIFIC_VECTOR_CONTOUR','Dedicated SVG, not final illustrative raster'
    elif (norm(stem)==norm(key) or key=='riddle_cudgel' and stem=='riddle_knotted_cudgel' or key=='knotted_cudgel' and stem=='base' or key=='209_last_bank_oar' and path.endswith('relic209/icon.webp') or key=='mire_gatekeeper_sign' and stem=='gatekeeper-trophy' or key=='ridge_cracked_clapper' and stem=='ridge_trophy_clapper' or key.startswith('story_dv315_') and stem==key[12:]):
        status,note='EXACT_RASTER','Dedicated item raster; visually inspected contact sheet for silhouette, not canonical historical detail'
    else:
        status,note='SEMANTIC_HOLD','Filename differs from authored identity; review exact mapping before publication'
    note=note+(' '+SEMANTIC[key] if key in SEMANTIC and not (path and ('/art041-approved/' in path or key=='marsh_crusher' and '/gear062/' in path)) else '')
    candidates=known_candidates(r,path)
    if key=='ember_brand':candidates=[c for c in candidates if c['path'].endswith('.svg')]
    if status in {'CATEGORY_PLACEHOLDER','SPECIFIC_VECTOR_CONTOUR','PROXY_MISMATCH','WRONG_ASSET_KIND','SEMANTIC_HOLD'}:
        missing='TRACKED_ALTERNATIVE_TO_REVIEW' if candidates else 'NO_OTHER_VERIFIED_TRACKED_ASSET; PRIVATE_RESERVE_UNRESOLVED'
    else:missing='NOT_MISSING'
    rows.append({**r,'renderStatus':status,'semanticNote':note,'resolutionStatus':missing,'selectedPath':path,'resolvedUrl':o['source'] if path else 'embedded_svg','atlasCell':cell,'naturalDimensions':[o['width'],o['height']],'atlasClip':o['clip'],'selectedSha256':hashlib.sha256((ROOT/path).read_bytes()).hexdigest() if path else hashlib.sha256(o['source'].encode()).hexdigest(),'attempted':o['attempted'],'unusedSameIdCandidates':candidates})
owner={r['id']:r for r in rows}
for s in secondary:
    r=owner[s['id']]
    s['matchesOwner']=s['path']==r['selectedPath'] and s['cell']==r['atlasCell'] and bool(s['path'])
    if s['path'] is None:
        s['matchesOwner']=r['selectedPath'] is None
    s['classification']='SAME_ART' if s['matchesOwner'] else 'EXPECTED_BASE_ONLY' if s['context']=='public_base_only' else 'STATE_VARIANT' if s['context'].startswith('cudgel_') else 'CONTEXT_DIFFERENCE'
summary={'base':inp['base'],'trackedPublicImageFiles':len(FILES),'primaryCount':len(rows),'sourceDefinedCount':sum(r['scope']=='server_definition' for r in rows),'renderStatus':dict(Counter(r['renderStatus'] for r in rows)),'sourceDefinedStatus':dict(Counter(r['renderStatus'] for r in rows if r['scope']=='server_definition')),'contextCount':dict(Counter(s['context'] for s in secondary)),'secondaryDifferences':dict(Counter(s['context'] for s in secondary if not s['matchesOwner'])),'httpErrors':obs['http_errors'],'browserErrors':obs['browser_errors'],'flags':json.loads((proof/'flags.json').read_text())}
assert len(rows)==len(identity)
assert all(r['naturalDimensions'][0]>0 and r['naturalDimensions'][1]>0 for r in rows)
assert owner['rags']['selectedPath'].endswith('art041-approved/rags.webp')
assert owner['marsh_crusher']['selectedPath'].endswith('/gear062/marsh_crusher.webp')
assert owner['ember_brand']['selectedPath'].endswith('/0519/ember_brand.svg') and owner['ember_brand']['renderStatus']=='SPECIFIC_VECTOR_CONTOUR'
assert all(owner[row['code']]['selectedPath'].endswith('/art041-approved/'+row['code']+'.webp') for row in json.loads((ROOT/'qa/art041/runtime-assets.json').read_text())['cells'] if row['code']==row['canonical_id'])
assert not obs['http_errors'] and not obs['browser_errors']
(QA/'catalogue.json').write_text(json.dumps({'summary':summary,'rows':rows,'secondary':secondary},indent=2,ensure_ascii=False))
fields='id code variant name category scope sources recipeIds trophy renderStatus semanticNote resolutionStatus selectedPath atlasCell resolvedUrl naturalDimensions selectedSha256 unusedSameIdCandidates'.split()
with (QA/'catalogue.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader()
    for r in rows:
        w.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for k,v in r.items()})
print(json.dumps(summary,ensure_ascii=False,indent=2))
print('Debt IDs',[(r['id'],r['renderStatus'],r['resolutionStatus'],[x['path'] for x in r['unusedSameIdCandidates']]) for r in rows if r['renderStatus'] not in {'EXACT_RASTER','EXACT_ATLAS_CELL'}])
