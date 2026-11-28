"""Editable PowerPoint version of the revised Figure 5 (M07 matched comparison).

Panels b-e are native PowerPoint charts with embedded data sheets (right-click
> Edit Data); panel a is the only raster (the reconstructed images).  Values
are read from the same tables as figure_review_m07_baselines.py, so the slide
and the PNG/PDF figure show identical numbers.  Slide 2 lists the plotted
values.  Output: figures/editable/review/Figure5_M07_editable.pptx
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from lxml import etree  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.chart.data import CategoryChartData, XyChartData  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_MARKER_STYLE  # noqa: E402
from pptx.enum.dml import MSO_LINE_DASH_STYLE  # noqa: E402
from pptx.util import Inches, Pt  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "analysis"), str(ROOT / "figure_scripts"), str(Path(__file__).parent)]
import figure_style as S  # noqa: E402
import figure_review_m07_baselines as F  # noqa: E402

RES = ROOT / "results" / "review"
OUT = ROOT / "figures" / "editable" / "review"
OUT.mkdir(parents=True, exist_ok=True)
FONT = "Arial"


def rgb(hexstr):
    h = hexstr.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def style_chart(chart, size=7):
    chart.font.name = FONT
    chart.font.size = Pt(size)
    chart.has_legend = False


def set_log(axis, base=10):
    scaling = axis._element.find("{http://schemas.openxmlformats.org/drawingml/2006/chart}scaling")
    lb = etree.SubElement(scaling, "{http://schemas.openxmlformats.org/drawingml/2006/chart}logBase")
    lb.set("val", str(base))
    scaling.remove(lb)
    scaling.insert(0, lb)


def axis_title(axis, text):
    axis.has_title = True
    axis.axis_title.text_frame.text = text
    r = axis.axis_title.text_frame.paragraphs[0].runs[0]
    r.font.size = Pt(7); r.font.bold = False; r.font.name = FONT


def line_fmt(series, color, dash=None, width=1.25, marker=None, marker_size=4, filled=True):
    series.format.line.color.rgb = rgb(color)
    series.format.line.width = Pt(width)
    if dash:
        series.format.line.dash_style = dash
    series.smooth = False
    m = series.marker
    if marker is None:
        m.style = XL_MARKER_STYLE.NONE
    else:
        m.style = marker
        m.size = marker_size
        m.format.line.color.rgb = rgb(color)
        m.format.fill.solid()
        m.format.fill.fore_color.rgb = rgb(color) if filled else RGBColor(255, 255, 255)


def no_line(series):
    series.format.line.fill.background()


def text(slide, x, y, w, h, s, size=7, bold=False, color="222222"):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]; r = p.add_run(); r.text = s
    r.font.size = Pt(size); r.font.bold = bold; r.font.name = FONT; r.font.color.rgb = rgb(color)
    return tb


def panel_a_png(path):
    S.use_paper_style()
    fig = plt.figure(figsize=(7.09, 1.95), facecolor="white")
    F.panel_a(fig, [0.04, 0.02, 0.95, 0.86])
    fig.savefig(path, dpi=600, facecolor="white")
    plt.close(fig)


def main():
    f = pd.read_csv(RES / "m07_crash_benchmark.csv")
    g = f[f.case.isin(F.GAPS)]
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(7.6), Inches(9.3)
    sl = prs.slides.add_slide(prs.slide_layouts[6])
    X0 = 0.25

    # a: raster panel
    png = OUT / "_panel_a.png"
    panel_a_png(png)
    sl.shapes.add_picture(str(png), Inches(X0), Inches(0.35), width=Inches(7.09))
    text(sl, X0 - 0.15, 0.2, 0.3, 0.25, "a", 11, True)

    # b: failed-region RMSE vs gap (line chart, log y)
    gaps = [1, 2, 4, 8, 16, 32]
    cd = CategoryChartData(); cd.categories = [str(x) for x in gaps]
    styles = []
    for m, src, lab, col, ls, mk in F.SERIES:
        q = g[(g.method == m) & (g.mask_source == src)].groupby("gap_width_lines").rmse_damaged.mean().reindex(gaps)
        cd.add_series(lab, [round(float(v), 5) for v in q.values])
        styles.append((col, ls, mk))
    gf = sl.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(X0), Inches(2.55), Inches(3.45), Inches(2.6), cd)
    ch = gf.chart; style_chart(ch)
    dash = {"-": None, "--": MSO_LINE_DASH_STYLE.DASH, ":": MSO_LINE_DASH_STYLE.ROUND_DOT, "-.": MSO_LINE_DASH_STYLE.DASH_DOT}
    mks = {"o": XL_MARKER_STYLE.CIRCLE, "s": XL_MARKER_STYLE.SQUARE, "^": XL_MARKER_STYLE.TRIANGLE, "x": XL_MARKER_STYLE.X, None: None}
    for s, (col, ls, mk) in zip(ch.plots[0].series, styles):
        line_fmt(s, col, dash[ls], marker=mks[mk])
    set_log(ch.value_axis)
    ch.value_axis.minimum_scale = 0.01; ch.value_axis.maximum_scale = 1.0
    ch.value_axis.tick_labels.number_format = '0.00'; ch.value_axis.tick_labels.number_format_is_linked = False
    ch.value_axis.has_major_gridlines = False
    axis_title(ch.category_axis, "consecutive failed lines"); axis_title(ch.value_axis, "failed-region RMSE")
    ch.has_legend = True; ch.legend.position = XL_LEGEND_POSITION.BOTTOM; ch.legend.include_in_layout = False
    ch.legend.font.size = Pt(6); ch.legend.font.name = FONT
    text(sl, X0 - 0.15, 2.45, 0.3, 0.25, "b", 11, True)

    # c: failed RMSE vs intact change (scatter; one series per method x mask)
    summ = g.groupby(["method", "mask_source"])[["rmse_damaged", "intact_rmse_change"]].mean().reset_index()
    cols = {"m07": S.BLUE, "m07_sr": S.VERMILLION, "interp": S.ORANGE, "tv": S.GREEN, "nlm": "#8C6D31",
            "cs": S.PINK, "gp": S.PURPLE, "restore_m07": "#2B83BA", "restore_m07_sr": "#F4A582"}
    names = {"m07": "M07", "m07_sr": "M07-SR", "interp": "line interp.", "tv": "TV", "nlm": "NLM", "cs": "CS",
             "gp": "GP", "restore_m07": "M07, flagged only", "restore_m07_sr": "M07-SR, flagged only"}
    msk = {"auto": ("M07 mask", XL_MARKER_STYLE.CIRCLE, True), "auto_sr": ("M07-SR mask", XL_MARKER_STYLE.CIRCLE, False),
           "true": ("true mask", XL_MARKER_STYLE.SQUARE, False)}
    xy = XyChartData(); fmt = []
    for _, r in summ.iterrows():
        if r.method not in cols or r.mask_source not in msk or r.rmse_damaged > 0.3:
            continue
        s = xy.add_series(f"{names[r.method]} ({msk[r.mask_source][0]})")
        s.add_data_point(round(float(r.intact_rmse_change), 5), round(float(r.rmse_damaged), 5))
        fmt.append((cols[r.method], msk[r.mask_source]))
    gf = sl.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER, Inches(X0 + 3.7), Inches(2.55), Inches(3.4), Inches(2.6), xy)
    ch = gf.chart; style_chart(ch)
    for s, (col, (_, mk, filled)) in zip(ch.plots[0].series, fmt):
        s.format.line.color.rgb = rgb(col); s.format.line.width = Pt(1)  # single point: no segment drawn; sets marker border in LibreOffice
        s.marker.style = mk; s.marker.size = 6
        s.marker.format.line.color.rgb = rgb(col); s.marker.format.fill.solid()
        s.marker.format.fill.fore_color.rgb = rgb(col) if filled else RGBColor(255, 255, 255)
    ch.value_axis.has_major_gridlines = False
    ch.value_axis.minimum_scale = 0.065; ch.value_axis.maximum_scale = 0.115
    axis_title(ch.category_axis, "intact-region RMSE change"); axis_title(ch.value_axis, "failed-region RMSE")
    text(sl, X0 + 3.55, 2.45, 0.3, 0.25, "c", 11, True)
    text(sl, X0 + 3.75, 5.17, 3.4, 0.45,
         "Filled circle: M07 mask; open circle: M07-SR mask; open square: true mask. Colors: M07 blue, M07-SR orange, "
         "line interpolation yellow, TV green, NLM brown, CS pink, GP purple. Blind baselines are off scale.", 6)

    # d: coverage
    xy = XyChartData(); fmt = []
    xy_d = xy.add_series("nominal"); [xy_d.add_data_point(v, v) for v in (0.45, 1.0)]
    fmt.append(("999999", MSO_LINE_DASH_STYLE.DASH, None))
    for tag, col, lab in (("m07", S.BLUE, "M07"), ("m07_sr", S.VERMILLION, "M07-SR")):
        c = pd.read_csv(RES / f"{tag}_calibration_coverage.csv")
        for setn, meth, ls, mk, sl_lab in (("heldout_test", "raw_gaussian", MSO_LINE_DASH_STYLE.ROUND_DOT, XL_MARKER_STYLE.CIRCLE, "raw, held-out"),
                                          ("heldout_test", "calibrated", None, XL_MARKER_STYLE.CIRCLE, "calibrated, held-out"),
                                          ("crash_benchmark_transfer", "calibrated", MSO_LINE_DASH_STYLE.DASH, XL_MARKER_STYLE.SQUARE, "calibrated, crash benchmark")):
            q = c[(c.set == setn) & (c.method == meth) & (c.region == "damaged")].sort_values("nominal")
            s = xy.add_series(f"{lab}, {sl_lab}")
            for a, b in zip(q.nominal, q.observed):
                s.add_data_point(float(a), round(float(b), 4))
            fmt.append((col, ls, mk))
    gf = sl.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER_LINES, Inches(X0), Inches(5.95), Inches(3.45), Inches(3.05), xy)
    ch = gf.chart; style_chart(ch)
    for s, (col, ls, mk) in zip(ch.plots[0].series, fmt):
        line_fmt(s, col, ls, marker=mk, marker_size=4)
    for ax in (ch.category_axis, ch.value_axis):
        ax.minimum_scale = 0.45; ax.maximum_scale = 1.0; ax.major_unit = 0.1
    ch.value_axis.has_major_gridlines = False
    axis_title(ch.category_axis, "nominal coverage"); axis_title(ch.value_axis, "empirical coverage (failed pixels)")
    ch.has_legend = True; ch.legend.position = XL_LEGEND_POSITION.BOTTOM; ch.legend.include_in_layout = False
    ch.legend.font.size = Pt(5.5); ch.legend.font.name = FONT
    text(sl, X0 - 0.15, 5.85, 0.3, 0.25, "d", 11, True)

    # e: detector false flags (log), no missed lines
    d = pd.read_csv(RES / "m07_crash_detection.csv")
    tab = d.groupby(["detector", "threshold"])[["tp", "fp", "fn"]].sum().reset_index()
    pub = tab[tab.detector == "published_CT"]; sr = tab[tab.detector == "self_referenced"]
    cd = CategoryChartData()
    cd.categories = [f"CT q<{t:.1f}" for t in pub.threshold] + ["SR q<0.5"]
    cd.add_series("false-flagged lines", [int(v) for v in list(pub.fp) + list(sr.fp)])
    cd.add_series("missed failed lines", [int(v) for v in list(pub.fn) + list(sr.fn)])
    gf = sl.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(X0 + 3.7), Inches(5.95), Inches(3.4), Inches(3.05), cd)
    ch = gf.chart; style_chart(ch)
    ch.plots[0].series[0].format.fill.solid(); ch.plots[0].series[0].format.fill.fore_color.rgb = rgb(S.ORANGE)
    ch.plots[0].series[1].format.fill.solid(); ch.plots[0].series[1].format.fill.fore_color.rgb = rgb(S.BLUE)
    ch.plots[0].has_data_labels = True
    ch.plots[0].data_labels.font.size = Pt(6); ch.plots[0].data_labels.number_format = "0"
    ch.plots[0].data_labels.number_format_is_linked = False
    ch.value_axis.has_major_gridlines = False
    axis_title(ch.value_axis, "lines (60 cases)")
    ch.has_legend = True; ch.legend.position = XL_LEGEND_POSITION.TOP; ch.legend.include_in_layout = False
    ch.legend.font.size = Pt(6)
    text(sl, X0 + 3.55, 5.85, 0.3, 0.25, "e", 11, True)
    text(sl, X0 + 3.8, 9.02, 3.3, 0.2, f"{int(pub.tp.iloc[0])} truly failed lines; none missed at any setting.", 6)

    # slide 2: values
    s2 = prs.slides.add_slide(prs.slide_layouts[6])
    t = g.groupby(["method", "mask_source"])[["rmse_damaged", "intact_rmse_change", "intact_altered_frac"]].mean().reset_index()
    lines = ["Plotted values (means over 30 contiguous-gap cases; results/review/m07_crash_benchmark.csv)", ""]
    for _, r in t.iterrows():
        lines.append(f"{r.method:15s} {r.mask_source:10s} failed RMSE {r.rmse_damaged:.4f}   intact change {r.intact_rmse_change:+.4f}   intact > 3σ {100 * r.intact_altered_frac:.1f}%")
    tb = s2.shapes.add_textbox(Inches(0.3), Inches(0.3), Inches(7.0), Inches(8.7)); tf = tb.text_frame; tf.word_wrap = True
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run(); r.text = ln; r.font.size = Pt(6.5); r.font.name = "Consolas"
    out = OUT / "Figure5_M07_editable.pptx"
    prs.save(out)
    png.unlink()
    return out


if __name__ == "__main__":
    print(main())
