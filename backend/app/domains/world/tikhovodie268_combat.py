"""Native city story combat transport (SHR-268, closed).

The caller owns the adventure164 actor/item locks, revision, receipt and
transaction. There is no separate endpoint, wallet, inventory or HP engine.
The existing Ridge fight engine, gear transport, magic, curse, biographical
records and XP are used; the city story owns spark loss and finishing.
"""
from copy import deepcopy

from app.core.config import settings
from app.domains.combat import ridge_067 as fight, gear_062 as gear, fate201_magic as magic, traits169
from app.domains.crafting import cudgel266
from app.domains.world import attributes203, curse202, fate200, fate201, pack261, survival, xp203
from app.api.mire_063 import gear_rows
from app.api.ridge_067 import available_supply, supply_pack, tracked_weapon, worn

BATTLE = "battle268"
NEXT = "battleNext268"
FOES = {"shishiga": fight.CITY_SHISHIGA, "measurer": fight.CITY_MEASURER}
ATTEMPT_KEYS = ("attempt268", "cityAttempt268", "attempt")
HEALS = ("field_wrap","tonic")


def active(saved):
    return (saved.get(BATTLE) or {}).get("status") == "active"


def _items(char,edge,items):
    # Existing custody + journey selection; foreign and home-only supplies
    # cannot affect the simulated kit or actual paid spell.
    usable=fate200.available_items(char,fate201.condition_state(char),
                                   pack261.items_available(edge,items))
    return [i for i in usable if i.hut_id==char.hut_id
            and (fate200.category(i)!="WEAPON" or not i.equipped_slot or i.equipped_slot=="MAIN_HAND")]


def start(char,saved,edge,items,encounter,*,victory_scene,defeat_scene,attempt=None):
    """Pin one city combat. Never grant HP, stamina, wear, XP or rewards."""
    if encounter not in FOES or not victory_scene or not defeat_scene or active(saved):
        raise ValueError("Эта схватка сейчас недоступна")
    attempt=attempt if attempt is not None else next((saved.get(k) for k in ATTEMPT_KEYS if type(saved.get(k)) is int),None)
    if type(attempt) is not int or attempt<=0 or char.hp<=0:
        raise ValueError("Неверное состояние городского похода")
    usable=_items(char,edge,items)
    # Suppressed weapons remain tracked, not damaged by the curse; magic's
    # native advance suppresses virtual power at each committed turn.
    rows=gear_rows(usable)
    weapon=tracked_weapon(usable,rows.get("weapon"))
    kit=gear.build_loadout(usable,gear160=True,preparation166=True,trait169=traits169.enabled())
    style,_,_=worn(usable,gear160=True)
    # Native deterministic battle phase seed. No client randomness or retry roll.
    seed=fate201.base.stable_number(fate201.secret(),"tikhovodie268-combat",char.id,attempt,encounter)%12
    battle=fight.start(FOES[encounter],hp=char.hp,stamina=max(1,char.stamina),
                       route="main",seed=seed,style=style,supplies=supply_pack(usable),
                       weapon_condition=max(0,weapon.durability) if weapon is not None else None,
                       combat_balance=fight.STORY_BALANCE,gear_loadout=kit)
    battle.update(maxHp=char.max_hp,maxStamina=char.max_stamina,stamina=char.stamina,
                  gearRows=rows,cityAttributes={stat:attributes203.excess(char,stat)
                                               for stat in ("strength","dexterity","endurance","will")})
    # Only a witnessed, committed story fact may inform the battle. Preserve
    # the pin across reload; old in-progress battles keep their original rules.
    if settings.enable_balance275:
        from app.domains.world import balance275
        balance275.equip(battle,weapon)
    if settings.enable_balance275 and encounter=="measurer":
        battle["pressure275"]=True
    if encounter=="measurer" and "FLAG_268_CHAIN" in saved.get("flags",()):
        battle["citySpareWinch"]=True
    if weapon is not None:battle["weaponItemId"]=str(weapon.id)
    magic.pin_battle(battle,settings.enable_fate201)
    saved[BATTLE]=battle
    saved[NEXT]={"victory":victory_scene,"failure":defeat_scene,
                 "attempt":attempt,"encounter":encounter,"context":f"tikh268:{attempt}:{encounter}"}
    return battle


def _reconcile(char,edge,battle,items):
    usable=_items(char,edge,items)
    prev=deepcopy(battle)
    rows=gear_rows(usable)
    weapon=tracked_weapon(usable,prev.get("weaponItemId"))
    if prev.get("weaponItemId") and prev.get("weaponCondition") is not None:
        prev["weaponCondition"]=min(prev["weaponCondition"],max(0,weapon.durability) if weapon is not None else 0)
    gear.reconcile(prev["gearKit"],prev["gearCondition"],prev["gearRows"],rows,usable)
    # Resume at no higher HP/energy than the committed combat snapshot, even
    # if a player departed to the hut. Rest is not a free mid-combat heal.
    prev["hp"]=max(0,min(char.hp,prev["hp"]))
    prev["stamina"]=max(0,min(char.stamina,prev["stamina"]))
    for code,count in prev.get("supplies",{}).items():
        prev["supplies"][code]=min(count,sum(i.quantity for i in usable if i.template_code==code and fate200.category(i)=="CONSUMABLE" and not i.equipped_slot))
    return prev,usable,rows,weapon


_TELLS={
    "city_probe":"Мерщик медленно кладёт жердь поперёк кладки.",
    "city_chain":"Кольца цепи дребезжат, через них выступает вода.",
    "city_flood":"Мерщик поднимает посох, за ним встаёт тёмный вал.",
    "pounce":"Шишига припадает на задние лапы, собираясь прыгнуть.",
    "circle":"Шишига движется по краю кладки, словно ищет щель.",
    "thrust":"Существо выпрямляется и направляет остриё в твою сторону.",
    "swing":"Оружие уходит далеко в сторону перед широким замахом.",
    "feint":"Замах начинается и внезапно меняет направление.",
    "brace":"Противник собирает вес в неподвижной стойке.",
    "rest":"Противник переводит дух; вода на миг успокаивается.",
}


def present(char,saved,edge,items=None):
    """Current witness facts + lawful actions, never hidden RNG/thresholds."""
    if not active(saved):return None
    if items is None:items=vars(char).get("_relic252_items",vars(char).get("items"))
    battle=saved[BATTLE]
    if items is not None:
        current,usable,rows,_=_reconcile(char,edge,battle,items)
        choices=magic.choice_rows(char,usable,current,rows)
    else:
        # Conservative read-only fallback: do not advertise a paid use without
        # authoritative item rows. Normal expedition refresh binds them.
        current=battle
        choices=[r for r in fight.view(current)["actions"] if r["id"] not in HEALS]
    state=fight.view(current)
    enemy=state["enemy"]
    intent=enemy["intent"]["id"]
    phase=enemy.get("phase")
    title=enemy["name"]
    text=" ".join(filter(None,(_TELLS.get(intent,enemy["intent"]["label"]),
                                    "Фаза: "+phase["label"]+"." if phase else "",
                                    f"У противника {enemy['hp']} из {enemy['maxHp']} здоровья.")))
    # No native tactic hint (which may explicitly name a correct counter) or
    # enemy profile list and no future phases in adventure choices.
    return {"title":title,"description":text,
            "choices":[{"id":r["id"],"label":r["label"],"stamina_cost":r.get("cost",0)}
                       for r in choices if r.get("enabled")],
            "meta":{"enemy":title,"hp":enemy["hp"],"maxHp":enemy["maxHp"],
                    "phase":phase,"intent":enemy["intent"]["label"]}}


async def advance(db,char,raw,edge,saved,items,action):
    """Apply a single actual native turn; root dispatches only current revision.

    terminal statuses do not call survival.finish or life153.defeat; the city
    story must apply its single intermediate/terminal spark transition.
    """
    if not active(saved):raise ValueError("Схватка уже завершена")
    route=saved.get(NEXT) or {}
    if route.get("encounter") not in FOES or saved[BATTLE]["foe"]!=FOES[route["encounter"]]:
        raise ValueError("Неверный противник")
    prev,usable,rows,weapon=_reconcile(char,edge,saved[BATTLE],items)
    if prev["hp"]<=0:raise ValueError("Сначала требуется завершить потерю искры")
    allowed={r["id"] for r in magic.choice_rows(char,usable,prev,rows) if r.get("enabled")}
    if action not in allowed:raise ValueError("Этот ход сейчас недоступен")
    bit=available_supply(usable,action) if action in HEALS else None
    if action in HEALS and bit is None:raise ValueError("Припас закончился")
    before_hp,before_energy=char.hp,char.stamina
    before_dur=weapon.durability if weapon is not None else 0
    actual_weapon=bool(weapon is not None and before_dur>0 and prev["gearCondition"].get("weapon") and not curse202.no_weapon(char))
    if build:=prev.get("build275"):
        from app.domains.world import balance275
        prev["connected275"]=bool(actual_weapon and str(weapon.id)==build["weapon"] and
                                  balance275.direction(weapon)==build["kind"])
    # Magic native adapter may debit resources/weapon directly; do not debit
    # those again. It does not consume the Ridge healing row; do that once.
    b=await magic.advance_locked(db,char,raw,usable,prev,action,rows=rows)
    if b.pop("connected275",None) is not None and b.get("build275")!=prev.get("build275"):
        from app.domains.world import wisdom266
        wisdom266.mark(raw,b["build275"]["kind"])
    if bit is not None:
        bit.quantity-=1
        survival.journey_spend(edge,bit.template_code,1)
        if bit.quantity==0:await db.delete(bit)
    for code,n in (b.get("incantationReceipt201") or {}).get("resources",{}).items():
        survival.journey_spend(edge,code,n)
    dealt=max(0,prev["enemyHp"]-b["enemyHp"])
    native_action=(b.get("incantationReceipt201") or {}).get("nativeAction",action)
    if weapon is not None and b.get("weaponCondition") is not None:
        # A magical cast may already have updated the row. Measure the actual
        # complete debit against the same UUID, then only clamp to native state.
        # Credit before ordinary wear (magic may already have worn to zero).
        context=route["context"];opponent=fight.CITY_PROFILES[b["foe"]][0]
        if dealt and native_action in ("attack","heavy") and actual_weapon:
            # Pure metadata callback must see the actual pre-hit condition.
            # Native paid incantation already mutates the row, even when its
            # follow-up strike breaks it; restore condition only for the hook,
            # then immediately reinstate the authoritative native debit.
            after_magic=weapon.durability
            try:
                weapon.durability=before_dur
                cudgel266.record_use(char,context,"Сражение в Тиховодье",item=weapon,
                                    category="boss" if b["foe"]==fight.CITY_MEASURER else "dangerous",
                                    location="Тиховодье",opponent=opponent)
            finally:
                weapon.durability=after_magic
        actual_after=min(weapon.durability,b["weaponCondition"])
        cudgel266.record_break(weapon,before_dur,actual_after,source="Сражение в Тиховодье")
        weapon.durability=actual_after
        if b["status"]!="active":
            cudgel266.record_result(char,weapon,context,b["status"],opponent=opponent)
    gear.persist_ridge_armor(b,b["gearRows"],rows,usable)
    char.hp=max(0,min(char.max_hp,b["hp"]))
    char.stamina=max(0,min(char.max_stamina,b["stamina"]))
    saved[BATTLE]=b
    status=b["status"]
    text=b.get("lastEvent") or ""
    if status=="victory":
        # Same native XP ledger. Stable catalogue identity, existing one-time
        # boss award and bounded repeat ordinary award. Reward/ending claims
        # are owned by adventure164, not this transport.
        amount=await xp203.award(db,char,"boss" if b["foe"]==fight.CITY_MEASURER else "enemy",b["foe"])
        if amount:text+=f" Опыт +{amount}."
    if status!="active":
        saved.pop(BATTLE,None);saved.pop(NEXT,None)
    return {"status":status,"text":text,"next_scene":None if status=="active" else route["victory"] if status=="victory" else route["failure"],
            "damage_dealt":dealt,"damage_received":max(0,before_hp-char.hp),"stamina_delta":char.stamina-before_energy,
            "weapon_wear":max(0,before_dur-weapon.durability) if weapon is not None else 0}
