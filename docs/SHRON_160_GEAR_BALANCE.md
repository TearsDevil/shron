# SHR-DEV-160 — equipment truth (0.8.9)

## Findings and scope
Production baseline 0a6a3cc (0.8.8): the native Mire melee damage base survived removal or breakage of the actual weapon; guard always used the same reduction without a shield. Ridge chapter combat used only a tiny style bonus and ignored real physical armor and its wear. Ridge hunt gave a static up-to-three armor points, with no piece wear. Cooperative combat had phantom baseline attacks and weapon wear without an actual weapon. The independently signed baseline playthrough also won a follow-up hunt with a broken weapon.

New modern encounters snapshot gear in a new revision. Actual equipment, quality, damage stat and durability govern the hit; unarmed and broken gear use the same reduced power. Physical armor and shield protection depend on actual remaining piece condition. Guard remains useful without a shield, but a real shield improves it. Ward-specific resistance, stamina saving and wear reduction are bounded and apply only while serviceable. No arbitrary gear-score gate, enemy HP increase, or random penalty. An exhausted Ridge encounter with a survivor now retreats instead of treating time as defeat; actual lethal damage still follows existing Five Sparks. Training remains unchanged. Existing chapter attempts pin their revision when departing; hunts pin it at start (the separate catalogue commit adds the hunt marker); active snapshots never acquire revised math retroactively. A cooperative hero carries the same pinned revision as their own chapter attempt. Legacy automatic night raids / communal siege are not in this modern encounter release; their distinct power resolver still merits a separate measured check.

Rollout switch ENABLE_GEAR160 defaults false. It is read at new departure, and /health exposes gear160. The separate catalogue switch is ENABLE_EQUIPMENT160. Disable for subsequent starts without rewriting active fights. No DB migration. home/prepare/tracks views expose advisory gearWarnings (craft/repair, canonical recipeCode, optional physical itemId), not a route gate.

## Model (not live telemetry)
Run from checkout root:
`GAME_DATA_DIR=$PWD/game_data PYTHONPATH=$PWD/backend python qa/gear160_balance.py qa/gear160_balance.csv`.
The script pairs 12 deterministic seeds for 8 loadouts × 15 encounters × 2 policies × 2 rule revisions = 5,760 encounter runs. The 15 encounters are Mire Bog / Gatekeeper, Ridge Wolf / Bellringer, all nine actual hunt foe profiles and two co-op enemies. Full 100 HP, engine stamina cap, 3 field wraps where selectable, shelter route; duo 76 HP/56 stamina and one aid item each. This is intentionally a favorable isolated scenario, not 30-day campaign or player telemetry. Tactical reads intent and chooses available counter/defense/aid; blind repeatedly attacks (guard if needed). New variants use the exact catalog stats, stored by canonical base identity; quality 30 starting, 65 medium, 80 rare, 95 top. Average turns include terminated retreats; HP is median for wins. Complete results in CSV. No actual player records were accessed.

| Kit | Solo Gatekeeper tactical old/new (12) | Bellringer tactical old/new (12) | Duo Gatekeeper blind old/new (12) | Duo Gatekeeper tactical old/new (12) | All-hunt blind old/new (108) |
|---|---:|---:|---:|---:|---:|
| Naked | 11/0 | 12/0 | 0/0 | 7/0 | 60/12 |
| Completely broken | 4/0 | 12/0 | 0/0 | 5/0 | 60/12 |
| Base club+lapti | 12/12 | 12/12 | 1/0 | 9/9 | 60/60 |
| Medium | 12/12 | 12/12 | 8/8 | 12/12 | 60/60 |
| Rare | 12/12 | 12/12 | 9/9 | 12/12 | 72/84 |
| Top | 12/12 | 12/12 | 8/9 | 12/12 | 84/84 |

Naked tactical Bog remains winnable only with very narrow margin in this full-health model (median 64→2 HP, 8→23 turns). Bellringer's unarmed blows against armor are particularly weak; no automatic loss of life for retreat at the existing turn budget. Medium and better solo boss kits still win frequently under full starting meters and stocked medicine; real gear now matters, but late-game difficulty merits monitoring and wounded-state trials before further tuning. Medium duo blind still has fewer wins than coordinated, no guaranteed victory. A separate 64-seed solo Gatekeeper sensitivity used club/lapti Q30 and three field wraps; 63/64 tactical victories before and after, while the old heavy-spam-with-dodge policy fell from 64/64 to 37/64. This is a trajectory check, not a promise of victory.

## Checks
57 tests passed, 4 skipped without disposable database, 33 subtests passed. The six added pure tests exercise empty/broken/usable/worn weapons, physical armor and shield, bounded traits, Ridge story/hunt wear, independent coop wear, and exact old snapshot behavior. Signed natural gameplay and browser checks are part of integrated release acceptance, not represented by these model numbers. Physical iPhone not tested here.
