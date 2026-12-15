#!/bin/sh
# Builds Comeback.app and zips it for sharing: dist/Comeback.zip
set -eu
cd "$(dirname "$0")"
./build.sh
mkdir -p dist
rm -f dist/Comeback.zip
ditto -c -k --keepParent build/Comeback.app dist/Comeback.zip
# A disk image people can open and drag into Applications
rm -rf dist/dmg dist/Comeback.dmg; mkdir -p dist/dmg
cp -R build/Comeback.app dist/dmg/; ln -s /Applications dist/dmg/Applications
hdiutil create -quiet -volname "Comeback" -srcfolder dist/dmg -ov -format UDZO dist/Comeback.dmg
rm -rf dist/dmg
echo "Packaged dist/Comeback.dmg ($(du -h dist/Comeback.dmg | cut -f1))"
SIZE=$(du -h dist/Comeback.zip | cut -f1)
echo "Packaged dist/Comeback.zip ($SIZE)"
echo "Note: signed with a local certificate, not an Apple Developer ID, so people must right-click > Open once."
echo "To remove that step you need an Apple Developer ID certificate and notarization."
