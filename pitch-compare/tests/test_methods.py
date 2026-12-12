"""간단한 검사: 깨끗한 배음 소리에서 네 방법이 음 이름(±50센트)을 맞히는지 본다.

실행:  python tests/test_methods.py
FFT 최고점과 HPS는 칸 폭 때문에 낮은 음에서 틀리는 것이 정상이라(보고서 5장) 440Hz 위에서만 검사한다.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from signals import FS, make_tone, add_noise   # noqa: E402
from methods import METHODS                    # noqa: E402


def cents(a, b):
    return 1200 * np.log2(a / b)


def main():
    rng = np.random.default_rng(1)
    checks = fails = 0
    cases = [(name, f0) for name in ("자기상관", "YIN") for f0 in (82.41, 110, 220, 440, 880)]
    cases += [(name, f0) for name in ("FFT 최고점", "HPS") for f0 in (440, 660, 880)]
    for name, f0 in cases:
        x = make_tone(f0, 4096, "harmonic", rng=rng)
        est = METHODS[name](x, FS)
        ok = abs(cents(est, f0)) < 50
        checks += 1
        fails += not ok
        print(f"{'ok  ' if ok else 'FAIL'}  {name:8s} {f0:7.2f} Hz -> {est:7.2f} Hz")
    # 잡음 함수: 요청한 SNR이 나오는지
    x = make_tone(220, 44100, "sine", rng=rng)
    y = add_noise(x, 10, rng=rng)
    snr = 10 * np.log10(np.mean(x ** 2) / np.mean((y - x) ** 2))
    ok = abs(snr - 10) < 0.3
    checks += 1
    fails += not ok
    print(f"{'ok  ' if ok else 'FAIL'}  add_noise SNR 10 dB -> {snr:.2f} dB")
    print(f"{checks} checks, {fails} failures")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
