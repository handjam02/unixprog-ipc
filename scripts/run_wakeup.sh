#!/bin/bash
# 실험 1: 1단계 "클라이언트가 많을 때 지연이 더 짧은" 원인 확인
# 추정: 클라이언트 1개면 쉬던 CPU를 깨우는 시간이 지연에 들어간다.
# 방법: 같은 1단계 왕복 지연 측정을 (A) 그냥, (B) 모든 CPU에 낮은 우선순위(nice 19)로
#       바쁜 루프를 돌려 CPU가 잠들지 않게 한 상태로 번갈아 3번씩 잰다.
#       추정이 맞다면 B에서 클라이언트 1개의 지연이 크게 줄어 클라이언트 8개에 가까워진다.
# 결과: phase1/results/extra/wakeup_<시각>/ (보고서 2.4절, 1단계 추가 실험 C)
set -u
REPO="$(cd "$(dirname "$0")/.." && pwd)"; OUT="$REPO/phase1/results/extra/wakeup_$(date +%Y%m%d_%H%M%S)"; mkdir -p "$OUT"
make -s -C "$REPO/phase1" >/dev/null || exit 1
spin_on()  { PIDS=(); for i in $(seq "$(nproc)"); do nice -n 19 sh -c 'while :; do :; done' & PIDS+=($!); done; sleep 2; }
spin_off() { kill "${PIDS[@]}" 2>/dev/null; wait "${PIDS[@]}" 2>/dev/null; sleep 5; }
start=$(date +%s)
for r in 1 2 3; do
  for mode in idle busy; do
    [ "$mode" = busy ] && spin_on
    for ipc in pipe shm; do
      echo "=== 회차 $r/3: $mode $ipc ($(( $(date +%s) - start ))초 경과)"
      "$REPO/phase1/${ipc}_bench" -m lat -s 64,1K,16K,256K -c 1,8 -r 300 -W 500 -o "$OUT/r${r}_${mode}" >/dev/null 2>"$OUT/r${r}_${mode}_${ipc}.log" \
        || echo "  실패: $OUT/r${r}_${mode}_${ipc}.log 확인"
    done
    [ "$mode" = busy ] && spin_off
  done
done
make -s -C "$REPO/phase1" ipc-check
echo "=== 끝: $(( $(date +%s) - start ))초. 정리: python3 scripts/wakeup_sum.py $OUT"
