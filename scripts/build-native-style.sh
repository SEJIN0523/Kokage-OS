#!/bin/bash
set -euo pipefail
cd "${1:?native style source directory}"
moc=${MOC:-/usr/lib/qt6/libexec/moc}
"$moc" kokage.cpp -o kokage.moc
read -r -a flags <<< "$(pkg-config --cflags --libs Qt6Widgets)"
xcb=()
if pkg-config --exists xcb; then read -r -a xcb <<< "$(pkg-config --cflags --libs xcb)"; fi
# The style links the UI Kit painters so stock Qt controls match Kokage apps.
g++ -O2 -std=c++17 -fPIC -shared -fvisibility=hidden -I../kokage-ui kokage.cpp ../kokage-ui/kit.cpp -o libkokage.so "${flags[@]}" "${xcb[@]}"
