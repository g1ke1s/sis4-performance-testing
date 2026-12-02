#!/usr/bin/env python3
"""
analyze.py - build the results tables from Locust CSV output.

Usage:  python3 analyze.py [results_dir] [--think 1.0] [--warmup 10]

Reads, per load level N:
    u{N}_stats.csv          -> percentiles, request and failure counts (post --reset-stats)
    u{N}_stats_history.csv  -> throughput over the steady-state window only

Rules this script follows:
  * Every percentile comes from one run's own CSV row. Percentiles are never averaged
    or combined across runs or endpoints.
  * Throughput = (requests at end - requests at window start) / (window seconds), where
    the window starts `warmup` seconds after the user count first reaches N.
  * Offered load = N / (Z + W_low): what N users would generate if the server never
    queued. Z = mean think time, W_low = mean response time of the lowest-load run.
  * Little's Law check = N / (Z + W_N), using the run's own mean response time.
    In a closed system it should be close to the measured throughput.
"""
import csv
import glob
import os
import re
import sys


def args():
    d, think, warmup = "results", 1.0, 10
    a = sys.argv[1:]
    i = 0
    while i < len(a):
        if a[i] == "--think":
            think = float(a[i + 1]); i += 2
        elif a[i] == "--warmup":
            warmup = int(a[i + 1]); i += 2
        else:
            d = a[i]; i += 1
    return d, think, warmup


def read_stats(path):
    rows = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            rows[r["Name"]] = r
    return rows


def steady_throughput(path, users, warmup):
    pts = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r["Name"] == "Aggregated":
                pts.append((int(r["Timestamp"]), int(r["User Count"]), int(r["Total Request Count"])))
    reached = [p for p in pts if p[1] >= users]
    if not reached:
        return None, 0
    t0 = reached[0][0] + warmup
    window = [p for p in pts if p[0] >= t0]
    # if --reset-stats dropped the counter inside the window, start after the drop
    for i in range(1, len(window)):
        if window[i][2] < window[i - 1][2]:
            window = window[i:]
    if len(window) < 2:
        return None, 0
    dt = window[-1][0] - window[0][0]
    return (window[-1][2] - window[0][2]) / dt, dt


def fnum(x, nd=1):
    return f"{x:.{nd}f}"


def main():
    d, think, warmup = args()
    files = glob.glob(os.path.join(d, "u*_stats.csv"))
    levels = sorted(int(re.search(r"u(\d+)_stats\.csv$", f).group(1)) for f in files)
    if not levels:
        sys.exit(f"no u*_stats.csv files in {d}")

    runs = {}
    for n in levels:
        stats = read_stats(os.path.join(d, f"u{n}_stats.csv"))
        thr, dt = steady_throughput(os.path.join(d, f"u{n}_stats_history.csv"), n, warmup)
        runs[n] = (stats, thr, dt)

    w_low = float(runs[levels[0]][0]["Aggregated"]["Average Response Time"]) / 1000.0

    out = []
    out.append(f"Source: `{d}/`. Think time Z = {think} s. Steady-state window starts {warmup} s "
               f"after all users are running. W_low = mean response time at {levels[0]} users "
               f"= {w_low*1000:.0f} ms. Percentiles are Locust's (rounded to 2 significant figures above 100 ms).\n")
    out.append("### Aggregated (all endpoints)\n")
    out.append("| Users | Offered load (req/s) | Throughput, steady state (req/s) | Little's Law check N/(Z+W) | "
               "p50 (ms) | p95 (ms) | p99 (ms) | Mean (ms) | Requests | Error rate |")
    out.append("|---|---|---|---|---|---|---|---|---|---|")
    for n in levels:
        stats, thr, dt = runs[n]
        a = stats["Aggregated"]
        reqs, fails = int(a["Request Count"]), int(a["Failure Count"])
        w = float(a["Average Response Time"]) / 1000.0
        offered = n / (think + w_low)
        little = n / (think + w)
        out.append(f"| {n} | {fnum(offered)} | {fnum(thr) if thr else 'n/a'} ({dt} s) | {fnum(little)} | "
                   f"{a['50%']} | {a['95%']} | {a['99%']} | {float(a['Average Response Time']):.0f} | "
                   f"{reqs} | {100*fails/reqs:.2f} % |")

    out.append("\n### Per endpoint\n")
    out.append("| Users | Endpoint | Requests | p50 (ms) | p95 (ms) | p99 (ms) | Max (ms) | Error rate |")
    out.append("|---|---|---|---|---|---|---|---|")
    for n in levels:
        stats = runs[n][0]
        for name, r in stats.items():
            if name == "Aggregated":
                continue
            reqs, fails = int(r["Request Count"]), int(r["Failure Count"])
            out.append(f"| {n} | `{name}` | {reqs} | {r['50%']} | {r['95%']} | {r['99%']} | "
                       f"{float(r['Max Response Time']):.0f} | {100*fails/reqs:.2f} % |")

    text = "\n".join(out) + "\n"
    print(text)
    with open(os.path.join(d, "table.md"), "w") as f:
        f.write(text)


if __name__ == "__main__":
    main()
