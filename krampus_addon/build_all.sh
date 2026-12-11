#!/usr/bin/env bash
# Rebuilds the whole Krampus add-on from source: geometry+texture, sounds, packs, validation, archives, previews.
set -euo pipefail
cd "$(dirname "$0")"
python3 tools/build_geo.py out
python3 tools/build_sounds.py out/sounds
python3 tools/build_addon.py
python3 tools/package.py
python3 tools/render.py out/krampus.geo.json out/krampus.png preview_model.png
python3 tools/preview_anims.py preview_animations.png
