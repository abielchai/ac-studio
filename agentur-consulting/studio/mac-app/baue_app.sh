#!/bin/zsh
# Baut „AC Studio.app“ (eigenes Fenster fürs lokale AC Studio) nach ~/Applications. Aufruf: zsh baue_app.sh [Zielordner]
set -e
D="${0:A:h}"
ZIEL="${1:-$HOME/Applications}"
APP="$ZIEL/AC Studio.app"
PY="${AC_PYTHON:-$HOME/.venvs/ac/bin/python}"
TMP=$(mktemp -d)
mkdir -p "$ZIEL"
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
swiftc -O -o "$APP/Contents/MacOS/AC Studio" "$D/ACStudio.swift" -framework Cocoa -framework WebKit
"$PY" "$D/icon.py" "$TMP/icon.png"
mkdir "$TMP/AppIcon.iconset"
for s in 16 32 128 256 512; do
  sips -z $s $s "$TMP/icon.png" --out "$TMP/AppIcon.iconset/icon_${s}x${s}.png" >/dev/null
  sips -z $((s*2)) $((s*2)) "$TMP/icon.png" --out "$TMP/AppIcon.iconset/icon_${s}x${s}@2x.png" >/dev/null
done
iconutil -c icns "$TMP/AppIcon.iconset" -o "$APP/Contents/Resources/AppIcon.icns"
cat > "$APP/Contents/Info.plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>AC Studio</string>
  <key>CFBundleDisplayName</key><string>AC Studio</string>
  <key>CFBundleIdentifier</key><string>de.agentur-consulting.studio-app</string>
  <key>CFBundleExecutable</key><string>AC Studio</string>
  <key>CFBundleIconFile</key><string>AppIcon</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>1.0</string>
  <key>CFBundleVersion</key><string>1</string>
  <key>LSMinimumSystemVersion</key><string>13.0</string>
  <key>NSHighResolutionCapable</key><true/>
  <key>CFBundleURLTypes</key><array><dict><key>CFBundleURLName</key><string>AC Studio</string><key>CFBundleURLSchemes</key><array><string>acstudio</string></array></dict></array>
  <key>NSAppTransportSecurity</key><dict><key>NSAllowsLocalNetworking</key><true/></dict>
</dict></plist>
EOF
codesign --force --sign - "$APP" >/dev/null 2>&1 || true
rm -rf "$TMP"
touch "$APP"
echo "$APP"
