"""Record the exact geometry of each manuscript figure.

Each figure module is imported and its own ``build()`` is run, but
``figure_style.save`` is replaced so that instead of writing a PNG it walks the
finished figure and records, for every axes, its rectangle in figure fractions
together with its limits, scales, ticks and labels — and every figure-level
text.  The PowerPoint builder places its native charts at those rectangles, so
the slide inherits the manuscript layout instead of re-deriving it.

    python capture_layout.py            -> ../slides_assets/pc/layout.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt          # noqa: E402
import numpy as np                       # noqa: E402

import _compat  # noqa: E402,F401
import figure_style as S  # noqa: E402

OUT = ROOT / "slides_assets" / "pc" / "layout.json"

MODULES = {
    "figure_02b_quality_weighting_comparison": ("make_figure_02_corrected", "build_comparison"),
    "figure_05_external_baselines": ("make_figure_05_baselines", "build"),
    "figure_06_experimental_diagnostics": ("make_figure_06_diagnostics", "build"),
    "figure_07_coupled_twins": ("make_figure_07_twins", "build"),
    "figure_08_real_stm_lattice": ("make_figure_08_real_stm", "build"),
    "figure_09_afm_calibration": ("make_figure_09_calibration", "build"),
}

captured = {}


def rgba_to_hex(color):
    r, g, b, _a = matplotlib.colors.to_rgba(color)
    return "%02X%02X%02X" % (round(r * 255), round(g * 255), round(b * 255))


def describe(fig, stem):
    boxes = []
    for index, ax in enumerate(fig.axes):
        p = ax.get_position()
        box = [round(v, 6) for v in (p.x0, p.y0, p.width, p.height)]
        twin_of = next((j for j, other in enumerate(boxes)
                        if other["bbox"] == box), None)
        boxes.append({
            "index": index,
            "bbox": box,
            "twin_of": twin_of,
            "xlim": [float(v) for v in ax.get_xlim()],
            "ylim": [float(v) for v in ax.get_ylim()],
            "xscale": ax.get_xscale(),
            "yscale": ax.get_yscale(),
            "xticks": [float(v) for v in ax.get_xticks()],
            "yticks": [float(v) for v in ax.get_yticks()],
            "xticklabels": [t.get_text() for t in ax.get_xticklabels()],
            "yticklabels": [t.get_text() for t in ax.get_yticklabels()],
            "xlabel": ax.get_xlabel(),
            "ylabel": ax.get_ylabel(),
            "title": ax.get_title(),
            "n_images": len(ax.images),
            "n_lines": len(ax.lines),
            "n_patches": len(ax.patches),
            "n_texts": len(ax.texts),
            "visible_spines": [side for side, sp in ax.spines.items() if sp.get_visible()],
        })
    texts = [{
        "x": float(t.get_position()[0]), "y": float(t.get_position()[1]),
        "s": t.get_text(), "size": float(t.get_fontsize()),
        "color": rgba_to_hex(t.get_color()),
        "bold": str(t.get_weight()) in ("bold", "600", "700", "heavy"),
        "ha": t.get_ha(), "va": t.get_va(),
    } for t in fig.texts]

    captured[Path(stem).name] = {
        "figsize": [float(v) for v in fig.get_size_inches()],
        "axes": boxes,
        "texts": texts,
    }
    plt.close(fig)
    return Path(stem).with_suffix(".png"), Path(stem).with_suffix(".pdf")


S.save = describe

if __name__ == "__main__":
    for name, (module_name, func_name) in MODULES.items():
        print("[", name, "]", flush=True)
        module = __import__(module_name)
        # figure 2's module keeps its own reference to figure_style
        module.S.save = describe
        getattr(module, func_name)()
    OUT.write_text(json.dumps(captured, indent=1), encoding="utf-8")
    print("wrote", OUT, f"{OUT.stat().st_size/1024:.0f} kB")
