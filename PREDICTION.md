# Prediction (written and committed before any test run)

Tool: Little's Law, L = λ × W (concurrency = throughput × response time).

## Inputs

- Target defaults: `WORKERS = 5`, `WORK_SECONDS = 0.05`. `/slow` takes 4 × 0.05 = 0.20 s
  and uses the same semaphore.
- Workload mix (locustfile.py): `/items` 60 %, `/items/[id]` 30 %, `/slow` 10 %.
- Think time: uniform 0.5–1.5 s, mean Z = 1.0 s.

## 1. Server capacity

Mean service time per request:

    S = 0.6 × 0.05 + 0.3 × 0.05 + 0.1 × 0.20 = 0.045 + 0.020 = 0.065 s

Capacity = WORKERS / S = 5 / 0.065 = **76.9 req/s ≈ 77 req/s**

(The banner `target.py` prints, 100 req/s, ignores `/slow`. That number applies only to
a workload with no `/slow` requests.)

## 2. Requests per second from one virtual user

At low load the response time is about the service time, W ≈ 0.065 s.

    per user = 1 / (Z + W) = 1 / (1.0 + 0.065) = **0.939 req/s**

## 3. Users at the knee

    N* = capacity / per user = 76.9 / 0.939 = **≈ 82 users**

## Predicted behaviour at the planned load levels

| Users | Offered load (N × 0.939) | Predicted throughput | Predicted mean response time |
|---|---|---|---|
| 40 | 37.6 req/s | ≈ 37.6 req/s | ≈ 65 ms |
| 80 | 75.1 req/s | ≈ 75 req/s (98 % utilisation) | rising, with queueing starting |
| 120 | 112.7 req/s | flat at ≈ 77 req/s | N/X − Z = 120/76.9 − 1.0 ≈ 0.56 s |
| 160 | 150.2 req/s | flat at ≈ 77 req/s | 160/76.9 − 1.0 ≈ 1.08 s |

Percentile expectations:

- At 40 users, the aggregated p50 should be about 50 ms. The aggregated **p95 should
  already be about 200 ms**, because 10 % of all requests are `/slow` (200 ms), so the
  95th percentile falls inside the `/slow` group.
- Above the knee, every percentile should grow, because each request first waits in the
  semaphore queue. Waiting time should dominate the 50–200 ms of service time.
- I expect the error rate to stay at 0 % at every level. `ThreadingHTTPServer` starts a
  thread per connection, and Locust has no request timeout, so overload should show up
  as queueing rather than as errors.

## Requirement verdict (predicted)

The requirement (REPORT.md §3) sets p95 < 300 ms at 80 users. 80 users is about 98 %
utilisation, just under the knee. I predict the requirement is **borderline, and more
likely to fail than pass**: with random think times, queueing near ρ ≈ 1 should push
p95 above 300 ms.
