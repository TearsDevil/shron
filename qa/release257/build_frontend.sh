#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
# Private local review build; no publication permission.
export SHRON_257_ART_PRIVATE=1 VITE_SHRON256_PRIVATE_ART=1 VITE_SHRON257_PRIVATE_ART=1
node frontend/build/release257Guard.mjs frontend/public/assets qa/story257/manifest.json qa/ui257/manifest.json
bash qa/release254/build_frontend.sh
