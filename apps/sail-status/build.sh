#!/bin/bash
# Builds and signs build/SAIL Status.app. ./build.sh install also copies it to ~/Applications and starts it.
set -euo pipefail
cd "$(dirname "$0")"
swift build -c release
app="build/SAIL Status.app"
rm -rf "$app"; mkdir -p "$app/Contents/MacOS"
cp .build/release/SailStatus "$app/Contents/MacOS/SailStatus"
cat > "$app/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleIdentifier</key><string>be.nauta.sail-status</string>
  <key>CFBundleName</key><string>SAIL Status</string>
  <key>CFBundleExecutable</key><string>SailStatus</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>0.1.0</string>
  <key>CFBundleVersion</key><string>1</string>
  <key>LSMinimumSystemVersion</key><string>15.0</string>
  <key>LSUIElement</key><true/>
</dict></plist>
PLIST
cert="Barry Local Code Signing"
if security find-identity -p codesigning | grep -q "\"$cert\""; then sign="$cert"; else sign="-"; fi
codesign --force --options runtime -s "$sign" "$app"
echo "built $app (signed: $sign)"
if [ "${1:-}" = "install" ]; then
  mkdir -p ~/Applications
  pkill -x SailStatus 2>/dev/null || true
  rm -rf ~/Applications/"SAIL Status.app"; cp -R "$app" ~/Applications/
  open ~/Applications/"SAIL Status.app"
  echo "installed and started ~/Applications/SAIL Status.app"
fi
