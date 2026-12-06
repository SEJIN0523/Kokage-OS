#!/bin/sh
set -eu
output=$(/opt/kokage-ci/xrandr --query | awk '/ connected/{print $1;exit}')
test -n "$output"
exec /opt/kokage-ci/xrandr --output "$output" --mode 1920x1200
