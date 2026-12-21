# SHR-DEV-139: Pixi scene ownership and 0.7.32 release gate

Production at start: `885029dccbf99040230ffeac665043f19ece825f` (0.7.31), Render `dep-dck59l40916s73cndegg`. This is the rollback point. Roll back to that deploy in Render if post-deploy health or gameplay fails; only the application changes, schema, balance, assets and save format are unchanged. Recheck `/health`, `/ready` and actual client bundle version after deployment or rollback.

## Reproduction and correction

A Canvas regression harness keeps two Pixi apps alive, takes a batch from the shared pool into the survivor, and closes the other app. In Pixi 8.23 the legacy `app.destroy(true, ...)` releases renderer-global resources; the survivor's active batch loses its renderer, and its next render throws the exact `null (reading 'geometry')` exception. The game similarly keeps the map renderer parked while a battle renderer is created and destroyed. This reproduces the failure mechanism behind the four identical messages, whose original run did not retain stacks.

Use the explicit per-app cleanup options instead: remove the canvas, destroy owned children and contexts, and do not release shared renderer pools. The control case uses identical art and draws three frames on the surviving app without an exception. Map callbacks are revoked on disposal; active local image loads are stopped before removing the battle renderer. This is a lifecycle correction, not an exception handler or another performance tuning pass.

CI adds the deterministic browser regression alongside the existing mobile tests. The release acceptance exercises five consecutive game cycles in Chromium at 390×844, checks gameplay revisions, verifies multiple distinct atlas cells were actually sent through Canvas for the enemy in each battle, and requires zero JS exceptions. Production may be released only after the clean run and CI. A native iPhone check is still separate from Chromium.
