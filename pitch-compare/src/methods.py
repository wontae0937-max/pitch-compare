"""음 높이(기본 주파수)를 찾는 네 가지 방법.

네 방법 모두 같은 입력(소리 조각 x, 샘플링 주파수 fs)과 같은 탐색 범위(FMIN~FMAX)를 쓴다.
모두 직접 구현했고, 외부 라이브러리는 FFT 계산(numpy.fft)에만 쓴다.
"""
import numpy as np

FMIN, FMAX = 60.0, 1200.0  # 찾을 주파수 범위 (Hz)


# ---------------------------------------------------------------- 시간 쪽
def autocorr(x, fs, fmin=FMIN, fmax=FMAX, max_lag=None):
    """방법 ① 자기상관.

    r(τ) = Σ x[i]·x[i+τ] 를 τ마다 직접 계산한다. (정수 τ)
    τ=0 근처의 큰 봉우리를 피하려고 r(τ)가 처음 0 아래로 내려간 뒤부터 보고,
    그 범위에서 r(τ)가 가장 큰 τ를 주기로 본다.  주파수 = fs / τ
    max_lag를 주면 그 τ까지만 계산한다. (속도 실험용)
    """
    x = x - np.mean(x)
    n = len(x)
    tau_min = int(fs / fmax)
    tau_max = min(int(fs / fmin), n - 1) if max_lag is None else min(max_lag, n - 1)
    r = np.empty(tau_max + 1)
    for tau in range(tau_max + 1):          # 직접 계산: τ 하나에 O(n)
        r[tau] = np.dot(x[: n - tau], x[tau:])
    neg = np.nonzero(r[: tau_max + 1] < 0)[0]
    start = max(tau_min, int(neg[0])) if len(neg) else tau_min
    tau = start + int(np.argmax(r[start : tau_max + 1]))
    return fs / tau


def yin(x, fs, fmin=FMIN, fmax=FMAX, threshold=0.1, max_lag=None):
    """방법 ② YIN (de Cheveigné & Kawahara, 2002)

    1) 차이 함수 d(τ) = Σ (x[i] − x[i+τ])²            (창 길이 W = n − τmax 로 고정)
    2) 누적 평균 정규화 d'(τ) = d(τ) / ((1/τ) Σ_{j≤τ} d(j)),  d'(0) = 1
    3) d'(τ)가 문턱값 아래로 처음 내려간 뒤의 첫 극소점 τ를 고른다 (없으면 전체 최솟값)
    4) 포물선 보간으로 τ를 소수점까지 다듬는다.  주파수 = fs / τ
    """
    x = x - np.mean(x)
    n = len(x)
    tau_min = int(fs / fmax)
    tau_max = int(fs / fmin) if max_lag is None else max_lag
    tau_max = min(tau_max, n // 2)
    w = n - tau_max
    d = np.zeros(tau_max + 1)
    for tau in range(1, tau_max + 1):       # 직접 계산: τ 하나에 O(W)
        diff = x[:w] - x[tau : tau + w]
        d[tau] = np.dot(diff, diff)
    dn = np.ones(tau_max + 1)
    cums = np.cumsum(d[1:])
    dn[1:] = d[1:] * np.arange(1, tau_max + 1) / np.where(cums == 0, 1, cums)

    tau = None
    t = tau_min
    while t < tau_max:
        if dn[t] < threshold:
            while t + 1 < tau_max and dn[t + 1] < dn[t]:
                t += 1
            tau = t
            break
        t += 1
    if tau is None:
        tau = tau_min + int(np.argmin(dn[tau_min : tau_max + 1]))
    if 0 < tau < tau_max:                   # 포물선 보간
        a, b, c = dn[tau - 1], dn[tau], dn[tau + 1]
        den = a - 2 * b + c
        shift = 0.5 * (a - c) / den if den != 0 else 0.0
        return fs / (tau + shift)
    return fs / tau


# ---------------------------------------------------------------- 주파수 쪽
def _spectrum(x):
    x = x - np.mean(x)
    return np.abs(np.fft.rfft(x * np.hanning(len(x))))   # Hann 창 + FFT


def fft_peak(x, fs, fmin=FMIN, fmax=FMAX):
    """방법 ③ FFT 최고점.

    Hann 창을 곱해 FFT로 스펙트럼을 구하고, 범위 안에서 가장 큰 칸 k를 고른다.
    주파수 = k · fs / n   (보간 없음: 한 칸 폭이 그대로 해상도)
    """
    n = len(x)
    s = _spectrum(x)
    k_lo, k_hi = int(np.ceil(fmin * n / fs)), int(fmax * n / fs)
    k = k_lo + int(np.argmax(s[k_lo : k_hi + 1]))
    return k * fs / n


def hps(x, fs, fmin=FMIN, fmax=FMAX, harmonics=4):
    """방법 ④ HPS (Harmonic Product Spectrum)

    스펙트럼 S(k)를 1/2, 1/3, 1/4로 줄인 사본 S(2k), S(3k), S(4k)를 원래 것과 곱한다.
    배음이 모두 겹치는 기본음 자리만 크게 남으므로 그 칸 k를 고른다.  주파수 = k · fs / n
    """
    n = len(x)
    s = _spectrum(x)
    k_lo, k_hi = int(np.ceil(fmin * n / fs)), int(fmax * n / fs)
    p = np.log(s[: k_hi + 1] + 1e-12)        # 곱 대신 로그를 더한다 (결과는 같고, 값이 넘치지 않는다)
    for h in range(2, harmonics + 1):
        idx = np.arange(k_hi + 1) * h
        valid = idx < len(s)
        p[valid] += np.log(s[idx[valid]] + 1e-12)
        p[~valid] += np.log(1e-12)
    k = k_lo + int(np.argmax(p[k_lo : k_hi + 1]))
    return k * fs / n


METHODS = {
    "자기상관": autocorr,
    "YIN": yin,
    "FFT 최고점": fft_peak,
    "HPS": hps,
}
