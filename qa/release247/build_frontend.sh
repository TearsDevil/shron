#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
# Explicit review build, never a deployment/publication permission.
export SHRON_245_ART_PRIVATE=1 SHRON_246_ART_PRIVATE=1 SHRON_245D_ART_PRIVATE=1
export VITE_SHRON246_PRIVATE_ART=1 VITE_SHRON245D_PRIVATE_ART="${SHRON247_ATLAS_PREVIEW:-1}"
node frontend/build/release245Guard.mjs frontend/public/assets qa/art245/manifest.json
node frontend/build/release246Guard.mjs frontend/public/assets qa/art246/manifest.json qa/art245d/manifest.json qa/art247/manifest.json
bash qa/release239/build_frontend.sh
