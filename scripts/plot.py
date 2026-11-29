#!/usr/bin/env python3
"""plot.py -- 보고서 그림을 다시 그린다 (figures/fig2-1.png ... fig6-10.png)

    python3 scripts/plot.py        (저장소 맨 위 폴더에서 실행)

필요: sudo apt install python3-matplotlib fonts-noto-cjk
E0 집계표도 data/app/e0_20261127_230125/aggregate.csv로 저장한다.
자료는 git에 있는 요약 CSV만 쓴다 (1단계 phase1/results, 응용 data/app/*/client_summary.csv,
server_summary.csv). 집계 방법은 보고서 6.2절과 같다.
"""
import matplotlib; matplotlib.use('Agg')   # 창 없이 파일로만 저장
import matplotlib.pyplot as plt
plt.rcParams['font.family'] = 'Noto Sans CJK JP'
plt.rcParams['axes.unicode_minus'] = False

import csv
import glob
import os
import statistics as st
from collections import defaultdict

E0 = "data/app/e0_20261127_230125"
P1 = "phase1/results/20261122_231005"          # 1단계 본 측정
P1_EXTRA = "phase1/results/extra"              # 1단계 추가 실험 (링 칸 수)
OUT = "figures"
SIZES = [4096, 16384, 65536, 262144]
SIZE_NAME = {64: "64B", 1024: "1KB", 4096: "4KB", 16384: "16KB", 65536: "64KB",
             262144: "256KB", 1048576: "1MB"}
SIZE_K = {4096: "4K", 16384: "16K", 65536: "64K", 262144: "256K"}   # server_summary의 label
CLIENTS = [1, 2, 4, 8]
MB = 1024 * 1024                              # MB/s는 1MB = 1,048,576바이트
P1_SIZES = [64, 1024, 16384, 262144, 1048576]
MODE_NAME = {"stats": "통계", "norm": "정규화"}
STYLE = {"pipe": dict(color="tab:blue", marker="o", label="파이프"),
         "shm": dict(color="tab:red", marker="s", label="공유 메모리")}


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def exp_dir(name):
    """data/app/<name>_<날짜_시각> 폴더 (여러 개면 마지막)"""
    found = sorted(glob.glob(f"data/app/{name}_2*"))
    if not found:
        raise SystemExit(f"결과 폴더 없음: data/app/{name}_*")
    return found[-1]


def aggregate(d):
    """client_summary.csv -> {(ipc, mode, size, clients): 값}  (보고서 6.2절 방식)
    지연(mean, median, p99, max): 클라이언트 실행별 값(30회 x 클라이언트 수)의 중앙값
    처리량: 같은 회차 클라이언트들의 합 -> 30회의 중앙값"""
    groups = defaultdict(list)
    for r in read_csv(f"{d}/client_summary.csv"):
        groups[(r["ipc"], r["mode"], int(r["size"]), int(r["clients"]))].append(r)
    agg = {}
    for k, rows in groups.items():
        per_run = defaultdict(float)
        for r in rows:
            per_run[r["run"]] += float(r["chunks_per_s"])
        agg[k] = dict(mean=st.median(float(r["mean_us"]) for r in rows),
                      median=st.median(float(r["median_us"]) for r in rows),
                      p99=st.median(float(r["p99_us"]) for r in rows),
                      max=st.median(float(r["max_us"]) for r in rows),
                      thr=st.median(per_run.values()),
                      cli_hwm=st.median(int(r["vmhwm_kb"]) for r in rows) / 1024)
    return agg


def server(d):
    """server_summary.csv -> {(ipc, mode, size, clients): 청크당 값}"""
    srv = {}
    size_of = {v: k for k, v in SIZE_K.items()}
    for r in read_csv(f"{d}/server_summary.csv"):
        mode, size, c = r["label"].split("_")      # 예: stats_4K_c1
        ch = float(r["chunks"])
        srv[(r["ipc"], mode, size_of[size], int(c[1:]))] = dict(
            user=float(r["utime_us"]) / ch, sys=float(r["stime_us"]) / ch,
            cpu=(float(r["utime_us"]) + float(r["stime_us"])) / ch,
            vcs=float(r["nvcsw"]) / ch, hwm=int(r["vmhwm_kb"]) / 1024)
    return srv


def phase1():
    """1단계 요약 -> {(ipc, mode, size, clients): 행}"""
    p = {}
    for ipc in ["pipe", "shm"]:
        for r in read_csv(f"{P1}/{ipc}_summary.csv"):
            p[(ipc, r["mode"], int(r["msg_size"]), int(r["clients"]))] = r
    return p


def lat_errorbar(ax, x, med, p99, mean, s, xlabel=True):
    """중앙값 선 + p99까지 막대 + 평균 빈 점 (지연 그림 공통)"""
    ax.errorbar(x, med, yerr=[[0] * len(med), [p - m for p, m in zip(p99, med)]],
                color=s["color"], marker=s["marker"], capsize=3,
                label=f'{s["label"]} 중앙값 (막대: p99)')
    if mean is not None:
        ax.plot(x, mean, linestyle="none", marker=s["marker"], markersize=9,
                markerfacecolor="none", color=s["color"], label=f'{s["label"]} 평균')


def clients_axis(ax):
    ax.set_xscale("log", base=2)
    ax.set_xticks(CLIENTS, [str(c) for c in CLIENTS])
    ax.set_xlabel("동시 클라이언트 수")
    ax.grid(alpha=0.3)


def size_axis(ax, sizes):
    ax.set_xscale("log", base=2)
    ax.set_xticks(sizes, [SIZE_NAME[s] for s in sizes])
    ax.set_xlabel("메시지 크기")
    ax.grid(alpha=0.3, which="both")


def save(fig, name):
    fig.tight_layout()
    fig.savefig(f"{OUT}/{name}.png", dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------- 2장 (1단계)

def fig2_1(p):
    """그림 2-1: 메시지 크기별 왕복 지연, 클라이언트 수마다 한 칸"""
    fig, axes = plt.subplots(1, 4, figsize=(18, 4.6), sharey=True)
    for ax, c in zip(axes, CLIENTS):
        for ipc in ["pipe", "shm"]:
            rows = [p[(ipc, "latency", s, c)] for s in P1_SIZES]
            lat_errorbar(ax, P1_SIZES, [float(r["median_us"]) for r in rows],
                         [float(r["p99_us"]) for r in rows],
                         [float(r["mean_us"]) for r in rows], STYLE[ipc])
        ax.set_yscale("log")
        ax.set_ylim(bottom=2)
        size_axis(ax, P1_SIZES)
        ax.set_title(f"1단계 왕복, 클라이언트 {c}")
    axes[0].set_ylabel("왕복 지연 (µs, 로그)")
    axes[0].legend(fontsize=8)
    save(fig, "fig2-1")


def fig2_2(p):
    """그림 2-2: 메시지 크기별 처리량 (위: msg/s, 아래: MB/s와 memcpy 속도의 1/2)"""
    memcpy = {(int(r["size"]), int(r["threads"])): float(r["copy_GBps"])
              for r in read_csv(f"{P1}/memcpy_ref.csv")}
    fig, axes = plt.subplots(2, 4, figsize=(18, 8), sharex=True)
    for j, c in enumerate(CLIENTS):
        for ipc in ["pipe", "shm"]:
            rows = [p[(ipc, "throughput", s, c)] for s in P1_SIZES]
            s = STYLE[ipc]
            axes[0][j].plot(P1_SIZES, [float(r["msgs_per_sec_median"]) for r in rows],
                            color=s["color"], marker=s["marker"], label=f'{s["label"]} 중앙값')
            axes[1][j].plot(P1_SIZES, [float(r["bytes_per_sec_median"]) / MB for r in rows],
                            color=s["color"], marker=s["marker"], label=f'{s["label"]} 중앙값')
        ref = [memcpy.get((s, c)) for s in P1_SIZES]
        if all(v is not None for v in ref):
            axes[1][j].plot(P1_SIZES, [v * 1e9 / MB / 2 for v in ref], "k--", linewidth=1,
                            label="memcpy 속도의 1/2")
        axes[0][j].set_title(f"1단계 처리량, 클라이언트 {c}")
        for ax in (axes[0][j], axes[1][j]):
            ax.set_yscale("log")
            size_axis(ax, P1_SIZES)
    axes[0][0].set_ylabel("처리량 (msg/s, 로그)")
    axes[1][0].set_ylabel("처리량 (MB/s, 로그)")
    axes[0][0].legend(fontsize=8)
    axes[1][0].legend(fontsize=8)
    save(fig, "fig2-2")


def fig2_3(p):
    """그림 2-3: 크기마다 한 칸, 클라이언트 수별 왕복 지연(위)과 처리량(아래)"""
    fig, axes = plt.subplots(2, 5, figsize=(20, 8))
    for j, size in enumerate(P1_SIZES):
        for ipc in ["pipe", "shm"]:
            lat = [p[(ipc, "latency", size, c)] for c in CLIENTS]
            thr = [p[(ipc, "throughput", size, c)] for c in CLIENTS]
            s = STYLE[ipc]
            lat_errorbar(axes[0][j], CLIENTS, [float(r["median_us"]) for r in lat],
                         [float(r["p99_us"]) for r in lat],
                         [float(r["mean_us"]) for r in lat], s)
            axes[1][j].plot(CLIENTS, [float(r["bytes_per_sec_median"]) / MB for r in thr],
                            color=s["color"], marker=s["marker"], label=s["label"])
        axes[0][j].set_title(f"1단계, 메시지 {SIZE_NAME[size]}")
        axes[0][j].set_ylabel("왕복 지연 (µs)")
        axes[1][j].set_ylabel("처리량 (MB/s)")
        for ax in (axes[0][j], axes[1][j]):
            clients_axis(ax)
            ax.set_ylim(bottom=0)
    axes[0][0].legend(fontsize=8)
    axes[1][0].legend(fontsize=8)
    save(fig, "fig2-3")


def fig2_4(p):
    """그림 2-4: 클라이언트 1개, 왕복당 클라이언트 커널 CPU, 문맥 교환, 메모리"""
    fig, axes = plt.subplots(1, 3, figsize=(18, 4.8))
    for ipc in ["pipe", "shm"]:
        rows = [p[(ipc, "latency", s, 1)] for s in P1_SIZES]
        # 왕복 수 = (워밍업 + 기록) x 메시지 수 x 클라이언트 수
        n = [(int(r["warmup"]) + int(r["reps"])) * int(r["msgs_per_rep"]) * int(r["clients"])
             for r in rows]
        s = STYLE[ipc]
        axes[0].plot(P1_SIZES, [float(r["cli_stime_ms"]) * 1000 / k for r, k in zip(rows, n)],
                     color=s["color"], marker=s["marker"], label=s["label"])
        axes[1].plot(P1_SIZES, [float(r["cli_nvcsw"]) / k for r, k in zip(rows, n)],
                     color=s["color"], marker=s["marker"], label=f'{s["label"]} 클라이언트')
        axes[1].plot(P1_SIZES, [float(r["srv_nvcsw"]) / k for r, k in zip(rows, n)],
                     color=s["color"], marker=s["marker"], markerfacecolor="none",
                     linestyle="--", label=f'{s["label"]} 서버')
    axes[0].set_yscale("log")
    axes[0].set_ylabel("클라이언트 시스템 CPU 시간 (µs/왕복, 로그)")
    axes[0].set_title("1단계 왕복당 커널 CPU (클라이언트 1)")
    axes[1].set_ylabel("자발적 문맥 교환 (회/왕복)")
    axes[1].set_title("1단계 문맥 교환 (클라이언트 1)")
    for ax in axes[:2]:
        size_axis(ax, P1_SIZES)
        ax.legend(fontsize=8)
    # 메모리: 1MB 지연 측정이 끝난 시점의 VmRSS
    x = [0, 1]
    width = 0.35
    cli = [int(p[(ipc, "latency", 1048576, 1)]["cli_vmrss_kb"]) / 1024 for ipc in ["pipe", "shm"]]
    srv = [int(p[(ipc, "latency", 1048576, 1)]["srv_vmrss_kb"]) / 1024 for ipc in ["pipe", "shm"]]
    axes[2].bar([i - width / 2 for i in x], cli, width, label="클라이언트", color="tab:gray")
    axes[2].bar([i + width / 2 for i in x], srv, width, label="서버", color="tab:orange")
    axes[2].set_xticks(x, ["파이프", "공유 메모리"])
    axes[2].set_ylabel("VmRSS (MB)")
    axes[2].set_title("1단계 메모리 (클라이언트 1, 1MB 측정 뒤)")
    axes[2].legend(fontsize=9)
    axes[2].grid(alpha=0.3, axis="y")
    save(fig, "fig2-4")


def fig2_5(p):
    """그림 2-5: 링 칸 수에 따른 공유 메모리 처리량 (1단계 추가 실험 A, 클라이언트 1)"""
    ring = {}
    for name, q in [("e1_q16", 16), ("e1_q256", 256)]:
        for r in read_csv(f"{P1_EXTRA}/{name}/shm_summary.csv"):
            ring[(q, int(r["msg_size"]))] = float(r["msgs_per_sec_median"])
    sizes = [64, 1024]
    bars = [("파이프", "tab:blue", [float(p[("pipe", "throughput", s, 1)]["msgs_per_sec_median"]) for s in sizes]),
            ("링 4칸 (본 측정)", "tab:orange", [float(p[("shm", "throughput", s, 1)]["msgs_per_sec_median"]) for s in sizes]),
            ("링 16칸", "tab:green", [ring[(16, s)] for s in sizes]),
            ("링 256칸", "tab:red", [ring[(256, s)] for s in sizes])]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    width = 0.2
    for i, (label, color, vals) in enumerate(bars):
        ax.bar([k + (i - 1.5) * width for k in range(len(sizes))], [v / 1e6 for v in vals],
               width, label=label, color=color)
    ax.set_xticks(range(len(sizes)), [SIZE_NAME[s] for s in sizes])
    ax.set_xlabel("메시지 크기 (클라이언트 1)")
    ax.set_ylabel("처리량 (백만 msg/s, 30회 중앙값)")
    ax.set_title("1단계 추가 실험 A: 링 칸 수")
    ax.set_ylim(0, 1.9)
    ax.legend(fontsize=9, ncol=4, loc="upper center")
    ax.grid(alpha=0.3, axis="y")
    save(fig, "fig2-5")


# ---------------------------------------------------------------- 6장 (응용)

def fig6_1(agg):
    """그림 6-1: 모드 2줄 x 크기 4칸, 클라이언트 수별 요청 지연"""
    fig, axes = plt.subplots(2, 4, figsize=(18, 8))
    for i, mode in enumerate(["stats", "norm"]):
        for j, size in enumerate(SIZES):
            ax = axes[i][j]
            for ipc in ["pipe", "shm"]:
                v = [agg[(ipc, mode, size, c)] for c in CLIENTS]
                lat_errorbar(ax, CLIENTS, [x["median"] for x in v], [x["p99"] for x in v],
                             [x["mean"] for x in v], STYLE[ipc])
            ax.set_title(f'E0 요청 지연: {MODE_NAME[mode]} 모드, 청크 {SIZE_NAME[size]}')
            clients_axis(ax)
            ax.set_ylabel("요청 지연 (µs)")
            ax.set_ylim(bottom=0)
    axes[0][0].legend(fontsize=8)
    save(fig, "fig6-1")


def fig6_2(agg):
    """그림 6-2: 모드 2줄 x 크기 4칸, 클라이언트 수별 처리량"""
    fig, axes = plt.subplots(2, 4, figsize=(18, 8))
    for i, mode in enumerate(["stats", "norm"]):
        for j, size in enumerate(SIZES):
            ax = axes[i][j]
            for ipc in ["pipe", "shm"]:
                thr = [agg[(ipc, mode, size, c)]["thr"] for c in CLIENTS]
                s = STYLE[ipc]
                ax.plot(CLIENTS, thr, color=s["color"], marker=s["marker"], label=s["label"])
            ax.set_title(f'E0 처리량: {MODE_NAME[mode]} 모드, 청크 {SIZE_NAME[size]}')
            clients_axis(ax)
            ax.set_ylabel("처리량 (청크/s, 클라이언트 합)")
            ax.set_ylim(bottom=0)
    axes[0][0].legend(fontsize=9)
    save(fig, "fig6-2")


def fig6_3(agg):
    """그림 6-3: 중앙값 지연 배수 (파이프 / 공유 메모리), 1보다 크면 공유 메모리가 빠름"""
    fig, axes = plt.subplots(1, 2, figsize=(15, 4.6), sharey=True)
    colors = ["tab:blue", "tab:orange", "tab:green", "tab:red"]
    width = 0.18
    for ax, mode in zip(axes, ["stats", "norm"]):
        for i, c in enumerate(CLIENTS):
            ratio = [agg[("pipe", mode, s, c)]["median"] / agg[("shm", mode, s, c)]["median"]
                     for s in SIZES]
            ax.bar([k + (i - 1.5) * width for k in range(len(SIZES))], ratio, width,
                   color=colors[i], label=str(c))
        ax.axhline(1, color="black", linewidth=1)
        ax.set_xticks(range(len(SIZES)), [SIZE_NAME[s] for s in SIZES])
        ax.set_xlabel("청크 크기")
        ax.set_title(f"E0 중앙값 지연 배수 (파이프 / 공유 메모리), {MODE_NAME[mode]} 모드")
        ax.legend(title="클라이언트", fontsize=9)
        ax.grid(alpha=0.3, axis="y")
    axes[0].set_ylabel("파이프 / 공유 메모리 (배, 1보다 크면 공유 메모리가 빠름)")
    save(fig, "fig6-3")


def fig6_4(srv):
    """그림 6-4: 서버 청크당 CPU(클라이언트 1), 자발적 문맥 교환, 최대 메모리 (클라이언트 1, 8)"""
    fig, axes = plt.subplots(2, 3, figsize=(18, 8))
    x = list(range(len(SIZES)))
    for i, mode in enumerate(["stats", "norm"]):
        for ipc in ["pipe", "shm"]:
            s = STYLE[ipc]
            axes[i][0].plot(x, [srv[(ipc, mode, z, 1)]["user"] for z in SIZES], color=s["color"],
                            marker=s["marker"], label=f'{s["label"]} 사용자')
            axes[i][0].plot(x, [srv[(ipc, mode, z, 1)]["sys"] for z in SIZES], color=s["color"],
                            marker=s["marker"], markerfacecolor="none", linestyle="--",
                            label=f'{s["label"]} 시스템')
            for c, ls in [(1, "-"), (8, ":")]:
                axes[i][1].plot(x, [srv[(ipc, mode, z, c)]["vcs"] for z in SIZES], color=s["color"],
                                marker=s["marker"], linestyle=ls, label=f'{s["label"]} c={c}')
                axes[i][2].plot(x, [srv[(ipc, mode, z, c)]["hwm"] for z in SIZES], color=s["color"],
                                marker=s["marker"], linestyle=ls, label=f'{s["label"]} c={c}')
        name = MODE_NAME[mode]
        axes[i][0].set_title(f"E0 서버 청크당 CPU (클라이언트 1개) ({name})")
        axes[i][0].set_ylabel("서버 CPU 시간 (µs/청크)")
        axes[i][1].set_title(f"E0 서버 자발적 문맥 교환 ({name})")
        axes[i][1].set_ylabel("자발적 문맥 교환 (회/청크)")
        axes[i][2].set_title(f"E0 서버 최대 메모리 ({name})")
        axes[i][2].set_ylabel("서버 최대 메모리 VmHWM (MB)")
        for ax in axes[i]:
            ax.set_xticks(x, [SIZE_NAME[z] for z in SIZES])
            ax.set_xlabel("청크 크기")
            ax.set_ylim(bottom=0)
            ax.grid(alpha=0.3)
            ax.legend(fontsize=8)
    save(fig, "fig6-4")


def fig6_5(agg):
    """그림 6-5: 같은 설정(기본판, 클라이언트 8)을 다른 회차에 잰 결과.
    조건마다 한 칸, x축은 회차. 그 회차에 없는 IPC는 그리지 않는다."""
    sessions = [("E0", agg), ("E1 (e1_per)", aggregate(exp_dir("e1_per"))),
                ("E2 (e2_rw_k8)", aggregate(exp_dir("e2_rw_k8"))),
                ("E5 기본판 (e5_base)", aggregate(exp_dir("e5_base")))]
    conds = [("stats", 4096), ("stats", 65536), ("stats", 262144),
             ("norm", 4096), ("norm", 16384), ("norm", 65536), ("norm", 262144)]
    fig, axes = plt.subplots(2, len(conds), figsize=(24, 7.5))
    for j, (mode, size) in enumerate(conds):
        # 이 조건을 잰 회차만 x축에 놓는다
        here = [(name, a) for name, a in sessions
                if any((ipc, mode, size, 8) in a for ipc in ["pipe", "shm"])]
        for ipc in ["pipe", "shm"]:
            xs, lat, thr = [], [], []
            for k, (name, a) in enumerate(here):
                v = a.get((ipc, mode, size, 8))
                if v:
                    xs.append(k); lat.append(v["median"]); thr.append(v["thr"])
            s = STYLE[ipc]
            axes[0][j].plot(xs, lat, color=s["color"], marker=s["marker"], linestyle="none",
                            markersize=8, label=s["label"])
            axes[1][j].plot(xs, thr, color=s["color"], marker=s["marker"], linestyle="none",
                            markersize=8, label=s["label"])
        axes[0][j].set_title(f"{MODE_NAME[mode]} {SIZE_NAME[size]}, 클라이언트 8")
        for ax in (axes[0][j], axes[1][j]):
            ax.set_xticks(range(len(here)), [n for n, _ in here], rotation=30, ha="right",
                          fontsize=8)
            ax.set_xlim(-0.5, len(here) - 0.5)
            ax.set_ylim(bottom=0)
            ax.grid(alpha=0.3)
    axes[0][0].set_ylabel("중앙값 요청 지연 (µs)")
    axes[1][0].set_ylabel("처리량 (청크/s)")
    axes[0][0].legend(fontsize=9)
    fig.suptitle("같은 설정을 다른 측정 회차에 잰 결과 (서버 설정이 기본판과 같은 실험만)")
    save(fig, "fig6-5")


def fig6_7():
    """그림 6-7: E1 클라이언트별 통계 락 범위 (클라이언트별 mutex vs 테이블 mutex 1개), 클라이언트 8"""
    per, table = aggregate(exp_dir("e1_per")), aggregate(exp_dir("e1_table"))
    conds = [("stats", 4096), ("stats", 262144), ("norm", 4096), ("norm", 262144)]
    fig, axes = plt.subplots(2, 4, figsize=(18, 8))
    width = 0.35
    for j, (mode, size) in enumerate(conds):
        for k, ipc in enumerate(["pipe", "shm"]):
            color = STYLE[ipc]["color"]
            for off, (a, alpha, name) in zip([-width / 2, width / 2],
                                              [(per, 1.0, "클라이언트별 락"), (table, 0.45, "테이블 락")]):
                v = a[(ipc, mode, size, 8)]
                axes[0][j].errorbar([k + off], [v["median"]], yerr=[[0], [v["p99"] - v["median"]]],
                                    color=color, alpha=alpha, marker=STYLE[ipc]["marker"], capsize=4,
                                    label=f'{STYLE[ipc]["label"]}, {name}')
                axes[1][j].bar([k + off], [v["thr"]], width, color=color, alpha=alpha,
                               label=f'{STYLE[ipc]["label"]}, {name}')
        axes[0][j].set_title(f"E1 락 범위: {MODE_NAME[mode]} {SIZE_NAME[size]}, 클라이언트 8")
        axes[0][j].set_ylabel("요청 지연 (µs, 점: 중앙값, 막대: p99)")
        axes[1][j].set_ylabel("처리량 (청크/s)")
        for ax in (axes[0][j], axes[1][j]):
            ax.set_xticks([0, 1], ["파이프", "공유 메모리"])
            ax.set_xlabel("IPC (진한 색: 클라이언트별 락, 연한 색: 테이블 락)")
            ax.set_ylim(bottom=0)
            ax.grid(alpha=0.3, axis="y")
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(f"{OUT}/fig6-7.png", dpi=150)
    plt.close(fig)


def fig6_8():
    """그림 6-8: E2 전체 통계 락 종류(rwlock / mutex)와 쓰기 간격 K, 통계 모드 클라이언트 8"""
    K = [1, 8, 64]
    runs = {(lock, k): aggregate(exp_dir(f"e2_{lock}_k{k}")) for lock in ["rw", "mx"] for k in K}
    lock_name = {"rw": "읽기-쓰기 락", "mx": "뮤텍스"}
    line = {"rw": "-", "mx": "--"}
    fig, axes = plt.subplots(2, 2, figsize=(15, 8))
    for j, size in enumerate([4096, 65536]):
        for ipc in ["pipe", "shm"]:
            s = STYLE[ipc]
            for lock in ["rw", "mx"]:
                v = [runs[(lock, k)][(ipc, "stats", size, 8)] for k in K]
                fill = s["color"] if lock == "rw" else "white"
                axes[0][j].plot(K, [x["median"] for x in v], color=s["color"], marker=s["marker"],
                                markerfacecolor=fill, linestyle=line[lock],
                                label=f'{s["label"]} {lock_name[lock]}')
                axes[1][j].plot(K, [x["thr"] for x in v], color=s["color"], marker=s["marker"],
                                markerfacecolor=fill, linestyle=line[lock],
                                label=f'{s["label"]} {lock_name[lock]}')
        axes[0][j].set_title(f"E2 전체 통계 락: 통계 {SIZE_NAME[size]}, 클라이언트 8")
        axes[0][j].set_ylabel("중앙값 요청 지연 (µs)")
        axes[1][j].set_ylabel("처리량 (청크/s)")
        for ax in (axes[0][j], axes[1][j]):
            ax.set_xscale("log", base=2)
            ax.set_xticks(K, [str(k) for k in K])
            ax.set_xlabel("K (K청크마다 전체 통계 쓰기)")
            ax.set_ylim(bottom=0)
            ax.grid(alpha=0.3)
            ax.legend(fontsize=8)
    save(fig, "fig6-8")


def fig6_9():
    """그림 6-9: E5 개선 전후 (공유 메모리, 정규화 모드). 기본판 vs 제자리 처리"""
    d = {"base": exp_dir("e5_base"), "inplace": exp_dir("e5_inplace")}
    a = {k: aggregate(v) for k, v in d.items()}
    sv = {k: server(v) for k, v in d.items()}
    look = {"base": dict(color="tab:gray", marker="o", label="기본판"),
            "inplace": dict(color="tab:green", marker="D", label="제자리 처리")}
    fig, axes = plt.subplots(4, 4, figsize=(18, 15))
    for j, size in enumerate(SIZES):
        for k in ["base", "inplace"]:
            s = look[k]
            v = [a[k][("shm", "norm", size, c)] for c in CLIENTS]
            lat_errorbar(axes[0][j], CLIENTS, [x["median"] for x in v], [x["p99"] for x in v], None, s)
            axes[1][j].plot(CLIENTS, [x["thr"] for x in v], color=s["color"], marker=s["marker"],
                            label=s["label"])
            w = [sv[k][("shm", "norm", size, c)] for c in CLIENTS]
            axes[2][j].plot(CLIENTS, [x["hwm"] for x in w], color=s["color"], marker=s["marker"],
                            label=s["label"])
            axes[3][j].plot(CLIENTS, [x["cpu"] for x in w], color=s["color"], marker=s["marker"],
                            label=s["label"])
        axes[0][j].set_title(f"E5 공유 메모리 정규화, 청크 {SIZE_NAME[size]}")
        axes[0][j].set_ylabel("요청 지연 (µs, 점: 중앙값, 막대: p99)")
        axes[1][j].set_ylabel("처리량 (청크/s)")
        axes[2][j].set_ylabel("서버 최대 메모리 (MB)")
        axes[3][j].set_ylabel("서버 CPU (µs/청크)")
        for ax in axes[:, j]:
            clients_axis(ax)
            ax.set_ylim(bottom=0)
    axes[0][0].legend(fontsize=8)
    save(fig, "fig6-9")


def fig6_10():
    """그림 6-10: E5 번갈아 다시 측정 (scripts/run_e5alt.sh). 회차별 지연 중앙값, 기존판 vs 개선판
    지연 = 같은 실행 안 클라이언트별 중앙값의 중앙값 -> 실행들의 중앙값 (scripts/e5alt_sum.py와 같음)
    1·3·5회차는 기존판을, 2·4회차는 개선판을 먼저 쟀다"""
    lat = defaultdict(dict)                       # (size, clients) -> {(회차, 판): µs}
    for d in sorted(glob.glob("data/app/e5alt_r*_*")):
        name = os.path.basename(d)                # e5alt_r1_base_20261130_015015
        r, v = int(name.split("_")[1][1:]), name.split("_")[2]
        runs = defaultdict(lambda: defaultdict(list))
        for x in read_csv(f"{d}/client_summary.csv"):
            runs[(int(x["size"]), int(x["clients"]))][x["run"]].append(float(x["median_us"]))
        for k, rs in runs.items():
            lat[k][(r, v)] = st.median(st.median(cs) for cs in rs.values())
    if not lat:
        raise SystemExit("결과 폴더 없음: data/app/e5alt_r*")
    rounds = sorted({r for k in lat for (r, _) in lat[k]})
    look = {"base": dict(color="tab:gray", marker="o", label="기존판 (복사 후 처리)"),
            "inplace": dict(color="tab:green", marker="D", label="개선판 (제자리 처리)")}
    fig, axes = plt.subplots(2, 4, figsize=(18, 8.5))
    for i, size in enumerate([65536, 262144]):
        for j, c in enumerate(CLIENTS):
            ax, L = axes[i][j], lat[(size, c)]
            for v in ["base", "inplace"]:
                ax.plot(rounds, [L[(r, v)] for r in rounds], linewidth=1.5, **look[v])
            ch = st.median(100 * (L[(r, "inplace")] / L[(r, "base")] - 1) for r in rounds)
            win = sum(L[(r, "inplace")] < L[(r, "base")] for r in rounds)
            res = f"지연 {ch:+.0f}%, 개선판 빠름 {win}/{len(rounds)}" if win >= 4 else f"판단 못 함 ({win}/{len(rounds)})"
            ax.set_title(f"{SIZE_NAME[size]}, 클라이언트 {c}: {res}", fontsize=11)
            ax.set_xticks(rounds, [f"{r}\n{'기존 먼저' if r % 2 else '개선 먼저'}" for r in rounds],
                          fontsize=8)
            ax.grid(alpha=0.3)
            lo = min(L.values()); hi = max(L.values())
            ax.set_ylim(lo - 0.15 * (hi - lo) - 5, hi + 0.15 * (hi - lo) + 5)
            if j == 0:
                ax.set_ylabel("요청 지연 중앙값 (µs)")
            if i == 1:
                ax.set_xlabel("회차 (먼저 잰 판)")
    axes[0][0].legend(fontsize=8)
    fig.suptitle("E5 번갈아 다시 측정: 공유 메모리, 정규화 모드, 회차마다 조건당 10번", fontsize=13)
    save(fig, "fig6-10")


def fig6_6():
    """그림 6-6: E3 워커 수, 정규화 256KB 클라이언트 8"""
    W = [1, 2, 4, 8]
    a = {w: aggregate(exp_dir(f"e3_w{w}")) for w in W}
    fig, axes = plt.subplots(1, 3, figsize=(18, 4.8))
    for ipc in ["pipe", "shm"]:
        s = STYLE[ipc]
        v = [a[w][(ipc, "norm", 262144, 8)] for w in W]
        lat_errorbar(axes[0], W, [x["median"] for x in v], [x["p99"] for x in v], None, s)
        axes[1].plot(W, [x["thr"] for x in v], color=s["color"], marker=s["marker"], label=s["label"])
    ratio = [a[w][("pipe", "norm", 262144, 8)]["median"] / a[w][("shm", "norm", 262144, 8)]["median"]
             for w in W]
    axes[2].bar(range(len(W)), ratio, color="tab:purple", width=0.5)
    for i, r in enumerate(ratio):
        axes[2].text(i, r + 0.03, f"{r:.2f}", ha="center", fontsize=10)
    axes[2].axhline(1, color="black", linewidth=1)
    axes[2].set_xticks(range(len(W)), [str(w) for w in W])
    axes[2].set_xlabel("서버 워커 수")
    axes[2].set_ylabel("파이프 / 공유 메모리 (배)")
    axes[2].set_title("지연 배수 (중앙값)")
    axes[2].grid(alpha=0.3, axis="y")
    axes[0].set_title("E3 요청 지연 (정규화 256KB, 클라이언트 8)")
    axes[0].set_ylabel("요청 지연 (µs, 점: 중앙값, 막대: p99)")
    axes[1].set_title("E3 처리량")
    axes[1].set_ylabel("처리량 (청크/s)")
    for ax in axes[:2]:
        ax.set_xscale("log", base=2)
        ax.set_xticks(W, [str(w) for w in W])
        ax.set_xlabel("서버 워커 수")
        ax.set_ylim(bottom=0)
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)
    save(fig, "fig6-6")


def write_table(agg, srv):
    """E0 집계표 (보고서 6.3절, 부록). 64조건 x 한 줄"""
    path = f"{E0}/aggregate.csv"
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ipc", "mode", "size", "clients", "lat_mean_us", "lat_median_us", "lat_p99_us",
                    "lat_max_us", "chunks_per_s", "mb_per_s", "srv_user_us_per_chunk",
                    "srv_sys_us_per_chunk", "srv_vcsw_per_chunk", "srv_vmhwm_mb", "cli_vmhwm_mb"])
        for mode in ["stats", "norm"]:
            for size in SIZES:
                for c in CLIENTS:
                    for ipc in ["pipe", "shm"]:
                        a, v = agg[(ipc, mode, size, c)], srv[(ipc, mode, size, c)]
                        w.writerow([ipc, mode, size, c, f'{a["mean"]:.1f}', f'{a["median"]:.1f}',
                                    f'{a["p99"]:.1f}', f'{a["max"]:.1f}', f'{a["thr"]:.0f}',
                                    f'{a["thr"] * size / MB:.1f}', f'{v["user"]:.1f}', f'{v["sys"]:.1f}',
                                    f'{v["vcs"]:.2f}', f'{v["hwm"]:.1f}', f'{a["cli_hwm"]:.1f}'])
    print("집계표:", path)


def main():
    os.makedirs(OUT, exist_ok=True)
    agg = aggregate(E0)
    # 검산: 보고서 6.3절 표 (통계 4KB c1 = 파이프 102, 공유 메모리 103us)
    print("검산", round(agg[("pipe", "stats", 4096, 1)]["median"]),
          round(agg[("shm", "stats", 4096, 1)]["median"]))
    write_table(agg, server(E0))
    p = phase1()
    fig2_1(p)
    fig2_2(p)
    fig2_3(p)
    fig2_4(p)
    fig2_5(p)
    fig6_1(agg)
    fig6_2(agg)
    fig6_3(agg)
    fig6_4(server(E0))
    fig6_5(agg)
    fig6_6()
    fig6_7()
    fig6_8()
    fig6_9()
    fig6_10()
    print("저장:", sorted(os.listdir(OUT)))


if __name__ == "__main__":
    main()
