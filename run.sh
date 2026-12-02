#!/usr/bin/env bash
# run.sh - headless Locust runs at several load levels, one CSV set per level.
#
# Start the target first, in another terminal:   python3 target.py
# Then:                                           ./run.sh
#
# Overridable:  LEVELS="40 80 120 160"  DURATION=60s  SPAWN_RATE=20  OUT=results
#               EXTRA_ARGS="--processes 2"  (passed through to locust)
set -euo pipefail

LEVELS="${LEVELS:-40 80 120 160}"
DURATION="${DURATION:-60s}"
SPAWN_RATE="${SPAWN_RATE:-20}"
OUT="${OUT:-results}"
HOST="http://127.0.0.1:8000"
EXTRA_ARGS="${EXTRA_ARGS:-}"

mkdir -p "$OUT"

# Refuse to run unless the local target answers. Never point this at a host you do not own.
if ! curl -s -o /dev/null "$HOST/items"; then
  echo "Target not reachable at $HOST - start it with: python3 target.py" >&2
  exit 1
fi

# Machine and tool info, recorded with the results
{
  echo "date:     $(date -Iseconds)"
  echo "os:       $(. /etc/os-release 2>/dev/null && echo "$PRETTY_NAME") / $(uname -srm)"
  echo "cpu:      $(lscpu 2>/dev/null | awk -F: '/Model name/ {gsub(/^ +/,"",$2); print $2; exit}')"
  echo "cores:    $(nproc)"
  echo "ram:      $(free -h | awk '/Mem:/ {print $2}')"
  echo "python:   $(python3 --version 2>&1)"
  echo "locust:   $(locust --version 2>&1 | head -1)"
  echo "target:   WORKERS=${WORKERS:-5} WORK_SECONDS=${WORK_SECONDS:-0.05} (as exported to target.py)"
  echo "profile:  levels=[$LEVELS] duration=$DURATION spawn_rate=$SPAWN_RATE extra='$EXTRA_ARGS'"
  echo "note:     Locust and target run on the same machine (127.0.0.1)"
} > "$OUT/env.txt"
cat "$OUT/env.txt"

for users in $LEVELS; do
  echo "=== $users users, $DURATION ==="
  # --reset-stats: statistics restart once all users are spawned, so the
  # stats CSV covers the steady state only (no ramp-up).
  locust -f locustfile.py --host "$HOST" --headless \
         --users "$users" --spawn-rate "$SPAWN_RATE" --run-time "$DURATION" \
         --reset-stats --only-summary --loglevel WARNING \
         --csv "$OUT/u${users}" $EXTRA_ARGS
  sleep 5   # let the target drain between levels
done

echo "Done. CSVs in $OUT/. Build the table with: python3 analyze.py $OUT"
