#!/bin/bash
set -euo pipefail
cd "${1:?compiled Control Center source directory}"
read -r -a flags <<< "$(pkg-config --cflags Qt6Widgets)"
read -r -a libs <<< "$(pkg-config --libs Qt6Widgets)"
g++ -O2 -std=c++17 -fPIC -Wall -Wextra "${flags[@]}" ../kokage-ui/check.cpp libkokage-ui.a -o check-kit "${libs[@]}"
QT_QPA_PLATFORM=offscreen ./check-kit
