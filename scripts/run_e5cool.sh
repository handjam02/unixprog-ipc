#!/bin/bash
# 실험 2: 256KB 클라이언트 8개에서 "먼저 잰 쪽이 약 30% 빠른" 순서 영향이 발열 때문인지 확인
# 방법: 기존판과 개선판(-X inplace)을 판마다 60초 식힌 뒤 번갈아 8회차 측정 (회차마다 먼저 재는 판을 바꿈).
#       발열이 원인이라면 식히는 시간을 두었을 때 순서 영향이 줄어든다.
# 결과: data/app/e5cool_<시각>/ (보고서 6.5절, 원자료 .gz는 git과 제출 tar에서 뺌)
set -u
REPO="$(cd "$(dirname "$0")/.." && pwd)"; ROUNDS=${1:-8}; RUNS=${2:-10}; COOL=${3:-60}
OUT="$REPO/data/app/e5cool_$(date +%Y%m%d_%H%M%S)"; mkdir -p "$OUT"; cd "$REPO" || exit 1
start=$(date +%s)
for r in $(seq 1 "$ROUNDS"); do
  if [ $((r % 2)) = 1 ]; then order="base inplace"; else order="inplace base"; fi
  for v in $order; do
    echo "=== 회차 $r/$ROUNDS: $v ($(( $(date +%s) - start ))초 경과), ${COOL}초 식히는 중"; sleep "$COOL"
    if [ "$v" = base ]; then X=(); else X=(-E "-X inplace"); fi
    res=$(scripts/run_app.sh -i shm -m norm -s 256K -c 8 -R "$RUNS" -P 0 "${X[@]}" -T "e5alt_r${r}_${v}" | sed -n 's/^결과 폴더: //p' | tail -1)
    [ -n "$res" ] && mv "$res" "$OUT/" || echo "  결과 폴더를 찾지 못함"
  done
done
ipcs -m -s | grep -i eaa || echo "7조 key로 남은 IPC 자원 없음"
echo "=== 끝: $(( $(date +%s) - start ))초. 정리: python3 scripts/e5alt_sum.py $OUT"
