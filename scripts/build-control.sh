#!/bin/bash
set -euo pipefail
cd "${1:?control source directory}"
read -r -a flags <<< "$(pkg-config --cflags --libs Qt6Widgets)"
g++ -O2 -std=c++17 -fPIE -pie -fstack-protector-strong -D_FORTIFY_SOURCE=2 -Wl,-z,relro,-z,now -Wall -Wextra main.cpp -o kokage-control "${flags[@]}"
