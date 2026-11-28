"""Supplementary figure: sensitivity of M07 (published settings) and M07-SR
(self-referenced settings, Sec. S18) to normalisation, detector thresholds,
filter parameters, noise level and sampling.  Reads results/review/sensitivity_*.csv."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "figure_scripts")]
import figure_style as S  # noqa: E402

RES = ROOT / "results" / "review"
COL = {"published": S.BLUE, "sr": S.VERMILLION}
LAB = {"published": "M07 (published settings)", "sr": "M07-SR"}


def main():
    S.use_paper_style()
    fig, axes = plt.subplots(2, 3, figsize=(7.09, 5.1))
    plt.subplots_adjust(left=0.08, right=0.985, top=0.93, bottom=0.11, wspace=0.45, hspace=0.75)

    # a: normalisation -> false-flagged and missed lines
    ax = axes[0, 0]; S.style_axis(ax)
    f = pd.read_csv(RES / "sensitivity_normalisation.csv")
    order = ["quarter_range", "half_range", "reference_0to1", "real_data_convention", "double_range_clipped", "physical_metres_100nm"]
    names = ["×0.25", "×0.5", "[0,1]", "[−0.3,1.4]", "×2", "metres"]
    x = np.arange(len(order))
    for i, v in enumerate(("published", "sr")):
        q = f[f.variant == v].groupby("setting")[["fp_lines", "fn_lines"]].mean().reindex(order)
        ax.bar(x + (i - 0.5) * 0.38, q.fp_lines, 0.36, color=COL[v], label=LAB[v])
        ax.plot(x + (i - 0.5) * 0.38, q.fn_lines, "k_", ms=7, mew=1.4)
    ax.set_yscale("symlog", linthresh=1); ax.set_ylim(0, 150); ax.set_yticks([0, 1, 10, 100]); ax.set_yticklabels(["0", "1", "10", "100"])
    ax.set_xticks(x); ax.set_xticklabels(names, rotation=45, ha="right", fontsize=6.2)
    ax.set_ylabel("lines per case"); ax.set_title("input scaling", fontsize=8)
    ax.text(0.02, 0.97, "bars: false flags; –: missed", transform=ax.transAxes, fontsize=5.8, va="top", color=S.TEXT)

    # b: normalisation -> failed-region RMSE and intact change
    ax = axes[0, 1]; S.style_axis(ax)
    for v in ("published", "sr"):
        q = f[f.variant == v].groupby("setting")[["rmse_damaged", "intact_rmse_change"]].mean().reindex(order)
        ax.plot(x, q.rmse_damaged, "o-", color=COL[v], ms=3)
        ax.plot(x, q.intact_rmse_change, "s--", color=COL[v], ms=3, mfc="white")
    ax.set_xticks(x); ax.set_xticklabels(names, rotation=45, ha="right", fontsize=6.2)
    ax.set_ylabel("RMSE (normalised)"); ax.set_title("input scaling", fontsize=8)
    ax.text(0.02, 0.97, "●: failed region  □: intact change", transform=ax.transAxes, fontsize=5.8, va="top", color=S.TEXT)

    # c: thresholds one at a time (published), z0 (SR)
    ax = axes[0, 2]; S.style_axis(ax)
    t = pd.read_csv(RES / "sensitivity_thresholds.csv")
    for key, col in (("theta_c", S.BLUE), ("theta_o", S.GREEN), ("tau_cons", S.ORANGE), ("theta_t", S.PURPLE)):
        q = t[(t.variant == "published") & (t.setting == key)].groupby("factor").fp_lines.mean()
        ax.plot(q.index, q.values, "o-", color=col, ms=3, label=key.replace("theta_", "θ_").replace("tau_cons", "τ_cons"))
    q = t[(t.variant == "sr") & (t.setting.isin(["z0"]))].groupby("factor").fp_lines.mean()
    q.loc[1.0] = t[(t.variant == "sr") & (t.setting == "theta_t") & (t.factor == 1.0)].fp_lines.mean()
    q = q.sort_index()
    ax.plot(q.index, q.values, "s-", color=S.VERMILLION, ms=3, label="z₀ (M07-SR)")
    ax.set_xscale("log", base=2); ax.set_xticks([0.5, 0.75, 1, 1.5, 2]); ax.set_xticklabels(["0.5", "0.75", "1", "1.5", "2"])
    ax.set_yscale("symlog", linthresh=1); ax.set_ylim(0, 100); ax.set_yticks([0, 1, 10, 100]); ax.set_yticklabels(["0", "1", "10", "100"])
    ax.set_xlabel("threshold / default"); ax.set_ylabel("false-flagged lines / case")
    ax.legend(fontsize=5.6, frameon=False, ncol=1, loc="upper right")
    ax.set_title("detector thresholds", fontsize=8)

    # d: filter parameters (intact change)
    ax = axes[1, 0]; S.style_axis(ax)
    ff = RES / "sensitivity_filter.csv"
    if ff.exists():
        g = pd.read_csv(ff)
        for key, ls in (("sigma_s", "-"), ("sigma_meas", "--"), ("sigma_sk", ":")):
            for v in ("published", "sr"):
                q = g[(g.variant == v) & (g.setting == key)].groupby("factor").intact_rmse_change.mean()
                ax.plot(q.index, q.values, ls, marker="o", ms=2.6, color=COL[v],
                        label={"sigma_s": "σ_s (M07-SR: estimate × factor)", "sigma_meas": "σ_meas", "sigma_sk": "σ_sk"}[key] if v == "published" else None)
        ax.axhline(0, color=S.RULE, lw=0.7)
        ax.set_xscale("log", base=2); ax.set_xlabel("parameter / default"); ax.set_ylabel("intact-region RMSE change")
        ax.legend(fontsize=5.8, frameon=False)
        ax.set_title("filter parameters", fontsize=8)

    # e: noise level
    ax = axes[1, 1]; S.style_axis(ax)
    fn = RES / "sensitivity_noise.csv"
    if fn.exists():
        n = pd.read_csv(fn)
        for v in ("published", "sr"):
            q = n[(n.variant == v) & (n.gap == 0)].groupby("noise").fp_lines.mean()
            ax.plot(q.index, q.values, "o-", color=COL[v], ms=3)
            q = n[(n.variant == v) & (n.gap == 4)].groupby("noise").rmse_damaged.mean()
            ax2 = ax if v == "published" else ax
        ax.set_xscale("log", base=2); ax.set_xticks([0.01, 0.02, 0.04, 0.08]); ax.set_xticklabels(["0.01", "0.02", "0.04", "0.08"])
        ax.set_yscale("symlog", linthresh=1); ax.set_ylim(0, 20); ax.set_yticks([0, 1, 10]); ax.set_yticklabels(["0", "1", "10"])
        ax.set_xlabel("noise s.d. (normalised)"); ax.set_ylabel("false flags / clean image")
        ax.set_title("noise level (scan speed)", fontsize=8)

    # f: sampling
    ax = axes[1, 2]; S.style_axis(ax)
    fs = RES / "sensitivity_sampling.csv"
    if fs.exists():
        s = pd.read_csv(fs)
        for v in ("published", "sr"):
            q = s[(s.variant == v) & (s.gap == 4)].groupby("fov").rmse_damaged.mean()
            ax.plot(q.index, q.values, "o-", color=COL[v], ms=3)
            q = s[(s.variant == v) & (s.gap == 0)].groupby("fov").intact_rmse_change.mean()
            ax.plot(q.index, q.values, "s--", color=COL[v], ms=3, mfc="white")
        ax.set_xscale("log", base=2); ax.set_xticks([1, 2, 4]); ax.set_xticklabels(["1", "2", "4"])
        ax.set_xlabel("pixel and line spacing (×)"); ax.set_ylabel("RMSE")
        ax.text(0.02, 0.97, "●: 4-line gap  □: intact change (clean)", transform=ax.transAxes, fontsize=5.6, va="top", color=S.TEXT)
        ax.set_title("scan size / line spacing", fontsize=8)

    h = [plt.Line2D([], [], color=COL[v], lw=2, label=LAB[v]) for v in ("published", "sr")]
    fig.legend(handles=h, ncol=2, frameon=False, loc="lower center", fontsize=7)
    for ax, l in zip(axes.ravel(), "abcdef"):
        ax.text(-0.3, 1.12, l, transform=ax.transAxes, weight="bold", fontsize=10.5, color=S.INK)
    return S.save(fig, ROOT / "figures" / "sources" / "review" / "figure_review_sensitivity")


if __name__ == "__main__":
    print(main())
