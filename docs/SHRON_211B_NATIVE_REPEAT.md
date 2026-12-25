# SHR-DEV-211B — targeted native mobile reset acceptance

Private/local acceptance only. Client source 0.8.46 plus 211B UI commits `29d3d99`, `24f1b3f`, `b49a886`; backend runtime/SQL byte-identical to sibling checkpoint `d503bab05b2f02f48394eb4cdcb3a11bf3af6d3d`. Build/TypeScript PASS. Chromium with mobile touch viewports, DPR1; physical iPhone and Telegram WebView **not** tested.

Fresh, disposable PostgreSQL16 UTF-8, bound loopback, both private archive schemas and both owner flags; synthetic owner row provisioned with normal `HutService` before startup (required by readiness), independent mock Telegram bot and signed initData. No actual player, live bot, Production, public/published assets, or working database. External browser traffic blocked. Playwright forwards actual upstream confirmation response unchanged, capturing receipt before the intentional document reload invalidates the response handle.

## Results

- One synthetic owner completes three distinct native customization + first approach actions, then three successful repeat resets: 320×568, 390×844, 402×874. Every successful confirmation is real HTTP 200, with distinct backup ID and ordinal (1, 2, 3); rapid double button events still produced only one successful POST per generation. No fake reset response; backend dedicated tests cover actual archive persistence and restoration.
- First confirmation cancellation: no POST. Second confirmation cancellation: preparation only, no confirm. Phrase gates submission. A real valid second-tab state-changing command after prepare caused confirm HTTP 409, reason shown and a new prepare required. Error and confirmations scroll into view even on 320px. The stale attempt created no generation, and the next valid confirmation succeeded.
- Fresh signed auth after each successful reset returned a new bearer, same character ID, onboarding_step=0, fresh customization; visible archive count increased to 1/2/3 and reset remained enabled. Ordinary signed nonowner received status404 and no affordance. Zero JavaScript exceptions, no horizontal document overflow in screenshots. Local DB and server shut down and removed.
- `repeatEnabled` is server-controlled; inactive flag retains accurate existing one-time warning. No owner identity embedded in frontend. No automatic retry for ambiguous response; fresh auth only. A 409 returns to preparation with visible server detail. Module-wide confirmation lock survives settings remount and remains held until document reload when commit result is success or ambiguous.

Reproduce using isolated environment and built frontend from repository root (PG and HTTP ports must be separate, unused local ports):

```
python qa/owner211a/run_local.py --pg-bin /path/to/pg16/bin --pg-port LOCAL_PG_PORT --port LOCAL_HTTP_PORT --chrome /path/to/chromium --out /private/output --reset --repeat
```

Proof archive: 16 actual UI PNG and JSON report, no DB rows, credentials, raw art or logs. Backend archive tests and readiness are separate from this client evidence.
