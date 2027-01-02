FROM node:22-slim AS frontend-build

WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
# Legacy asset URLs retain their -private suffix; only approved WebP are tracked.
ENV VITE_WORLD078_PRIVATE_ART=1 \
    VITE_INVENTORY080_PRIVATE_ART=1 \
    VITE_RIDGE078_PRIVATE_ICONS=1 \
    VITE_TRAVEL081_PRIVATE_ART=1 \
    VITE_SHRON_VOICES072=1 \
    VITE_SHRON_BESTIARY084_ART=1 \
    VITE_SHRON_HUNT088_ART=1 \
    VITE_SHRON_MAVKA119=1 \
    VITE_SHRON_LEECH121=1 \
    VITE_SHRON_HUNTER127=1 \
    VITE_SHRON_WOLF133=1 \
    VITE_SHRON_BORDER134=1 \
    VITE_SHRON_GATEKEEPER140=1 \
    VITE_SHRON_BELLRINGER151=1 \
    VITE_SHRON_ART102=1 \
    VITE_SHRON_SHISHIGA154=1 \
    VITE_SHRON_LESHY179=1
ARG SHRON_ASSET_EDGE147
# 228: source-only default; closed art requires an explicit exact approved list.
ARG SHRON_228_ART_RELEASE=1
ARG VITE_FATE201_PRIVATE_ART=1
ARG VITE_SHRON217_PRIVATE_ART=1
ARG VITE_SHRON218_PRIVATE_ART=1
ARG VITE_SHRON219_PRIVATE_ART=1
ARG VITE_SHRON220_PRIVATE_ART=1
ARG VITE_SHRON221_PRIVATE_ART=1
ARG VITE_SHRON225_PRIVATE_ART=1
ARG VITE_SHRON227_PRIVATE_ART=1
COPY qa/release228/publication228.json /tmp/shron-228-art-approval.json
# Closed 233B candidate: explicit local image packaging; no deployment approval.
ARG SHRON_233_ART_PRIVATE=1
COPY qa/road233/packaging.json /tmp/shron-233-private-art.json
ARG SHRON_234T_ART_PRIVATE=1
ARG VITE_SHRON234T_PRIVATE_ART=1
COPY qa/night234t/manifest.json /tmp/shron-234t-private-art.json
ARG SHRON_234W_ART_PRIVATE=0
COPY qa/release234w/private_assets.json /tmp/shron-234w-private-art.json
ARG SHRON_245_ART_PRIVATE=0
COPY qa/art245/manifest.json /tmp/shron-245-private-art.json
ARG SHRON_246_ART_PRIVATE=0
ARG VITE_SHRON246_PRIVATE_ART=0
COPY qa/art246/manifest.json /tmp/shron-246-private-art.json
ARG SHRON_245D_ART_PRIVATE=0
ARG VITE_SHRON245D_PRIVATE_ART=0
COPY qa/art245d/manifest.json /tmp/shron-245d-private-art.json
COPY qa/art247/manifest.json /tmp/shron-247-private-art.json
# SHR-ART-250 closed 254 candidate only, explicit build opt-in.
ARG SHRON_250_ART_PRIVATE=0
ARG VITE_SHRON250_PRIVATE_ART=0
COPY qa/art254/manifest.json /tmp/shron-250-private-art.json
# 257 closed candidate: exact accepted derivatives only.
ARG SHRON_257_ART_PRIVATE=0
ARG VITE_SHRON256_PRIVATE_ART=0
ARG VITE_SHRON257_PRIVATE_ART=0
COPY qa/story257/manifest.json /tmp/shron-257-story-art.json
COPY qa/ui257/manifest.json /tmp/shron-257-ui-art.json
ARG SHRON_096_ART_RELEASE=0
ARG VITE_SHRON267_PRIVATE_ART=0
ARG VITE_SHRON275_PRIVATE_ART=0
COPY qa/release096/art-manifest.json /tmp/shron-096-art.json
COPY qa/art703-reserve/runtime-assets.json /tmp/shron-703-approved.json
COPY qa/art707/runtime-assets.json /tmp/shron-707-approved.json
RUN node build/art710R1Guard.mjs public/assets
RUN node build/art710Guard.mjs public/assets && node build/art711Guard.mjs public/assets && node build/art708Guard.mjs public/assets && node build/art707Guard.mjs public/assets /tmp/shron-707-approved.json && node build/art703Guard.mjs public/assets /tmp/shron-703-approved.json && node build/card681FrameGuard.mjs public/assets && node build/release097WorkshopGuard.mjs public/assets && node build/release097CardGuard.mjs public/assets && node build/release588Guard.mjs public/assets && node build/release096Guard.mjs public/assets /tmp/shron-096-art.json && node build/release257Guard.mjs public/assets /tmp/shron-257-story-art.json /tmp/shron-257-ui-art.json && node build/release254Guard.mjs public/assets /tmp/shron-250-private-art.json && node build/release246Guard.mjs public/assets /tmp/shron-246-private-art.json /tmp/shron-245d-private-art.json /tmp/shron-247-private-art.json && node build/release245Guard.mjs public/assets /tmp/shron-245-private-art.json && node build/release234wGuard.mjs public/assets /tmp/shron-234w-private-art.json && node build/release228Guard.mjs public/assets /tmp/shron-228-art-approval.json && node build/release233Guard.mjs public/assets /tmp/shron-233-private-art.json && node build/release234tGuard.mjs public/assets /tmp/shron-234t-private-art.json && npm run build

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    GAME_DATA_DIR=/app/game_data

# Release 0.8.0 enables the verified rules; a Render environment override
# FIVE_SPARKS153_ENABLED=false disables them without rewriting saves.
ENV FIVE_SPARKS153_ENABLED=true
# Operator may disable new encounters while existing stories remain resumable.
ENV ENABLE_ADVENTURE164=true
# Owner accepted 179B–179E. Explicit Render overrides can stop VIII and
# evacuate ongoing encounters before an application rollback.
ENV ENABLE_LESHY179=true ENABLE_LESHY179_ART_READY=true

WORKDIR /app
COPY backend/app/ ./app/
COPY backend/pyproject.toml ./
RUN pip install --no-cache-dir .
COPY backend/ ./
COPY game_data/ ./game_data/
COPY ops/shron201_custody.sql ops/shron201_fate.sql ops/shron612_storage.sql ./ops/
COPY --from=frontend-build /build/dist/ ./frontend_dist/
COPY qa/shron083_assets_manifest.json qa/verify_shron083_assets.py \
     qa/shron086_assets_manifest.json qa/verify_shron086_assets.py \
     qa/shron091_assets_manifest.json qa/verify_shron091_assets.py \
     qa/verify_wolf133.py qa/verify_border134.py qa/verify_gatekeeper140.py qa/verify_bellringer151.py \
     qa/map154_art_assets.sha256 qa/verify_map154_art.py qa/verify_shishiga154a.py qa/art165_contract.py qa/art070_contract.py /tmp/shron-release-assets/
RUN python /tmp/shron-release-assets/verify_shron083_assets.py --root /app/frontend_dist/assets \
    && python /tmp/shron-release-assets/verify_shron086_assets.py --root /app/frontend_dist/assets \
    && python /tmp/shron-release-assets/verify_shron091_assets.py --root /app/frontend_dist/assets \
    && python /tmp/shron-release-assets/verify_wolf133.py /app/frontend_dist/assets/live133 \
    && python /tmp/shron-release-assets/verify_border134.py /app/frontend_dist/assets/live134 \
    && python /tmp/shron-release-assets/verify_gatekeeper140.py /app/frontend_dist/assets/live140 \
    && python /tmp/shron-release-assets/verify_bellringer151.py /app/frontend_dist/assets/live151 \
    && python /tmp/shron-release-assets/verify_map154_art.py --root /app/frontend_dist/assets/102-private \
    && python /tmp/shron-release-assets/verify_shishiga154a.py /app/frontend_dist/assets/live154 \
    && python /tmp/shron-release-assets/art165_contract.py --root /app/frontend_dist/assets \
    && python /tmp/shron-release-assets/art070_contract.py --root /app/frontend_dist/assets \
    && rm -rf /tmp/shron-release-assets

# Render starts only against an explicitly migrated schema. No automatic re-upgrade after rollback.
CMD ["sh", "-ec", "if [ \"${RENDER:-}\" = true ] || [ -n \"${RENDER_SERVICE_ID:-}\" ] || [ -n \"${CAMPAIGN228_ID:-}\" ] || [ -n \"${CAMPAIGN228_EPOCH:-}\" ] || [ -n \"${CAMPAIGN228_STARTED_AT:-}\" ]; then python -m app.core.release_schema086; else alembic upgrade head; fi; exec uvicorn app.main:app --host 0.0.0.0 --port \"${PORT:-8000}\""]
