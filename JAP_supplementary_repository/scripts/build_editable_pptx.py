"""Assemble the publication figures as an editable PowerPoint deck.

What "editable" means here, precisely, because the distinction matters:

* **Native chart objects.** Three quantitative panels are rebuilt as real
  PowerPoint charts with their own embedded worksheets - Figure 4A (pooled
  component effects as a point-plus-interval series), Figure 5D (spectral error by
  method) and Figure 5E (interval coverage). Double-clicking them opens the
  data; axis titles, colours, fonts and series can all be edited in PowerPoint.
* **Native text and legends.** Panel letters, figure titles, legends and the
  provenance note on every slide are PowerPoint text boxes and shapes. Legend
  swatches are drawn as shapes, not baked into an image.
* **Movable raster panels.** The remaining quantitative panels and every
  microscopy image are placed as individual picture objects, each with alt text
  naming its vector source. They can be moved, resized or swapped for the
  supplied SVG/PDF, but their internal tick labels are part of the image.

Nothing in the deck is a screenshot of an assembled figure: each panel is the
component that ``figure_scripts/manuscript/build_figures_04_to_08.py`` exported, and each native
chart is driven by the CSV files in ``figures/sources/plot_data``.

Usage
-----
    python scripts/build_editable_pptx.py                 # Figures 4, 5 and 7
    python scripts/build_editable_pptx.py --figures 4 5   # Figures 4 and 5 only

``--figures`` writes a separate deck named for the figures it contains, so the
full assembly is never overwritten by a subset.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_MARKER_STYLE
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "figures" / "sources"
PARTS = SOURCES / "components"
DATA = SOURCES / "plot_data"
FIGDIR = ROOT / "figures" / "editable"
OUT = FIGDIR / "figures_4_5_7_editable.pptx"

SLIDE_W, SLIDE_H = Inches(13.333), Inches(7.5)
INK = RGBColor(0x1A, 0x1A, 0x1A)
MUTED = RGBColor(0x60, 0x60, 0x60)

EFFECT_COLOR = {
    "confidence": "E69F00", "state": "CC79A7", "coupling": "009E73",
    "dual_pass": "0072B2", "smoother": "6F4C9B",
}
EFFECT_LABEL = {
    "confidence": "Quality weighting", "state": "Higher-order state",
    "coupling": "Lateral regularization", "dual_pass": "Pass fusion",
    "smoother": "RTS smoothing",
}
EFFECT_ORDER = ["confidence", "state", "coupling", "dual_pass", "smoother"]

METHOD_COLOR = {"TV": "009E73", "NLM": "E69F00", "CS": "CC79A7",
                "GP": "6F4C9B", "Kalman": "0072B2"}

# Figure 4 strata, in the order the published figure uses.
ARTIFACT_ORDER = ["clean", "drift", "tip_change", "oscillation", "crash",
                  "combined"]
ARTIFACT_LABEL = {"clean": "Clean", "drift": "Drift", "tip_change": "Tip change",
                  "oscillation": "Oscillation", "crash": "Crash",
                  "combined": "Combined"}
SURFACE_ORDER = ["sinusoidal", "step_terrace", "rough"]
SURFACE_LABEL = {"sinusoidal": "Sinusoidal", "step_terrace": "Step terrace",
                 "rough": "Rough"}

# Axis furniture copied from figure_scripts/manuscript/figure_04_paired_effects.py so the slide and the
# published figure share one definition of the scale.
LINTHRESH = 5.0
LINSCALE = 0.9
XLIM = (-220.0, 34.0)
TICKS = [-100, -30, -10, 0, 10, 30]
TICKS_NARROW = [-100, -10, 0, 10]
GROUP_PITCH = 0.155
CAP = 0.045
RULE = "4D4D4D"
GRID = "DCDCDC"
GRID_RGB = RGBColor.from_string(GRID)
RULE_RGB = RGBColor.from_string(RULE)


def symlog(value, linthresh=LINTHRESH, base=10.0, linscale=LINSCALE):
    """matplotlib's symmetrical-log transform, reimplemented.

    PowerPoint chart axes are linear or log10 only, so the pass-fusion contrast
    - two orders of magnitude larger than the rest - cannot share a linear axis
    with the others without collapsing them onto the origin. The charts
    therefore plot transformed abscissae, and the tick labels are native text
    boxes placed at the transformed tick positions. Untransformed effect sizes
    stay in plot_data/figure04_effects.csv.
    """
    adjust = linscale / (1.0 - 1.0 / base)
    magnitude = abs(value)
    if magnitude <= linthresh:
        return value * adjust
    scaled = linthresh * (adjust + math.log(magnitude / linthresh, base))
    return math.copysign(scaled, value)


class Panel:
    """A plot rectangle on the slide, in slide coordinates (EMU)."""

    def __init__(self, left, top, width, height, ylim, ticks):
        self.left, self.top = int(left), int(top)
        self.width, self.height = int(width), int(height)
        self.x0, self.x1 = symlog(XLIM[0]), symlog(XLIM[1])
        self.y0, self.y1 = ylim
        self.ticks = ticks

    @property
    def right(self):
        return self.left + self.width

    @property
    def bottom(self):
        return self.top + self.height

    def px(self, transformed):
        span = self.x1 - self.x0
        return Emu(int(self.left + self.width * (transformed - self.x0) / span))

    def py(self, row):
        span = self.y1 - self.y0
        return Emu(int(self.top + self.height * (self.y1 - row) / span))


def add_rule(slide, x1, y1, x2, y2, colour, width_pt):
    line = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, x1, y1, x2, y2)
    line.line.color.rgb = colour
    line.line.width = Pt(width_pt)
    line.shadow.inherit = False
    return line


def panel_furniture(slide, panel, separators=()):
    """Gridlines, zero rule, group separators and spines as native shapes."""
    for tick in panel.ticks:
        x = panel.px(symlog(tick))
        zero = tick == 0
        add_rule(slide, x, Emu(panel.top), x, Emu(panel.bottom),
                 RULE_RGB if zero else GRID_RGB, 0.9 if zero else 0.6)
    for row in separators:
        y = panel.py(row)
        add_rule(slide, Emu(panel.left), y, Emu(panel.right), y, GRID_RGB, 0.6)
    add_rule(slide, Emu(panel.left), Emu(panel.top), Emu(panel.left),
             Emu(panel.bottom), RULE_RGB, 0.9)
    add_rule(slide, Emu(panel.left), Emu(panel.bottom), Emu(panel.right),
             Emu(panel.bottom), RULE_RGB, 0.9)


def panel_axis_labels(slide, panel, title="RMSE improvement (%)"):
    for tick in panel.ticks:
        x = panel.px(symlog(tick))
        add_text(slide, f"{tick:g}", Emu(int(x) - int(Inches(0.30))),
                 Emu(panel.bottom + int(Inches(0.06))), Inches(0.60),
                 Inches(0.18), size=9, align=PP_ALIGN.CENTER)
    add_text(slide, title, Emu(panel.left),
             Emu(panel.bottom + int(Inches(0.29))), Emu(panel.width),
             Inches(0.22), size=9.5, bold=True, align=PP_ALIGN.CENTER)


def row_labels(slide, panel, rows, left, width, size=10):
    for label, row in rows:
        add_text(slide, label, left,
                 Emu(int(panel.py(row)) - int(Inches(0.11))), width,
                 Inches(0.22), size=size, align=PP_ALIGN.RIGHT)


CHART_NS = ('xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"')


def pin_plot_area(chart):
    """Pin the inner plot area to the whole graphic frame.

    Without this the renderer picks the plot rectangle, and the gridlines, tick
    labels and rules drawn as slide shapes would not line up with the data.
    """
    plot_area = chart._chartSpace.find(qn("c:chart")).find(qn("c:plotArea"))
    layout = plot_area.find(qn("c:layout"))
    manual = parse_xml(
        f'<c:layout {CHART_NS}><c:manualLayout><c:layoutTarget val="inner"/>'
        '<c:xMode val="edge"/><c:yMode val="edge"/><c:x val="0"/><c:y val="0"/>'
        '<c:w val="1"/><c:h val="1"/></c:manualLayout></c:layout>')
    if layout is None:
        plot_area.insert(0, manual)
    else:
        plot_area.replace(layout, manual)


def clear_chart_fill(chart):
    """Transparent chart and plot area, so the furniture beneath shows through."""
    space = chart._chartSpace
    chart_element = space.find(qn("c:chart"))
    blank = f'<c:spPr {CHART_NS}><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>'
    existing = space.find(qn("c:spPr"))
    if existing is not None:
        space.replace(existing, parse_xml(blank))
    else:
        chart_element.addnext(parse_xml(blank))
    plot_area = chart_element.find(qn("c:plotArea"))
    existing = plot_area.find(qn("c:spPr"))
    if existing is not None:
        plot_area.replace(existing, parse_xml(blank))
    else:
        plot_area.append(parse_xml(blank))


# ── Figure 5 ─────────────────────────────────────────────────────────────────
GAP_CASES = ["one_failed_line", "gap_2", "gap_4", "gap_8", "gap_16", "gap_32"]
METHOD_ORDER = ["tv", "nlm", "cs", "gp", "kalman"]
METHOD_LABEL = {"tv": "Total variation", "nlm": "Non-local means",
                "cs": "Compressed sensing", "gp": "Gaussian process",
                "kalman": "Kalman + RTS"}
METHOD_SHORT = {"tv": "TV", "nlm": "NLM", "cs": "CS", "gp": "GP",
                "kalman": "Kalman"}
METHOD5_COLOR = {"tv": "009E73", "nlm": "E69F00", "cs": "CC79A7",
                 "gp": "6F4C9B", "kalman": "0072B2"}
GAP_FILL = "F7E7EA"


class Frame:
    """A plot rectangle with linear or log10 axes, in slide coordinates."""

    def __init__(self, left, top, width, height, xlim, ylim,
                 xlog=False, ylog=False):
        self.left, self.top = int(left), int(top)
        self.width, self.height = int(width), int(height)
        self.xlim, self.ylim = xlim, ylim
        self.xlog, self.ylog = xlog, ylog

    @property
    def right(self):
        return self.left + self.width

    @property
    def bottom(self):
        return self.top + self.height

    @staticmethod
    def _fraction(value, limits, log):
        low, high = limits
        if log:
            value = math.log10(value)
            low, high = math.log10(low), math.log10(high)
        return (value - low) / (high - low)

    def px(self, value):
        return Emu(int(self.left + self.width
                       * self._fraction(value, self.xlim, self.xlog)))

    def py(self, value):
        return Emu(int(self.bottom - self.height
                       * self._fraction(value, self.ylim, self.ylog)))


def frame_furniture(slide, frame, xticks=(), yticks=(), spines=True):
    """Gridlines and spines for a Frame, as native connectors."""
    for tick in xticks:
        x = frame.px(tick)
        add_rule(slide, x, Emu(frame.top), x, Emu(frame.bottom), GRID_RGB, 0.6)
    for tick in yticks:
        y = frame.py(tick)
        add_rule(slide, Emu(frame.left), y, Emu(frame.right), y, GRID_RGB, 0.6)
    if spines:
        add_rule(slide, Emu(frame.left), Emu(frame.top), Emu(frame.left),
                 Emu(frame.bottom), RULE_RGB, 0.9)
        add_rule(slide, Emu(frame.left), Emu(frame.bottom), Emu(frame.right),
                 Emu(frame.bottom), RULE_RGB, 0.9)


def frame_x_labels(slide, frame, ticks, title=None, fmt="{:g}", size=9):
    for tick in ticks:
        x = frame.px(tick)
        add_text(slide, fmt.format(tick), Emu(int(x) - int(Inches(0.32))),
                 Emu(frame.bottom + int(Inches(0.05))), Inches(0.64),
                 Inches(0.18), size=size, align=PP_ALIGN.CENTER)
    if title:
        add_text(slide, title, Emu(frame.left),
                 Emu(frame.bottom + int(Inches(0.26))), Emu(frame.width),
                 Inches(0.22), size=9.5, bold=True, align=PP_ALIGN.CENTER)


def frame_y_labels(slide, frame, ticks, title=None, fmt="{:g}", size=9,
                   side="left"):
    for tick in ticks:
        y = frame.py(tick)
        if side == "left":
            left = Emu(frame.left - int(Inches(0.58)))
            align = PP_ALIGN.RIGHT
        else:
            left = Emu(frame.right + int(Inches(0.05)))
            align = PP_ALIGN.LEFT
        add_text(slide, fmt.format(tick), left,
                 Emu(int(y) - int(Inches(0.09))), Inches(0.56), Inches(0.18),
                 size=size, align=align)
    if title:
        add_y_title(slide, frame, title, side=side)


def add_y_title(slide, frame, text, size=9.5, side="left"):
    """A rotated axis title; the box is rotated about its own centre."""
    width = Emu(frame.height + int(Inches(0.5)))
    height = Inches(0.24)
    offset = int(Inches(0.90)) if side == "left" else -int(Inches(0.78))
    centre_x = frame.left - offset if side == "left" else frame.right - offset
    centre_y = frame.top + frame.height // 2
    box = add_text(slide, text, Emu(centre_x - int(width) // 2),
                   Emu(centre_y - int(height) // 2), width, height, size=size,
                   bold=True, align=PP_ALIGN.CENTER)
    box.rotation = 270
    return box


def set_log_axis(axis, base=10):
    """python-pptx has no API for logarithmic axes; inject c:logBase."""
    scaling = axis._element.find(qn("c:scaling"))
    element = parse_xml(f'<c:logBase {CHART_NS} val="{base}"/>')
    existing = scaling.find(qn("c:logBase"))
    if existing is not None:
        scaling.replace(existing, element)
    else:
        scaling.insert(0, element)


def blank_chart(slide, frame, chart_type, data):
    """A transparent chart pinned to the frame, with both axes hidden."""
    graphic = slide.shapes.add_chart(chart_type, Emu(frame.left),
                                     Emu(frame.top), Emu(frame.width),
                                     Emu(frame.height), data)
    chart = graphic.chart
    chart.has_legend = False
    chart.has_title = False
    style_chart(chart, 9)
    for axis in (chart.category_axis, chart.value_axis):
        axis.has_major_gridlines = False
        axis.visible = False
    chart.category_axis.minimum_scale = frame.xlim[0]
    chart.category_axis.maximum_scale = frame.xlim[1]
    chart.value_axis.minimum_scale = frame.ylim[0]
    chart.value_axis.maximum_scale = frame.ylim[1]
    if frame.xlog:
        set_log_axis(chart.category_axis)
    if frame.ylog:
        set_log_axis(chart.value_axis)
    pin_plot_area(chart)
    clear_chart_fill(chart)
    return chart


def style_series(series, colour, dashed=False, marker=XL_MARKER_STYLE.CIRCLE,
                 marker_size=5, line=True):
    rgb = RGBColor.from_string(colour)
    if line:
        series.format.line.color.rgb = rgb
        series.format.line.width = Pt(1.5)
        if dashed:
            series.format.line.dash_style = MSO_LINE.DASH
    else:
        series.format.line.fill.background()
    if marker is XL_MARKER_STYLE.NONE:
        series.marker.style = XL_MARKER_STYLE.NONE
        return
    series.marker.style = marker
    series.marker.size = marker_size
    series.marker.format.fill.solid()
    series.marker.format.fill.fore_color.rgb = rgb
    series.marker.format.line.color.rgb = RGBColor.from_string("FFFFFF")
    series.marker.format.line.width = Pt(0.75)


def add_shaded_band(slide, frame, x_low, x_high, colour=GAP_FILL):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, frame.px(x_low), Emu(frame.top),
        Emu(int(frame.px(x_high)) - int(frame.px(x_low))), Emu(frame.height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor.from_string(colour)
    shape.line.fill.background()
    shape.shadow.inherit = False
    return shape


def bar_chart(slide, frame, categories, values, colours):
    """Native column chart on a log value axis, one colour per category."""
    data = CategoryChartData()
    data.categories = categories
    data.add_series("PSD error", values)
    graphic = slide.shapes.add_chart(
        XL_CHART_TYPE.COLUMN_CLUSTERED, Emu(frame.left), Emu(frame.top),
        Emu(frame.width), Emu(frame.height), data)
    chart = graphic.chart
    chart.has_legend = False
    chart.has_title = False
    style_chart(chart, 9)
    plot = chart.plots[0]
    plot.vary_by_categories = True
    plot.gap_width = 55
    for index, colour in enumerate(colours):
        point = plot.series[0].points[index]
        point.format.fill.solid()
        point.format.fill.fore_color.rgb = RGBColor.from_string(colour)
    chart.value_axis.minimum_scale = frame.ylim[0]
    chart.value_axis.maximum_scale = frame.ylim[1]
    chart.value_axis.has_major_gridlines = False
    chart.value_axis.visible = False
    if frame.ylog:
        set_log_axis(chart.value_axis)
    chart.category_axis.has_major_gridlines = False
    chart.category_axis.visible = False
    pin_plot_area(chart)
    clear_chart_fill(chart)
    return chart


def whisker_points(low, high, row, cap=CAP):
    """One polyline per interval: both end caps and the bar in a single pass.

    The retrace along each cap is invisible, which keeps a five-effect panel to
    five line series instead of one series per interval.
    """
    x_low, x_high = symlog(low), symlog(high)
    return [(x_low, row + cap), (x_low, row - cap), (x_low, row),
            (x_high, row), (x_high, row + cap), (x_high, row - cap)]


def effect_chart(slide, panel, intervals, points):
    """Native XY chart: five interval polylines plus five marker series."""
    data = XyChartData()
    for effect in EFFECT_ORDER:
        series = data.add_series(EFFECT_LABEL[effect] + " 95% CI")
        for low, high, row in intervals[effect]:
            for x, y in whisker_points(low, high, row):
                series.add_data_point(x, y)
            series.add_data_point(None, None)      # breaks the polyline
    for effect in EFFECT_ORDER:
        series = data.add_series(EFFECT_LABEL[effect])
        for mean, row in points[effect]:
            series.add_data_point(symlog(mean), row)

    graphic = slide.shapes.add_chart(
        XL_CHART_TYPE.XY_SCATTER_LINES, Emu(panel.left), Emu(panel.top),
        Emu(panel.width), Emu(panel.height), data)
    chart = graphic.chart
    chart.has_legend = False
    style_chart(chart, 9)
    series_list = list(chart.plots[0].series)
    count = len(EFFECT_ORDER)
    for index, effect in enumerate(EFFECT_ORDER):
        colour = RGBColor.from_string(EFFECT_COLOR[effect])
        whisker = series_list[index]
        whisker.marker.style = XL_MARKER_STYLE.NONE
        whisker.format.line.color.rgb = colour
        whisker.format.line.width = Pt(1.2)
        marker = series_list[count + index]
        marker.marker.style = XL_MARKER_STYLE.CIRCLE
        marker.marker.size = 6
        marker.marker.format.fill.solid()
        marker.marker.format.fill.fore_color.rgb = colour
        marker.marker.format.line.color.rgb = RGBColor.from_string("FFFFFF")
        marker.marker.format.line.width = Pt(0.75)
        marker.format.line.fill.background()
    chart.category_axis.minimum_scale = panel.x0
    chart.category_axis.maximum_scale = panel.x1
    chart.category_axis.has_major_gridlines = False
    chart.category_axis.visible = False
    chart.value_axis.minimum_scale = panel.y0
    chart.value_axis.maximum_scale = panel.y1
    chart.value_axis.has_major_gridlines = False
    chart.value_axis.visible = False
    pin_plot_area(chart)
    clear_chart_fill(chart)
    return chart


# ── small helpers ─────────────────────────────────────────────────────────────
def add_text(slide, value, left, top, width, height, size=12, bold=False,
             color=INK, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(left, top, width, height)
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = 0
    frame.margin_top = frame.margin_bottom = 0
    paragraph = frame.paragraphs[0]
    paragraph.alignment = align
    run = paragraph.add_run()
    run.text = value
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = "Arial"
    return box


def add_picture(slide, name, left, top, width, alt, height=None):
    path = PARTS / f"{name}.png"
    if not path.exists():
        return None
    picture = slide.shapes.add_picture(str(path), left, top, width=width,
                                       height=height)
    picture.name = name
    try:                                   # alt text lives in the shape's XML
        picture._element._nvXxPr.cNvPr.set("descr", alt)
    except Exception:
        pass
    return picture


def add_legend(slide, entries, left, top, per_row=3, row_height=Inches(0.26),
               swatch=Inches(0.22), gap=Inches(2.55), size=10):
    """Native legend: a coloured shape plus a text box for each entry."""
    for index, (label, colour) in enumerate(entries):
        row, column = divmod(index, per_row)
        x = left + column * gap
        y = top + row * row_height
        marker = slide.shapes.add_shape(MSO_SHAPE.OVAL, x, y + Emu(20000),
                                        swatch, swatch)
        marker.fill.solid()
        marker.fill.fore_color.rgb = RGBColor.from_string(colour)
        marker.line.color.rgb = RGBColor.from_string("FFFFFF")
        marker.line.width = Pt(0.75)
        marker.shadow.inherit = False
        add_text(slide, label, x + swatch + Inches(0.07), y,
                 gap - swatch - Inches(0.15), row_height, size=size)


def style_chart(chart, font_size=10):
    chart.font.size = Pt(font_size)
    chart.font.name = "Arial"
    chart.font.color.rgb = INK


def provenance(slide, text):
    add_text(slide, text, Inches(0.45), SLIDE_H - Inches(0.62),
             SLIDE_W - Inches(0.9), Inches(0.5), size=10, color=MUTED)


# ── slides ────────────────────────────────────────────────────────────────────
def slide_figure4(presentation):
    """Figure 4, laid out as in the manuscript, with three native charts.

    Every quantitative mark on this slide comes from an embedded worksheet;
    every label, rule and gridline is a native text box or shape. No panel on
    this slide is a picture.
    """
    slide = presentation.slides.add_slide(presentation.slide_layouts[6])
    add_text(slide, "Figure 4  Paired effects of reconstruction components",
             Inches(0.45), Inches(0.25), Inches(9.0), Inches(0.4), size=17,
             bold=True)

    effects = pd.read_csv(DATA / "figure04_effects.csv")
    effects = effects[effects.metric == "rmse"]

    def collect(stratum, order):
        """Interval and marker coordinates for a stratified panel."""
        block = effects[effects.stratum == stratum]
        intervals = {effect: [] for effect in EFFECT_ORDER}
        points = {effect: [] for effect in EFFECT_ORDER}
        centres = []
        for group_index, level in enumerate(order):
            centre = float(len(order) - 1 - group_index)
            centres.append(centre)
            for effect_index, effect in enumerate(EFFECT_ORDER):
                match = block[(block.level == level) & (block.effect == effect)]
                if match.empty:
                    continue
                row = match.iloc[0]
                offset = (len(EFFECT_ORDER) - 1) / 2.0 - effect_index
                y = centre + offset * GROUP_PITCH
                intervals[effect].append(
                    (float(row.ci_low), float(row.ci_high), y))
                points[effect].append((float(row["mean"]), y))
        return intervals, points, centres

    # Panel A - pooled over the benchmark, one interval per contrast.
    pooled = effects[effects.stratum == "overall"].set_index("effect")
    intervals_a = {effect: [] for effect in EFFECT_ORDER}
    points_a = {effect: [] for effect in EFFECT_ORDER}
    for index, effect in enumerate(EFFECT_ORDER):
        row = pooled.loc[effect]
        y = float(len(EFFECT_ORDER) - 1 - index)
        intervals_a[effect].append((float(row.ci_low), float(row.ci_high), y))
        points_a[effect].append((float(row["mean"]), y))

    panel_a = Panel(Inches(2.65), Inches(1.05), Inches(3.15), Inches(2.05),
                    (-0.6, len(EFFECT_ORDER) - 0.4), TICKS_NARROW)
    panel_c = Panel(Inches(2.65), Inches(4.05), Inches(3.15), Inches(1.55),
                    (-0.62, len(SURFACE_ORDER) - 0.38), TICKS_NARROW)
    panel_b = Panel(Inches(8.55), Inches(1.05), Inches(3.95), Inches(4.55),
                    (-0.62, len(ARTIFACT_ORDER) - 0.38), TICKS)

    intervals_b, points_b, centres_b = collect("artifact_type", ARTIFACT_ORDER)
    intervals_c, points_c, centres_c = collect("surface_type", SURFACE_ORDER)

    # Furniture first, so each transparent chart sits above its own gridlines.
    panel_furniture(slide, panel_a)
    panel_furniture(slide, panel_b, [c - 0.5 for c in centres_b[:-1]])
    panel_furniture(slide, panel_c, [c - 0.5 for c in centres_c[:-1]])

    effect_chart(slide, panel_a, intervals_a, points_a)
    effect_chart(slide, panel_b, intervals_b, points_b)
    effect_chart(slide, panel_c, intervals_c, points_c)

    for panel in (panel_a, panel_b, panel_c):
        panel_axis_labels(slide, panel)

    row_labels(slide, panel_a,
               [(EFFECT_LABEL[effect], float(len(EFFECT_ORDER) - 1 - index))
                for index, effect in enumerate(EFFECT_ORDER)],
               Inches(0.55), Inches(2.00))
    row_labels(slide, panel_c,
               list(zip([SURFACE_LABEL[level] for level in SURFACE_ORDER],
                        centres_c)), Inches(0.55), Inches(2.00))
    row_labels(slide, panel_b,
               list(zip([ARTIFACT_LABEL[level] for level in ARTIFACT_ORDER],
                        centres_b)), Inches(6.45), Inches(1.95))

    for letter, panel, left in (("A", panel_a, Inches(0.45)),
                                ("C", panel_c, Inches(0.45)),
                                ("B", panel_b, Inches(6.35))):
        add_text(slide, letter, left, Emu(panel.top - int(Inches(0.34))),
                 Inches(0.4), Inches(0.28), size=13, bold=True)

    add_legend(slide, [(EFFECT_LABEL[effect], EFFECT_COLOR[effect])
                       for effect in EFFECT_ORDER],
               Inches(0.85), Inches(6.42), per_row=5, gap=Inches(2.36))

    provenance(slide,
               "Every panel is a native PowerPoint chart with its own embedded "
               "worksheet; gridlines, rules, labels and the legend are native "
               "shapes and text.  Abscissae are symlog-transformed (linear "
               "within \u00b15%, logarithmic outside, matching the published "
               "axis); untransformed effect sizes are in figures/sources/"
               "plot_data/figure04_effects.csv.  Source: analysis/"
               "figure_scripts/manuscript/figure_04_paired_effects.py")
    return slide


def slide_figure5(presentation):
    """Figure 5, laid out as in the manuscript.

    Panels B, C, D and E are native charts with embedded worksheets holding the
    untransformed measurements; their logarithmic axes are real OOXML log axes.
    Panel A is the only raster content, and every tile is a separate picture.
    """
    slide = presentation.slides.add_slide(presentation.slide_layouts[6])
    add_text(slide, "Figure 5  External baselines and interval calibration",
             Inches(0.45), Inches(0.22), Inches(9.0), Inches(0.4), size=17,
             bold=True)

    bench = pd.read_csv(DATA / "figure05_benchmark.csv")
    gaps = bench[bench.case.isin(GAP_CASES)]
    raw_clean = gaps[gaps.method == "input"].groupby("mode").rmse_clean.mean()
    raw_rmse = float(gaps[(gaps.method == "input")
                          & (gaps["mode"] == "automatic")].rmse_corrupted.mean())

    # ── A: seven height tiles and six absolute-error strips ──────────────────
    titles = ["Ground truth", "Observed", "TV", "NLM", "CS", "GP",
              "Kalman + RTS"]
    tile_w, pitch, first = Inches(1.55), Inches(1.71), Inches(1.00)
    tile_h, strip_h = Inches(1.16), Inches(0.49)
    tile_top, strip_top = Inches(0.98), Inches(2.20)
    for index, title in enumerate(titles):
        left = Emu(int(first) + index * int(pitch))
        add_text(slide, title, left, Inches(0.76), tile_w, Inches(0.20),
                 size=8.5, align=PP_ALIGN.CENTER)
        add_picture(slide, f"05_image_{index}", left, tile_top, tile_w,
                    f"Figure 5A height map: {title}. Synthetic surface "
                    "normalized 0-1, regenerated by "
                    "figure_scripts/manuscript/build_figures_04_to_08.py", height=tile_h)
        if index:
            add_picture(slide, f"05_error_{index}", left, strip_top, tile_w,
                        f"Figure 5A absolute error: {title}. |reconstruction - "
                        "ground truth|, common scale 0 to 0.30",
                        height=strip_h)
    for label, centre_y, height in (("height", int(tile_top) + int(tile_h) // 2,
                                     tile_h),
                                    ("|error|",
                                     int(strip_top) + int(strip_h) // 2,
                                     strip_h)):
        box = add_text(slide, label, Inches(0.10),
                       Emu(centre_y - int(Inches(0.10))), Inches(0.80),
                       Inches(0.20), size=8, color=MUTED, align=PP_ALIGN.CENTER)
        box.rotation = 270
    add_text(slide, "A", Inches(0.45), Inches(0.66), Inches(0.4), Inches(0.26),
             size=13, bold=True)

    # ── B-E: four native charts in one row ───────────────────────────────────
    top, height = Inches(3.32), Inches(2.28)
    width = Inches(1.90)
    # 1.05 in of label column before each plot, and 0.85 in after panel D for
    # its second axis, so no label can reach a neighbouring panel.
    lefts = [Inches(1.50), Inches(4.45), Inches(7.40), Inches(11.45)]

    frame_b = Frame(lefts[0], top, width, height, (0.82, 40.0), (0.027, 0.56),
                    xlog=True, ylog=True)
    frame_c = Frame(lefts[1], top, width, height, (-0.004, 0.0245),
                    (0.055, 0.50), ylog=True)
    frame_d = Frame(lefts[2], top, width, height, (-0.5, 4.5), (9.0, 33.0),
                    ylog=True)
    frame_d2 = Frame(lefts[2], top, width, height, (-0.5, 4.5), (-1.0, 15.0))
    frame_e = Frame(lefts[3], top, Inches(1.70), height, (0.45, 1.0),
                    (0.4, 1.0))

    ticks_b_x = [1, 2, 4, 8, 16, 32]
    ticks_b_y = [0.03, 0.04, 0.06, 0.1, 0.2, 0.3, 0.4]
    ticks_c_x = [0.0, 0.005, 0.010, 0.015, 0.020]
    ticks_c_y = [0.06, 0.1, 0.2, 0.3, 0.4]
    ticks_d_y = [10, 20, 30]
    ticks_d2_y = [0, 5, 10, 15]
    ticks_e = [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
    ticks_e_y = [0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]

    frame_furniture(slide, frame_b, ticks_b_x, ticks_b_y)
    add_shaded_band(slide, frame_c, 0.010, frame_c.xlim[1])
    frame_furniture(slide, frame_c, ticks_c_x, ticks_c_y)
    frame_furniture(slide, frame_d, (), ticks_d_y)
    frame_furniture(slide, frame_e, ticks_e, ticks_e_y)

    # B - failed-region RMSE against gap width, blind and known-mask.
    data_b = XyChartData()
    for method in METHOD_ORDER:
        for mode in ("automatic", "oracle_mask"):
            block = gaps[(gaps.method == method) & (gaps["mode"] == mode)]
            if block.empty:
                continue
            grouped = block.groupby("gap_width_lines").rmse_corrupted.mean()
            name = f"{METHOD_SHORT[method]} " + ("blind" if mode == "automatic"
                                                 else "known mask")
            series = data_b.add_series(name)
            for gap, value in grouped.items():
                series.add_data_point(float(gap), float(value))
    chart_b = blank_chart(slide, frame_b, XL_CHART_TYPE.XY_SCATTER_LINES, data_b)
    for series, (method, mode) in zip(
            chart_b.plots[0].series,
            [(m, k) for m in METHOD_ORDER for k in ("automatic", "oracle_mask")]):
        blind = mode == "automatic"
        style_series(series, METHOD5_COLOR[method], dashed=not blind,
                     marker=XL_MARKER_STYLE.CIRCLE if blind
                     else XL_MARKER_STYLE.NONE, marker_size=4)
    y = frame_b.py(raw_rmse)
    add_rule(slide, Emu(frame_b.left), y, Emu(frame_b.right), y, MUTED, 0.9)
    add_text(slide, "raw", Emu(frame_b.left + int(Inches(0.06))),
             Emu(int(y) - int(Inches(0.20))), Inches(0.5), Inches(0.18),
             size=8, color=MUTED)
    frame_x_labels(slide, frame_b, ticks_b_x, "consecutive failed lines")
    frame_y_labels(slide, frame_b, ticks_b_y, "RMSE inside failed region")

    # C - recovery against collateral damage.
    data_c = XyChartData()
    order_c = []
    for method in METHOD_ORDER:
        for mode in ("automatic", "oracle_mask"):
            block = gaps[(gaps.method == method) & (gaps["mode"] == mode)]
            if block.empty:
                continue
            series = data_c.add_series(
                f"{METHOD_SHORT[method]} " + ("blind" if mode == "automatic"
                                              else "known mask"))
            series.add_data_point(
                float(block.rmse_clean.mean() - raw_clean[mode]),
                float(block.rmse_corrupted.mean()))
            order_c.append((method, mode))
    chart_c = blank_chart(slide, frame_c, XL_CHART_TYPE.XY_SCATTER, data_c)
    for series, (method, mode) in zip(chart_c.plots[0].series, order_c):
        blind = mode == "automatic"
        style_series(series, METHOD5_COLOR[method], line=False,
                     marker=XL_MARKER_STYLE.CIRCLE if blind
                     else XL_MARKER_STYLE.SQUARE, marker_size=6)
    x = frame_c.px(0.0)
    add_rule(slide, x, Emu(frame_c.top), x, Emu(frame_c.bottom), RULE_RGB, 0.9)
    frame_x_labels(slide, frame_c, ticks_c_x,
                   "damage to clean regions (\u0394RMSE)", fmt="{:.3f}", size=8)
    frame_y_labels(slide, frame_c, ticks_c_y, "RMSE inside failed region")

    # D - spectral error, with roughness bias on a second axis.
    automatic = gaps[gaps["mode"] == "automatic"]
    psd, bias = [], []
    for method in METHOD_ORDER:
        block = automatic[automatic.method == method]
        psd.append(float(block.psd_error.mean()))
        bias.append(None if block.sq_bias_rel.isna().all()
                    else float(block.sq_bias_rel.mean() * 100.0))
    bar_chart(slide, frame_d, [METHOD_SHORT[m] for m in METHOD_ORDER], psd,
              [METHOD5_COLOR[m] for m in METHOD_ORDER])
    data_d2 = XyChartData()
    series = data_d2.add_series("Roughness Sq bias (%)")
    for index, value in enumerate(bias):
        if value is not None:
            series.add_data_point(float(index), value)
    chart_d2 = blank_chart(slide, frame_d2, XL_CHART_TYPE.XY_SCATTER, data_d2)
    style_series(chart_d2.plots[0].series[0], "1A1A1A", line=False,
                 marker=XL_MARKER_STYLE.DIAMOND, marker_size=6)
    y = frame_d.py(float(automatic[automatic.method == "input"].psd_error.mean()))
    add_rule(slide, Emu(frame_d.left), y, Emu(frame_d.right), y, MUTED, 0.9)
    add_text(slide, "raw", Emu(frame_d.left + int(Inches(0.06))),
             Emu(int(y) - int(Inches(0.20))), Inches(0.5), Inches(0.18),
             size=8, color=MUTED)
    y = frame_d2.py(0.0)
    add_rule(slide, Emu(frame_d.left), y, Emu(frame_d.right), y, INK, 0.7)
    for index, method in enumerate(METHOD_ORDER):
        centre = frame_d.left + int(frame_d.width * (index + 0.5) / 5.0)
        add_text(slide, METHOD_SHORT[method], Emu(centre - int(Inches(0.32))),
                 Emu(frame_d.bottom + int(Inches(0.05))), Inches(0.64),
                 Inches(0.18), size=9, align=PP_ALIGN.CENTER)
    add_text(slide, "reconstruction method", Emu(frame_d.left),
             Emu(frame_d.bottom + int(Inches(0.26))), Emu(frame_d.width),
             Inches(0.22), size=9.5, bold=True, align=PP_ALIGN.CENTER)
    frame_y_labels(slide, frame_d, ticks_d_y, "PSD error")
    frame_y_labels(slide, frame_d2, ticks_d2_y, "roughness Sq bias (%)",
                   side="right")

    # E - interval coverage before and after calibration.
    coverage = pd.read_csv(DATA / "figure05_coverage.csv")
    coverage = coverage[(coverage.region == "all") & (coverage.split == "test")]
    data_e = XyChartData()
    labels_e = [("raw_gaussian", "0072B2", "Raw intervals"),
                ("validation_calibrated", "009E73", "Calibrated intervals")]
    for method, _colour, label in labels_e:
        block = coverage[coverage.method == method].sort_values("nominal")
        series = data_e.add_series(label)
        for nominal, observed in zip(block.nominal, block.observed):
            series.add_data_point(float(nominal), float(observed))
    chart_e = blank_chart(slide, frame_e, XL_CHART_TYPE.XY_SCATTER_LINES, data_e)
    for series, (_method, colour, _label) in zip(chart_e.plots[0].series,
                                                 labels_e):
        style_series(series, colour, marker_size=5)
    add_rule(slide, frame_e.px(0.45), frame_e.py(0.45), frame_e.px(1.0),
             frame_e.py(1.0), MUTED, 0.9)
    add_text(slide, "nominal = empirical", Emu(frame_e.left + int(Inches(0.62))),
             Emu(frame_e.top + int(Inches(0.06))), Inches(1.6), Inches(0.18),
             size=8, color=MUTED)
    frame_x_labels(slide, frame_e, ticks_e, "Nominal coverage", fmt="{:.1f}")
    frame_y_labels(slide, frame_e, ticks_e_y, "Empirical coverage",
                   fmt="{:.1f}")

    for letter, frame in (("B", frame_b), ("C", frame_c), ("D", frame_d),
                          ("E", frame_e)):
        add_text(slide, letter, Emu(frame.left - int(Inches(0.95))),
                 Emu(frame.top - int(Inches(0.30))), Inches(0.4), Inches(0.26),
                 size=13, bold=True)

    add_legend(slide, [(METHOD_LABEL[m], METHOD5_COLOR[m])
                       for m in METHOD_ORDER],
               Inches(0.55), Inches(6.28), per_row=5, gap=Inches(1.90))
    for offset, label, dashed in ((Inches(10.30), "Blind", False),
                                  (Inches(11.45), "Known mask", True)):
        y = Emu(int(Inches(6.28)) + int(Inches(0.13)))
        line = add_rule(slide, offset, y, Emu(int(offset) + int(Inches(0.34))),
                        y, INK, 1.5)
        if dashed:
            line.line.dash_style = MSO_LINE.DASH
        add_text(slide, label, Emu(int(offset) + int(Inches(0.42))),
                 Inches(6.28), Inches(1.0), Inches(0.26), size=10)

    provenance(slide,
               "Panels B-E are native PowerPoint charts with embedded "
               "worksheets holding untransformed measurements on real "
               "logarithmic axes; in panels B and C circles and solid lines are "
               "blind operation and squares and dashed lines are the "
               "known-mask control.  Gridlines, rules, tick labels and the legend "
               "are native shapes and text.  Panel A is raster: each height "
               "map and each absolute-error strip is a separate picture object "
               "regenerated by figure_scripts/manuscript/build_figures_04_to_08.py.  Data: "
               "figures/sources/plot_data/figure05_benchmark.csv and "
               "figure05_coverage.csv")
    return slide


def slide_experimental(presentation, name, title, note, components):
    available = [c for c in components if (PARTS / f"{c[0]}.png").exists()]
    if not available:
        return None
    slide = presentation.slides.add_slide(presentation.slide_layouts[6])
    add_text(slide, title, Inches(0.45), Inches(0.25), Inches(11.0), Inches(0.4),
             size=17, bold=True)
    for component, left, top, width, label in available:
        add_picture(slide, component, left, top, width,
                    f"{name}: {component}; movable image object, vector or PNG "
                    "source in figures/sources/components")
        add_text(slide, label, left, top - Inches(0.26), width, Inches(0.25),
                 size=10, color=MUTED)
    provenance(slide, note)
    return slide


def build(figures=("4", "5", "7"), out=None):
    figures = [str(f) for f in figures]
    presentation = Presentation()
    presentation.slide_width = SLIDE_W
    presentation.slide_height = SLIDE_H

    if "4" in figures:
        slide_figure4(presentation)
    if "5" in figures:
        slide_figure5(presentation)

    if "7" in figures:
        slide_experimental(
        presentation, "figure_07",
        "Figure 7  Preservation of lattice information in real STM images",
        "All panels are movable image objects; the microscopy and Fourier tiles are "
        "separate pictures. Quantitative panels B-D regenerate from "
        "figure_scripts/manuscript/build_figures_04_to_08.py from data/; plot data in "
        "figures/sources/plot_data/figure07_lattice.csv.",
            [("07_B", Inches(0.45), Inches(1.1), Inches(4.0), "B  Lattice retention vs line-artifact suppression"),
             ("07_C", Inches(4.75), Inches(1.1), Inches(4.0), "C  Pooled suppression by band"),
             ("07_D", Inches(9.05), Inches(1.1), Inches(3.8), "D  Dominant periods")])

    target = Path(out) if out is not None else OUT
    target.parent.mkdir(parents=True, exist_ok=True)
    presentation.save(target)

    all_slides = [
        {"figure": "4",
         "native": ["panel A (pooled): XY scatter chart with an embedded "
                    "worksheet - five interval polylines with end caps plus "
                    "five marker series",
                    "panel B (by artifact class): same construction, six groups",
                    "panel C (by surface family): same construction, three "
                    "groups",
                    "row labels, tick labels and axis titles as text boxes",
                    "gridlines, zero rules, group separators and spines as "
                    "connectors",
                    "panel letters", "legend swatches and labels",
                    "titles and provenance text"],
         "raster": [],
         "note": ("Abscissae are symlog-transformed (linthresh 5, linscale 0.9) "
                  "because PowerPoint axes are linear or log10 only; tick "
                  "labels are text boxes at the transformed tick positions and "
                  "the untransformed effect sizes are in the plot data."),
         "vector_sources": ["../manuscript/figure_04.svg", "../manuscript/figure_04.pdf"],
         "plot_data": ["../pipeline/plot_data/figure04_effects.csv"]},
        {"figure": "5",
         "native": ["panel B: XY scatter chart, embedded worksheet, log-log "
                    "axes, blind and known-mask series",
                    "panel C: XY scatter chart, embedded worksheet, filled "
                    "blind and hollow known-mask markers",
                    "panel D: column chart on a log axis plus an overlaid "
                    "scatter chart for the roughness-bias diamonds",
                    "panel E: coverage chart with an embedded worksheet",
                    "tick labels, axis titles, gridlines, rules and shaded "
                    "band as text boxes, connectors and shapes",
                    "panel letters", "legend swatches, line samples and labels",
                    "titles and provenance text"],
         "raster": ["panel A: seven height tiles and six absolute-error strips, "
                    "each a separate image object"],
         "vector_sources": ["../manuscript/figure_05.pdf"],
         "plot_data": ["../pipeline/plot_data/figure05_benchmark.csv",
                       "../pipeline/plot_data/figure05_coverage.csv"]},
        {"figure": "7",
         "native": ["panel letters", "titles and provenance text"],
         "raster": ["panels B, C and D"],
         "vector_sources": ["../manuscript/figure_07.pdf"],
         "plot_data": ["../pipeline/plot_data/figure07_lattice.csv"]},
    ]
    manifest = {
        "deck": target.relative_to(ROOT).as_posix(),
        "note": ("Native objects can be edited in PowerPoint: double-click a chart "
                 "to open its worksheet. Raster panels are movable and replaceable "
                 "picture objects whose tick labels are part of the image; the "
                 "composed figure PDF (and SVG for Figure 4) is the vector source."),
        "slides": [entry for entry in all_slides if entry["figure"] in figures],
    }
    map_path = (target.with_name(target.stem + "_assembly_map.json")
                if out is not None else FIGDIR / "figures_4_5_7_assembly_map.json")
    map_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(target.relative_to(ROOT))
    print(map_path.relative_to(ROOT))
    return target


def main():
    parser = argparse.ArgumentParser(
        description="Assemble the publication figures as an editable deck.")
    parser.add_argument("--figures", nargs="+", default=["4", "5", "7"],
                        help="which figures to include (default: 4 5 7)")
    args = parser.parse_args()
    figures = [str(value) for value in args.figures]
    if set(figures) == {"4", "5", "7"}:
        build(figures)
    else:
        stem = "figures_" + "_".join(sorted(figures)) + "_editable.pptx"
        build(figures, out=FIGDIR / stem)


if __name__ == "__main__":
    main()
