#!/usr/bin/env bash
# experiments.sh - experiments that test the candidate causes of the
# predicted-vs-measured gap (REPORT.md section 6). Starts and stops target.py itself.
# Port 8000 must be free before you run it.
#
#   E1a/E1b  connection burst: 40 users at spawn rate 20 vs 2, with the kernel's
#            listen-queue overflow counter read before and after each run
#   E2       WORKERS=10 at 160 users: does capacity double? (is the semaphore the bottleneck,
#            or the load generator / CPU?) Locust CPU is sampled during the run.
#   E3       1 user, 60 s: per-request overhead over the 50 ms / 200 ms service time
set -euo pipefail
OUT="${OUT:-results/experiments}"
mkdir -p "$OUT"
HOST="http://127.0.0.1:8000"

overflows() {  # TcpExt ListenOverflows from /proc/net/netstat
  awk '/^TcpExt:/ { if (!h) { for (i=1;i<=NF;i++) k[i]=$i; h=1 } else { for (i=1;i<=NF;i++) if (k[i]=="ListenOverflows") print $i } }' /proc/net/netstat
}

start_target() {  # $1 = WORKERS
  WORKERS="$1" python3 target.py > /dev/null 2>&1 &
  TARGET_PID=$!
  for _ in $(seq 20); do curl -s -o /dev/null "$HOST/items" && return; sleep 0.25; done
  echo "target did not start" >&2; exit 1
}

stop_target() { kill "$TARGET_PID" 2>/dev/null || true; wait "$TARGET_PID" 2>/dev/null || true; sleep 2; }

run() {  # name users spawn_rate duration
  local name=$1 users=$2 rate=$3 dur=$4
  local before after
  before=$(overflows)
  locust -f locustfile.py --host "$HOST" --headless --users "$users" --spawn-rate "$rate" \
         --run-time "$dur" --reset-stats --only-summary --loglevel WARNING \
         --csv "$OUT/${name}_u${users}" > "$OUT/${name}_u${users}.log" 2>&1 &
  local lpid=$!
  # sample load-generator CPU every 5 s
  : > "$OUT/${name}_cpu.txt"
  while kill -0 "$lpid" 2>/dev/null; do
    ps -o %cpu= -p "$lpid" >> "$OUT/${name}_cpu.txt" 2>/dev/null || true
    sleep 5
  done
  wait "$lpid" || true
  after=$(overflows)
  echo "$name users=$users spawn_rate=$rate duration=$dur listen_overflows_delta=$((after - before))" | tee -a "$OUT/summary.txt"
}

: > "$OUT/summary.txt"
cp results/env.txt "$OUT/env.txt" 2>/dev/null || true

start_target 5
run E1a_spawn20 40 20 60s
sleep 5
run E1b_spawn2 40 2 60s
sleep 5
run E3_single_user 1 1 60s
stop_target

start_target 10
run E2_workers10 160 20 60s
stop_target

echo "Done. Per-run CSVs and summary.txt in $OUT/"
