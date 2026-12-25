# SHR-DEV-197 — единый каталог экипировки

Production 0.8.40 неизменна. В объединённом кандидате 0.8.43 PR154 + PR156: 33 индивидуальных отображения для девяти точных исторических preset. Три инструмента T отображаются только в мирной примерочной, не превращаются в боевое оружие. Состояния относятся к исправным предметам в правильном слоте. Облегчённые дальние соседи сохраняют настоящий исторический спрайт, а не чужую внешность.

| ID | Предмет | Категория / слот | 0.8.40 | Кандидат 0.8.43 | Инвентарная графика / отдельный prop |
|---|---|---|---|---|---|
| knotted_cudgel | Суковатая дубина | WEAPON / MAIN_HAND | P | P | /assets/055/knotted_cudgel.png |
| bast_lapti | Крепкие онучи и лапти | ARMOR / BOOTS | A | A | /assets/041/bast_lapti.webp |
| bone_fishing_rod | Костяная удочка | TOOL / MAIN_HAND | T | T | /assets/041/bone_fishing_rod.webp |
| hearth_torch | Смоляной факел | TOOL / OFF_HAND | T | T | /assets/041/hearth_torch.webp |
| forest_snare | Лесной силок | TOOL / TRAP | A | A | `/assets/041/forest_snare.webp` |
| whetstone_strap | Точильный ремень с костью | ARMOR / BELT | A | A | /assets/0515/d5.webp, ячейка 15 |
| rawhide_satchel | Укреплённая перемётная сума | ARMOR / BACK | A | A | /assets/041/rawhide_satchel.webp |
| spiked_club | Окованная палица | WEAPON / MAIN_HAND | P | P | /assets/041/spiked_club.webp |
| marsh_crusher | Костолом Топи | WEAPON / MAIN_HAND | P | P | /assets/0519/marsh_crusher.svg |
| bark_buckler | Окованный щиток | ARMOR / OFF_HAND | P | P | /assets/041/bark_buckler.webp |
| iron_pick_axe | Кирка-мотыга | TOOL / MAIN_HAND | T | T | /assets/041/iron_pick_axe.webp |
| amber_ward_talisman | Янтарный оберег межи | ARMOR / NECK | A | A | /assets/041/amber_ward_talisman.webp |
| polearm_pike | Окованный рогатинник | WEAPON / MAIN_HAND | P | P | /assets/041/polearm_pike.webp |
| iron_cleaver | Кузнечный тесак | WEAPON / MAIN_HAND | P | P | /assets/0515/d5.webp, ячейка 13 |
| ember_brand | Клеймёный головёшковый посох | WEAPON / MAIN_HAND | P | P | /assets/hero183/ember_brand.webp |
| bark_sign | Берестяной знак | ARMOR / NECK | A | A | `/assets/188-items/bark_sign.webp` |
| smith_hammer | Молот мастера | TOOL / BELT | A | A | /assets/0515/d5.webp, ячейка 8 |
| hunter_spear | Копьё межи | WEAPON / MAIN_HAND | P | P | /assets/0515/d5.webp, ячейка 14 |
| hide_coat | Куртка ходока | ARMOR / BODY | A | A | /assets/0515/d5.webp, ячейка 12 |
| marsh_boots | Болотные сапоги | ARMOR / BOOTS | A | A | /assets/043/marsh_boots.webp |
| ridge_wind_cloak | Ветровая накидка | ARMOR (legacy TOOL) / CLOAK | A | A | /assets/ridge078-private/ridge_wind_cloak.webp |
| 160_grip_club | Дубина с плотным хватом | WEAPON / MAIN_HAND | P | P | /assets/189-items/160_grip_club-icon.webp |
| 160_road_coat | Дорожный кожаный поддоспешник | ARMOR / BODY | X | A | `/assets/161-items/160_road_coat.webp` |
| 160_firm_lapti | Двойные ходовые лапти | ARMOR / BOOTS | X | A | /assets/190-items/160_firm_lapti.webp (ICON) |
| 160_bark_ward | Берестяной знак очага | ARMOR / NECK | A | A | `/assets/188-items/160_bark_ward.webp` |
| 160_leech_spear | Копьё болотного промысловика | WEAPON / MAIN_HAND | V | P | /assets/191-items/160_leech_spear_{PROP,ICON}.webp |
| 160_hunter_buckler | Щиток костяного зацепа | ARMOR / OFF_HAND | P | P | /assets/189-items/160_hunter_buckler-icon.webp |
| 160_wolf_coat | Куртка волчьей тропы | ARMOR / BODY | A | A | `/assets/161-items/160_wolf_coat.webp` |
| 160_raven_boots | Сапоги обходчика колоколов | ARMOR / BOOTS | A | A | `/assets/187-items/160_raven_boots.webp` |
| 160_marsh_crusher | Костолом тлеющей гати | WEAPON / MAIN_HAND | V | P | /assets/191-items/160_marsh_crusher_{PROP,ICON}.webp |
| 160_boundary_pike | Рогатина каменной межи | WEAPON / MAIN_HAND | V | P | /assets/191-items/160_boundary_pike_{PROP,ICON}.webp |
| 160_watch_cleaver | Последний караул | WEAPON / MAIN_HAND | V | P | /assets/191-items/160_watch_cleaver_{PROP,ICON}.webp |
| 160_frost_ward | Оберег последней оттепели | ARMOR / NECK | A | A | `/assets/188-items/160_frost_ward.webp` |

A — индивидуальный послойный fitted-атлас, P — индивидуальный предметный prop, T — индивидуальный мирный prop, V — общий базовый prop, X — нет слоя.

Интеграционный контракт: 297/297 сочетаний (9 обликов ×33 предмета) с уникальными SHA256 соответствующей графики среди 33 предметов каждого героя; проверены соответствие каталога, точный нормализованный риг, fitted manifest и фактические байты атласа, серверная/локальная проекция, идентичность примерки и надевания, отсутствие записи инвентаря при примерке. На одного героя: 3 куртки, 4 обуви, 9 аксессуаров, 8 базовых боевых props, 6 индивидуальных вариантных props и 3 мирных инструмента.

Оставшаяся отдельная задача художественной иконки: forest_snare — прежний инвентарный знак открытого капкана (носимый сложенный силок уже индивидуален). Это не отсутствие носимого слоя и не основание заказывать повторно 33 комплекта.
