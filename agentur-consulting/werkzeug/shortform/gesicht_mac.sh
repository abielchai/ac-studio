#!/bin/zsh
# Gesichtsspur für eine Rohdatei: jedes 3. Bild als 960x540-JPG, dann Vision. Aufruf: gesicht_mac.sh roh.mov gesicht.json
set -e
D="${0:A:h}"; BIN="$HOME/Agentur Consulting/YouTube/01 - Reels/arbeit/gesicht_mac"
[ -x "$BIN" ] || swiftc -O "$D/gesicht_mac.swift" -o "$BIN"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
ffmpeg -v error -i "$1" -vf "fps=30000/3003,scale=960:540,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=$T/y.txt" -q:v 3 "$T/%06d.jpg"
grep YAVG "$T/y.txt" | sed 's/.*=//' > "$T/hell.txt"
"$BIN" "$T" "$T/hell.txt" "$2"
