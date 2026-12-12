"""모든 실험을 실행하고 결과를 results/ 폴더에 CSV로 저장한다.

실행:  python experiments/run_experiments.py
난수 시드를 고정했으므로 다시 실행해도 같은 숫자가 나온다. (시간 측정값만 컴퓨터마다 다르다)
"""
import csv
import os
import sys
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from signals import FS, make_tone, make_pluck, add_noise   # noqa: E402
from methods import METHODS, autocorr, yin            # noqa: E402

OUT = os.path.join(ROOT, "results")
os.makedirs(OUT, exist_ok=True)

FREQS = np.geomspace(80, 1000, 20)   # 시험할 정답 주파수 20개 (로그 간격)
REPEATS = 30                         # 주파수마다 반복 횟수 (위상·잡음을 매번 새로 뽑음)
KINDS = ["sine", "harmonic", "weak"]
LENGTHS = [1024, 2048, 4096]
SNRS = [None, 20, 10, 5, 0, -5]


def cents(est, true):
    return 1200 * np.log2(est / true)


def run_condition(rows, exp, kind, n, snr, seed):
    rng = np.random.default_rng(seed)
    for f0 in FREQS:
        for _ in range(REPEATS):
            x = add_noise(make_tone(f0, n, kind, rng=rng), snr, rng=rng)
            for name, fn in METHODS.items():
                est = fn(x, FS)
                rows.append([exp, kind, n, "inf" if snr is None else snr,
                             round(f0, 3), name, round(est, 3), round(cents(est, f0), 2)])


def accuracy_experiments():
    rows = []
    seed = 0
    # 실험 1: 소리 종류 × 조각 길이 (잡음 없음)
    for kind in KINDS:
        for n in LENGTHS:
            seed += 1
            run_condition(rows, "length", kind, n, None, seed)
            print(f"  length  {kind:8s} n={n}")
    # 실험 2: 잡음 단계 (배음 소리, 2048 샘플)
    for snr in SNRS:
        seed += 1
        run_condition(rows, "noise", "harmonic", 2048, snr, seed)
        print(f"  noise   snr={snr}")
    with open(os.path.join(OUT, "trials.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["exp", "kind", "n", "snr_db", "f0", "method", "estimate", "cents_error"])
        w.writerows(rows)
    print(f"  -> results/trials.csv ({len(rows)}줄)")


def yin_threshold_experiment():
    """YIN의 문턱값을 바꿔 가며 잡음 속 정답률을 본다. (배음 소리, 2048 샘플)"""
    rows = []
    for i, snr in enumerate([None, 10, 5, 0]):
        rng = np.random.default_rng(500 + i)
        for f0 in FREQS:
            for _ in range(REPEATS):
                x = add_noise(make_tone(f0, 2048, "harmonic", rng=rng), snr, rng=rng)
                for th in [0.1, 0.2, 0.3, 0.5]:
                    est = yin(x, FS, threshold=th)
                    rows.append(["inf" if snr is None else snr, th, round(f0, 3), round(est, 3),
                                 round(cents(est, f0), 2)])
    with open(os.path.join(OUT, "yin_threshold.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["snr_db", "threshold", "f0", "estimate", "cents_error"])
        w.writerows(rows)
    print("  -> results/yin_threshold.csv")


GUITAR = {"E2": 82.41, "A2": 110.00, "D3": 146.83, "G3": 196.00, "B3": 246.94, "E4": 329.63}


def guitar_experiment():
    """기타 여섯 줄을 튕긴 소리(카플러스-스트롱)로 네 방법을 다시 잰다. 잡음 없음."""
    rows = []
    seed = 700
    for excite in ["shape", "noise"]:
        for n in [2048, 4096]:
            for start in [0.0, 0.1, 0.5]:
                seed += 1
                rng = np.random.default_rng(seed)
                for string, f in GUITAR.items():
                    for _ in range(REPEATS):
                        x, f_true = make_pluck(f, n, start, excite, rng=rng)
                        for name, fn in METHODS.items():
                            est = fn(x, FS)
                            rows.append([excite, n, start, string, round(f_true, 3), name, round(est, 3),
                                         round(cents(est, f_true), 2)])
    with open(os.path.join(OUT, "guitar.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["excite", "n", "start_s", "string", "f0", "method", "estimate", "cents_error"])
        w.writerows(rows)
    print(f"  -> results/guitar.csv ({len(rows)}줄)")


def time_one(fn, x, runs):
    ts = []
    for _ in range(runs):
        t0 = time.perf_counter()
        fn(x, FS)
        ts.append(time.perf_counter() - t0)
    return float(np.median(ts)) * 1000  # ms


def timing_experiments():
    rng = np.random.default_rng(99)
    sizes = [512, 1024, 2048, 4096, 8192, 16384]
    variants = dict(METHODS)
    # 시간 복잡도 확인용: τ를 조각 길이의 절반까지 전부 계산하는 버전 (이론상 O(n²))
    variants["자기상관(τ 전부)"] = lambda x, fs: autocorr(x, fs, fmin=1, max_lag=len(x) // 2)
    variants["YIN(τ 전부)"] = lambda x, fs: yin(x, fs, fmin=1, max_lag=len(x) // 2)
    rows = []
    for n in sizes:
        x = make_tone(220.0, n, "harmonic", rng=rng)
        for name, fn in variants.items():
            runs = 30 if n <= 4096 else 10
            ms = time_one(fn, x, runs)
            rows.append([name, n, round(ms, 4)])
        print(f"  timing  n={n}")
    with open(os.path.join(OUT, "timing.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["method", "n", "median_ms"])
        w.writerows(rows)
    print("  -> results/timing.csv")


if __name__ == "__main__":
    if sys.argv[1:] == ["guitar"]:          # 기타 실험만 따로 돌릴 때: python experiments/run_experiments.py guitar
        print("기타 줄 소리 실험")
        guitar_experiment()
        sys.exit(0)
    print("정확도 실험")
    accuracy_experiments()
    print("YIN 문턱값 실험")
    yin_threshold_experiment()
    print("기타 줄 소리 실험")
    guitar_experiment()
    print("속도 실험")
    timing_experiments()
