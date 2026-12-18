# SHR-DEV-074 F · Реестр ID, связанных с текущим рюкзаком

База `e167b79`. Это объединение фактических материалов, рецептов, таблиц добычи, транспорта двух глав и локальных словарей отображения. Динамические имена изготовленных вещей и содержимое рабочих сохранений не читались. Маркер «—» в категории означает, что однозначной серверной категории нет в проверенном источнике, а не новый класс. У одной вещи может встретиться ресурсное определение и отдельная категория добычи; в игре приоритет у фактического серверного экземпляра.

Источники: M — materials_genes.json; R — recipes_riddles.json; D — drops.json; T — expedition loot mapping (слева игровой alias, учитывается только фактический ID справа); S — действующие литералы Кряжа/трофеев; U — клиентские словари. «Сохранить» означает существующий файл/реестр и техническую пригодность, не новую художественную приёмку.

| ID | Название | Серверные категории | Источники | Изображение | Статус |
|---|---|---|---|---|---|---|
| `amber_ward_talisman` | Янтарный оберег межи | ARMOR | R, U | assets/041/amber_ward_talisman.webp | 128×128; сохранить |
| `ancient_heartwood` | Сердцевина древня | — | U | assets/041/ancient_heartwood.webp | 128×128; сохранить |
| `antivenom` | Отвар от яда | CONSUMABLE | R | assets/0515/d5.png, 10 | Ячейка 80×80; сохранить |
| `ash_dust` | Зола | RESOURCE | M, D, T, U | assets/0520/ash_dust.webp | 180×180; сохранить |
| `bark_buckler` | Окованный щиток | ARMOR | R, U | assets/041/bark_buckler.webp | 128×128; сохранить |
| `bark_sign` | Берестяной знак | ARMOR | R | — | Нет выделенной иконки; приоритет по фактическому появлению |
| `bast` | Пучок лыка | RESOURCE | M, D, T, U | assets/055/bast.png | 80×80; сохранить |
| `bast_lapti` | Крепкие онучи и лапти | ARMOR | R, U | assets/041/bast_lapti.webp | 128×128; сохранить |
| `bog_amber` | Болотный янтарь | RESOURCE | M, D, T, U | assets/055/bog_amber.png | 80×80; сохранить |
| `bog_oak` | Морёный дуб | RESOURCE | M, D, T, U | assets/041/bog_oak.webp | 128×128; сохранить |
| `bone_fishing_rod` | Костяная удочка | TOOL | R, U | assets/041/bone_fishing_rod.webp | 128×128; сохранить |
| `bone_hook` | Костяной крючок | RESOURCE | M, D, U | assets/0515/d5.png, 18 | Ячейка 80×80; сохранить |
| `bone_splinters` | Костяные осколки | RESOURCE | M, T, U | assets/041/bone_splinters.webp | 128×128; сохранить |
| `dried_catch` | Вяленый улов | CONSUMABLE | R | assets/0515/d5.png, 16 | Ячейка 80×80; сохранить |
| `dry_branch` | Сухой сук | RESOURCE | M, D, T, U | assets/055/dry_branch.png | 80×80; сохранить |
| `ember_brand` | Клеймёный головёшковый посох | WEAPON | R, U | assets/0519/ember_brand.svg | SVG; сохранить |
| `eternal_ember` | Угли вечного горна | RESOURCE | M, D, T, U | assets/041/eternal_ember.webp | 128×128; сохранить |
| `field_wrap` | Лыковая повязка | CONSUMABLE | R | assets/0515/d5.png, 9 | Ячейка 80×80; сохранить |
| `forest_snare` | Лесной силок | TOOL | R, U | assets/041/forest_snare.webp | 128×128; сохранить |
| `forged_spike` | Кованый костыль | RESOURCE | M, D, T, U | assets/041/forged_spike.webp | 128×128; сохранить |
| `fresh_fish` | Свежая рыба | RESOURCE | M | assets/059/fresh_fish.png | 80×84; сохранить |
| `glowing_moss` | Светящийся мох | — | U | assets/041/glowing_moss.webp | 128×128; сохранить |
| `hazel_rod` | Гибкий орешник | RESOURCE | M, D, T, U | assets/041/hazel_rod.webp | 128×128; сохранить |
| `hearth_torch` | Смоляной факел | TOOL | R, U | assets/041/hearth_torch.webp | 128×128; сохранить |
| `hide_coat` | Куртка ходока | ARMOR | R | assets/0515/d5.png, 12 | Ячейка 80×80; сохранить |
| `hunter_spear` | Копьё межи | WEAPON | R | assets/0515/d5.png, 14 | Ячейка 80×80; сохранить |
| `iron_cleaver` | Кузнечный тесак | WEAPON | R, U | assets/0515/d5.png, 13 | Ячейка 80×80; сохранить |
| `iron_pick_axe` | Кирка-мотыга | TOOL | R, U | assets/041/iron_pick_axe.webp | 128×128; сохранить |
| `iron_strip` | Железная полоса | RESOURCE | M, D, T, U | assets/041/iron_strip.webp | 128×128; сохранить |
| `knotted_cudgel` | Суковатая дубина | WEAPON | R, U | assets/055/knotted_cudgel.png | 80×80; сохранить |
| `marsh_bone` | Кость Болотника | RESOURCE | M, D, T, U | assets/055/marsh_bone.png | 80×80; сохранить |
| `marsh_boots` | Болотные сапоги | ARMOR | R | assets/043/marsh_boots.webp | 80×100; сохранить |
| `marsh_crusher` | Костолом Топи | WEAPON | R, U | assets/0519/marsh_crusher.svg | SVG; сохранить |
| `marsh_ore` | Болотная руда | RESOURCE | D, U | assets/057/marsh_ore.png | 80×80; сохранить |
| `marsh_slime` | Болотная слизь | RESOURCE | D, U | assets/0519/marsh_slime.svg | SVG; сохранить |
| `mavka_tear` | Слеза Мавки | — | U | assets/041/mavka_tear.webp | 128×128; сохранить |
| `mire_gatekeeper_sign` | Знак смотрителя гати | QUEST | S | frontend/src/mire063/art/gatekeeper-trophy.webp | Трофей; подключить к Goods |
| `plakun_dew` | Роса плакун-травы | — | U | assets/041/plakun_dew.webp | 128×128; сохранить |
| `polearm_pike` | Окованный рогатинник | WEAPON | R, U | assets/041/polearm_pike.webp | 128×128; сохранить |
| `rags` | Ветошь | RESOURCE | M, T, U | assets/0519/rags.svg | SVG; сохранить |
| `raw_firewood` | Дрова | RESOURCE, CONSUMABLE | M, D, T, U | assets/057/raw_firewood.png | 80×80; сохранить |
| `rawhide_satchel` | Укреплённая перемётная сума | ARMOR | R, U | assets/041/rawhide_satchel.webp | 128×128; сохранить |
| `rawhide_strap` | Сыромятный ремень | RESOURCE | M, D, U | assets/057/rawhide_strap.png | 80×80; сохранить |
| `riddle_bast_lapti` | Запись на почерневшем лыке | RIDDLE | D, U | assets/041/riddle_bast_lapti.webp | 128×128; сохранить |
| `riddle_bone_fishing_rod` | Берестяная загадка ручья | RIDDLE | D, U | assets/041/riddle_bone_fishing_rod.webp | 128×128; сохранить |
| `riddle_cudgel` | Береста старосты | — | U | assets/041/riddle_knotted_cudgel.webp | 128×128; сохранить |
| `riddle_iron_cleaver` | Береста кованого тесака | — | U | assets/041/riddle_iron_cleaver.webp | 128×128; сохранить |
| `riddle_knotted_cudgel` | Обрывок бересты с опушки | RIDDLE | D, U | assets/041/riddle_knotted_cudgel.webp | 128×128; сохранить |
| `riddle_night_ward` | Береста полуночного оберега | — | U | assets/0519/riddle_night_ward.svg | SVG; сохранить |
| `ridge_bell_bronze` | Звонарная бронза | RESOURCE | S | — | Нет выделенной иконки; приоритет по фактическому появлению |
| `ridge_cracked_clapper` | Расколотое било | QUEST | S | frontend/src/ridge067/art/ridge_trophy_clapper.webp | Трофей; подключить к Goods |
| `ridge_signal_mallet` | Сигнальный молоточек | TOOL | S | — | Нет выделенной иконки; приоритет по фактическому появлению |
| `ridge_slate` | Сланцевая пластина | RESOURCE | S | — | Нет выделенной иконки; приоритет по фактическому появлению |
| `ridge_trail_marker` | Метка сухой тропы | TOOL | S | — | Нет выделенной иконки; приоритет по фактическому появлению |
| `ridge_watch_felt` | Войлок дозорных | RESOURCE | S | — | Нет выделенной иконки; приоритет по фактическому появлению |
| `ridge_wind_cloak` | Ветровая накидка | TOOL | S | — | Нет выделенной иконки; приоритет по фактическому появлению |
| `rune_key` | Рунный ключ | RESOURCE | D, U | assets/041/rune_key.webp | 128×128; сохранить |
| `rusty_nails` | Ржавые гвозди | RESOURCE | M, D, T, U | assets/055/rusty_nails.png | 80×80; сохранить |
| `scrap_metal` | Лом | RESOURCE | M, T, U | assets/041/scrap_metal.webp | 128×128; сохранить |
| `smith_hammer` | Молот мастера | TOOL | R | assets/0515/d5.png, 8 | Ячейка 80×80; сохранить |
| `spiked_club` | Окованная палица | WEAPON | R, U | assets/041/spiked_club.webp | 128×128; сохранить |
| `starosta_key` | Ржавый ключ старосты | QUEST | D, U | assets/055/starosta_key.png | 80×80; сохранить |
| `tonic` | Знахарский настой | CONSUMABLE | R | assets/0515/d5.png, 11 | Ячейка 80×80; сохранить |
| `trail_ration` | Паёк дозорного | CONSUMABLE | R | assets/059/trail_ration.png | 80×76; сохранить |
| `whetstone_strap` | Точильный ремень с костью | ARMOR | R, U | assets/0515/d5.png, 15 | Ячейка 80×80; сохранить |
| `wild_game` | Мелкая дичь | RESOURCE | M | assets/0515/d5.png, 17 | Ячейка 80×80; сохранить |
| `wolf_fang` | Волчий клык | RESOURCE | M, D, U | assets/055/wolf_fang.png | 80×80; сохранить |
| `wolf_sinew` | Волчья жила | RESOURCE | M, D, T, U | assets/0515/d5.png, 19 | Ячейка 80×80; сохранить |
| `wood_chips` | Щепа | RESOURCE | M, T, U | assets/041/wood_chips.webp | 128×128; сохранить |

Всего 69 ID. Отдельный приоритетный художественный список находится в SHRON_074_ART_033_HANDOFF.md.
