# SIS 4 — Simple performance test

Kenessary Garifulla · 26MD0316 · Software Testing and Debugging · KBTU 2026

> **Only run this against `127.0.0.1`.** A load test is indistinguishable from a
> denial-of-service attack. `run.sh` refuses to start unless the local target answers.

| File | What it is |
|---|---|
| `target.py` | Practice server: env-configurable `WORKERS` / `WORK_SECONDS`, plus `GET /slow` (4× slower, same semaphore) |
| `locustfile.py` | Workload model: `/items` 6, `/items/[id]` 3, `/slow` 1, think time 0.5–1.5 s |
| `PREDICTION.md` | Little's Law prediction, committed before any run |
| `run.sh` | Headless runs at 40/80/120/160 users, 60 s each, CSV per level, machine info |
| `analyze.py` | Builds the results tables from the CSVs (numbers come from code, not by hand) |
| `experiments.sh` | Experiments that explain the predicted-vs-measured gap |
| `REPORT.md` | The report: conditions, requirement, results, prediction gap, conclusion |
| `results/` | Raw Locust CSVs, `env.txt`, `table.md`, `experiments/` |
| `AI_APPENDIX.md` | AI use disclosure |

## Run it from a clean clone

Requires Python 3.10+, `pip`, `curl`, Linux or macOS. Recorded run: Ubuntu 24.04,
Python 3.13.18, Locust 2.48.0, 2 vCPUs (see `results/env.txt`).

```bash
pip install locust            # 2.48.0 used for the recorded results

# Terminal 1 - the target (defaults WORKERS=5 WORK_SECONDS=0.05)
python3 target.py

# Terminal 2 - the load test, then the table
./run.sh                      # ~5 min; writes results/u{N}_*.csv and results/env.txt
python3 analyze.py results    # prints the tables and writes results/table.md
```

Options for `run.sh` (environment variables):

```bash
LEVELS="40 80 120 160" DURATION=60s SPAWN_RATE=20 OUT=results ./run.sh
```

If you start the target with other values, export the same values in the shell that
runs `run.sh`, so that `env.txt` records them.
For example: `WORKERS=10 python3 target.py` and `WORKERS=10 ./run.sh`.

### Experiments (§6 of the report)

Stop `target.py` first. The script starts and stops it itself.

```bash
./experiments.sh              # ~5 min; writes results/experiments/
cat results/experiments/summary.txt
```

`experiments.sh` reads the TCP `ListenOverflows` counter from `/proc/net/netstat`, so
E1 needs Linux. Running `./run.sh` again overwrites `results/`. Use `OUT=` to keep the
recorded run.
