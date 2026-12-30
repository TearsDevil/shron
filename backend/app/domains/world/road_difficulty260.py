"""Opt-in pilot for author-reviewed ordinary 045 trip hazards.

Only ordinary two-outcome obstacles below are covered. Never changes a saga,
mandatory trace, tutorial, unprepared recovery outing or other authored choice.
The existing resolver spends its own kit, applies the selected authored outcome,
and records its actual receipt; this module selects that outcome only.
"""
from app.core.config import settings
from app.domains.world import balance275
from app.models.game import ItemCategory
from app.domains.crafting import mastery
from app.domains.world import attributes203, curse202, fate199, fate201, first_evening224, weather130

MARK = 'roadDifficulty260'
# Existing authored outcomes already describe these exact physical tools. A
# crafted article replaces the improvised raw-material kit, not an extra fee.
# Only an explicitly selected alternative spends a true consumable.
PREP261 = {
    ('EVT_045_BW_03','c1'): ('rope261','Закрепить походную верёвку (1) за ствол и спуститься в овраг'),
    ('EVT_045_R1A_BW_05','c1'): ('rope261','Подрезать сучья и перетянуть бревно походной верёвкой (1)'),
    ('EVT_045_R1A_RM_06','c1'): ('rope261','Обвязать ось походной верёвкой (1) и вытянуть суму с берега'),
    ('EVT_045_R1A_RM_08','c1'): ('antivenom','Выпить противоядие (1) и собрать руду с края'),
    ('EVT_268_TIKH_01','c1'): ('rope261','Закрепить решётку походной верёвкой (1) и снять свободную скобу'),
    ('EVT_268_TIKH_09','c1'): ('rope261','Обвязать держатель походной верёвкой (1) и вытянуть на берег'),
}
PREP_SUFFIX261 = ':supply261'


def applies(edge,event):
    if MARK not in edge or len(settings.fate201_secret.encode())<32:return False
    from app.domains.world import tikhovodie268_region
    if event.get('region_id')==tikhovodie268_region.REGION:
        return edge[MARK].get('tikh268') is True
    return settings.enable_difficulty260 and (not edge[MARK].get('tikh268') or edge[MARK].get('legacy260') is True)

def prepared_option(edge,event,choice):
    if not applies(edge,event):return None
    entry=PREP261.get((event['id'],choice['id']))
    if not entry or (edge.get('stock261') or {}).get(entry[0],0)<1:return None
    return {**choice,'id':choice['id']+PREP_SUFFIX261,'text':entry[1],
            'required_items':[],'_prepared261':entry[0]}


def supply_prose(code,outcome):
    if code=='antivenom':
        return outcome['narrative'].replace('Зольный настой','Противоядие').replace('Настой удержал','Противоядие удержало')
    return outcome['narrative']

# Same physical obstacle and same attribute for its alternative routes. Values
# are kept server-side. The first outcome of every listed two-way choice has
# been checked against the actual prose and outcome fields, not text heuristics.
HAZARDS = {
    'EVT_045_R1A_BW_01': {'c1': ('intellect','carpenter','BELT'), 'c2': ('dexterity','hunter','BOOTS')},
    'EVT_045_R1A_BW_02': {'c1': ('intellect','hunter',''), 'c2': ('will','hunter','OFF_HAND'), 'c3': ('dexterity','hunter','BODY')},
    'EVT_045_BW_03': {'c1': ('strength','carpenter','BOOTS'), 'c2': ('dexterity','carpenter','BOOTS')},
    'EVT_045_R1A_BW_04': {'c1': ('intellect','seer',''), 'c2': ('will','seer','')},
    'EVT_045_R1A_BW_05': {'c1': ('strength','carpenter','BELT'), 'c2': ('endurance','carpenter','BODY')},
    'EVT_045_R1A_RM_06': {'c1': ('strength','carpenter','BELT'), 'c2': ('dexterity','carpenter','BOOTS')},
    'EVT_045_R1A_RM_08': {'c1': ('endurance','herbalist',''), 'c2': ('endurance','herbalist','')},
    'EVT_045_R1A_RM_09': {'c1': ('intellect','herbalist',''), 'c2': ('strength','carpenter','BODY')},
    'EVT_045_R1A_RM_10': {'c1': ('dexterity','hunter','BOOTS'), 'c2': ('dexterity','hunter','BOOTS')},
    'EVT_268_TIKH_01': {'c1': ('strength','smith','BELT')},
    'EVT_268_TIKH_02': {'c1': ('dexterity','carpenter','BODY')},
    'EVT_268_TIKH_03': {'c1': ('endurance','carpenter','BOOTS')},
    'EVT_268_TIKH_04': {'c1': ('will','seer','')},
    'EVT_268_TIKH_05': {'c1': ('strength','carpenter','BELT')},
    'EVT_268_TIKH_06': {'c1': ('dexterity','smith','BOOTS')},
    'EVT_268_TIKH_07': {'c1': ('dexterity','tanner','BOOTS')},
    'EVT_268_TIKH_08': {'c1': ('intellect','seer','')},
    'EVT_268_TIKH_09': {'c1': ('strength','smith','BELT')},
    'EVT_268_TIKH_10': {'c1': ('intellect','tanner','BOOTS')},
}


def pin(char, raw, edge):
    from app.domains.world import tikhovodie268_region
    local = tikhovodie268_region.admitted(raw,edge)
    if ((not settings.enable_difficulty260 and not local) or len(settings.fate201_secret.encode())<32 or char is None or
            first_evening224.active_tutorial(char) or (int(raw.get('road_count', 0)) < 2 and not local)):
        return
    # Snapshot historical route identity and weather, not live clock on re-entry.
    edge[MARK] = {'turn': int(raw.get('road_turn', 0)), 'journey': int(raw.get('journeys', 0)),
                  'weather': weather130.conditions().weather, 'phase': edge.get('phase')}
    if local:edge[MARK].update(tikh268=True,legacy260=bool(settings.enable_difficulty260))


def threshold(event_id, choice_id, probability, *, paid_kit, stat_points=0,
              profession_rank=0, gear=False, luck=0, bad_weather=False, night=False, prepared_supply=False):
    """DC in D20 pips: native favorable chance baseline minus unprepared exposure.

    Existing paid kit is preparation, not another debit. Natural 1/20 always
    select authored adverse/favorable first or second outcome respectively.
    """
    if choice_id not in HAZARDS.get(event_id, balance275.EXTRA.get(event_id, {})):return None
    pips = round(float(probability)*20)
    exposure = 0 if paid_kit or prepared_supply else 4
    aid = min(3, max(0, stat_points)//3) + int(profession_rank>=3) + int(gear)
    aid += max(-1,min(1,int(luck))) - int(bad_weather) - int(night) + 2*int(prepared_supply)
    return max(2,min(19,21-(pips-exposure+aid)))


def select(char, raw, edge, items, event, choice, *, paid_kit, prepared_supply=False):
    if not applies(edge,event):return None
    meta = HAZARDS.get(event['id'], {}).get(choice['id'])
    if meta is None and balance275.MARK in edge and paid_kit:
        meta=balance275.EXTRA.get(event['id'], {}).get(choice['id'])
    outcomes=choice.get('outcomes', ())
    if meta is None or len(outcomes)!=2 or not all(o.get('probability',0)>0 for o in outcomes):return None
    stat, job, slot=meta
    usable=curse202.suppress_weapon(char,items)
    gear=bool(slot and any(i.equipped_slot==slot and i.quantity>0 and i.durability>0
                          and ((slot in {"BODY","BOOTS"} and i.category==ItemCategory.ARMOR)
                               or (slot=="BELT" and i.category==ItemCategory.TOOL)
                               or (slot=="OFF_HAND" and i.template_code=="hearth_torch"))
                          for i in usable))
    mark=edge[MARK]; secret=fate201.secret()
    from app.domains.world.difficulty260 import stable_d20
    rank=mastery.level(mastery.experience(char,job)) if job in mastery.rules['names'] else 0
    dc=threshold(event['id'],choice['id'],outcomes[0]['probability'],paid_kit=paid_kit,
                 stat_points=attributes203.excess(char,stat),profession_rank=rank,gear=gear,
                 luck=fate199.sealed_luck(secret,char.id),
                 bad_weather=mark['weather'] in {'rain','fog','storm'},night=mark['phase']=='night',prepared_supply=prepared_supply)
    # Same sealed die for alternatives of one witnessed obstacle, not per
    # button click. Authoritative accepted commands already remove encounter.
    die=stable_d20(secret,'ordinary045',char.id,mark['turn'],mark['journey'],event['id'])
    return outcomes[0] if die==20 or (die!=1 and die>=dc) else outcomes[1]
