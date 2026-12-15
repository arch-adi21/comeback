#!/bin/sh
# Re-renders the per-tier pictures for every exported model. Run after changing any model.
cd "$(dirname "$0")"
B=/Applications/Blender.app/Contents/MacOS/Blender
for f in out/*.usdz; do
  n=$(basename "$f" .usdz)
  case "$n" in dbg_*) continue;; esac
  echo "rendering $n"
  ASSET=$n "$B" --factory-startup --background --python src/render_tiers.py 2>&1 | grep -E "TIER_RENDERED|Error|Traceback" | tail -1
done
echo "ALL_DONE"
