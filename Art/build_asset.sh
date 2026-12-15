#!/bin/sh
# Rebuilds one model end to end:  Art/build_asset.sh hero
#   1) Blender script -> out/<name>.usdz   2) patch translucency   3) per-tier pictures
cd "$(dirname "$0")"
n="$1"; script="src/$n.py"
B=/Applications/Blender.app/Contents/MacOS/Blender
[ -f "$script" ] || { echo "no $script"; exit 1; }
"$B" --factory-startup --background --python "$script" 2>&1 | grep -E "ASSET_OK|Traceback|Error" | cut -c1-140
python3 -I lib/fix_alpha.py "out/$n.usdz"
ASSET=$n "$B" --factory-startup --background --python src/render_tiers.py 2>&1 | grep -E "TIER_RENDERED|Traceback|Error" | tail -1
