import json
from math import comb
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent

SEED = 42
# Верхние границы J_1, ..., J_5 в обозначениях лекции 7.
J = [10, 24, 52, 108, 220]
# Коэффициенты двухмасштабного соотношения для m = 4.
P = np.array([2.0 ** (-3) * comb(4, k) for k in range(5)], dtype=float)


def N4(x):
    """Кубический B-сплайн N_4(x) по кусочным формулам."""
    x = np.asarray(x, dtype=float)
    y = np.zeros_like(x)

    mask = (x >= 0.0) & (x < 1.0)
    y[mask] = x[mask] ** 3 / 6.0

    mask = (x >= 1.0) & (x < 2.0)
    t = x[mask]
    y[mask] = (-3.0 * t**3 + 12.0 * t**2 - 12.0 * t + 4.0) / 6.0

    mask = (x >= 2.0) & (x < 3.0)
    t = x[mask]
    y[mask] = (3.0 * t**3 - 24.0 * t**2 + 60.0 * t - 44.0) / 6.0

    mask = (x >= 3.0) & (x <= 4.0)
    t = x[mask]
    y[mask] = (4.0 - t) ** 3 / 6.0

    return y


def make_data(seed=SEED):
    """b_n, n = -4, ..., 14, и a_n, n = 0, ..., 10."""
    rng = np.random.default_rng(seed)
    b = rng.uniform(-5.0, 5.0, 19)
    a = np.array([b[n : n + 9].mean() for n in range(11)])
    return b, a


def refine_once(a_prev, j_prev):
    """Один шаг уточнения: коэффициенты a(k, j) по a(k-1, i)."""
    j_new = 2 * j_prev + 4
    a_new = np.zeros(j_new + 1)

    for j in range(j_new + 1):
        total = 0.0
        for i in range(j_prev + 1):
            t = j - 2 * i
            if 0 <= t <= 4:
                total += P[t] * a_prev[i]
        a_new[j] = total

    return a_new, j_new


def build_levels(a0):
    """Массивы коэффициентов уровней 0, 1, 2, 3, 4 и границы J_1..J_5."""
    levels = [np.asarray(a0, dtype=float)]
    bounds = [J[0]]

    for _ in range(4):
        a_next, j_next = refine_once(levels[-1], bounds[-1])
        levels.append(a_next)
        bounds.append(j_next)

    if bounds != J:
        raise RuntimeError(f"Неверные границы: {bounds}")

    return levels, bounds


def f_exact(x, a):
    """Значения f(x) по определению."""
    x = np.asarray(x, dtype=float)
    y = np.zeros_like(x)

    for n, an in enumerate(a):
        y += an * N4(x - n)

    return y


def values_on_dyadic(a_level, j_level, level, n):
    """f(n / 2^level) через коэффициенты a(level, .) и значения N_4 в целых.

    Используется N_4(1) = N_4(3) = 1/6, N_4(2) = 2/3.
    """
    n = np.asarray(n, dtype=int)
    out = np.zeros(n.shape, dtype=float)

    for shift, weight in ((1, 1.0 / 6.0), (2, 2.0 / 3.0), (3, 1.0 / 6.0)):
        idx = n - shift
        ok = (idx >= 0) & (idx <= j_level)
        out[ok] += weight * a_level[idx[ok]]

    return out


def ru(value, digits=6):
    """Число с запятой в качестве разделителя и типографским минусом."""
    if abs(value) < 0.5 * 10.0 ** (-digits):
        value = 0.0
    text = f"{value:.{digits}f}".replace(".", ",")
    return text.replace("-", "−")


def sci_ru(value, digits=2):
    """Число в виде m*10^e для подстановки в формулу LaTeX."""
    if value == 0.0:
        return "0"
    exponent = int(np.floor(np.log10(abs(value))))
    mantissa = value / 10.0**exponent
    mantissa_text = f"{mantissa:.{digits}f}".replace(".", ",")
    return f"{mantissa_text}\\cdot10^{{{exponent}}}"


def md_table(headers, rows):
    """Простая pipe-таблица Markdown с центрированием."""
    lines = [
        "| " + " | ".join(headers) + " |",
        "|" + "|".join([":---:"] * len(headers)) + "|",
    ]
    for row in rows:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines) + "\n"


def save_figures(a, levels, bounds, x8, y8, x16, y16):
    """Четыре рисунка отчёта."""
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 11,
            "axes.titlesize": 12,
            "axes.labelsize": 11,
            "legend.fontsize": 9,
            "axes.grid": True,
            "grid.alpha": 0.3,
        }
    )

    # Рисунок 1. Кубический B-сплайн.
    fig, ax = plt.subplots(figsize=(7.4, 3.9))
    xx = np.linspace(-0.3, 4.3, 3000)
    ax.plot(xx, N4(xx), color="tab:blue", linewidth=2.4, label=r"$N_4(x)$")
    for k in range(5):
        ax.axvline(k, color="gray", linestyle=":", linewidth=0.9, alpha=0.7)
    ax.plot(
        np.arange(5),
        N4(np.arange(5)),
        "o",
        markerfacecolor="white",
        markeredgecolor="tab:blue",
        markeredgewidth=1.6,
        markersize=6,
        zorder=5,
    )
    for k, text in ((1, r"$1/6$"), (2, r"$2/3$"), (3, r"$1/6$")):
        ax.annotate(
            text,
            xy=(k, N4(k)),
            xytext=(0, 9),
            textcoords="offset points",
            ha="center",
            fontsize=10,
        )
    ax.set_xlim(-0.3, 4.3)
    ax.set_ylim(-0.03, 0.74)
    ax.set_xticks(range(5))
    ax.set_xlabel("x")
    ax.set_ylabel(r"$N_4(x)$")
    ax.set_title(r"Кубический B-сплайн $N_4(x)$")
    ax.legend(loc="upper right")
    fig.tight_layout()
    fig.savefig(ROOT / "fig_N4.png", dpi=220)
    plt.close(fig)

    # Рисунок 2. Слагаемые двухмасштабного соотношения.
    fig, ax = plt.subplots(figsize=(7.4, 3.9))
    xx = np.linspace(0.0, 4.0, 3000)
    colors = plt.cm.viridis(np.linspace(0.08, 0.86, 5))
    for k in range(5):
        ax.plot(
            xx,
            P[k] * N4(2.0 * xx - k),
            linestyle="--",
            linewidth=1.6,
            color=colors[k],
            label=rf"$p_{{4,{k}}}N_4(2x-{k})$",
        )
    ax.plot(xx, N4(xx), color="black", linewidth=2.6, label=r"$N_4(x)$")
    ax.set_xlim(0.0, 4.0)
    ax.set_ylim(-0.02, 0.76)
    ax.set_xlabel("x")
    ax.set_ylabel("слагаемые")
    ax.set_title("Двухмасштабное соотношение: слагаемые суммы")
    ax.legend(loc="upper right", ncol=2, framealpha=0.95)
    fig.tight_layout()
    fig.savefig(ROOT / "fig_two_scale.png", dpi=220)
    plt.close(fig)

    # Рисунок 3. Точный график f(x).
    fig, ax = plt.subplots(figsize=(8.2, 3.9))
    xx = np.linspace(0.0, 10.0, 4001)
    yy = f_exact(xx, a)
    ax.plot(xx, yy, color="tab:blue", linewidth=2.2)
    ax.set_xlim(0.0, 10.0)
    ax.set_ylim(min(-0.05, yy.min() - 0.05), yy.max() + 0.08)
    ax.set_xticks(range(11))
    ax.set_xlabel("x")
    ax.set_ylabel(r"$f(x)$")
    ax.set_title(r"Функция $f(x)$ на отрезке $[0,10]$")
    fig.tight_layout()
    fig.savefig(ROOT / "fig_f.png", dpi=220)
    plt.close(fig)

    # Рисунок 4. Три способа построения и разность приближений.
    fig, (ax1, ax2) = plt.subplots(
        1,
        2,
        figsize=(10.8, 3.9),
        gridspec_kw={"width_ratios": [1.45, 1.0]},
    )

    ax1.plot(xx, yy, color="black", linewidth=2.6, label="точное значение")
    ax1.plot(
        x8, y8, linestyle="--", color="tab:red", linewidth=1.5, label=r"сетка $1/8$"
    )
    ax1.plot(
        x16, y16, linestyle=":", color="tab:blue", linewidth=1.9, label=r"сетка $1/16$"
    )
    ax1.set_xlim(0.0, 10.0)
    ax1.set_ylim(min(-0.05, yy.min() - 0.05), yy.max() + 0.08)
    ax1.set_xlabel("x")
    ax1.set_ylabel(r"$f(x)$")
    ax1.set_title(r"(а) график на $[0,10]$")
    ax1.legend(loc="upper left")

    xd = np.linspace(4.0, 5.0, 2001)
    fd = f_exact(xd, a)
    e8 = (np.interp(xd, x8, y8) - fd) * 1e4
    e16 = (np.interp(xd, x16, y16) - fd) * 1e4
    ax2.axhline(0.0, color="black", linewidth=0.8)
    ax2.plot(xd, e8, color="tab:red", linewidth=1.6, label=r"$1/8$")
    ax2.plot(xd, e16, color="tab:blue", linewidth=1.6, label=r"$1/16$")
    ax2.set_xlim(4.0, 5.0)
    ax2.set_xlabel("x")
    ax2.set_ylabel(r"$(L_h-f)\cdot10^4$")
    ax2.set_title(r"(б) разность на $[4,5]$")
    ax2.legend(loc="upper right")

    fig.tight_layout()
    fig.savefig(ROOT / "fig_f_compare.png", dpi=220)
    plt.close(fig)


def main():
    b, a = make_data()
    levels, bounds = build_levels(a)

    # Численная проверка двухмасштабного соотношения.
    rng = np.random.default_rng(7)
    xt = rng.uniform(0.0, 4.0, 2000)
    rhs = sum(P[k] * N4(2.0 * xt - k) for k in range(5))
    two_scale_err = float(np.max(np.abs(N4(xt) - rhs)))

    # Проверка быстрого вычисления на всех четырёх уровнях.
    level_errors = []
    for level in range(1, 5):
        n = np.arange(0, 10 * 2**level + 1)
        x = n / 2.0**level
        fast = values_on_dyadic(levels[level], bounds[level], level, n)
        exact = f_exact(x, a)
        level_errors.append(float(np.max(np.abs(fast - exact))))

    # Точная кривая и ломаные по сеткам 1/8 и 1/16.
    xf = np.linspace(0.0, 10.0, 100001)
    yf = f_exact(xf, a)

    n8 = np.arange(0, 10 * 8 + 1)
    x8 = n8 / 8.0
    y8 = values_on_dyadic(levels[3], bounds[3], 3, n8)

    n16 = np.arange(0, 10 * 16 + 1)
    x16 = n16 / 16.0
    y16 = values_on_dyadic(levels[4], bounds[4], 4, n16)

    err8 = np.abs(np.interp(xf, x8, y8) - yf)
    err16 = np.abs(np.interp(xf, x16, y16) - yf)
    mask45 = (xf >= 4.0) & (xf <= 5.0)

    max_err_8 = float(err8.max())
    max_err_16 = float(err16.max())
    max_err_8_45 = float(err8[mask45].max())
    max_err_16_45 = float(err16[mask45].max())

    # Таблица на отрезке [4, 5].
    k = np.arange(32)
    xk = 4.0 + k / 31.0
    m = np.floor(16.0 * xk).astype(int)
    m = np.minimum(m, 79)
    xl = m / 16.0
    xr = (m + 1) / 16.0

    fl = values_on_dyadic(levels[4], bounds[4], 4, m)
    fr = values_on_dyadic(levels[4], bounds[4], 4, m + 1)
    approx = fl + (fr - fl) * (16.0 * xk - m)
    exact = f_exact(xk, a)
    diff = approx - exact

    idx_max = int(np.argmax(np.abs(diff)))
    max_diff_45 = float(abs(diff[idx_max]))

    # Проверка попадания x_k в промежуток [m/16, (m+1)/16].
    if np.any(xk < xl - 1e-12) or np.any(xk > xr + 1e-12):
        raise RuntimeError("Нарушено разбиение на промежутки")

    save_figures(a, levels, bounds, x8, y8, x16, y16)

    # Таблица J_1..J_5.
    rows_j = []
    for idx, j_value in enumerate(J, start=1):
        formula_value = 14 * 2 ** (idx - 1) - 4
        rows_j.append([str(idx), str(j_value), str(formula_value)])
    (ROOT / "_table_J.md").write_text(
        md_table(
            ["$k$", "$J_k$", "$14\\cdot2^{k-1}-4$"],
            rows_j,
        ),
        encoding="utf-8",
    )

    # Проверка быстрого вычисления.
    rows_check = []
    for level, err in enumerate(level_errors, start=1):
        rows_check.append([str(level), str(bounds[level]), "$" + sci_ru(err, 1) + "$"])
    (ROOT / "_table_check.md").write_text(
        md_table(
            ["$k$", "$J_{k+1}$", "Максимальное отклонение"],
            rows_check,
        ),
        encoding="utf-8",
    )

    # Значения b_n и a_n.
    rows_data = []
    for idx in range(19):
        n = idx - 4
        a_text = ru(a[n], 4) if 0 <= n <= 10 else "–"
        rows_data.append([ru(n, 0), ru(b[idx], 4), a_text])
    (ROOT / "_table_data.md").write_text(
        md_table(["$n$", "$b_n$", "$a_n$"], rows_data),
        encoding="utf-8",
    )

    # Погрешности линейных приближений.
    rows_error = [
        [
            "$1/8$",
            "$0{,}125$",
            "$" + sci_ru(max_err_8) + "$",
            "$" + sci_ru(max_err_8_45) + "$",
        ],
        [
            "$1/16$",
            "$0{,}0625$",
            "$" + sci_ru(max_err_16) + "$",
            "$" + sci_ru(max_err_16_45) + "$",
        ],
    ]
    (ROOT / "_table_error.md").write_text(
        md_table(
            [
                "Сетка",
                "Шаг $h$",
                "Максимальная ошибка на $[0,10]$",
                "Максимальная ошибка на $[4,5]$",
            ],
            rows_error,
        ),
        encoding="utf-8",
    )

    # Таблица на [4, 5].
    rows_45 = []
    for idx in range(32):
        rows_45.append(
            [
                str(k[idx]),
                ru(xk[idx], 6),
                str(m[idx]),
                ru(exact[idx], 6),
                ru(approx[idx], 6),
                ru(diff[idx], 6),
            ]
        )
    (ROOT / "_table_45.md").write_text(
        md_table(
            ["$k$", "$x_k$", "$m$", "$f(x_k)$", "$\\tilde f(x_k)$", "$\\Delta_k$"],
            rows_45,
        ),
        encoding="utf-8",
    )

    # CSV для Excel: разделитель ;, десятичная запятая.
    with (ROOT / "table_4_5.csv").open("w", encoding="utf-8-sig", newline="") as f:
        f.write("k;x_k;m;f_exact;f_approx;difference\n")
        for idx in range(32):
            f.write(
                f"{k[idx]};{ru(xk[idx], 6)};{m[idx]};{ru(exact[idx], 6)};"
                f"{ru(approx[idx], 6)};{ru(diff[idx], 6)}\n"
            )

    summary = {
        "seed": SEED,
        "J": J,
        "p": P.tolist(),
        "b": b.tolist(),
        "a": a.tolist(),
        "two_scale_err": two_scale_err,
        "level_errors": level_errors,
        "max_err_8": max_err_8,
        "max_err_16": max_err_16,
        "max_err_8_45": max_err_8_45,
        "max_err_16_45": max_err_16_45,
        "ratio": max_err_8 / max_err_16,
        "ratio_45": max_err_8_45 / max_err_16_45,
        "max_diff_45": max_diff_45,
        "max_diff_45_k": idx_max,
        "max_diff_45_x": float(xk[idx_max]),
    }
    (ROOT / "_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("seed:", SEED)
    print("a_n:", ", ".join(f"{v:.4f}" for v in a))
    print("J:", J)
    print(f"two-scale error: {two_scale_err:.3e}")
    print("level errors:", ", ".join(f"{e:.2e}" for e in level_errors))
    print(f"max err 1/8: {max_err_8:.6e}")
    print(f"max err 1/16: {max_err_16:.6e}")
    print(f"ratio: {max_err_8 / max_err_16:.4f}")
    print(f"max diff on [4,5]: {max_diff_45:.6e} at k={idx_max}")
    print("files: fig_N4.png, fig_two_scale.png, fig_f.png, fig_f_compare.png")
    print(
        "tables: _table_J.md, _table_check.md, _table_data.md, _table_error.md, _table_45.md"
    )
    print("csv: table_4_5.csv")


if __name__ == "__main__":
    main()
