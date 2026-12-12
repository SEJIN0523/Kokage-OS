#!/bin/bash
set -euo pipefail
read -r -a flags <<< "$(pkg-config --cflags --libs Qt6Widgets)"
g++ -O2 -std=c++17 -fPIC -Wall -Wextra -I native/kokage-ui native/kokage-style/check.cpp -o native/kokage-style/check-style "${flags[@]}"
plugins=$(mktemp -d)
trap 'rm -rf -- "$plugins"' EXIT
mkdir -p "$plugins/styles"
cp native/kokage-style/libkokage.so "$plugins/styles/"
for scale in 1 2; do
    QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR="$scale" QT_PLUGIN_PATH="$plugins" native/kokage-style/check-style
done
