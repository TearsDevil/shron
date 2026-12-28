#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
# Closed local equivalent of OCI frontend (no publish/direct use approval).
SHRON_234W_ART_PRIVATE=1 node frontend/build/release234wGuard.mjs frontend/public/assets qa/release234w/private_assets.json
bash qa/release234t/build_frontend.sh
