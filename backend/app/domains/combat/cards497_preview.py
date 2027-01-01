"""Read-only, same-revision 6×3 card preview.

Resolve only the single currently permitted play on a private copy with the
actual pinned engine. Never end a turn, draw a card, consult future intent,
or expose a hidden random/character value. Native adapter supplies actual
external cost/context separately; no inventory mutation or payment here.
"""
from copy import deepcopy


def row(label,value=None,*,condition=None,detail=None):
    return {"label":label,**({"value":value} if value is not None else {}),
            **({"condition":condition} if condition else {}),**({"detail":detail} if detail else {})}


def _gate_reasons(s,k,cid):
    from . import cards389 as e,cards454_rules as r,traits489_rules as learned
    a=s["six439"];reason=[]
    if s["result"]:reason.append("Бой завершён.")
    if not a["slots"]:reason.append("Розыгрыши на этот ход исчерпаны.")
    if s["power"]<e.C[cid][1]:reason.append("Не хватает усилия.")
    from . import cards530_rules as finite
    if finite.active(s) and not finite.can_pay(s,cid):reason.append("Не хватает постоянных сил.")
    rule=r.RULES.get(cid)
    gate=rule[4] if rule else learned.RULES.get(cid,(None,)*8)[7]
    if rule and rule[5] and cid in a.get("used454",[]):reason.append("Этот приём уже использован в текущем ходу.")
    if gate=="heavy" and s["intent"]!="heavy":reason.append("Нужен тяжёлый замах противника.")
    if gate=="incoming" and s["intent"] not in ("strike","heavy"):reason.append("Противник должен готовить удар или тяжёлый замах.")
    if gate=="marked" and not reason:
        from . import cards514_rules as reach
        reason.append(reach.requirement(s) if reach.applies(s) and cid==reach.CONTRACT["card"] else "Нужна отмеченная цель.")
    if gate=="power_room" and s["power"]>=4:reason.append("Усилие уже на пределе.")
    if gate=="wounded" and s["hp"]>=s["maxHp"]:reason.append("Нужно неполное здоровье.")
    if gate=="fast" and s["enemyKind"]!="fast":reason.append("Нужен быстрый противник в подходящей местности.")
    if cid in ("band","tonic440") and s["hp"]>=s["maxHp"]:reason.append("Здоровье уже полное; для подлинной перевязи может требоваться лечение раны.")
    if cid=="blood" and s["hp"]<=3:reason.append("Не хватает здоровья для платы кровью.")
    if cid.startswith("spell_"):
        q=s.get("magic")
        if not q or q.get("spent"):reason.append("Наговор уже истрачен или его источник недоступен.")
        elif s.get("weaponWear",0)<=q["wear"]:reason.append("Оружию не хватит прочности на наговор.")
        elif s["hp"]<=q["hp"]:reason.append("Не хватает здоровья для наговора.")
        elif q.get("staminaAvailable",0)<q["stamina"]:reason.append("Не хватает запаса сил для наговора.")
    if gate=="memory" or cid in learned.RULES:
        if not reason:reason.append("Свойство требует подходящего состояния закреплённого предмета и боя; используется один раз.")
    if not reason:reason.append("Приём недоступен в текущем положении.")
    return reason


def _effective_block(s):
    from . import cards468_rules as tempo
    return tempo.effective_block(s,s["block"]) if tempo.active(s) else s["block"]


def _play_copy(s,k,target):
    from . import cards389 as engine
    clone=deepcopy(s)
    result=engine.play(clone,k,target)
    return clone,result


def projection(s,k):
    from . import cards389 as engine,cards454_rules as rules, cards468_rules as tempo,traits489_rules as learned
    cid=engine.code(s,k);cost=engine.C[cid][1]
    result=[row("Усилие (расход)",cost),row("Розыгрыш (расход)",1)];reasons=[]
    from . import cards530_rules as finite
    if finite.active(s):result.append(row("Силы (расход)",finite.price(s,cid),detail="Конечный учебный запас постоянных сил, не новый розыгрыш."))
    # Without a selected opponent, only show target-independent immediate
    # effects. Use a valid *present* target to compute them; never expose mark
    # counters or a per-target attack value from hidden target state.
    grouped=bool(s.get("targets"))
    targets=[t["id"] for t in s.get("targets",[]) if t["hp"]>0 and engine.legal(s,k,t["id"])]
    target=targets[0] if grouped and targets else None
    if not ((grouped and targets) or (not grouped and engine.legal(s,k))):
        return result+[row("Эффект",condition="Приём сейчас недоступен.")],_gate_reasons(s,k,cid)
    clone,played=_play_copy(s,k,target)
    base_dmg=played["damage"]
    can_damage=bool(base_dmg or cid in rules.DAMAGE or cid in engine.PIERCE or cid in engine.HEAVY or cid in ("cut","nick","knock","oak","rip","counter","rush","jab"))
    if grouped and can_damage:
        result.append(row("Урон",condition="После выбора допустимой цели; зависит от её состояния."))
    elif can_damage:
        result.append(row("Урон",base_dmg,detail="Сколько здоровья потеряет противник при текущем положении."))
    if played["block"] or cid in engine.BLOCK:
        result.append(row("Защита",played["block"],detail="Добавляется к запасу защиты до ответа врага; не обещает полного поглощения урона."))
        extra=_effective_block(clone)-_effective_block(s)-played["block"]
        if extra:
            result.append(row("Дополнительная защита",extra,
                              condition="При текущем намерении врага и уже сыгранных приёмах."))
    if cid in ("band","tonic440"):
        result.append(row("Здоровье (восстановление)",max(0,clone["hp"]-s["hp"])))
        result.append(row("Припас (расход)",1,detail="Одна физическая карта; не возвращается в бой."))
    if clone["hp"]<s["hp"]:
        result.append(row("Здоровье (расход)",s["hp"]-clone["hp"]))
    if cid.startswith("spell_"):
        q=s["magic"]
        result.append(row("Силы ритуала (расход)",q["stamina"]))
        result.extend(row(f"Материал: {material}",n,detail="Расход наговора.") for material,n in sorted(q["price"].items()))
        result.append(row("Наговор",condition="Не возвращается в руку после применения."))
    if "weaponWear" in s:
        wear=s["weaponWear"]-clone.get("weaponWear",0)
        if grouped and can_damage and s["six439"]["roles"][k]=="weapon" and s["weaponWear"]>0:
            result.append(row("Износ оружия",condition="Зависит от того, дошёл ли удар по выбранной цели."))
        elif wear or cid=="memory489_service" or (cid.startswith("spell_") and s.get("magic")):
            result.append(row("Износ оружия",wear))
            if clone.get("weaponWear")==0 and s["weaponWear"]>0:
                result.append(row("Поломка",condition="После этого приёма оружие больше не работает."))
    before=s["six439"];after=clone["six439"]
    recovered=clone["power"]-s["power"]+cost
    if grouped and cid=="spark":
        result.append(row("Возврат усилия",condition="Если выбранная цель уже отмечена."))
    elif recovered:
        result.append(row("Возврат усилия",recovered))
    if cid in engine.MARK or rules.RULES.get(cid,(None,)*9)[7]:
        result.append(row("Метка",condition="На выбранного противника до конца хода." if rules.compatible(s) else "На выбранного противника."))
    weak0=before.get("weak454",{});weak1=after.get("weak454",{})
    weak_key=target or "single"
    if (grouped and rules.RULES.get(cid,(None,)*9)[6]) or (not grouped and weak1.get(weak_key,0)!=weak0.get(weak_key,0)):
        result.append(row("Ослабление прямого удара",None if grouped else weak1[weak_key]-weak0.get(weak_key,0),
                          condition="До конца хода выбранной цели."))
    if not before.get("mobile468") and after.get("mobile468"):
        result.append(row("Смена позиции",condition="Влияет на последующие приёмы и ответ противника."))
    if not before.get("guarded468") and after.get("guarded468"):
        result.append(row("Прикрытие",condition="Учитывается при ответе противника."))
    if not grouped and clone.get("recoil",0)>s.get("recoil",0):
        result.append(row("Встречный удар",condition="При завершении этого хода враг ответит на тяжёлый замах."))
    if not grouped and before.get("counter468") and not after.get("counter468"):
        result.append(row("Контратака",condition="Расходуется открывшаяся возможность ответа."))
    if after.get("boost468",0)>before.get("boost468",0):
        result.append(row("Передышка",condition="На следующих ходах; ограниченный запас передышек.",
                          detail="Не восстанавливает здоровье или припасы."))
    if cid=="memory515_shield":
        result.append(row("Износ щита",condition="При действительном поглощении удара; зависит от ответа врага."))
    if cid in learned.RULES or cid=="memory457_stone":
        result.append(row("Память вещи",condition="Один раз за этот бой; нужен закреплённый экземпляр."))
        if cid=="memory489_service" and clone.get(learned.KEY,{}).get("wearSaved"):
            result.append(row("Сбережённая прочность",clone[learned.KEY]["wearSaved"]))
    # These are observed inputs to the deterministic calculation; never
    # show hidden luck, seed, thresholds, unpublished hand or future intents.
    if not grouped and can_damage:
        reasons.append("Урон учитывает текущее здоровье цели, намерение, оружие и уже выполненные приёмы.")
    if played["block"]:
        reasons.append("Защита учитывает текущие характеристики героя и положение в бою.")
    if s.get("mods",{}).get("rust") and any(x.get("label")=="Износ оружия" and x.get("value",0)>0 for x in result):
        reasons.append("Ржавое дыхание увеличивает износ обычного оружейного приёма; наговор использует собственную цену.")
    if grouped:
        reasons.append("Цель ещё не выбрана. Эффекты на конкретную цель показаны условно.")
    if not reasons:reasons.append("Эффект этого розыгрыша при текущем состоянии боя.")
    return result,reasons


def apply_native(card,*,stamina,stamina_cost,role,pay_magic,heal_needed,ash,exact_heal=None):
    """Native long-term costs, as opposed to the educational simulation.

    Healing depends on the real item and saga bonus; current snapshot lacks
    the authoritative item row. Never present the simulated heal as exact.
    """
    card["preview"].append(row("Силы (расход)",stamina_cost,detail="Действующий запас сил персонажа."))
    # Spell ritual stamina is already included in the fully paid total.
    if pay_magic:
        card["preview"]=[p for p in card["preview"] if p["label"]!="Силы ритуала (расход)"]
    if ash and stamina_cost:
        card["previewReasons"].append("Зольная жажда отнимает ещё 1 ед. сил. Эта потеря уже учтена в цене карты.")
    if role=="supply":
        card["preview"]=[p for p in card["preview"] if p["label"]!="Здоровье (восстановление)"]
        if exact_heal is None:
            card["preview"].append(row("Лечение",condition="Фактическое лечение зависит от перевязи, текущей раны и условий похода.",detail="Одна настоящая перевязь расходуется только при подтверждённом действии."))
        else:
            card["preview"].append(row("Здоровье (восстановление)",exact_heal,detail="Текущее недостающее здоровье и оплаченная перевязь с учетом условий похода. Одна перевязь; если есть подходящая рана, лечится и она."))
    if stamina_cost>stamina:
        card["previewReasons"].append("Не хватает сил персонажа.")
    if role=="supply" and not heal_needed:
        card["previewReasons"].append("Перевязь сейчас не нужна.")
    if not card["enabled"]:
        permitted={"Усилие (расход)","Розыгрыш (расход)","Силы (расход)"}
        card["preview"]=[p for p in card["preview"] if p["label"] in permitted]
        card["preview"].append(row("Эффект",condition="Приём сейчас недоступен; ресурсы не расходуются."))
