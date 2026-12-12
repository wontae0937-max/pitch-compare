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


def add_noise(x, snr_db, rng=None):
    """신호 대 잡음비(SNR, dB)에 맞춰 백색 잡음을 더한다. snr_db=None이면 그대로 돌려준다."""
    if snr_db is None:
        return x
    rng = np.random.default_rng() if rng is None else rng
    p_signal = np.mean(x ** 2)
    p_noise = p_signal / (10 ** (snr_db / 10))
    return x + rng.normal(0, np.sqrt(p_noise), len(x))
