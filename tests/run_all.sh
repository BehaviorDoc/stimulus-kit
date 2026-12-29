#!/usr/bin/env bash
# Run from the repo root: bash tests/run_all.sh
# Needs: python3, playwright (pip install playwright && playwright install chromium), pillow.
set -e
python3 tests/make_images.py
python3 -m http.server 8765 >/dev/null 2>&1 & SERVER=$!
trap "kill $SERVER" EXIT
sleep 1
for t in test_skins test_photo_library test_vbmapp_tags test_ipad_offline test_all_pages test_picture_bank test_outcomes test_ablls_tasks test_sync; do echo "== $t"; python3 tests/$t.py; done
