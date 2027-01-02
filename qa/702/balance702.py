"""Deterministic paired diagnostic: actual 483 reduction, synthetic equipment
pools (454), exact 560 ambient foe specs, finite external stamina. Does not
claim native expedition survival or native UUID/economic/five-spark statistics.
"""
import argparse,json,collections
from app.domains.combat import cards389 as e,cards439 as h,cards454_rules as r,cards483 as c,release560
from app.domains.combat.cards389 import BLOCK
def run(build,region,policy,seed,retained,*,hero_hp=72,stamina=35,power=4,supplies=True,family=None,strong=False):
    kind,hp=release560.REGIONS[region];rules=release560.SPECS[region][4]
    t=c.start_fixture(build=build,seed=seed,enemy=kind,supplies=supplies,_family=family)
    if strong:
        from app.domains.combat.cards392_enemies import args
        foe=args(kind);hp=foe['enemy_hp'];rules=foe['enemy_rules']
    a=t['six439'];s=e.start((1,0,0),seed,card_codes=t['cards'],max_hp=72,power=power,enemy_kind=kind,enemy_hp=hp,enemy_rules=rules,
      six={'rule':c.VERSION,'retain':False,'roles':a['roles'],'refs':a['refs'],'build':build,'family454':a['family454'],**({h.HAND_KEY:h.HAND702} if retained else {})})
    s['hp']=hero_hp
    st=stamina; hand_turns=no_atk=no_def=no_heal=none=uses=0
    while not s['result']:
        hand_turns+=1
        legal=[k for k in s['hand'] if e.legal(s,k) and e.C[e.code(s,k)][1]<=st]
        dmg=lambda k:r.DAMAGE.get(e.code(s,k),{'stab':6,'oak':10,'jab':3}.get(e.code(s,k),0))
        guard=lambda k:BLOCK.get(e.code(s,k),0)
        heal=lambda k:e.code(s,k)=='band'
        no_atk+=not any(dmg(k)>0 for k in legal);no_def+=not any(guard(k)>0 for k in legal);no_heal+=not any(heal(k) for k in legal);none+=not legal
        for _ in range(3):
            if s['result']:break
            legal=[k for k in s['hand'] if e.legal(s,k) and e.C[e.code(s,k)][1]<=st]
            if not legal:break
            def score(k):
                code=e.code(s,k);cost=e.C[code][1];d=dmg(k);b=guard(k)
                missing=s['maxHp']-s['hp'];gap=max(0,e.incoming(s)-s['block'])
                v=(d*(2 if policy=='aggressive' else 1)+min(gap,b)*(2 if policy=='guard' else 1)+min(missing,9)*int(heal(k))*(2 if policy=='survival' else 1))
                if code=='c454_103' and any(e.code(s,j)=='c454_038' for j in s['hand']):v+=4
                if code=='c454_101' and s['power']<3:v+=4
                return v/(cost+1),-k
            k=max(legal,key=score)
            if score(k)[0]<=0:break
            st-=e.C[e.code(s,k)][1];h.play(s,k);e.validate(s)
        if s['result']:break
        if policy=='survival' and (s['hp']<12 or (st<=0 and not any(e.legal(s,k) and e.C[e.code(s,k)][1]==0 for k in s['hand']))):h.retreat(s);break
        h.end(s);e.validate(s)
    return {'fights':1,s['result']:1,'hp_left':s['hp'],'received':s['received'],'healed':s['healed'],'spent_stamina':stamina-st,
        'turns':hand_turns,'no_attack':no_atk,'no_defense':no_def,'no_heal':no_heal,'no_action':none,'supplies':len(s['used'])}

def main():
    p=argparse.ArgumentParser();p.add_argument('--seeds',type=int,default=128);p.add_argument('--single',action='store_true');p.add_argument('--stress',action='store_true');a=p.parse_args()
    out={}
    if a.stress:
        cases={'zero_bare':dict(hero_hp=35,stamina=0,power=1,supplies=False,family='none'),
               'injured_bare':dict(hero_hp=35,stamina=6,power=2,supplies=False,family='none'),
               'broken_bare':dict(hero_hp=35,stamina=15,power=2,supplies=False,family='none'),
               'injured_armed':dict(hero_hp=35,stamina=15,power=2,supplies=False),
               'strong_armed':dict(hero_hp=72,stamina=35,power=4,supplies=True,strong=True)}
        for label,options in cases.items():
            for region in release560.REGIONS:
                for policy in ('aggressive','survival'):
                    for retained in (False,True):
                        totals=collections.Counter()
                        for seed in range(1,a.seeds+1):totals.update(run('balanced',region,policy,seed,retained,**options))
                        out[f'{label}/{region}/{policy}/{"5x3" if retained else "6x3"}']=dict(totals)
        print(json.dumps({'seedFirst':1,'seedLast':a.seeds,'mode':'synthetic stressed no-weapon/no-supply vs exact ambient and stronger training foes; not native gear wear simulation','cases':cases,'cells':out},indent=2));return
    for build in ('balanced' ,'attack','guard','survival') if not a.single else ('balanced',):
      for region in release560.REGIONS if not a.single else ('REG_045_ROTTEN_MIRE',):
       for policy in ('aggressive','guard','survival') if not a.single else ('survival',):
        for retained in (False,True):
         totals=collections.Counter()
         for seed in range(1,a.seeds+1):totals.update(run(build,region,policy,seed,retained))
         out[f'{build}/{region}/{policy}/{"5x3" if retained else "6x3"}']=dict(totals)
    print(json.dumps({'seedFirst':1,'seedLast':a.seeds,'mode':'synthetic deck pools, exact ambient enemy specification, finite 35 travel stamina','cells':out},indent=2))
if __name__=='__main__':main()
