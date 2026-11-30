#!/usr/bin/env python3
"""e5alt_seg.py -- E5 번갈아 다시 측정의 서버 구간 비교 (보고서 6.5절 "번갈아 잰 결과의 평가")

data/app/e5alt_r*_{base,inplace}_*/server_shm_norm_<크기>_c<클라이언트>_chunks.csv.gz
(워커가 청크마다 남긴 큐 대기, 처리, 응답 전송 시간)에서 워밍업 청크(seq < 100)를 빼고
회차·판마다 구간별 중앙값을 구한 뒤, 5회차 중앙값과 회차별 차이(개선판 - 기존판)를 정리한다.
원자료 .gz는 용량 때문에 git과 제출 tar에 없으므로 결과를 data/app/e5alt_segments.csv로 남긴다.

사용: python3 scripts/e5alt_seg.py [data/app]
"""
import csv, glob, gzip, re, statistics as st, sys
from collections import defaultdict

root = sys.argv[1] if len(sys.argv) > 1 else "data/app"
SEG = ["qwait_ns", "proc_ns", "send_ns"]
WARMUP = 100
R = defaultdict(dict)                               # (KB, clients) -> {(회차, 판): {구간: µs}}
for d in sorted(glob.glob(f"{root}/e5alt_r*_*")):
    r, v = re.search(r"e5alt_r(\d+)_(base|inplace)", d).groups()
    for f in glob.glob(f"{d}/server_shm_norm_*_chunks.csv.gz"):
        m = re.search(r"norm_(\d+)K_c(\d+)", f)
        rows = [x for x in csv.DictReader(gzip.open(f, "rt")) if int(x["seq"]) >= WARMUP]
        R[(int(m.group(1)), int(m.group(2)))][(int(r), v)] = {
            s: st.median(int(x[s]) for x in rows) / 1000 for s in SEG}
if not R:
    raise SystemExit(f"원자료 없음: {root}/e5alt_r*/server_*_chunks.csv.gz")

out = f"{root}/e5alt_segments.csv"
with open(out, "w", newline="") as fo:
    w = csv.writer(fo)
    w.writerow(["size_kb", "clients", "segment", "base_us", "inplace_us", "diff_median_us", "rounds_reduced"])
    for k in sorted(R):
        rounds = sorted({r for (r, _) in R[k]})
        line = []
        for s in SEG:
            b = st.median(R[k][(r, "base")][s] for r in rounds)
            i = st.median(R[k][(r, "inplace")][s] for r in rounds)
            dd = [R[k][(r, "inplace")][s] - R[k][(r, "base")][s] for r in rounds]
            red = sum(x < 0 for x in dd)
            w.writerow([k[0], k[1], s[:-3], f"{b:.1f}", f"{i:.1f}", f"{st.median(dd):.1f}", f"{red}/{len(rounds)}"])
            line.append(f"{s[:-3]} {b:.0f}->{i:.0f} ({st.median(dd):+.0f}, {red}/{len(rounds)})")
        print(f"{k[0]}K c{k[1]}: " + " | ".join(line))
print("저장:", out)
