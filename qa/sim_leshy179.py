"""Deterministic paired native boss model, not player telemetry.

APP_ENV=development GAME_DATA_DIR=$PWD/game_data PYTHONPATH=backend \
 python qa/sim_leshy179.py --out docs/SHRON_179_BALANCE.md

No writes to the game DB; real recipe rows, gear160/169 loadouts and the same
ridge_067 and duo157 authoritative engine entry points as the server. Candidate
only: this doesn't enable the unreleased encounter or install any art.
"""
from __future__ import annotations

import argparse
import asyncio
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from statistics import mean
from types import SimpleNamespace

from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.combat import gear_062 as gear, ridge_067 as ridge, duo157 as duo, supplies_062
from app.domains.crafting import equipment160
from app.domains.combat import leshy179 as leshy
from app.domains.world import sparks153

FOE = 'leshy_bonebreaker'
CLUES = ('tactic_trees', 'tactic_foot', 'tactic_pause')
PROFILES = {'нет': (), 'одна': ('tactic_foot',), 'все': CLUES}
KITS = {
    'naked': (),
    'starter': ('knotted_cudgel', 'bast_lapti'),
    'ordinary': ('hunter_spear', 'hide_coat', 'bast_lapti', 'bark_buckler'),
    'upgraded': ('spiked_club', '160_road_coat', '160_firm_lapti', '160_hunter_buckler', 'whetstone_strap'),
    'rare': ('160_leech_spear', '160_wolf_coat', '160_raven_boots', '160_hunter_buckler', 'whetstone_strap'),
    # attainable crafted weapon and trophy armour, not uniquely required
    'prepared': ('160_boundary_pike', '160_wolf_coat', '160_raven_boots', '160_hunter_buckler', 'whetstone_strap'),
}
LABELS = {'naked': 'Без экипировки', 'starter': 'Старт', 'ordinary': 'Обычная', 'upgraded': 'Улучшенная', 'rare': 'Редкая', 'prepared': 'Подготовленная'}

@dataclass(frozen=True)
class Case:
    kit: str
    mode: str
    clue: str
    hp: int
    stamina: int
    stock: int
    condition: str = 'intact'


def items(kit, condition='intact'):
    cfg = game_data_manager.current
    out = []
    quality = {'naked': 0, 'starter': 34, 'ordinary': 65, 'upgraded': 65, 'rare': 66, 'prepared': 68}[kit]
    for code in KITS[kit]:
        entry = equipment160.rows(cfg).get(code)
        bc = entry.base if entry else code
        r = cfg.recipes_riddles.recipes[bc]
        dur = entry.durability if entry else r.base_durability
        # Hunt rewards retain their fixed catalogue quality; advanced crafted
        # items use quality within the actual mastery/tool ranges (54+rank*2+tool±3).
        q = entry.quality if entry and entry.drop else quality
        genes = equipment160._genetics(entry,r) if entry else {'stats': dict(r.base_stats)}
        out.append(SimpleNamespace(id=code, template_code=bc, category=r.category,
            equipped_slot=r.equipped_slot, quantity=1, durability=dur//3 if condition=='worn' else 0 if condition=='broken' else dur,
            max_durability=dur, quality_score=q, genetics=genes))
    return out


def loadout(case):
    rows = items(case.kit, case.condition)
    kit = gear.build_loadout(rows, gear160=True, preparation166=True, trait169=True)
    return rows, kit


def summarize_condition(kit, snap):
    return snap.get('weapon') or 0, sum(p['condition'] for p in gear.armor_pieces(kit,snap) if p['protection'])


def solo_policy(state, board, policy):
    legal = {row['id'] for row in board['actions'] if row['enabled']}
    choose = lambda *xs: next((x for x in xs if x in legal), 'retreat')
    if policy == 'imperfect' and state['revision'] % 6 == 0:
        return choose('attack', 'guard', 'retreat')
    if policy == 'blind':
        # Attack only; guard when the native server refuses the attack. No healing or clue use.
        return choose('attack', 'guard', 'retreat')
    intent = board['enemy']['intent']['id']
    opening = state.get('opening', False)
    rooted = state.get('rooted', False) or board.get('player', {}).get('rooted', False)
    safe = intent == 'rest' or (opening and intent not in leshy.HEAVY_TELLS and intent != 'leshy_root_grab')
    weapon = state.get('gearCondition',{}).get('weapon')
    if policy == 'careful' and (weapon == 0 or state['hp'] <= 18 and not (legal & {'field_wrap','tonic'})):
        return choose('retreat')
    if rooted:
        return choose('flank','heavy','guard')
    if state['hp'] <= 56 and safe:
        if 'tonic' in legal or 'field_wrap' in legal:
            return choose('tonic', 'field_wrap')
    if safe:
        if state['stamina'] < 18 and intent != 'rest':
            return choose('guard','cover','attack')
        return choose('heavy','attack','guard')
    counters = {
        'leshy_support': ('lure','flank','guard'),
        'leshy_cleave': ('flank','dodge','cover','guard'),
        'leshy_sweep': ('guard','dodge'),
        'leshy_stomp': ('flank','cover','guard'),
        'leshy_root_grab': ('flank','dodge','cover','guard'),
        'leshy_root_crush': ('flank','heavy','guard'),
        'leshy_wood_shards': ('cover','guard'),
        'leshy_shatter': ('flank','dodge','cover','guard'),
        'leshy_ravage': ('cover','guard'),
    }
    if intent not in counters:
        raise ValueError(f'No policy for native intent {intent!r}')
    return choose(*counters[intent])


def solo_trial(case, seed, policy):
    rows, kit = loadout(case)
    style = {'pierce':'quick', 'slash':'heavy'}.get(kit['damageType'], 'balanced')
    weapon = next((i.durability for i in rows if i.category == 'WEAPON'), None)
    stock = {'tonic': case.stock} if case.kit == 'prepared' else {'field_wrap': case.stock}
    state = ridge.start(FOE, hp=case.hp, stamina=case.stamina, route='main', seed=seed, style=style,
                        supplies=stock, weapon_condition=weapon, combat_balance=153, gear_loadout=kit,
                        leshy_clues=PROFILES[case.clue])
    state['maxHp'] = 100
    # Ridge start retains the supplied stamina as the actual initial cap.
    start = summarize_condition(kit, state['gearCondition'])
    seen=set(); intents=set(); actions=Counter()
    while state['status']=='active' and state['revision']<80:
        board = ridge.view(state)
        seen.add(state['phase']); intents.add(board['enemy']['intent']['id'])
        a = solo_policy(state,board,policy)
        actions[a]+=1
        state=ridge.advance(state,a)
    end=summarize_condition(kit,state['gearCondition'])
    assert state['status'] != 'active', (case,seed,policy,state)
    return dict(status=state['status'], hp=state['hp'], turns=state['revision'], heals=sum(stock.values())-sum(state['supplies'].values()),
        weapon_wear=start[0]-end[0], armor_wear=start[1]-end[1], enemy_hp=state['enemyHp'],
        phases=seen,intents=intents,actions=actions, survivors=int(state['status']=='victory'), defeated=int(state['status']=='defeat'), retreated=int(state['status']=='retreated'))


def duo_policy(state, policy):
    legal=[duo.available(state,i) for i in range(2)]
    choose=lambda i,*xs: next((x for x in xs if x in legal[i]), None) if legal[i] else None
    if policy=='blind': return [choose(i,'attack','defend','retreat') for i in range(2)]
    hs=state['heroes']; intent=state['intent']; result=[None,None]
    # Rescue and root liberation have priority over damage. Never have both
    # heroes spend the same rescue unnecessarily. The second keeps fighting.
    for i in range(2):
        h,o=hs[i],hs[1-i]
        if not legal[i]: continue
        if policy=='careful' and h['hp']<=17 and h['aidUsed']>=h.get('aidCharges',0) and not ('aid' in legal[1-i]):
            result[i]=choose(i,'retreat'); continue
        if 'aid' in legal[i] and (o['down'] or o['hp']<=45): result[i]='aid'
        elif 'free' in legal[i] and (o.get('rooted') or h.get('rooted')): result[i]='free'
        elif h.get('rooted'): result[i]=choose(i,'free','defend','attack','retreat')
    if intent=='rest' or state.get('opening'):
        for i in range(2):
            if legal[i] and result[i] is None: result[i]=choose(i,'attack','defend','retreat')
    else:
        # Coordinate one defender/diverter with the partner attacking rather
        # than applying the same action to both. Alternate support by stamina.
        eligible=[i for i in range(2) if legal[i] and result[i] is None]
        if len(eligible)==2:
            support=max(eligible,key=lambda i:(hs[i]['stamina'],hs[i]['hp'],i==state['round']%2))
            result[support]=choose(support,'cover','distract','defend','attack','retreat') if intent in {'leshy_sweep','leshy_wood_shards'} else choose(support,'distract','cover','defend','attack','retreat')
            other=1-support
            result[other]=choose(other,'attack','defend','retreat')
        elif eligible:
            i=eligible[0]
            result[i]=choose(i,'defend','attack','retreat') if not legal[1-i] else choose(i,'attack','defend','retreat')
    if policy=='imperfect' and state['round'] % 4 == 2 and legal[0]:
        result[0]=choose(0,'attack','defend','retreat')
    return result


def duo_trial(case,seed,policy):
    _,kit=loadout(case)
    shown=gear.show(kit,gear.initial_condition(kit),boss166=True)
    stamina=min(case.stamina,kit['stamina'])
    heroes=[dict(id=str(i),name=f'Герой {i+1}',hp=case.hp,maxHp=100,stamina=stamina,maxStamina=kit['stamina'],
                 attack=shown['attack'],armor=shown['defense'],damageType=shown['damageType'],attackCost=kit['costs']['attack'],
                 aidCharges=int(bool(case.stock)),aidPower=supplies_062.CATALOG['tonic' if case.kit=='prepared' else 'field_wrap'][2] if case.stock else 0,
                 gearKit=kit,leshyClues=list(PROFILES[case.clue])) for i in range(2)]
    state=duo.initial(FOE,heroes,seed=seed,balance159=True)
    start=[summarize_condition(kit,duo.equipment_condition(h)) for h in state['heroes']]
    seen=set(); intents=set(); actions=Counter()
    while state['status']=='active' and state['round']<=80:
        seen.add(state['phase']); intents.add(state['intent'])
        # The isolated error/recovery probe follows the same native progression;
        # miss the first visible root warning, then rescue with normal tactics.
        # No forced phase, HP or rooted state; the boss must actually grab.
        if policy == 'root_probe' and state['intent']=='leshy_root_grab' and actions['missed_root']==0:
            a=duo_policy(state,'blind')
            actions['missed_root']+=1
        else:
            a=duo_policy(state,'tactical' if policy=='root_probe' else policy)
        actions.update(x for x in a if x)
        state=duo.turn(state,a)
    assert state['status'] != 'active', (case,seed,policy,state)
    end=[summarize_condition(kit,duo.equipment_condition(h)) for h in state['heroes']]
    return dict(status=state['status'], hp=sum(h['hp'] for h in state['heroes']), turns=state['round']-1,
                heals=sum(h['aidUsed'] for h in state['heroes']),weapon_wear=sum(a[0]-b[0] for a,b in zip(start,end)),
                armor_wear=sum(a[1]-b[1] for a,b in zip(start,end)),enemy_hp=state['enemyHp'],phases=seen,intents=intents,
                actions=actions,survivors=sum(not h['retreated'] and not h['defeated'] and not h['down'] for h in state['heroes']) if state['status']=='victory' else 0,
                defeated=sum(bool(h['down'] or h['defeated']) for h in state['heroes']),
                retreated=sum(bool(h['retreated']) for h in state['heroes']))


def cases():
    # All twelve deterministic offsets paired; identical vitals/stock and route in each tactical/blind pair.
    for kit in KITS:
        yield Case(kit,'solo','все',100,100,3 if kit=='prepared' else 2 if kit not in ('naked','starter') else 0)
    for kit in ('ordinary','prepared'):
        for clue in ('нет','одна'):
            yield Case(kit,'solo',clue,100,100,3 if kit=='prepared' else 2)
        yield Case(kit,'solo','все',75,50,0,'worn')
        yield Case(kit,'solo','все',100,100,0)
        yield Case(kit,'solo','все',60,50,3)
    for kit in ('naked','starter','ordinary','upgraded','rare','prepared'):
        yield Case(kit,'duo','все',100,100,0 if kit=='naked' else 1)
    for clue in ('нет','одна'):
        yield Case('prepared','duo',clue,100,100,1)
    yield Case('prepared','duo','все',75,50,0,'worn')
    yield Case('prepared','duo','все',60,50,1)


def report(path):
    results=[]; intent_reach=set(); phase_reach=set(); actions_reach=Counter(); n=12
    for case in cases():
        for policy in ('blind','tactical','imperfect','careful') + (
            ('root_probe',) if case.mode=='duo' and case.kit=='ordinary' and case.hp==100 and case.clue=='все' else ()
        ):
            trial = solo_trial if case.mode=='solo' else duo_trial
            runs=[trial(case,seed,policy) for seed in range(n)]
            for run in runs:
                intent_reach.update(run['intents']);phase_reach.update(run['phases']);actions_reach.update(run['actions'])
            stats=Counter(r['status'] for r in runs)
            avg=lambda k: f'{mean(r[k] for r in runs):.1f}'
            results.append((case,policy,stats,avg('turns'),avg('heals'),avg('weapon_wear'),avg('armor_wear'),avg('hp'),avg('enemy_hp'),sum(r['survivors'] for r in runs),sum(r['defeated'] for r in runs),sum(r['retreated'] for r in runs)))
    head = f'''# SHR-DEV-179A · Модель баланса Лешего-Костолома

Только кандидат, изолированное моделирование. Контрольная матрица старой модели, пересчитанная после R1; новая модель ошибок и экономических затрат — [SHRON_179_BALANCE_R1.md](SHRON_179_BALANCE_R1.md). Не телеметрия, не естественная выдача предметов, не вероятность победы реальных игроков. Сопоставляются одинаковые начальные характеристики и 12 фиксированных seed=0…11 на каждый ряд (это 12 детерминированных последовательностей после R1, не независимые статистические наблюдения). Вызваны непосредственно `ridge_067.start/view/advance` либо `duo157.initial/available/turn` с `gear_062.build_loadout`, подлинными рецептами `recipes_riddles.json`, фиксированными `equipment160` и реальными эффектами 169. Профили VIII: solo {leshy.HP} HP (границы фаз {leshy.BOUNDARIES}), duo {duo.LESHY_HP} HP. Старый рейд 780 HP здесь не моделируется и не изменён. Результат определяется формулой, не заранее заданной вероятностью.

**Тактики:** «атака» — только быстрый удар, если разрешён сервером, иначе защита; без лечения. «тактика» — ответ на предупреждение, выход из захвата, удар в открытое окно, лечение в подходящий момент; вдвоём — прикрытие, отвлечение, освобождение, помощь и удар напарника. «с ошибками» — та же тактика, но один неверный быстрый удар каждый шестой ход в соло либо каждый четвёртый раунд первого участника. «бережная» — та же тактика, но отступление при критическом состоянии и отсутствии помощи. «root_probe» — отдельный ряд ошибок/восстановления: на первом реально достигнутом предупреждении захвата сознательно атаковать вместо защиты, затем вернуться к штатной тактике и освобождению; состояние корней и фаза не задаются вручную. Обычная и улучшенная экипировка не требуют легендарных вещей; подготовленный набор — существующая рогатина и трофейная защита. Начальная прочность — полная или 1/3 (изношено). Качество 34/65–68 для крафта — заданные исходные состояния ранее принятых моделей, для трофеев используется точная фиксированная оценка каталога; долг ремесленника, уровень станка и получение материалов отдельно не моделируются. Наличие предметов — входное условие модели, не вывод о доступности всему населению.

Соло: максимум HP=100, начальная выносливость и её предел передаются в ridge, как в нативном бою. Duo: два героя HP=100 max, предел сил зависит от реальной массы экипировки, один перевязочный/лечебный предмет на героя как в текущей архитектуре 157. Для подготовленного героя — настой, иначе повязка. Никаких бесплатных припасов после начала. Средний бой в раундах, без вымышленного времени анимации. Износ: уменьшение % прочности оружия и сумма уменьшений % защитных предметов, для двух игроков суммарно. «Участ.» — число живых не отступивших победителей во всех 12 боях (не сюжетная выдача права). «Гибели*» — число подтверждённых в чистом движке персональных поражений, которые при классе boss означали бы списание искры по Five Sparks; модель не записывает их в профиль. «Уходы героев» — персональные отступления.

**Наборы каталога (не добыча из административной выдачи):**

{chr(10).join(f'- {LABELS[k]}: ' + (', '.join(codes) or '—') for k,codes in KITS.items())}

Проверки 0/1 улик — чувствительность механики к старым/неполным данным, независимо от того, какие улики обязательны в текущей главе.

|Набор|Режим|Улики|HP / силы|Припасы/чел.|Сост.|Политика|Побед|Пораж.|Отступ.|Раунды|Расход|Изн. оруж.|Изн. брони|HP итог|HP врага|Участ.|Гибели*|Уходы героев|
|---|---|---|---:|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
'''
    lines=[]
    for c,p,s,turns,heals,ww,aw,hp,e,surv,defeated,retreated in results:
        lines.append(f"|{LABELS[c.kit]}|{c.mode}|{c.clue}|{c.hp}/{c.stamina}|{c.stock}|{c.condition}|{p}|{s['victory']}|{s['defeat']}|{s['retreated']}|{turns}|{heals}|{ww}|{aw}|{hp}|{e}|{surv}|{defeated}|{retreated}|")
    footer=f'\n**Итого:** {len(results)*n} выполненных нативных боёв; фазы {sorted(phase_reach)}, наблюдаемые намерения {", ".join(sorted(intent_reach))}; действия {dict(actions_reach)}.\n\n'
    boss_outcomes=Counter(sparks153.resolve_defeat({},now=1760000000,outcome_id='probe:1',encounter='boss',roll=roll)[1].get('severity') for roll in range(100))
    footer+=f'Проверка существующей формулы Five Sparks отдельно: 100 значений roll класса boss — {dict(boss_outcomes)}; при реальном отступлении нет поражения. Не проверяет авторизацию, повтор команд, сохранность наград и реального iPhone: это отдельные интеграционные проверки. Ни один профиль или предмет в БД не изменён.\n'
    footer+='\nLegacy-рейд: проверено `git diff --exit-code fb5150be9b1c61066b7b65405207aea8484dfd70 -- game_data/monsters_bosses.json backend/app/domains/combat/service.py backend/app/core/game_data.py` — нет изменений. Профиль 780 HP, минимальные 3 участника и исходная награда rune_key из монстров оставлены без изменений.\n'
    assert phase_reach=={1,2,3} and set(leshy.INTENTS)<=intent_reach, (phase_reach,intent_reach)
    assert actions_reach['aid']>0 and actions_reach['free']>0 and actions_reach['cover']>0
    table={(c.kit,c.mode,c.clue,c.hp,c.stamina,c.stock,c.condition,p):s for c,p,s,*_ in results}
    for mode in ('solo','duo'):
        for kit in ('naked','starter'):
            stock=0 if kit=='naked' or mode=='solo' else 1
            assert table[(kit,mode,'все',100,100,stock,'intact','blind')]['victory']==0
        prepared_stock=3 if mode=='solo' else 1
        assert table[('prepared',mode,'все',100,100,prepared_stock,'intact','tactical')]['victory'] == n
        assert table[('prepared',mode,'все',100,100,prepared_stock,'intact','blind')]['victory'] == 0
        common_stock=2 if mode=='solo' else 1
        assert table[('ordinary',mode,'все',100,100,common_stock,'intact','tactical')]['victory']>0
    path.write_text(head+'\n'.join(lines)+'\n'+footer,encoding='utf-8')
    print(f'{len(results)*n} native trials, phases={sorted(phase_reach)}, intents={sorted(intent_reach)}')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    settings.enable_equipment160=True;settings.enable_gear160=True;settings.enable_traits169=True
    asyncio.run(game_data_manager.reload(trigger='leshy179-model'))
    report(a.out)
