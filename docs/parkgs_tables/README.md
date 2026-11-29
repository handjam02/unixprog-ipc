# 박건석 판 집계표

`scripts/plot_parkgs.py`(박건석, claude.ai)가 저장소 요약 CSV로 만든 집계표 13개. 11/29에 `집계표_tables.zip`으로 받았다. 기록으로 보관하며, 보고서 수치와 부록 집계표는 `scripts/plot.py`가 만든 `data/app/e0_20261127_230125/aggregate.csv`를 쓴다.

`e0_conditions.csv`를 `aggregate.csv`와 E0 64개 조건에서 비교한 결과:

- 중앙값, p99, 처리량, 서버 최대 메모리: 차이 0.04% 이하 (반올림)
- 평균, 최대 지연: 묶는 방법이 달라 값이 다르다. `aggregate.csv`는 30회 실행 값의 중앙값, 이 표는 평균은 실행별 평균의 평균, 최대는 30회 중 가장 큰 값.

같이 받은 `plot_입력파일.zip`(192개)은 main의 파일과 바이트까지 같아서 넣지 않았다.
