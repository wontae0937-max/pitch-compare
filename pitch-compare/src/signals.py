"""실험용 소리를 코드로 만든다. 정답 주파수를 알고 있으므로 정확도를 숫자로 잴 수 있다."""
import numpy as np

FS = 44100  # 샘플링 주파수 (Hz)


def make_tone(f0, n, kind="harmonic", fs=FS, rng=None):
    """길이 n 샘플의 소리 조각을 만든다.

    kind
      - "sine"     : 순수한 사인파 (배음 없음)
      - "harmonic" : 배음 8개, k번째 배음의 크기 1/k (일반적인 악기 흉내)
      - "weak"     : 기본음이 약하고 2배음이 가장 큰 소리 (기본음 0.2, 2배음 1.0, 이후 1/k)
    위상은 rng로 무작위로 정한다. 배음이 나이퀴스트 주파수를 넘으면 뺀다.
    """
    rng = np.random.default_rng() if rng is None else rng
    t = np.arange(n) / fs
    if kind == "sine":
        amps = [1.0]
    elif kind == "harmonic":
        amps = [1.0 / k for k in range(1, 9)]
    elif kind == "weak":
        amps = [0.2, 1.0] + [1.0 / k for k in range(3, 9)]
    else:
        raise ValueError(kind)
    x = np.zeros(n)
    for k, a in enumerate(amps, start=1):
        if k * f0 >= fs / 2:
            break
        x += a * np.sin(2 * np.pi * k * f0 * t + rng.uniform(0, 2 * np.pi))
    return x / np.max(np.abs(x))


def make_pluck(f_target, n, start=0.0, excite="shape", fs=FS, decay=0.996, pick=0.2, rng=None):
    """카플러스-스트롱(Karplus–Strong) 방식으로 기타 줄을 튕긴 소리를 흉내 낸다.

    길이 L의 버퍼에 줄을 튕긴 처음 모양을 넣은 뒤, 매 샘플 y[t] = decay · (y[t−L] + y[t−L−1]) / 2 를 반복한다.
    평균을 내는 단계가 높은 배음을 빨리 줄이고 decay가 전체 소리를 줄인다.

    excite (처음 모양)
      - "shape": 손가락으로 줄을 당긴 모양. pick 지점이 꼭짓점인 삼각형에 작은 잡음(10%)을 더한다.
                 실제 튕긴 줄처럼 배음이 1/k²로 줄고, pick 지점에 맞는 배음은 약해진다.
      - "noise": 원래 카플러스-스트롱처럼 잡음으로 채운다. 배음 크기가 무작위로 들쭉날쭉해진다.
    pick: 줄의 어디를 튕겼는지 (0.2 = 브리지에서 1/5 지점).
    start: 튕긴 뒤 몇 초 지난 곳부터 조각을 자를지 (0 = 튕기는 순간).

    이 방식의 주기는 L + 0.5 샘플이므로, 실제 기본 주파수는 f_target과 조금 다르다.
    (x, 실제 기본 주파수)를 함께 돌려준다.
    """
    rng = np.random.default_rng() if rng is None else rng
    L = int(round(fs / f_target - 0.5))
    f_true = fs / (L + 0.5)
    if excite == "shape":
        pos = np.arange(L + 1) / L
        exc = np.where(pos < pick, pos / pick, (1 - pos) / (1 - pick))   # 꼭짓점이 pick인 삼각형
        exc = exc - np.mean(exc) + 0.1 * rng.uniform(-1, 1, L + 1)
    elif excite == "noise":
        exc = rng.uniform(-1, 1, L + 1)
        shift = int(round(pick * L))                # 튕긴 위치의 효과 (빗살 필터)
        exc = exc - np.concatenate([np.zeros(shift), exc[:-shift]])
    else:
        raise ValueError(excite)
    total = int(start * fs) + n
    y = np.zeros(L + 1 + total + L)
    y[: L + 1] = exc
    s = L + 1
    while s < len(y):                               # 한 주기(L 샘플)씩 한꺼번에 계산
        e = min(s + L, len(y))
        y[s:e] = decay * 0.5 * (y[s - L : e - L] + y[s - L - 1 : e - L - 1])
        s = e
    x = y[L + 1 + int(start * fs) : L + 1 + total]
    x = x - np.mean(x)
    return x / np.max(np.abs(x)), f_true


def add_noise(x, snr_db, rng=None):
    """신호 대 잡음비(SNR, dB)에 맞춰 백색 잡음을 더한다. snr_db=None이면 그대로 돌려준다."""
    if snr_db is None:
        return x
    rng = np.random.default_rng() if rng is None else rng
    p_signal = np.mean(x ** 2)
    p_noise = p_signal / (10 ** (snr_db / 10))
    return x + rng.normal(0, np.sqrt(p_noise), len(x))
