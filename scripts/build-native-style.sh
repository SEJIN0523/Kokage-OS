#!/bin/bash
set -euo pipefail
cd "${1:?native style source directory}"
/usr/lib/qt6/libexec/moc kokage.cpp -o kokage.moc
read -r -a flags <<< "$(pkg-config --cflags --libs Qt6Widgets xcb)"
g++ -O2 -std=c++17 -fPIC -shared kokage.cpp -o libkokage.so "${flags[@]}"
