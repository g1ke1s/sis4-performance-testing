Source: `results/`. Think time Z = 1.0 s. Steady-state window starts 10 s after all users are running. W_low = mean response time at 40 users = 80 ms. Percentiles are Locust's (rounded to 2 significant figures above 100 ms).

### Aggregated (all endpoints)

| Users | Offered load (req/s) | Throughput, steady state (req/s) | Little's Law check N/(Z+W) | p50 (ms) | p95 (ms) | p99 (ms) | Mean (ms) | Requests | Error rate |
|---|---|---|---|---|---|---|---|---|---|
| 40 | 37.0 | 37.5 (47 s) | 37.0 | 52 | 200 | 1100 | 80 | 2209 | 0.00 % |
| 80 | 74.0 | 71.6 (45 s) | 71.3 | 97 | 250 | 340 | 123 | 4087 | 0.00 % |
| 120 | 111.1 | 75.3 (43 s) | 76.1 | 570 | 790 | 1100 | 577 | 4180 | 0.00 % |
| 160 | 148.1 | 77.4 (42 s) | 76.7 | 1100 | 1400 | 2100 | 1087 | 4070 | 0.00 % |

### Per endpoint

| Users | Endpoint | Requests | p50 (ms) | p95 (ms) | p99 (ms) | Max (ms) | Error rate |
|---|---|---|---|---|---|---|---|
| 40 | `GET /items` | 1290 | 52 | 75 | 1100 | 1293 | 0.00 % |
| 40 | `GET /items/[id]` | 699 | 52 | 72 | 1100 | 1302 | 0.00 % |
| 40 | `GET /slow` | 220 | 201 | 220 | 260 | 1250 | 0.00 % |
| 80 | `GET /items` | 2443 | 91 | 210 | 280 | 2367 | 0.00 % |
| 80 | `GET /items/[id]` | 1248 | 89 | 200 | 250 | 2111 | 0.00 % |
| 80 | `GET /slow` | 396 | 240 | 370 | 490 | 2535 | 0.00 % |
| 120 | `GET /items` | 2482 | 560 | 750 | 1100 | 1711 | 0.00 % |
| 120 | `GET /items/[id]` | 1266 | 560 | 750 | 1100 | 2166 | 0.00 % |
| 120 | `GET /slow` | 432 | 710 | 910 | 1500 | 2044 | 0.00 % |
| 160 | `GET /items` | 2466 | 1000 | 1400 | 2000 | 2802 | 0.00 % |
| 160 | `GET /items/[id]` | 1203 | 1100 | 1300 | 2000 | 2339 | 0.00 % |
| 160 | `GET /slow` | 401 | 1200 | 1500 | 2100 | 2436 | 0.00 % |
