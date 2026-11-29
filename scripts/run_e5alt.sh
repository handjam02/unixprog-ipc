#!/bin/bash
# E5 개선 전후를 번갈아 측정 (shm, 정규화, 64K/256K, 클라이언트 1/2/4/8)
# 회차마다 먼저 재는 판을 바꿔(전후, 후전 ...) 시간에 따른 변동이 한쪽에만 쌓이지 않게 한다
# 사용: scripts/run_e5alt.sh [회차 수=5] [조건당 횟수=10] [추가 run_app 옵션...]
set -u
ROUNDS=${1:-5}; RUNS=${2:-10}; shift 2 2>/dev/null; EXTRA=("$@")
cd "$(dirname "$0")/.." || exit 1
start=$(date +%s)
for r in $(seq 1 "$ROUNDS"); do
    if [ $((r % 2)) = 1 ]; then order="base inplace"; else order="inplace base"; fi
    for v in $order; do
        echo "=== 회차 $r/$ROUNDS: $v ($(( $(date +%s) - start ))초 경과)"
        if [ "$v" = base ]; then
            scripts/run_app.sh -i shm -m norm -s "64K 256K" -c "1 2 4 8" -R "$RUNS" -T "e5alt_r${r}_base" "${EXTRA[@]}" | tail -1
        else
            scripts/run_app.sh -i shm -m norm -s "64K 256K" -c "1 2 4 8" -R "$RUNS" -E "-X inplace" -T "e5alt_r${r}_inplace" "${EXTRA[@]}" | tail -1
        fi
    done
done
echo "=== 전체 끝: $(( $(date +%s) - start ))초"
ipcs -m -s | grep -i eaa || echo "7조 key로 남은 IPC 자원 없음"
