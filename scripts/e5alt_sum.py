#!/usr/bin/env python3
"""e5alt_sum.py -- E5 번갈아 다시 측정(scripts/run_e5alt.sh) 결과 정리 (보고서 6.5절 "전후 비교 2")

조건마다 회차별로
  지연   = 같은 실행(run) 안 클라이언트별 중앙값의 중앙값 -> 실행들의 중앙값
  처리량 = 같은 실행 안 클라이언트 처리량의 합 -> 실행들의 중앙값
을 구하고, 회차마다 개선판(inplace)을 기존판(base)과 비교한 변화율과 그 5회차 중앙값을 출력한다.
1·3·5회차는 기존판을, 2·4회차는 개선판을 먼저 쟀으므로 순서별 변화율도 따로 출력한다.

사용: python3 scripts/e5alt_sum.py [data/app]
"""
import csv, glob, re, statistics as st, sys
from collections import defaultdict

root = sys.argv[1] if len(sys.argv) > 1 else "data/app"
lat, thr, mem = defaultdict(dict), defaultdict(dict), defaultdict(dict)
for d in sorted(glob.glob(f"{root}/e5alt_r*_*")):
    r, v = re.search(r"e5alt_r(\d+)_(base|inplace)", d).groups()
    r = int(r)
    runs = defaultdict(lambda: defaultdict(list))
    for x in csv.DictReader(open(f"{d}/client_summary.csv")):
        runs[(int(x["size"]), int(x["clients"]))][int(x["run"])].append(x)
    for k, rs in runs.items():
        lat[k][(r, v)] = st.median(st.median(float(c["median_us"]) for c in cs) for cs in rs.values())
        thr[k][(r, v)] = st.median(sum(float(c["chunks_per_s"]) for c in cs) for cs in rs.values())
    for x in csv.DictReader(open(f"{d}/server_summary.csv")):
        m = re.match(r"norm_(\d+)K_c(\d+)", x["label"])
        mem[(int(m.group(1)) * 1024, int(m.group(2)))][(r, v)] = float(x["vmhwm_kb"]) / 1024

rounds = sorted({r for k in lat for (r, _) in lat[k]})
pct = lambda a, b: 100 * (a / b - 1)
print("조건, 개선판이 빠른 회차, 지연 변화% 중앙값, 처리량 변화% 중앙값, 메모리MB 기존->개선, 회차별 지연 변화%(기존판 먼저 | 개선판 먼저)")
for k in sorted(lat):
    dl = {r: pct(lat[k][(r, "inplace")], lat[k][(r, "base")]) for r in rounds}
    dt = {r: pct(thr[k][(r, "inplace")], thr[k][(r, "base")]) for r in rounds}
    mb = st.median(mem[k][(r, "base")] for r in rounds)
    mi = st.median(mem[k][(r, "inplace")] for r in rounds)
    odd = " ".join(f"{dl[r]:+.0f}" for r in rounds if r % 2)
    even = " ".join(f"{dl[r]:+.0f}" for r in rounds if not r % 2)
    print(f"{k[0] // 1024}K c{k[1]}, {sum(x < 0 for x in dl.values())}/{len(rounds)}, "
          f"{st.median(dl.values()):+.1f}, {st.median(dt.values()):+.1f}, {mb:.1f}->{mi:.1f}, {odd} | {even}")
