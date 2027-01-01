"""Independent release-C admission. No global legacy author flags or new gameplay.
The canonical graph is exclusively server data and stays readable for accepted
owners after closing new admissions. Scope relies on the existing verified
campaign228 transaction fence and signed auth, not an APP_ENV bypass.
"""
import hashlib,json
from functools import lru_cache
from app.core.config import settings
from app.core import campaign228

KEY='village588'
HASHES={'village299_v1.json':'04dfc06bc7cebf5646e1dbbbc50a6e93b849230fc736bddc5c20f2b6d7069f54',
        'village309_late.json':'0e0c07c3fe9ba1acca4921d18a4117fe9ded78767fa010ceba139750e095a92e'}
VERSION='588-village-v2:'+hashlib.sha256(json.dumps(HASHES,sort_keys=True).encode()).hexdigest()[:16]
CLUES={'village316:tracks','village316:rumour','village316:reed'}

@lru_cache(maxsize=2)
def _data(root):
    try:
        return (root/'release096_profile.json').is_file() and all(hashlib.sha256((root/name).read_bytes()).hexdigest()==sha for name,sha in HASHES.items())
    except OSError:return False

def data_ready():return _data(settings.game_data_dir)

@lru_cache(maxsize=2)
def _deferred(root):return tuple(json.loads((root/'release096_profile.json').read_text(encoding='utf-8'))['deferred_flags'])

def scope():
    if settings.app_env.strip().lower()!='production' or not data_ready():return False
    try:
        # The existing campaign228 engine begin_fence is mandatory on every
        # runtime transaction. Production readiness also verifies writer role,
        # RLS, triggers and campaign marker, with no reset/privileged writer.
        campaign228.release_requirements(require_bound=True)
        # Do not let a valid C marker become a bypass for unrelated deferred
        # experiments. Only the original released flag profile is accepted.
        blocked=_deferred(settings.game_data_dir)
        return campaign228.configured() is not None and not any(getattr(settings,k,False) for k in blocked)
    except Exception:return False

def admitting():return settings.enable_village588 and scope()

def _mark(clue):return {'version':VERSION,'campaign':campaign228.configured().binding,'clue':clue}

def valid(marker,clue=None):
    return bool(scope() and isinstance(marker,dict) and marker.get('version')==VERSION and
                marker.get('campaign')==campaign228.configured().binding and marker.get('clue') in CLUES and
                (clue is None or marker['clue']==clue))

def pinned(raw):
    return bool(raw and valid(raw.get(KEY)) and (raw.get('village316') or {}).get('heard')==raw[KEY]['clue'])

def pin_scene(edge,clue):
    if admitting() and clue in CLUES:edge[KEY]=_mark(clue)

def scene_pinned(edge):
    clue=(edge or {}).get('roadAsideScene129')
    return clue in CLUES and valid(edge.get(KEY),clue)

def heard(raw,edge,clue):
    if scene_pinned(edge) and clue==edge[KEY]['clue']:
        raw[KEY]=dict(edge[KEY])
    edge.pop(KEY,None)

def readable(raw):return pinned(raw)
