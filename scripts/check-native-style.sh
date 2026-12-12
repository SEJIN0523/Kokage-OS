#!/bin/bash
set -euo pipefail
read -r -a flags <<< "$(pkg-config --cflags --libs Qt6Widgets)"
g++ -O2 -std=c++17 -fPIC -Wall -Wextra -I native/kokage-ui native/kokage-style/check.cpp -o native/kokage-style/check-style "${flags[@]}"
plugins=$(mktemp -d)
trap 'rm -rf -- "$plugins"' EXIT
mkdir -p "$plugins/styles"
cp native/kokage-style/libkokage.so "$plugins/styles/"
for scale in 1 2; do
    pixels=1440x900
    if [ "$scale" = 2 ]; then pixels=2880x1800; fi
    HOME="$plugins/home" XDG_CONFIG_HOME="$plugins/home/.config" QT_QPA_PLATFORM=xcb QT_SCALE_FACTOR="$scale" QT_PLUGIN_PATH="$plugins" \
        xvfb-run -a -s "-screen 0 ${pixels}x24" native/kokage-style/check-style
done
