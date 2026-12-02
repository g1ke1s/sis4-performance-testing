# AI appendix — SIS 4

AI policy for this assignment: Level 1 (allowed, with disclosure).
Model used: Claude (Anthropic).

How I used it: AI wrote code and checked my reasoning. Every number in REPORT.md comes
from `analyze.py`, which reads the Locust CSVs. No model typed in or summarised a result
number. Because the handout warns that models read percentile data badly, the analysis
script never averages percentiles across runs or endpoints. Every percentile in the
report is a single run's own CSV value.

Raw outputs that are code are the files in this repository, at the commit where each
first appears (`git log`). Text outputs are copied below.

---

## Prompt 1 — Target

```
Modify this target.py for a local load test (127.0.0.1 only). Keep WORKERS/WORK_SECONDS
configurable via env vars, and add a GET /slow endpoint that takes 4x longer than the
others and shares the same semaphore. Don't change anything else. Explain each change
in one line so I can list it in my report.
```

**Output:** `target.py`, plus:

- `WORKERS` and `WORK_SECONDS` now read from environment variables, with the original values (5, 0.05) as defaults.
- Added `SLOW_FACTOR = 4`. `GET /slow` sleeps `WORK_SECONDS * SLOW_FACTOR` (0.20 s).
- The `/slow` branch is inside the existing `with gate:` block, so it uses the same semaphore as every other path.
- The bind address (`127.0.0.1`), port, handler logic and startup banner are unchanged. The banner still prints `WORKERS / WORK_SECONDS`, which ignores `/slow`.

## Prompt 2 — Workload model → locustfile

```
My workload model: GET /items weight 6, GET /items/[id] weight 3, GET /slow weight 1;
think time uniform 0.5–1.5 s; the mix is assumed (no analytics): the handout's
list-heavy browsing ratio, with 10 % given to the slow endpoint. Write a locustfile
that implements exactly this, using name= grouping. Don't invent extra tasks or change
my weights.
```

**Output:** `locustfile.py`. Three tasks with weights 6/3/1, `wait_time = between(0.5, 1.5)`,
and names `GET /items`, `GET /items/[id]`, `GET /slow`.

## Prompt 3 — Check the prediction (after it's committed)

```
Here is my Little's Law prediction: S = 0.6×0.05 + 0.3×0.05 + 0.1×0.20 = 0.065 s;
capacity = 5 / 0.065 = 76.9 req/s; per user = 1 / (1.0 + 0.065) = 0.939 req/s;
knee = 76.9 / 0.939 ≈ 82 users; above the knee W = N/X − Z → 0.56 s at 120 users,
1.08 s at 160; at 80 users ≈ 98 % utilisation, so p95 < 300 ms likely fails.
Check ONLY the arithmetic and say whether any assumption is wrong. Don't give me
"correct" numbers. I'll keep my original prediction and record any correction
separately.
```

**Output:**

> Arithmetic: every step checks out. S = 0.045 + 0.020 = 0.065 s. 5 / 0.065 = 76.92.
> 1 / 1.065 = 0.939. 76.92 / 0.939 = 81.9. 120 / 76.9 − 1 = 0.560. 160 / 76.9 − 1 = 1.081.
> The offered-load values (N × 0.939) are correct.
>
> Assumptions worth questioning:
> 1. **The 98 % utilisation at 80 users** uses the per-user rate at *low-load* response
>    time. Locust users form a closed loop: each one waits for its response before
>    thinking again. As queueing raises W, each user's request rate falls, so the
>    utilisation actually reached may be lower than 80 × 0.939 / capacity. This is the
>    assumption most likely to change your verdict on the requirement.
> 2. **W ≈ service time at low load** ignores HTTP parsing, socket I/O and the Locust
>    client's own time. Some of that may happen inside the semaphore and add to S.
> 3. **The mix is probabilistic.** The realised share of `/slow` in a 60 s run will vary
>    a little, and S (and so capacity) varies with it.
> 4. **"No errors because there is no timeout"** holds for the application queue. It does
>    not cover the OS: connections can still be delayed or dropped before
>    `ThreadingHTTPServer` accepts them.

## Prompt 4 — Reproducible runs

```
Write run.sh that runs Locust headless at 4 load levels (40, 80, 120, 160 users), each
for 60s with --csv per level, and saves machine info (CPU, cores, RAM, OS, Python and
Locust versions) to env.txt. Also write a README that shows how to start the target
and run the tests from a clean clone.
```

**Output:** `run.sh` (with `--reset-stats` so each level's CSV covers the post-ramp
period, and a check that refuses to run unless `127.0.0.1:8000` answers) and `README.md`.

## Prompt 5 — Results table (a script does the numbers, not the model)

```
Write a Python script that reads my Locust *_stats.csv and *_stats_history.csv files
and outputs a markdown table: users, throughput (req/s over the steady-state window
only, after ramp-up), p50, p95, p99, error rate (failures/requests). Use the
"Aggregated" row plus per-endpoint rows. Never average percentiles across runs.
Show offered load (users / (think time + response time)) next to achieved throughput.
Don't report any numbers yourself. Just the code.
```

**Output:** `analyze.py`. Throughput is measured from 10 s after the target user count is
reached to the end of the run. Offered load uses the lowest-load run's mean response
time. An extra Little's Law check column, N / (Z + W_N), is printed. Output goes to
stdout and `results/table.md`.

## Prompt 6 — Explaining the gap

```
Predicted capacity: 76.9 req/s, measured: 75.3–77.4 req/s (steady state at 120 and 160
users). List candidate causes (HTTP overhead, GIL / thread scheduling, load generator on
the same machine, etc.). For each one, give a small experiment that would confirm or
rule it out. Don't tell me which is the cause.
```

**Output:**

> | Candidate cause | Experiment |
> |---|---|
> | Per-request HTTP / client overhead adds to the service time | Run 1 user with no contention and compare each endpoint's response time to its sleep time. |
> | Load generator on the same machine is the real ceiling | Double `WORKERS` and re-run at the highest level. If throughput does not rise, the generator or the CPU is the limit. Watch Locust's CPU. |
> | GIL / thread scheduling with many server threads | Same as above. Also compare server CPU usage: `time.sleep` work should leave the CPU mostly idle. |
> | Connection handling (listen backlog, accept loop) during ramp-up | Re-run one level with a much lower spawn rate. Read the kernel's `ListenOverflows` counter (`/proc/net/netstat`) before and after each run. |
> | Random variation in the request mix | Compare each run's realised `/slow` share and recompute S from it. |
> | Measurement resolution of the throughput window | Check the timestamp granularity in `_stats_history.csv` against the window length. |
> | A second Locust process changes results | Re-run with `--processes 2` and compare throughput at the same user count. |

Experiments run: E1 (spawn rate 20 vs 2 with `ListenOverflows`), E2 (`WORKERS=10` at
160 users with Locust CPU sampled), E3 (1 user, 60 s). See `experiments.sh`,
`results/experiments/` and REPORT.md §6.

## Prompt 7 — Review against the rubric

```
Here is my report and the grading rubric. Act as a strict grader. Flag any claim the
data shown doesn't support, any missing condition (machine, data, load profile,
duration), any place I used averages instead of percentiles, and any place I mixed up
throughput and offered load. Don't rewrite it.
```

**Output:**

> **Reproducibility (1.5).** Conditions are complete: machine, OS, tool versions, topology,
> data, load profile, durations, steady-state window. One gap: each level was run **once**.
> The requirement verdict at 80 users rests on a single 60 s run, and the report does not
> say so.
>
> **Numbers read correctly (1.5).**
> - The *offered load* column uses W_low = 80 ms (the 40-user mean). PREDICTION.md used
>   65 ms. The two offered-load figures for 80 users (74.0 vs 75.1) differ without
>   explanation.
> - *"Queueing delay rises very steeply between 93 % and 98 %"* is theory. None of the
>   data shown is at 98 %. Either tie it to the data or label it as theory.
> - E2: *"Locust ≈ 15 % CPU"* does not say how it was measured. `ps %cpu` is an average
>   over the process lifetime, not a peak.
> - Conclusion: *"capacity scales almost linearly with workers"* rests on one point. At
>   160 users with 10 workers the system was still below its new knee, so 145 req/s is a
>   lower bound, not a capacity. The same applies to "nearly 2×" in the §6 table.
> - Percentiles are used throughout. Means appear only beside percentiles and in Little's
>   Law, where the mean is the right quantity. Throughput and offered load are separate
>   columns and are not mixed up.
> - The knee claim ("between 80 and 120 users") is supported by the table. "≈ 82" is
>   correctly labelled as Little's Law.
>
> **Prediction and explanation (1.5).** Strong. The wrong verdict is stated plainly with
> a mechanism, and the missed p99 is explained and confirmed by an experiment.
>
> **Report quality (0.5).** The requirement is in the six-part form, and the conclusion
> has concrete next steps.

### Changes made after the review

- Stated that each level was run once. Added the 40-user repeat (p99 230 vs 1100 ms) as
  evidence that single-run tail percentiles are fragile.
- Explained why the offered-load column (W_low = 80 ms) differs from PREDICTION.md (65 ms).
- Replaced the 93 %/98 % claim with the measured p50 jump (97 → 570 ms), labelled the
  rest as queueing theory.
- Stated how Locust CPU was measured (`ps`, averaged over the run).
- Changed "almost linearly" and "nearly 2×" to "at least 1.9×", a lower bound, with the
  new knee (≈ 164 users) stated.
