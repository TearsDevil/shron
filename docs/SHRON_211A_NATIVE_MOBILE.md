# SHR-DEV-211A — native client acceptance (isolated)

**Not a physical iPhone test.** Chromium headless, mobile touch viewport (device pixel ratio 1), 320×568, 390×844, 402×874. The stand uses a disposable, freshly migrated PostgreSQL 16 UTF-8 database, loopback-only HTTP/PG, synthetic signed Telegram WebApp data and fake bot credentials. External HTTP is blocked by the browser harness. No production service, real user or data is touched. The server and temporary DB are stopped/deleted even after failure. The archive is private and excludes logs, credentials, database rows, raw art and the repository.

## Result

- Three naturally played Chapter I paths, 35 successful server story commands per viewport (105 total), plus real initial creation and reload. Screenshots cover hero creation, task and dialogue, resources, map, Šišiga encounter, native battle (six actual strikes each) and victory, cellar crafting, equipping the club and continued story, return and first night, Chapter II objective. The old hero persisted unchanged after ordinary reload. No JS exceptions; each screenshot checked no horizontal document overflow.
- 390 owner fixture: authenticated `/owner-reset/status` 200; first confirmation cancelled without POST, second confirmation cancelled after `prepare` without any `confirm` write, phrase gated; one real `POST /owner-reset/confirm` 200 only on explicit final click. New auth showed the same durable character identity with onboarding_step=0 and the customization UI reopened. The disposable synthetic character was actually reset. No actual player was reset. Nonowner 320/402: 404 status and no management affordance.
- Resident settings opens the separate native top-layer tutorial replay; its snapshot captured and closed. The replay itself is implemented/tested by the dedicated tutorial author.
- 390 legacy fixture explicitly seeded as a synthetic female veteran with incompatible old male preset, HP70/stamina25, equipped club. The equipment repair UI displayed neutral unresolved silhouette and only five female options. Selecting herbalist returned 200, actual rig with club in equipment and room, unchanged inventory and onboarding. No JS exceptions. No save/appearance was silently guessed.
- The UI displays server 409 stale preparation reason and returns to deliberate first stage; ambiguous transport/authorization failures reload/re-authenticate rather than retrying the destructive operation. Server authorization remains mandatory; no owner ID in the frontend.

## Reproduction

Build frontend via `npm ci && npm run build` in `frontend/`. From repo root, using isolated Python env with app deps, Alembic and Playwright installed:

```
python qa/owner211a/run_local.py --pg-bin /path/to/pg16/bin --pg-port LOCAL_FREE_PORT --port LOCAL_FREE_PORT --chrome /path/to/chromium --out /private/output --reset
python qa/owner211a/run_local.py --pg-bin /path/to/pg16/bin --pg-port LOCAL_FREE_PORT --port LOCAL_FREE_PORT --chrome /path/to/chromium --out /private/legacy --appearance
```

Different unused ports for HTTP and PostgreSQL. `--width 390` may isolate one target. No production environment, browser session, public push, live Telegram bot or Supabase connection is needed. Production install/real reset/physical iPhone are separate checks.
