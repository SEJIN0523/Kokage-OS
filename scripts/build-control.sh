#!/bin/bash
set -euo pipefail
cd "${1:?control source directory}"
read -r -a flags <<< "$(pkg-config --cflags Qt6Widgets)"
read -r -a libs <<< "$(pkg-config --libs Qt6Widgets)"
compiler=(-O2 -std=c++17 -fPIC -fstack-protector-strong -D_FORTIFY_SOURCE=2 -Wall -Wextra)
g++ "${compiler[@]}" "${flags[@]}" -c ../kokage-ui/widgets.cpp -o kokage-widgets.o
ar rcs libkokage-ui.a kokage-widgets.o
g++ -O2 -std=c++17 -fPIE -pie -fstack-protector-strong -D_FORTIFY_SOURCE=2 -Wl,-z,relro,-z,now -Wall -Wextra "${flags[@]}" -I../kokage-ui main.cpp libkokage-ui.a -o kokage-control "${libs[@]}"
