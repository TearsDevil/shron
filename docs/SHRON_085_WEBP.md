# SHR-DEV-085 — WebP для возможного выпуска

Точный список 26 производных. Подключать только после отдельного разрешения владельца на публикацию и доставку. В PR не добавлены файлы изображений; текущий публичный образ сохраняет старую доступную графику. При разрешённом выпуске нужен флаг `VITE_SHRON_BESTIARY084_ART=1` **при сборке клиента** и отдельная проверка штатного Docker-образа. Локальная команда `qa/stage_bestiary084_private.py` принимает приватный архив v2, проверяет контрольные суммы и исключает резервные материалы. Ни 11 концептов трофеев, ни портрет Хорта не поставляются клиенту. Боевые портреты двух боссов и изображения настоящих трофеев уже есть в текущих ресурсах.

| Файл в каталоге assets | Байт | SHA-256 |
|---|---:|---|
| `bestiary084-private/01_bestiary_book_closed.webp` | 87940 | `4fe0890782f30f19c121f359abc8c24f4c12e2d03cd7ac02253d5e550e42c1a3` |
| `bestiary084-private/02_bestiary_book_open.webp` | 31306 | `e7c688a8390be98df361111ce2744fc83ebeeec393b4a58d8859053c5bd31cbf` |
| `bestiary084-private/03_bestiary_page_vertical_9x16.webp` | 60616 | `50f1c5e89eb81f93cbaf673d7732299761003f41e7db3b0f7330a0753c3cda89` |
| `bestiary084-private/04_bestiary_enemy_frame.webp` | 12270 | `8f5ddeed095e9ebe33654a6eb8ac4ca0f63c363cbfe5c6d3b756b426290cacc6` |
| `bestiary084-private/05_bestiary_unknown_silhouette.webp` | 57090 | `c1ca5502d46732ab2d2ca9725e791d6786d5393a8d7b50db0832ed6631ab6f06` |
| `bestiary084-private/06_bestiary_studied_wax_seal.webp` | 15590 | `2f3b0442647f96ce76aac36ec6165c6434dfad7d7a5bb43a6be63df861ff0baf` |
| `bestiary084-private/07_bestiary_red_bookmark.webp` | 10020 | `6eb088703fd952d0a7c09b3b5f5d85aba8acd8e2809a41be3c350e801b573121` |
| `bestiary084-private/08_bestiary_page_next_button.webp` | 18796 | `a4607ee27c62b10b90669cb5212d4eb92e4fcb3e3ca79dbf2221fbe313ce0f91` |
| `bestiary084-private/09_bestiary_page_prev_button.webp` | 24850 | `8f15c7dc62685cabbf7346b5ef5448b987b133e117874ff273af9625e263a383` |
| `bestiary084-private/10_bestiary_unique_trophy_frame.webp` | 10310 | `444332653ae90bae51b4177e2b7e3f7bdcb4801041775f363f116bf2667bc250` |
| `bestiary084-private/encounter_bolotnik.webp` | 89102 | `677e9e8f6e0a4176cc1036239502de2eb60f18d7e028320d3355fb5a4c8a502f` |
| `bestiary084-private/encounter_frost_wanderer.webp` | 72894 | `ec7e68a8a17136aa5e2c4ee233a9a96cd04904793a5cdaab3118fd536076a2d7` |
| `bestiary084-private/encounter_lost_watchman.webp` | 72806 | `c05eadd091e8719dafbc18f004c6ffef9819d504257f4207765812e53c9296be` |
| `bestiary084-private/encounter_mavka.webp` | 81714 | `9173818972f265e558f8c2855276cfb2890841bcd99c97726337916a2f1a3fe4` |
| `bestiary084-private/encounter_pilot_leech.webp` | 58176 | `e957296b5a3680e70f6fb3d80d1d84d5c1f1a21de28db45036e7a4a4ccb5241b` |
| `bestiary084-private/encounter_pilot_marsh_hunter.webp` | 74658 | `4343d5f766d657749f0725dcae9bae7066a656b947fbf76d56b4a9247fac4225` |
| `bestiary084-private/encounter_ridge_foe_raven.webp` | 92216 | `8bae7eb51a1faf87fd3df089b4eb3805339b102c52317d0cdaedd58e196a5c73` |
| `bestiary084-private/encounter_ridge_foe_stone_guard.webp` | 112264 | `0ada484afc5ba63abf087cdd16f7b0cfc57506433169f86fd7dae874420acbd7` |
| `bestiary084-private/encounter_ridge_foe_wolf.webp` | 97078 | `0be31536b0d6a04609ee3bb3b577ee7fdf03333992577abd26c9f993af31ffa6` |
| `bestiary084-private/encounter_shishiga.webp` | 91576 | `fa8d97820b765cfbc89f1bb96889f9764faf2dd25393b9119ab24628791146e6` |
| `outcome084-private/outcome_defeat.webp` | 75682 | `106861d372dbb4139f8e54a990c8052e568a4e95d17f5ebd3ac32587172bb277` |
| `outcome084-private/outcome_rare_trophy.webp` | 63414 | `9d6cb55fdc690b77fdfab4e2b6b64402f549ea21bc76003c7f08645e41e50cec` |
| `outcome084-private/outcome_retreat.webp` | 75952 | `11908abc33d320e8ed7730b60caae8a31fb4169b5cb55bab26d49006d5fc3baa` |
| `outcome084-private/outcome_return_home.webp` | 83432 | `90bf3f3076de37eb44a4036128a9c24f4ea3113686379398ecc3b3c69b2bcecd` |
| `outcome084-private/outcome_victory_mire.webp` | 99236 | `06f3d6b9e481ab698d370245d4678391b44ff4363831047aadbe3d1710024a4a` |
| `outcome084-private/outcome_victory_ridge.webp` | 68034 | `72b363975b4c93b5cf35fbc9d3f0c2f048a85ceac2e10c7a9453c0e1442b9c08` |

Всего: 1,637,022 байт.
