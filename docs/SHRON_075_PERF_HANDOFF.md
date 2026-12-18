# SHR-DEV-075 J — paired performance

Reference version: exact 0.6.6 SHA `1fc4b02b8da87cdeff488eb84fb6b5f56c0d5162`, built and run on the same isolated runner as the exact integration candidate. Not a comparison against live Render load or Telegram on hardware. No production pages or saves are needed.

Protocol: signed disposable character, local PG schema, 390×844, four fresh Chromium contexts across each ordered pair/network; normal and 220ms / 192000 down / 96000 up bytes/sec. Initial document and initial cabin are separate metrics. Chest, bag, stairs and bench actions sampled cold and warm, after visible DOM and two RAF. The browser automation adds overhead equally; CSS background decoding is not individually tracked; image decode wait bounded. Portrait is candidate-only and not comparable to an analogous feature on 0.6.6. This harness does not measure battle start. Prior 0.6.6/previous PR measurements do not certify new integrated performance.

Run `qa/shron075_paired_perf.mjs` on two distinct isolated numeric loopback URLs via exact version checkouts and only a fresh local synthetic test DB. `.github/workflows/performance075.yml` is a bounded QA runner, not the long natural workflow. For an isolated new workflow absent from main, use explicitly pinned SHA and exact branch push trigger rather than enabling dispatch on production. No manual publication or deploy permissions.

No measurement can be reported until actual paired CI completes; incomplete samples retain error rows and are not directly comparable with full samples. Physical Telegram iPhone separately.

## Actual result

[CI #50406025712](https://github.com/TearsDevil/shron/actions/runs/50406025712) SUCCESS, [raw paired results](https://github.com/TearsDevil/shron/actions/runs/50406025712/artifacts/17273884985), exact runtime SHA `5ecefff0dc4ae48fbd22fe13a4c1610e62586014`. Medians in milliseconds, runs n=4 per cell.

| Interaction | Local ordinary baseline → target | Slow baseline → target |
|---|---:|---:|
| Document ready | 89.5 → 78.5 | 3556.5 → 3611 |
| First cabin | 415 → 369 | 5900 → 5954 |
| Chest first / repeat | 860.5 → 836.5 / 93 → 93 | 2332 → 2349 / 2326 → 2325.5 |
| Bag first / repeat | 83.5 → 83.5 / 63 → 67 | 1542.5 → 1560 / 1544 → 1544 |
| Stairs down first / repeat | 827 → 834.5 / 100 → 100 | 1327 → 1321 / 833 → 833 |
| Stairs up first / repeat | 860.5 → 868.5 / 852 → 860.5 | 1343.5 → 1094 / 1344 → 1344 |
| Bench first / repeat during that visit | 833 → 833 / 136.5 → 130 | 1350 → 1508 / 827 → 834 |

Portrait did not appear in the benchmark prestate, so no portrait timing was observed; there is no equivalent 0.6.6 portrait dialogue. No battle-start timing. Slow first bench was 158 ms higher (~12%) in this small sample; not proof of generalized regression or improvement. Read the interaction measures as browser UI action to visible state, not server response times. No extra benchmark triggered for subsequent docs/QA or version-label changes.
