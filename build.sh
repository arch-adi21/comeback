#!/bin/sh
# Builds Comeback.app locally. No network, no signing identity needed (ad hoc).
set -eu
cd "$(dirname "$0")"
# Use full Xcode if installed (per command; no system setting is changed).
[ -d /Applications/Xcode.app/Contents/Developer ] && export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer
LOG=$(mktemp)
if ! swift build -c release >"$LOG" 2>&1; then
  sed 's/\x1b\[[0-9;]*m//g' "$LOG" | grep -E 'error:' | cut -c1-300 | head -15
  echo "BUILD FAILED (no app was produced)"
  rm -f "$LOG"; exit 1
fi
rm -f "$LOG"
BIN=$(swift build -c release --show-bin-path)/Comeback
APP=build/Comeback.app
rm -rf "$APP"; mkdir -p "$APP/Contents/MacOS"
cp "$BIN" "$APP/Contents/MacOS/Comeback"
# 3D models made in Blender (Art/out/*.usdz) travel inside the app.
mkdir -p "$APP/Contents/Resources/Models"
for f in Art/out/*.usdz; do case "$(basename "$f")" in dbg_*) continue;; esac; [ -e "$f" ] && cp "$f" "$APP/Contents/Resources/Models/"; done
# still pictures of every model at every tier (Art/tiers, made by Art/render_all.sh)
mkdir -p "$APP/Contents/Resources/Previews"
for f in Art/tiers/*.png; do [ -e "$f" ] && cp "$f" "$APP/Contents/Resources/Previews/"; done
# the generated looks: catalog.json + WebP pictures (Art/catalog/dist, made by Art/lib/merge_catalog.py)
mkdir -p "$APP/Contents/Resources/Looks"
for f in Art/catalog/dist/*; do [ -e "$f" ] && cp "$f" "$APP/Contents/Resources/Looks/"; done
[ -f Art/icon/Comeback.icns ] && cp Art/icon/Comeback.icns "$APP/Contents/Resources/Comeback.icns"
cat > "$APP/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>local.comeback.app</string>
<key>CFBundleName</key><string>Comeback</string>
<key>CFBundleDisplayName</key><string>Comeback</string>
<key>CFBundleExecutable</key><string>Comeback</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleIconFile</key><string>Comeback</string>
<key>CFBundleShortVersionString</key><string>0.4.0</string>
<key>CFBundleVersion</key><string>4</string>
<key>LSApplicationCategoryType</key><string>public.app-category.productivity</string>
<key>NSHumanReadableCopyright</key><string>Comeback. Original art is CC0.</string>
<key>LSMinimumSystemVersion</key><string>14.0</string>
<key>NSCalendarsFullAccessUsageDescription</key><string>Comeback reads only the start and end times of your meetings so it can stay quiet during them.</string>
<key>NSLocationWhenInUseUsageDescription</key><string>Comeback uses your Wi-Fi network name to tell office from home. Location never leaves this Mac.</string>
<key>NSLocationUsageDescription</key><string>Comeback uses your Wi-Fi network name to tell office from home.</string>
<key>LSUIElement</key><true/>
</dict></plist>
PLIST
# A stable identity keeps macOS permissions (Accessibility, Calendar, Location) across rebuilds.
if security find-identity -v -p codesigning | grep -q "Comeback Local Signing"; then
  codesign --force --sign "Comeback Local Signing" --identifier local.comeback.app "$APP" 2>&1 | tail -1
  echo "Signed with: Comeback Local Signing"
else
  codesign --force --sign - "$APP" 2>&1 | tail -1
  echo "Signed ad hoc (permissions reset on every rebuild)"
fi
echo "Built $APP"
