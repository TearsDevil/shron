#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
# Explicit closed review, never a release authorization.
export SHRON_250_ART_PRIVATE=1 VITE_SHRON250_PRIVATE_ART=1
node frontend/build/release254Guard.mjs frontend/public/assets qa/art254/manifest.json
bash qa/release247/build_frontend.sh
