#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
export SHRON_096_ART_RELEASE=1 VITE_SHRON267_PRIVATE_ART=1 VITE_SHRON275_PRIVATE_ART=1
node frontend/build/release096Guard.mjs frontend/public/assets qa/release096/art-manifest.json
bash qa/release257/build_frontend.sh
