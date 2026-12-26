"""Observed prologue results, not forecasts from edge.json's consequence hints.

The base passages describe only the just-completed action. Loot, injuries and
restoration are appended from the committed before/after observation; a search
with no roll success never claims a prize. No effect is resolved in this module.
"""

PLACE_TITLES = {
    "starosta_cart": "Телега старосты",
    "fallen_birch": "Упавшая берёза",
    "abandoned_well": "Заброшенный колодец",
    "boundary_stone": "Межевой камень",
    "return_trail": "Обратная тропа",
}

# Distinguish searches from intentional refusal/rest. A missed search is a
# result, not an echo of the button and not a fabricated object.
TEXT = {
    "fight_shishiga_for_key": "Шишига соскочила с телеги и преградила путь. Началась схватка.",
    "snatch_key_and_slip": "Удалось выскользнуть из-под цепких лап. Телега осталась позади.",
    "distract_shishiga_and_search": "Шишига отвлеклась; удалось отойти к разбросанному скарбу.",
    "pry_bark_with_tool_or_hand": "Под отсыревшей корой открылась сухая полость.",
    "reach_deep_hollow": "Под пальцами хрустнула труха в глубоком дупле.",
    "lower_line_into_well": "Из глубины потянуло сыростью. Обвязка снова на суше; шёпот стих.",
    "peer_and_listen_deep": "За гулом воды не удалось различить слов. Шёпот оборвался у самого края сруба.",
    "trace_runes_quietly": "Под пальцами проступили старые зарубки. Их очертания остались в памяти.",
    "clear_moss_around_base": "Под мокрым мхом открылось основание камня.",
    "stand_ground_against_khort": "Хорт бросился вперёд. После короткой стычки зверь больше не преграждает тропу.",
    "back_away_slowly": "Удалось отойти, не подпуская Хорта ближе. Зверь остался в малиннике.",
    "untangle_carefully": "Сырой узел поддался. Суматоха в колючих ветках стихла.",
    "cut_and_pull_bundle": "Ветки затрещали, узелок удалось вырвать из колючек.",
    "follow_prints_short": "Следы сапог довели до куста. Дальше колея размыта дождём.",
    "ignore_prints_return": "Отпечатки остались в грязи. Путь по опушке можно продолжить.",
    "harvest_tinder_gently": "Нарост отделён от валежника; под ним обнаружилась сухая древесная сердцевина.",
    "knock_tinder_off": "Нарост раскололся от удара. Крошки осыпались в мох.",
    "take_old_coin": "Грязь в щели жёлоба поддалась после нескольких попыток.",
    "leave_coin_as_offering": "Монета осталась на камне. У колодца снова тихо.",
    "walk_edge_of_trail": "Считая шаги вдоль кромки, удалось выйти из белёсого тумана.",
    "push_through_mist": "Туман не расступился сразу. Знакомые деревья показались уже за развилкой.",
    "keep_usable_wood_and_strap": "Старое древко удалось разобрать и осмотреть у плетня.",
    "snap_test_haft": "Треснувшее дерево поддалось на излом. Обломки осмотрены.",
    "freeze_and_observe": "Шорох в траве замер. У сруба можно было спокойно оглядеться.",
    "probe_reeds_with_branch": "Стебли разошлись, в траве что-то метнулось прочь.",
    "unroll_birch_carefully": "Береста разошлась под пальцами. Видны потемневшие строки.",
    "tuck_birch_away": "Свёрток удалось осмотреть, не разрывая почерневших краёв.",
    "dig_out_nails_and_clamp": "Из колеи удалена грязь. Под ней обнаружились следы старого железа.",
    "leave_rusted_iron": "Грязная колея осталась нетронутой. На тропе снова спокойно.",
    "warm_hands_briefly": "Тёплый камень оказался неожиданно приятен холодным пальцам.",
    "mark_stone_for_elder": "Место у тёплого знака осмотрено; его можно разыскать снова.",
    "take_cloth_scrap": "Колючие ветви отпустили лоскут. След неизвестного всё ещё ведёт в чащу.",
    "scan_bushes_around": "Заросли у тропы осмотрены. След теряется между колючими ветвями.",
    "drink_and_wash_face": "Студёная вода смыла лесную пыль с лица. Дыхание выровнялось.",
    "check_bank_for_snare_loot": "Берег осмотрен до самой корневой гряды. Вода журчит, словно ничего не было.",
    "take_charm_remains": "Выцветший оберег удалось снять с сухого сука.",
    "leave_charm_undisturbed": "Оберег остался висеть там, где его оставили. Ветки не потревожены.",
    "raise_guard_and_step_back": "Удалось отойти к укрытию. Тень в ветвях больше не показывалась.",
    "hush_and_slip_away": "Хруст остался за спиной; удалось тихо уйти по тропе.",
    "take_stash_all": "Сплетение корней раздвинулось. Тайник удалось осмотреть.",
    "take_part_leave_note": "Под корнями оставлена примета для следующего путника.",
}

NO_SEARCH = {
    "fight_shishiga_for_key", "back_away_slowly", "ignore_prints_return",
    "leave_coin_as_offering", "leave_rusted_iron", "warm_hands_briefly",
    "drink_and_wash_face", "leave_charm_undisturbed", "raise_guard_and_step_back",
}

KEY_TEXT = {
    "boundary_stone": "В мху найден ключ старосты. Теперь он при тебе.",
    "starosta_cart": "В скарбе у телеги обнаружился ключ старосты. Теперь он при тебе.",
    "abandoned_well": "У сруба удалось достать ржавый ключ старосты. Теперь он при тебе.",
    "return_trail": "Среди следов у тропы обнаружился ключ старосты. Теперь он при тебе.",
}


def prose(action, place, deltas, *, base=None):
    passages = [base if base is not None else TEXT.get(action, "Место осмотрено.")]
    bag = [row for row in deltas if row["kind"] == "bag" and row["delta"] > 0]
    if any(row.get("code") == "starosta_key" for row in bag):
        passages.append(KEY_TEXT.get(place, "Ключ старосты найден. Теперь он при тебе."))
    if any(row.get("code") != "starosta_key" for row in bag):
        passages.append("В сумку убраны находки.")
    elif not bag and action in TEXT and action not in NO_SEARCH:
        passages.append("Унести с собой ничего не удалось.")
    hp_delta = sum(row["delta"] for row in deltas if row["kind"] == "hp")
    if hp_delta < 0 and action != "strike":
        passages.append("Не обошлось без ранения.")
    elif hp_delta > 0:
        passages.append("Стало немного легче.")
    return " ".join(passages)
