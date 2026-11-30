#!/usr/bin/env python3
"""wakeup_sum.py -- 1단계 추가 실험 C 정리 (scripts/run_wakeup.sh 결과): 조건마다 왕복 지연 중앙값(µs)을 idle과 busy로, 3회차 중앙값으로 비교"""
import csv, glob, os, statistics as st, sys
from collections import defaultdict
out = sys.argv[1]
v = defaultdict(list)                          # (mode, ipc, size, clients) -> [회차별 중앙값]
for d in sorted(glob.glob(f"{out}/r*_*")):
    if not os.path.isdir(d): continue
    mode = os.path.basename(d).split("_")[1]
    for ipc in ("pipe", "shm"):
        f = f"{d}/{ipc}_summary.csv"
        if not os.path.exists(f): continue
        for x in csv.DictReader(open(f)):
            if x["mode"] == "latency":
                v[(mode, ipc, int(x["msg_size"]), int(x["clients"]))].append(float(x["median_us"]))
print("IPC   크기    | 클라이언트 1: 그냥 -> 바쁜 CPU | 클라이언트 8: 그냥 -> 바쁜 CPU")
for ipc in ("pipe", "shm"):
    for size in sorted({k[2] for k in v}):
        g = lambda m, c: st.median(v[(m, ipc, size, c)]) if v[(m, ipc, size, c)] else float("nan")
        print(f"{ipc:5} {size:>7} | {g('idle',1):9.1f} -> {g('busy',1):9.1f} | {g('idle',8):9.1f} -> {g('busy',8):9.1f}")
