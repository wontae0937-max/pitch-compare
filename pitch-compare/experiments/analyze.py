"""results/의 CSV를 읽어 요약표(results/summary_*.csv)와 그래프(report/figures/*.png)를 만든다.

실행:  python experiments/analyze.py   (run_experiments.py를 먼저 실행)
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt          # noqa: E402
from matplotlib import font_manager      # noqa: E402
import numpy as np                       # noqa: E402
import pandas as pd                      # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES, FIG = os.path.join(ROOT, "results"), os.path.join(ROOT, "report", "figures")
os.makedirs(FIG, exist_ok=True)

# 한글 글꼴: 설치된 것 중 하나를 고른다
for name in ["Malgun Gothic", "AppleGothic", "NanumGothic", "Noto Sans CJK KR", "Noto Sans CJK JP"]:
    if any(name == f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = name
        break
plt.rcParams.update({"axes.unicode_minus": False, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#9AA3AD", "axes.labelcolor": "#2B333B", "xtick.color": "#4A5563",
                     "ytick.color": "#4A5563", "axes.grid": True, "grid.color": "#E6E8EB", "grid.linewidth": 0.8,
                     "figure.dpi": 150, "font.size": 10})

ORDER = ["자기상관", "YIN", "FFT 최고점", "HPS"]
COLOR = {"자기상관": "#5B93E0", "YIN": "#26559C", "FFT 최고점": "#EE9442", "HPS": "#B0581A"}
STYLE = {"자기상관": ("o", "-"), "YIN": ("s", "-"), "FFT 최고점": ("^", "--"), "HPS": ("D", "--")}
KIND_KO = {"sine": "순수 사인파", "harmonic": "배음 소리", "weak": "기본음이 약한 소리"}

df = pd.read_csv(os.path.join(RES, "trials.csv"), dtype={"snr_db": str})
c = df["cents_error"]
df["correct"] = c.abs() < 50                                     # 반음의 절반(50센트) 안 = 음 이름을 맞힘
mult_up = [1200 * np.log2(k) for k in (2, 3, 4)]
# 배수 오류: 2·3·4배(또는 1/2·1/3·1/4) 근처 ±150센트. FFT 칸 폭 때문에 배수 오류도 조금 어긋나므로 넉넉하게 잡는다
df["octave_up"] = np.any([np.abs(c - m) < 150 for m in mult_up], axis=0)
df["octave_down"] = np.any([np.abs(c + m) < 150 for m in mult_up], axis=0)
df["other"] = ~(df.correct | df.octave_up | df.octave_down)


def summarize(g):
    ok = g[g.correct]
    return pd.Series({
        "정답률(%)": 100 * g.correct.mean(),
        "위로 배수 오류(%)": 100 * g.octave_up.mean(),
        "아래로 배수 오류(%)": 100 * g.octave_down.mean(),
        "기타 오류(%)": 100 * g.other.mean(),
        "맞힌 것의 평균 오차(센트)": ok.cents_error.abs().mean() if len(ok) else np.nan,
    })


length = df[df.exp == "length"]
s_len = length.groupby(["kind", "n", "method"]).apply(summarize, include_groups=False).round(1)
s_len.to_csv(os.path.join(RES, "summary_length.csv"), encoding="utf-8-sig")
noise = df[df.exp == "noise"]
s_noise = noise.groupby(["snr_db", "method"]).apply(summarize, include_groups=False).round(1)
s_noise.to_csv(os.path.join(RES, "summary_noise.csv"), encoding="utf-8-sig")


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, name), facecolor="white")
    plt.close(fig)


# 그림 1: 소리 종류별 정답률 (2048 샘플, 잡음 없음)
fig, axes = plt.subplots(1, 3, figsize=(10, 3.4), sharey=True)
for ax, kind in zip(axes, ["sine", "harmonic", "weak"]):
    vals = [s_len.loc[(kind, 2048, m), "정답률(%)"] for m in ORDER]
    bars = ax.bar(range(4), vals, color=[COLOR[m] for m in ORDER], width=0.66, edgecolor="white", linewidth=2)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 2, f"{v:.0f}", ha="center", fontsize=9, color="#2B333B")
    ax.set_xticks(range(4), ORDER, fontsize=9)
    ax.set_title(KIND_KO[kind], fontsize=11, color="#15202B")
    ax.set_ylim(0, 112)
    ax.grid(axis="x", visible=False)
axes[0].set_ylabel("정답률 (%, ±50센트 안)")
save(fig, "fig1_accuracy_by_kind.png")

# 그림 2: 오류 종류 (2048 샘플, 잡음 없음) - 누적 막대 그래프
fig, axes = plt.subplots(1, 3, figsize=(10, 3.4), sharey=True)
parts = [("정답률(%)", "#7FB77E", "맞힘"), ("위로 배수 오류(%)", "#E36F5A", "위로 배수(2·3·4배)"),
         ("아래로 배수 오류(%)", "#6A6FC9", "아래로 배수(1/2·1/3·1/4)"), ("기타 오류(%)", "#B8BEC6", "기타")]
for ax, kind in zip(axes, ["sine", "harmonic", "weak"]):
    bottom = np.zeros(4)
    for col, colr, lab in parts:
        v = np.array([s_len.loc[(kind, 2048, m), col] for m in ORDER])
        ax.bar(range(4), v, bottom=bottom, color=colr, width=0.66, edgecolor="white", linewidth=1.5, label=lab)
        bottom += v
    ax.set_xticks(range(4), ORDER, fontsize=9)
    ax.set_title(KIND_KO[kind], fontsize=11, color="#15202B")
    ax.grid(axis="x", visible=False)
axes[0].set_ylabel("비율 (%)")
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=4, frameon=False, fontsize=9)
fig.tight_layout(rect=(0, 0.08, 1, 1))
fig.savefig(os.path.join(FIG, "fig2_error_types.png"), facecolor="white")
plt.close(fig)


def lines(ax, xs, ys_by_m, logx=False):
    for m in ORDER:
        mk, ls = STYLE[m]
        ax.plot(xs, ys_by_m[m], marker=mk, linestyle=ls, color=COLOR[m], linewidth=2, markersize=6, label=m)
    if logx:
        ax.set_xscale("log")


# 그림 3: 조각 길이별 정답률 (배음 소리 / 기본음이 약한 소리)
fig, axes = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
for ax, kind in zip(axes, ["harmonic", "weak"]):
    lines(ax, range(3), {m: [s_len.loc[(kind, n, m), "정답률(%)"] for n in [1024, 2048, 4096]] for m in ORDER})
    ax.set_xticks(range(3), ["1024\n(23ms)", "2048\n(46ms)", "4096\n(93ms)"])
    ax.set_title(KIND_KO[kind], fontsize=11, color="#15202B")
    ax.set_xlabel("조각 길이 (샘플)")
    ax.set_ylim(0, 105)
axes[0].set_ylabel("정답률 (%)")
axes[1].legend(frameon=False, fontsize=9, loc="lower right")
save(fig, "fig3_accuracy_by_length.png")

# 그림 4: 주파수별 세밀한 오차 (배음 소리, 4096 / 1024 샘플, 맞힌 것만, 중앙값)
fig, axes = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
for ax, n in zip(axes, [1024, 4096]):
    sub = length[(length.kind == "harmonic") & (length.n == n) & length.correct]
    med = sub.groupby(["method", "f0"]).cents_error.apply(lambda s: s.abs().median()).unstack(0)
    lines(ax, med.index, {m: med[m] for m in ORDER}, logx=True)
    ax.set_title(f"배음 소리 · {n} 샘플", fontsize=11, color="#15202B")
    ax.set_xlabel("정답 주파수 (Hz, 로그 눈금)")
    ax.set_xticks([100, 200, 500, 1000], ["100", "200", "500", "1000"])
axes[0].set_ylabel("오차 중앙값 (센트, 맞힌 것만)")
axes[1].legend(frameon=False, fontsize=9)
save(fig, "fig4_fine_error_by_freq.png")

# 그림 5: 잡음에 따른 정답률 (배음 소리, 2048 샘플)
snr_order = ["inf", "20", "10", "5", "0", "-5"]
fig, ax = plt.subplots(figsize=(6.4, 3.6))
lines(ax, range(6), {m: [s_noise.loc[(s, m), "정답률(%)"] for s in snr_order] for m in ORDER})
ax.set_xticks(range(6), ["잡음 없음", "20", "10", "5", "0", "−5"])
ax.set_xlabel("신호 대 잡음비 SNR (dB, 오른쪽일수록 잡음이 큼)")
ax.set_ylabel("정답률 (%)")
ax.set_ylim(0, 105)
ax.legend(frameon=False, fontsize=9, loc="lower left")
save(fig, "fig5_accuracy_by_noise.png")

# 그림 6: 처리 시간 (로그-로그)
tm = pd.read_csv(os.path.join(RES, "timing.csv"))
fig, ax = plt.subplots(figsize=(6.6, 4))
for m in ORDER:
    d = tm[tm.method == m]
    mk, ls = STYLE[m]
    ax.plot(d.n, d.median_ms, marker=mk, linestyle=ls, color=COLOR[m], linewidth=2, markersize=6, label=m)
for m, base in [("자기상관(τ 전부)", "자기상관"), ("YIN(τ 전부)", "YIN")]:
    d = tm[tm.method == m]
    ax.plot(d.n, d.median_ms, marker=STYLE[base][0], linestyle=":", color=COLOR[base], linewidth=1.6,
            markersize=5, markerfacecolor="white", label=m)
ax.set_xscale("log", base=2)
ax.set_yscale("log")
ax.set_xticks([512, 1024, 2048, 4096, 8192, 16384], ["512", "1024", "2048", "4096", "8192", "16384"])
ax.set_xlabel("조각 길이 n (샘플)")
ax.set_ylabel("조각 하나 처리 시간 (ms, 중앙값)")
ax.legend(frameon=False, fontsize=8.5, ncol=2)
save(fig, "fig6_timing.png")

# 그림 7: YIN 문턱값과 잡음
yt = pd.read_csv(os.path.join(RES, "yin_threshold.csv"), dtype={"snr_db": str})
yt["correct"] = yt.cents_error.abs() < 50
s_th = (100 * yt.groupby(["threshold", "snr_db"]).correct.mean()).round(1).unstack()
s_th = s_th[["inf", "10", "5", "0"]]
s_th.to_csv(os.path.join(RES, "summary_yin_threshold.csv"), encoding="utf-8-sig")
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ramp = ["#9DBFEB", "#5B93E0", "#26559C", "#13305C"]
for (th, row), col, mk in zip(s_th.iterrows(), ramp, ["o", "s", "^", "D"]):
    ax.plot(range(4), row.values, marker=mk, color=col, linewidth=2, markersize=6, label=f"문턱값 {th}")
ax.set_xticks(range(4), ["잡음 없음", "10", "5", "0"])
ax.set_xlabel("신호 대 잡음비 SNR (dB)")
ax.set_ylabel("YIN 정답률 (%)")
ax.set_ylim(0, 105)
ax.legend(frameon=False, fontsize=9, loc="lower left")
save(fig, "fig7_yin_threshold.png")

# 그림 8: 기타 줄 소리 (2048 샘플, 튕긴 뒤 0 · 0.1 · 0.5초를 모두 합침)
gt = pd.read_csv(os.path.join(RES, "guitar.csv"))
gt["correct"] = gt.cents_error.abs() < 50
s_gt = (100 * gt.groupby(["excite", "n", "start_s", "method"]).correct.mean()).round(1).unstack()[ORDER]
s_gt.to_csv(os.path.join(RES, "summary_guitar.csv"), encoding="utf-8-sig")
strings = ["E2", "A2", "D3", "G3", "B3", "E4"]
fig, axes = plt.subplots(1, 2, figsize=(10, 3.7), sharey=True)
for ax, ex, title in zip(axes, ["shape", "noise"], ["줄을 당긴 모양으로 시작", "잡음으로 시작 (원래 카플러스-스트롱)"]):
    sub = gt[(gt.excite == ex) & (gt.n == 2048)]
    acc = (100 * sub.groupby(["method", "string"]).correct.mean()).unstack()[strings]
    w = 0.2
    for i, m in enumerate(ORDER):
        ax.bar(np.arange(6) + (i - 1.5) * w, acc.loc[m].values, width=w, color=COLOR[m], label=m,
               edgecolor="white", linewidth=1)
    ax.set_xticks(range(6), [f"{s_}\n{int(round(f))}Hz" for s_, f in
                             zip(strings, [82.4, 110, 146.8, 196, 246.9, 329.6])], fontsize=9)
    ax.set_title(title, fontsize=11, color="#15202B")
    ax.set_xlabel("기타 줄")
    ax.set_ylim(0, 105)
    ax.grid(axis="x", visible=False)
axes[0].set_ylabel("정답률 (%)")
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=4, frameon=False, fontsize=9)
fig.tight_layout(rect=(0, 0.07, 1, 1))
fig.savefig(os.path.join(FIG, "fig8_guitar.png"), facecolor="white")
plt.close(fig)


print(s_gt.to_string())
print(s_th.to_string())
print(s_len.to_string())
print(s_noise.to_string())
print(tm.pivot(index="n", columns="method", values="median_ms").round(3).to_string())
