#!/bin/sh
set -eu
export LC_ALL=C SYSTEMD_COLORS=0
agent_pid=$1
user_name=${2:-live}
uid=$(id -u "$user_name")
dir=/run/kokage-ci
printf 'sample\ttotal_kib\tavailable_kib\tpss_kib\tsystem_services\tuser_services\tcpu_total\tcpu_busy\n' > "$dir/metrics.tsv"
for sample in 1 2 3; do
    : > "$dir/pss.tsv"
    for file in /proc/[0-9]*/smaps_rollup; do
        pid=${file#/proc/}; pid=${pid%/smaps_rollup}
        if [ "$pid" = "$$" ] || [ "$pid" = "$agent_pid" ]; then continue; fi
        [ -r "$file" ] || continue
        pss=$(awk '/^Pss:/{print $2}' "$file" 2>/dev/null) || continue
        comm=$(cat "/proc/$pid/comm" 2>/dev/null) || continue
        printf '%s\t%s\n' "$comm" "${pss:-0}" >> "$dir/pss.tsv"
    done
    pss=$(awk '{sum+=$NF}END{print sum+0}' "$dir/pss.tsv")
    available=$(awk '/^MemAvailable:/{print $2}' /proc/meminfo)
    memory_total=$(awk '/^MemTotal:/{print $2}' /proc/meminfo)
    services=$(systemctl list-units --type=service --state=running --no-legend --no-pager | awk '!/kokage-ci/{count++}END{print count+0}')
    user_services=0
    if [ -S "/run/user/$uid/bus" ]; then
        user_services=$(runuser -u "$user_name" -- env XDG_RUNTIME_DIR="/run/user/$uid" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$uid/bus" systemctl --user list-units --type=service --state=running --no-legend --no-pager | wc -l)
    fi
    before=$(awk '/^cpu /{total=0;for(i=2;i<=9;i++)total+=$i;print total, total-$5-$6}' /proc/stat)
    sleep 10
    after=$(awk '/^cpu /{total=0;for(i=2;i<=9;i++)total+=$i;print total, total-$5-$6}' /proc/stat)
    delta=$(printf '%s\n%s\n' "$before" "$after" | awk 'NR==1{t=$1;b=$2}NR==2{print $1-t,$2-b}')
    total=${delta% *}; busy=${delta#* }
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$sample" "$memory_total" "$available" "$pss" "$services" "$user_services" "$total" "$busy" >> "$dir/metrics.tsv"
done
printf 'KOKAGE_METRICS %s\n' "$(base64 -w0 "$dir/metrics.tsv")" > /dev/ttyS0
printf 'KOKAGE_PSS %s\n' "$(base64 -w0 "$dir/pss.tsv")" > /dev/ttyS0
printf 'KOKAGE_DISK %s\n' "$(df -B1 --output=used / | tail -1 | tr -d ' ')" > /dev/ttyS0
# Same breakdown as `kokage-memdiag snapshot` on real hardware, right after the idle samples.
if [ -r /usr/lib/kokage/memdiag.py ]; then
    if python3 -I - > "$dir/memdiag.json" <<'PY'
import json, sys
sys.path.insert(0, "/usr/lib/kokage")
import memdiag as d
m, p, r = d.meminfo(), d.processes(), d.zone_reserve_kib()
print(json.dumps({"meminfo_kib": m, "reserve_kib": r, "breakdown_kib": d.breakdown(m, r),
                  "thp": d.read("/sys/kernel/mm/transparent_hugepage/enabled").strip(),
                  "pss_split_kib": {k: sum(x[k] for x in p) for k in ("anon", "file", "shmem", "thp")},
                  "top": [{k: x[k] for k in ("name", "pss", "anon", "file", "thp")} for x in p[:12]],
                  "gpu": d.gpu(), "swap": d.read("/proc/swaps").strip().splitlines()[1:]}))
PY
    then
        printf 'KOKAGE_MEMDIAG %s\n' "$(base64 -w0 "$dir/memdiag.json")" > /dev/ttyS0
    fi
fi
awk -F ': ' '/^model name/{print $2;exit}' /proc/cpuinfo > "$dir/cpu-model.txt"
printf 'KOKAGE_CPU_MODEL %s\n' "$(base64 -w0 "$dir/cpu-model.txt")" > /dev/ttyS0

if [ "$(cat "$dir/mode")" != baseline ]; then
python3 "$dir/extended-metrics.py" "$user_name"
printf 'KOKAGE_EXTENDED %s\n' "$(base64 -w0 "$dir/extended.json")" > /dev/ttyS0
fi
