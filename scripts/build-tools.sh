#!/bin/bash
# Kokage Capture and Kokage Snap: on-demand Qt Widgets tools linking the UI Kit.
set -euo pipefail
cd "${1:?tools source directory}"
read -r -a flags <<< "$(pkg-config --cflags Qt6Widgets xcb)"
read -r -a libs <<< "$(pkg-config --libs Qt6Widgets xcb)"
compiler=(-O2 -std=c++17 -fPIC -fstack-protector-strong -D_FORTIFY_SOURCE=2 -Wall -Wextra)
g++ "${compiler[@]}" "${flags[@]}" -c ../kokage-ui/widgets.cpp -o kokage-widgets.o
g++ "${compiler[@]}" "${flags[@]}" -c ../kokage-ui/kit.cpp -o kokage-kit.o
ar rcs libkokage-ui.a kokage-widgets.o kokage-kit.o
for tool in capture snap clock; do
    # -fPIC (not -fPIE): Qt built with reduce-relocations needs PIC code for its
    # meta-objects; -pie still gives a position-independent executable.
    g++ "${compiler[@]}" -pie -Wl,-z,relro,-z,now "${flags[@]}" -I../kokage-ui "$tool.cpp" libkokage-ui.a -o "kokage-$tool" "${libs[@]}"
done
