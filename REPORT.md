# SIS 4 — Simple performance test

**Kenessary Garifulla** · ID 26MD0316 · Software Testing and Debugging · KBTU 2026

The prediction was committed before any run (`git log`, commit *"Add target, workload
model and prediction (before any run)"*) and is in [`PREDICTION.md`](PREDICTION.md),
unchanged. Every number below was produced by `analyze.py` from the CSVs in `results/`;
none were typed in by hand or by a model.

---

## 0. Test conditions

| | |
|---|---|
| Machine | Cloud Linux VM, Intel Xeon @ 2.10 GHz, **2 vCPUs**, 7.8 GiB RAM |
| OS / tools | Ubuntu 24.04.5 LTS (kernel 6.18), Python 3.13.18, Locust 2.48.0 |
| Topology | Target and Locust on the **same machine**, `127.0.0.1:8000`, one Locust process |
| Target config | `WORKERS=5`, `WORK_SECONDS=0.05` (defaults); `/slow` = 4 × 0.05 = 0.20 s |
| Data | Static JSON responses, 29–33 bytes, no database or disk, nothing cached |
| Load profile | Closed model, 4 levels: 40 / 80 / 120 / 160 users, spawn rate 20 users/s, 60 s per level, `--reset-stats` after spawn, 5 s gap between levels |
| Steady-state window | Throughput counted from 10 s after all users are running to the end of the run (42–47 s per level) |
| Date | 2026-12-02 (`results/env.txt`) |

## 1. Target and what I changed

Base: the Week 12 `target.py`. Changes:

1. `WORKERS` and `WORK_SECONDS` are read from environment variables (defaults 5 and 0.05), so experiments can change capacity without editing code.
2. New `GET /slow` endpoint takes `4 × WORK_SECONDS` (0.20 s) and goes through **the same semaphore** as every other endpoint, so a slow request occupies a worker that fast requests need.
3. Nothing else changed. In particular the startup banner still prints `WORKERS / WORK_SECONDS` = 100 req/s, which is **not** this workload's capacity once `/slow` is in the mix (see §6).

## 2. Workload model

| Operation | Locust name | Weight | Share | Service time |
|---|---|---|---|---|
| List items | `GET /items` | 6 | 60 % | 50 ms |
| View one item | `GET /items/[id]` | 3 | 30 % | 50 ms |
| Expensive operation | `GET /slow` | 1 | 10 % | 200 ms |

Think time: uniform 0.5–1.5 s (mean 1.0 s) between a user's requests.

**Where the mix came from:** assumed, because there are no analytics for this system. I
kept the handout's list-heavy browsing pattern (2 list views per detail view instead of
7:3), and gave the expensive endpoint 10 % as a stand-in for something like a search.
Measured shares matched closely, for example 2466 / 1203 / 401 requests (60.6 / 29.6 /
9.9 %) at 160 users.

## 3. Performance requirement

> With **80 concurrent users** on **the mixed browse workload above** (`/items`,
> `/items/[id]`, `/slow` at 6:3:1, think time 0.5–1.5 s): **p95 under 300 ms**, **p99
> under 500 ms**, **error rate under 1 %**, sustained for **60 s**, on **a 2-vCPU Linux VM
> with Locust co-located on 127.0.0.1**, with **static in-memory responses (29–33-byte
> JSON, no database)**.

80 users is an assumed peak concurrency, chosen without analytics. It sits just under
the predicted knee of about 82 users, so it tests the system close to its limit.

## 4. Load test

- `locustfile.py`: the workload above, with `name=` grouping.
- `run.sh`: four headless runs, one CSV set per level, machine info saved to `results/env.txt`.
- `analyze.py`: builds the tables below from `results/u*_stats.csv` (percentiles,
  counts) and `results/u*_stats_history.csv` (steady-state throughput).

## 5. Results

**Offered load** = N / (Z + W_low), the request rate N users would generate if the server
never queued (Z = 1.0 s, W_low = 80 ms, the measured mean response time at 40 users).
This is not the 65 ms used in PREDICTION.md: the 40-user mean includes the ramp-up
artefact explained in §6, so this column runs about 1.5 % below the predicted offered load
(74.0 vs 75.1 req/s at 80 users).
**Throughput** is what the server actually completed in the steady-state window.

### Aggregated

| Users | Offered load (req/s) | Throughput (req/s) | p50 (ms) | p95 (ms) | p99 (ms) | Mean (ms) | Requests | Error rate |
|---|---|---|---|---|---|---|---|---|
| 40 | 37.0 | 37.5 | 52 | 200 | 1100 * | 80 | 2209 | 0.00 % |
| 80 | 74.0 | 71.6 | 97 | 250 | 340 | 123 | 4087 | 0.00 % |
| 120 | 111.1 | 75.3 | 570 | 790 | 1100 | 577 | 4180 | 0.00 % |
| 160 | 148.1 | 77.4 | 1100 | 1400 | 2100 | 1087 | 4070 | 0.00 % |

\* At 40 users, p99 comes from a ramp-up artefact: TCP connections dropped by the
listen queue and retried after 1 s. Experiment E1 (§6) confirms this. A repeat with a
gentler ramp gives p99 = 210 ms.

### Per endpoint

| Users | Endpoint | p50 | p95 | p99 | Error rate |
|---|---|---|---|---|---|
| 40 | `/items` | 52 | 75 | 1100 * | 0 % |
| 40 | `/items/[id]` | 52 | 72 | 1100 * | 0 % |
| 40 | `/slow` | 201 | 220 | 260 | 0 % |
| 80 | `/items` | 91 | 210 | 280 | 0 % |
| 80 | `/items/[id]` | 89 | 200 | 250 | 0 % |
| 80 | `/slow` | 240 | 370 | 490 | 0 % |
| 120 | `/items` | 560 | 750 | 1100 | 0 % |
| 120 | `/items/[id]` | 560 | 750 | 1100 | 0 % |
| 120 | `/slow` | 710 | 910 | 1500 | 0 % |
| 160 | `/items` | 1000 | 1400 | 2000 | 0 % |
| 160 | `/items/[id]` | 1100 | 1300 | 2000 | 0 % |
| 160 | `/slow` | 1200 | 1500 | 2100 | 0 % |

All values are in ms. Locust rounds percentiles above 100 ms to 2 significant figures,
so 1100 means 1050–1149 ms. Each percentile comes from its own run. Nothing is averaged
across runs or endpoints. The full table, with request counts and maximums, is in
`results/table.md`.

### Requirement verdict

At 80 users: p95 **250 ms < 300**, p99 **340 ms < 500**, errors **0 % < 1 %**, over 60 s.
**PASS** under the stated conditions, on **one** 60 s run. No repeat run was made at 80
users, so run-to-run variance at this level is unknown. At 40 users, a repeat (E1a) gave
p99 230 ms against 1100 ms in the main run, so single-run tail percentiles are fragile.
The margin is thin: `/slow` alone has p95 370 ms
and p99 490 ms, so a requirement written per endpoint would only just pass at p99.

## 6. Prediction against measurement

| Quantity | Predicted (PREDICTION.md) | Measured | Verdict |
|---|---|---|---|
| Capacity | 76.9 req/s | 75.3 (120 users), 77.4 (160 users) | Right, within about 2 % |
| Per-user rate at low load | 0.939 req/s | 37.5 / 40 = 0.94 req/s | Right |
| Knee | ≈ 82 users | Between 80 and 120 users (not resolvable more finely with these 4 levels) | Consistent |
| Mean response time at 120 / 160 users | 0.56 s / 1.08 s | 0.577 s / 1.087 s | Right |
| p95 at 40 users | ≈ 200 ms (the `/slow` 10 %) | 200 ms | Right |
| Error rate | 0 % | 0 % at every level | Right |
| Requirement at 80 users | Borderline, likely **FAIL** | **PASS** (p95 250 ms) | **Wrong** |
| p99 at 40 users | Not predicted | 1100 ms | **Missed** |

### Where I was wrong, and why

**1. I predicted 80 users would be at about 98 % utilisation and fail the p95 target. It
was about 93 % and passed.** I computed utilisation from offered load at the *low-load*
response time (80 × 0.939 = 75.1 req/s). But this is a **closed** system: each virtual
user waits for its response before thinking again. When queueing raises W, each user
sends less often. Little's Law with the measured W gives 80 / (1.0 + 0.1226) = 71.3 req/s,
and the measured throughput was 71.6. So utilisation was 71.6 / 76.9 ≈ 93 %, not 98 %.
Queueing theory predicts that waiting time grows sharply as utilisation approaches
100 %. The data shows it: p50 is 97 ms at 80 users and 570 ms at 120. That is why the
same requirement can pass at 93 % and fail at 98 %. A closed-loop generator throttles itself near the knee. An open-arrival test
(users arriving at a fixed rate regardless of response time) could fail the same
requirement.

**2. I did not predict the 1.1 s p99 at 40 users.** The cause is in Python's
`socketserver`: the listen backlog (`request_queue_size`) is **5**. Spawning 20 users per
second opens new TCP connections faster than the accept loop drains them. Dropped SYNs
are retried by the client kernel after **1 s**, and the requests that opened those
connections finished just after `--reset-stats`, so they were counted. The experiments
below confirm it.

### Why measured capacity sits so close to theoretical here

The handout expects measured capacity slightly below theoretical. I list the candidate
causes and test each one:

| Candidate cause | Experiment | Result | Conclusion |
|---|---|---|---|
| HTTP and client overhead inflates per-request time | **E3**: 1 user, 60 s, no contention | `/items` mean 52.5 ms vs 50; `/items/[id]` 52.2 vs 50; `/slow` 202.1 vs 200 | About 2 ms per request. E3 cannot tell how much of it is inside the semaphore. If none of it is, capacity is 76.9 req/s. If all of it is, S = 0.6×52.5 + 0.3×52.2 + 0.1×202.1 = 67.4 ms and capacity = 5 / 0.0674 ≈ 74.2 req/s. Measured 75.3 falls in that range. 77.4 is 0.5 above the theoretical maximum, within the ±2 % window error (last row). Overhead explains at most about 3.5 %. |
| Load generator on the same 2-vCPU machine caps throughput | **E2**: `WORKERS=10`, 160 users | 145.3 req/s steady-state (Locust process ≈ 15 % of one core, averaged over the run with `ps`) | **Ruled out** at this load. The same generator on the same machine sustains about 1.9× the measured capacity (145.3 / 77.4 = 1.88, 145.3 / 75.3 = 1.93), so the 77 req/s ceiling is the semaphore, not Locust or the CPU. |
| Connection setup bursts (listen backlog 5) | **E1a/E1b**: 40 users, spawn rate 20 vs 2, kernel `ListenOverflows` counter read before and after | Spawn 20: **26 overflows**, max 1306 ms. Spawn 2: **0 overflows**, max 265 ms, p99 210 ms | **Confirmed** as the cause of the 1.1 s tail. It affects latency during ramp-up, not steady-state capacity. |
| Random mix (`/slow` share varies) | Compare measured shares | `/slow` was 9.7–10.3 % per run | Moves capacity by about ±0.6 req/s: per-run capacity 5 / S is 76.3 at 120 users (10.3 % /slow, measured 75.3) and 77.2 at 160 users (9.85 % /slow, measured 77.4). Explains part of the 75.3 vs 77.4 difference. |
| Measurement resolution | — | History timestamps are whole seconds, window 42–47 s | ±1 s on the window ≈ ±2 % on throughput, so 77.4 (> 76.9 theoretical) is within error. |

The work here is `time.sleep`, which uses almost no CPU, so the GIL and thread
scheduling cost very little. In a CPU-bound server the gap would be much larger.

Experiment data: `results/experiments/` (`summary.txt`, CSVs, Locust CPU samples).
Script: `experiments.sh`.

## 7. Conclusion

**The knee is between 80 and 120 users, at about 82 users by Little's Law (capacity ≈
77 req/s).** From 80 to 160 users (2×), throughput went from 71.6 to only 77.4 req/s
(+8 %), while p50 rose from 97 ms to 1100 ms (11×). Beyond 80 users, every added user
only adds queueing.

If this were a real system, I would investigate next:

1. **The `/slow` endpoint.** It is 10 % of requests but takes 0.02 / 0.065 ≈ **31 % of
   worker time**, and it holds workers that fast requests are waiting for. Options:
   optimise it, cache it, or give it its own pool so it cannot starve `/items`.
2. **The real equivalent of `WORKERS`** (thread pool, DB connection pool). E2 shows
   doubling workers raised throughput to 145.3 req/s, about 1.9× the measured capacity (145.3 / 77.4 = 1.88, 145.3 / 75.3 = 1.93). 160 users was
   still below the new knee (≈ 164 users), so this is a lower bound, not a measured
   capacity. While the work is waiting rather than CPU, the pool size is the limit. In a real system I would find out whether the pool or the resource behind it
   (CPU, database) runs out first, before raising the pool size.
3. **The listen backlog.** Raise `request_queue_size` (or use a production server). A
   reconnect storm after a deploy would otherwise give users 1 s+ stalls even at low
   load.
4. **An open-arrival test** at the same request rate (≈ 72–75 req/s, arrivals independent
   of response time), to check whether the requirement still holds without the closed
   loop's self-throttling.

## Appendix

AI use disclosure: [`AI_APPENDIX.md`](AI_APPENDIX.md).
