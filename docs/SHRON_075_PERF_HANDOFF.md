# SHR-DEV-075 J — paired performance

Reference version: exact 0.6.6 SHA `1fc4b02b8da87cdeff488eb84fb6b5f56c0d5162`, built and run on the same isolated runner as the exact integration candidate. Not a comparison against live Render load or Telegram on hardware. No production pages or saves are needed.

Protocol: signed disposable character, local PG schema, 390×844, four fresh Chromium contexts across each ordered pair/network; normal and 220ms / 192000 down / 96000 up bytes/sec. Initial document and initial cabin are separate metrics. Chest, bag, stairs and bench actions sampled cold and warm, after visible DOM and two RAF. The browser automation adds overhead equally; CSS background decoding is not individually tracked; image decode wait bounded. Portrait is candidate-only and not comparable to an analogous feature on 0.6.6. This harness does not measure battle start. Prior 0.6.6/previous PR measurements do not certify new integrated performance.

Run `qa/shron075_paired_perf.mjs` on two distinct isolated numeric loopback URLs via exact version checkouts and only a fresh local synthetic test DB. `.github/workflows/performance075.yml` is a bounded QA runner, not the long natural workflow. For an isolated new workflow absent from main, use explicitly pinned SHA and exact branch push trigger rather than enabling dispatch on production. No manual publication or deploy permissions.

No measurement can be reported until actual paired CI completes; incomplete samples retain error rows and are not directly comparable with full samples. Physical Telegram iPhone separately.
