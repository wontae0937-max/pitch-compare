# 시간으로 볼까, 주파수로 볼까? — 음 높이 찾기 알고리즘 비교

2026-2 **고급알고리즘** 개인프로젝트 · 황원태 (2026193121)

짧은 소리 조각에서 기본 주파수(음 높이)를 찾는 방법 넷을 같은 조건에서 비교했다.

| | 기본 방법 | 개선 방법 |
| --- | --- | --- |
| **시간 쪽** (주기를 찾는다) | 자기상관 | YIN |
| **주파수 쪽** (성분을 쪼갠다) | FFT 최고점 | HPS |

- 코드와 보고서는 모두 [`pitch-compare/`](pitch-compare/) 폴더 안에 있다.
- 보고서: [pitch-compare/report/REPORT.md](pitch-compare/report/REPORT.md) (제출본: `pitch-compare/report/REPORT.pdf`)
- 실험에 쓴 소리는 모두 코드로 만든다. (`src/signals.py`) 실제 음원은 쓰지 않는다.

## 준비물

Python 3.10 이상과 아래 라이브러리.

```sh
cd pitch-compare
pip install -r requirements.txt
```

`numpy`(배열 계산과 FFT), `pandas`(결과 표 정리), `matplotlib`(그래프)를 쓴다.
네 방법은 모두 직접 구현했고, 라이브러리에서 가져온 것은 FFT 계산(`numpy.fft.rfft`) 하나다.

## 돌려보기

`pitch-compare` 폴더로 들어가서 차례로 실행한다.

```sh
cd pitch-compare
python tests/test_methods.py            # 1. 검사: 네 방법이 깨끗한 소리에서 음을 맞히는지
python experiments/run_experiments.py   # 2. 실험: results/*.csv 를 새로 쓴다 (약 30초)
python experiments/analyze.py           # 3. 정리: 요약표와 report/figures/*.png 를 새로 쓴다
```

- 결과 (검사)

```console
ok    자기상관       82.41 Hz ->   82.41 Hz
ok    YIN         82.41 Hz ->   82.41 Hz
...
17 checks, 0 failures
```

난수 시드를 고정했으므로 정확도 숫자는 누가 돌려도 같다. 시간 측정값(`results/timing.csv`)만
컴퓨터마다 다르다.

보고서 PDF를 다시 만들려면 (선택, `markdown`과 `playwright`가 필요):

```sh
pip install markdown playwright && playwright install chromium
python tools/make_pdf.py
```

## 실험

| 실험 | 바꾸는 것 | 고정한 것 |
| --- | --- | --- |
| 1. 소리 종류 × 조각 길이 | 사인파 / 배음 소리 / 기본음이 약한 소리 × 1024 / 2048 / 4096 샘플 | 잡음 없음 |
| 2. 잡음 | SNR 없음 · 20 · 10 · 5 · 0 · −5 dB | 배음 소리, 2048 샘플 |
| 3. YIN 문턱값 | 0.1 · 0.2 · 0.3 · 0.5 × SNR 없음 · 10 · 5 · 0 dB | 배음 소리, 2048 샘플 |
| 4. 처리 시간 | 조각 길이 512 ~ 16384 샘플 | 배음 소리 220 Hz |
| 5. 기타 줄 소리 | 처음 모양(당긴 모양 / 잡음) × 2048 / 4096 샘플 × 튕긴 뒤 0 · 0.1 · 0.5초 | 기타 여섯 줄 E2~E4 |

실험 1~3은 조건마다 정답 주파수 20개(80~1000 Hz, 로그 간격) × 30번 반복 = 600번 잰다. 실험 5는
카플러스-스트롱 방식으로 기타 줄을 튕긴 소리를 코드로 만들어, 조건마다 여섯 줄 × 30번 = 180번 잰다. 샘플링 주파수는
44.1 kHz, 찾는 범위는 네 방법 모두 60~1200 Hz다.

## 저장소 구조

```plaintext
저장소/
├── README.md                 # 이 파일
└── pitch-compare/
    ├── src/
    │   ├── signals.py            # 실험용 소리 만들기 (사인파 · 배음 · 기본음이 약한 소리 · 기타 줄, 잡음)
    │   └── methods.py            # 네 방법: autocorr · yin · fft_peak · hps
    ├── experiments/
    │   ├── run_experiments.py    # 실험 1~5를 돌려 results/ 에 CSV로 저장
    │   └── analyze.py            # 요약표(results/summary_*.csv)와 그래프(report/figures/)
    ├── tests/
    │   └── test_methods.py       # 간단한 검사 (프레임워크 없이 직접 씀)
    ├── results/                  # 측정값 원본 (trials · yin_threshold · guitar · timing .csv)과 요약표
    ├── report/
    │   ├── REPORT.md · REPORT.pdf  # 보고서 (PDF가 제출본)
    │   └── figures/*.png         # 그래프 (analyze.py가 만든다)
    ├── tools/make_pdf.py         # REPORT.md → REPORT.pdf
    └── requirements.txt
```
