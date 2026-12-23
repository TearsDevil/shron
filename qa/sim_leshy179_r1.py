"""Paired native model of fallible decisions; no probabilistic battle outcome.
Run from repo: APP_ENV=development GAME_DATA_DIR=$PWD/game_data PYTHONPATH=backend:qa python qa/sim_leshy179_r1.py --out docs/SHRON_179_BALANCE_R1.md
"""
from __future__ import annotations

import argparse
import asyncio
from collections import Counter
from copy import copy
from pathlib import Path
import json
import random
from statistics import mean

import sim_leshy179 as m
from app.domains.crafting.economy167 import repair_quote
from app.domains.combat import gear_062 as gear, ridge_067 as ridge, duo157 as duo, leshy179 as rules
from app.core.config import settings
from app.core.game_data import game_data_manager

POLICIES={'expert':0, 'occasional':10, 'fallible':25, 'reckless':40, 'blind':100}
CLUES={'none':(), 'support':('tactic_trees',), 'tell':('tactic_foot',), 'pause':('tactic_pause',), 'all':m.CLUES}
MISTAKES=('miss_guard','misread','early_counter','mistimed_heal','bad_root','continue_wounded')

def altered_solo(s,b,desired,rng,policy):
    legal={a['id'] for a in b['actions'] if a['enabled']}
    tell=b['enemy']['intent']['id']; root=s.get('rooted')
    heal=next((x for x in ('tonic','field_wrap') if x in legal),None)
    candidates=[]
    if root: candidates.append(('bad_root','guard'))
    elif tell!='rest':
        if desired in {'guard','cover','flank','dodge','lure'}:
            candidates.extend((('miss_guard','attack'),('misread','lure' if desired!='lure' else 'cover')))
        if tell in rules.HEAVY_TELLS or not s['opening']:
            candidates.append(('early_counter','heavy'))
        if heal and s['hp']>18: candidates.append(('mistimed_heal',heal))
    if s['hp']<=22 and desired in {'retreat','guard','cover','field_wrap','tonic'}:
        candidates.append(('continue_wounded','attack'))
    candidates=[(kind,a) for kind,a in candidates if a in legal and a!=desired]
    draw,selector=rng.randrange(100),rng.randrange(2**32)
    if candidates and draw<POLICIES[policy]: return candidates[selector % len(candidates)]
    return None,desired

def altered_duo(s,actions,i,rng,policy):
    legal=set(duo.available(s,i)); h,o=s['heroes'][i],s['heroes'][1-i]; tell=s['intent']; desired=actions[i]
    candidates=[]
    if h.get('rooted') or o.get('rooted'): candidates.append(('bad_root','attack'))
    elif tell!='rest':
        if desired in {'defend','cover','distract','free'}:
            candidates.extend((('miss_guard','attack'),('misread','cover' if desired=='distract' else 'defend')))
        if tell in rules.HEAVY_TELLS or not h.get('opening'):
            candidates.append(('early_counter','attack'))
        if o['hp']>18 and not o['down']: candidates.append(('mistimed_heal','aid'))
    if h['hp']<=22 and desired in {'retreat','defend','cover','aid'}:
        candidates.append(('continue_wounded','attack'))
    candidates=[(kind,a) for kind,a in candidates if a in legal and a!=desired]
    draw,selector=rng.randrange(100),rng.randrange(2**32)
    if candidates and draw<POLICIES[policy]: return candidates[selector % len(candidates)]
    return None,desired

def repairs(rows,kit,snap,raw_weapon=None):
    """Native repair_quote, projecting engine condition onto per-item durability.
    This is cost to restore from final conditions to full (not a DB repair)."""
    armor={a['slot']:a['condition'] for a in gear.armor_pieces(kit,snap)}
    total=Counter()
    for item in rows:
        new=copy(item)
        pct=snap.get('weapon') if item.category=='WEAPON' else armor.get(item.equipped_slot)
        if item.category=='WEAPON' and raw_weapon is not None:
            new.durability=min(new.durability,raw_weapon)
        elif pct is not None:
            new.durability=min(new.durability,(new.max_durability*pct+99)//100)
        total.update(repair_quote(new,game_data_manager.current))
    return total

def healing_materials(code,used):
    if not used:return Counter()
    r=game_data_manager.current.recipes_riddles.recipes[code]
    return Counter(code for code in (r.slots.base,r.slots.binding,r.slots.working_part) if code for _ in range(used))

def trial(kit_name,mode,clue,condition,hp,stamina,stock,policy,seed):
    case=m.Case(kit_name,mode,'все',hp,stamina,stock,condition)
    rows,kit=m.loadout(case); c=CLUES[clue]
    code='tonic' if kit_name=='prepared' else 'field_wrap'
    rng=[random.Random(seed*9871+2311*i+18) for i in range(2)]
    errors=Counter(); timing=Counter(); counts=Counter()
    if mode=='solo':
        style={'pierce':'quick','slash':'heavy'}.get(kit['damageType'],'balanced')
        weapon=next((i.durability for i in rows if i.category=='WEAPON'),None)
        s=ridge.start(m.FOE,hp=hp,stamina=stamina,route='main',seed=seed,style=style,
            supplies={code:stock},weapon_condition=weapon,combat_balance=153,gear_loadout=kit,leshy_clues=c)
        s['maxHp']=100
        before=gear.initial_condition(kit)
        while s['status']=='active':
            b=ridge.view(s)
            desired=m.solo_policy(s,b,'blind' if policy=='blind' else 'careful')
            kind,a=altered_solo(s,b,desired,rng[0],policy) if policy not in {'blind','expert'} else (None,desired)
            if kind:
                errors[kind]+=1
                timing[f'phase{s["phase"]}']+=1
            counts[b['enemy']['intent']['id']]+=1
            s=ridge.advance(s,a)
        after=s['gearCondition']; wear=m.summarize_condition(kit,before); end=m.summarize_condition(kit,after)
        repair=repairs(rows,kit,after,s['weaponCondition']); uses=stock-s['supplies'][code]
        restoration=healing_materials(code,uses); restoration.update(repair)
        return dict(status=s['status'],hp=s['hp'],turns=s['revision'],heals=uses,wear=wear[0]-end[0],armor=wear[1]-end[1],
                    repair=repair,restore=restoration,errors=errors,timing=timing,intents=counts,defeated=int(s['status']=='defeat'))
    shown=gear.show(kit,gear.initial_condition(kit),boss166=True)
    heroes=[dict(id=str(i),name=str(i),hp=hp,maxHp=100,stamina=min(stamina,kit['stamina']),maxStamina=kit['stamina'],
             attack=shown['attack'],armor=shown['defense'],damageType=shown['damageType'],attackCost=kit['costs']['attack'],
             aidCharges=int(bool(stock)),aidPower=m.supplies_062.CATALOG[code][2] if stock else 0,
             gearKit=kit,leshyClues=list(c)) for i in range(2)]
    s=duo.initial(m.FOE,heroes,seed=seed,balance159=True)
    start=[m.summarize_condition(kit,duo.equipment_condition(h)) for h in s['heroes']]
    while s['status']=='active':
        desired=m.duo_policy(s,'blind' if policy=='blind' else 'careful')
        actions=list(desired)
        if policy not in {'blind','expert'}:
            for i in range(2):
                kind,a=altered_duo(s,desired,i,rng[i],policy)
                if kind:errors[kind]+=1;timing[f'phase{s["phase"]}']+=1
                actions[i]=a
        counts[s['intent']]+=1
        s=duo.turn(s,actions)
    end=[m.summarize_condition(kit,duo.equipment_condition(h)) for h in s['heroes']]
    repair=Counter()
    for h in s['heroes']: repair.update(repairs(rows,kit,duo.equipment_condition(h)))
    uses=sum(h['aidUsed'] for h in s['heroes'])
    restoration=healing_materials(code,uses); restoration.update(repair)
    return dict(status=s['status'],hp=sum(h['hp'] for h in s['heroes']),turns=s['round']-1,heals=uses,
        wear=sum(a[0]-b[0] for a,b in zip(start,end)),armor=sum(a[1]-b[1] for a,b in zip(start,end)),
        repair=repair,restore=restoration,errors=errors,timing=timing,intents=counts,
        defeated=sum(h['defeated'] or h['down'] for h in s['heroes']))

def cases():
    for mode in ('solo','duo'):
        for kit in m.KITS:
            stock=0 if kit in {'naked','starter'} else 3 if mode=='solo' else 1
            for policy in POLICIES:
                yield (kit,mode,'all','intact',100,100,stock,policy)
        for kit in ('ordinary','prepared'):
            stock=3 if mode=='solo' else 1
            for clue in ('none','support','tell','pause'):
                for policy in ('expert','fallible'):
                    yield (kit,mode,clue,'intact',100,100,stock,policy)
            for cond,hp,stamina,stock in [('intact',60,50,stock),('worn',75,50,0),('intact',100,100,0)]:
                for policy in ('expert','fallible','reckless'):
                    yield (kit,mode,'all',cond,hp,stamina,stock,policy)

def aggregate(runs):
    status=Counter(x['status'] for x in runs)
    totals={key:Counter() for key in ('repair','restore','errors','timing','intents')}
    for run in runs:
        for key in totals:totals[key].update(run[key])
    return dict(**{x:status[x] for x in ('victory','defeat','retreated')},
        **{x:round(mean(r[x] for r in runs),2) for x in ('hp','turns','heals','wear','armor','defeated')},
        **{k:dict(sorted(v.items())) for k,v in totals.items()},
        **{'repair_units':round(sum(totals['repair'].values())/len(runs),2),
           'restore_units':round(sum(totals['restore'].values())/len(runs),2),
           'victory_err_max':max((sum(r['errors'].values()) for r in runs if r['status']=='victory'),default=0)})

def report(out,raw,baseline,n):
    lines=['# SHR-DEV-179A-R1 · Человеческие ошибки и стоимость подготовки','',
       f'{n} парных семян на каждую строку; {n*len(raw)} нативных боёв. Те же исходные состояния и seed для всех сравниваемых политик, снабжения и улик. Ошибки выбираются воспроизводимой независимой последовательностью random.Random на игрока: вероятность попытки ошибки 10/25/40% лишь на ходах, где есть легальное неверное действие. Список ошибок зависит от намерения/состояния, а два значения RNG расходуются на каждый ход независимо от наличия ошибки, чтобы парные последовательности не расходились на условном выборе. Некоторые намеренные ошибки могут оказаться безопасны в данной ситуации. Не случайные броски результата боя. Безошибочная осторожная политика сохраняет жизни, а не гарантирует победу; бездумная атакует и не лечится. На трёх фазах по три полных блока в основном маршруте 4 уникальных сигнатуры ДО и 12 ПОСЛЕ среди seed=0…11. Каждый блок по-прежнему содержит три предупреждения и передышку. Движок использует seed % 12 (как Production); при 24 семенах это 12 боевых последовательностей и две отдельные последовательности ошибок на каждую. Разные политики меняют число ходов и ветки захвата/пауз; это модель, не статистика игроков.','',
       'Расчёт сервера: ridge_067/duo157 + gear_062, реальные предметы и запасы. Обычный, улучшенный и редкий комплекты имеют одинаковые повязки; только отдельно выделенный подготовленный комплект имеет настой. Максимум HP=100, начальные HP/силы заданы явно. В дуэтах HP/износ/расход суммированы. Число ошибок в победах — максимум наблюдаемых, не безопасный предел. Стоимость ремонта — economy167.repair_quote для индивидуальных фактических предметов с итоговой прочностью (округление % к единицам), восстановление — ремонт + базовые обязательные слоты рецепта фактически израсходованных лекарств (без необязательного катализатора); сложение единиц разных материалов не равняется цене валюты, а лишь показывает объём; лечение оставшихся ран и пассивное восстановление сил не оценены.','',
       '|Набор|Режим|Улики|Сост.|HP/силы|Запас|Политика|Поб/Пор/Отст|HP|Ходы|Лекарства|Износ оруж/броня|Ремонт, ед.|Ремонт+лек., ед.|Макс. ошибок в победе|Личных пораж./бой|Поб. ДО|','|---|---|---|---|---|---:|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|']
    totals={k:Counter() for k in ('errors','timing','intents')}
    for key,v in raw.items():
        kit,mode,clue,cond,hp,stam,stock,policy=key.split('|')
        for k in totals: totals[k].update(v[k])
        lines.append(f"|{kit}|{mode}|{clue}|{cond}|{hp}/{stam}|{stock}|{policy}|{v['victory']}/{v['defeat']}/{v['retreated']}|{v['hp']}|{v['turns']}|{v['heals']}|{v['wear']}/{v['armor']}|{v['repair_units']}|{v['restore_units']}|{v['victory_err_max']}|{v['defeated']}|{baseline.get(key,{}).get('victory','—')}|")
    if baseline:
        lines+=['','## Сравнение ключевых строк ДО → ПОСЛЕ','',
                'ДО: серверные файлы PR #139 SHA 7504a39f1ff6763d82c443c1fb017b035dda449d, тот же новый сценарий ошибок и тот же набор семян. Повторить расчёт ДО с PYTHONPATH=<baseline>/backend:qa GAME_DATA_DIR=<baseline>/game_data, --json /tmp/before.json; затем ПОСЛЕ с PYTHONPATH=backend:qa GAME_DATA_DIR=$PWD/game_data, --baseline /tmp/before.json. Оба независимых расчёта не изменяют БД.','',
                '|Набор / улики / политика|Победы|HP|Ходы|Лекарства|Износ оруж/броня|Ремонт, ед.|Ремонт+лек., ед.|',
                '|---|---:|---:|---:|---:|---|---:|---:|']
        for key,v in raw.items():
            kit,mode,clue,cond,hp,stam,stock,policy=key.split('|')
            if not (kit in ('ordinary','upgraded','rare','prepared') and cond=='intact' and hp=='100' and stock!='0' and policy in ('expert','fallible')):continue
            if clue!='all' and kit!='prepared':continue
            old=baseline[key]; delta=lambda k:f'{old[k]} → {v[k]}'
            lines.append(f"|{kit} {mode} / {clue} / {policy}|{delta('victory')}|{delta('hp')}|{delta('turns')}|{delta('heals')}|{old['wear']}/{old['armor']} → {v['wear']}/{v['armor']}|{delta('repair_units')}|{delta('restore_units')}|")
    lines+=['','Ошибки: '+str(dict(totals['errors'])), 'Моменты ошибок: '+str(dict(totals['timing'])), 'Намерения: '+str(dict(totals['intents'])), '',
       '## Сопоставление состава затрат',
       'Суммы материалов на все семена одной строки (без валюты):']
    for key,v in raw.items():
        if key.startswith(('ordinary|','upgraded|','rare|')) and '|all|intact|100|100|' in key and key.endswith(('|expert','|fallible')):
            lines.append(f'- {key}: ремонт {v["repair"]}; ремонт и лекарства {v["restore"]}.')
    out.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    assert set(MISTAKES)<=totals['errors'].keys(),totals
    assert len(totals['timing'])==3
    for mode in ('solo','duo'):
        assert raw[f'naked|{mode}|all|intact|100|100|0|blind']['victory']==0
        assert raw[f'starter|{mode}|all|intact|100|100|0|expert']['victory']>0
        stock=3 if mode=='solo' else 1
        assert raw[f'ordinary|{mode}|none|intact|100|100|{stock}|expert']['victory']>0
        assert raw[f'prepared|{mode}|all|intact|100|100|{stock}|blind']['victory']==0
        if hasattr(rules,'pattern_intent'):
            assert raw[f'prepared|{mode}|all|intact|100|100|{stock}|expert']['turns']<raw[f'prepared|{mode}|none|intact|100|100|{stock}|expert']['turns']

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True)
    p.add_argument('--json',type=Path);p.add_argument('--baseline',type=Path);p.add_argument('--seeds',type=int,default=24)
    a=p.parse_args()
    settings.enable_equipment160=True;settings.enable_gear160=True;settings.enable_traits169=True
    asyncio.run(game_data_manager.reload(trigger='leshy179-r1-model'))
    raw={}
    for case in cases():
        key='|'.join(map(str,case));raw[key]=aggregate([trial(*case,seed) for seed in range(a.seeds)])
    if a.json:a.json.write_text(json.dumps(raw,ensure_ascii=False,indent=2))
    report(a.out,raw,json.loads(a.baseline.read_text()) if a.baseline else {},a.seeds)
    print(f'{len(raw)*a.seeds} native trials, {len(raw)} rows')
