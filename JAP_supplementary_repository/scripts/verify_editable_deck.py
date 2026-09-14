"""Check the editable PowerPoint deck against the plot data it claims to plot.

The deck is only useful if the numbers inside its embedded worksheets are the
measurements, not a redrawing. This script opens the deck as a zip archive,
reads every chart part directly from its XML, and compares the cached series
values with the quantities recomputed from
``figures/sources/plot_data/``.

    python scripts/verify_editable_deck.py [deck.pptx]

Exit status is non-zero if any series disagrees.
"""

from __future__ import annotations

import math
import re
import sys
import zipfile
from pathlib import Path

import pandas as pd
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "figures" / "sources" / "plot_data"
DEFAULT = ROOT / "figures" / "editable" / "figures_4_5_7_editable.pptx"
C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
TOL = 1e-6

EFFECT_ORDER = ["confidence", "state", "coupling", "dual_pass", "smoother"]
EFFECT_LABEL = {"confidence": "Quality weighting", "state": "Higher-order state",
                "coupling": "Lateral regularization", "dual_pass": "Pass fusion",
                "smoother": "RTS smoothing"}
GAP_CASES = ["one_failed_line", "gap_2", "gap_4", "gap_8", "gap_16", "gap_32"]
METHOD_ORDER = ["tv", "nlm", "cs", "gp", "kalman"]
METHOD_SHORT = {"tv": "TV", "nlm": "NLM", "cs": "CS", "gp": "GP",
                "kalman": "Kalman"}


def symlog(value, linthresh=5.0, base=10.0, linscale=0.9):
    adjust = linscale / (1.0 - 1.0 / base)
    magnitude = abs(value)
    if magnitude <= linthresh:
        return value * adjust
    return math.copysign(
        linthresh * (adjust + math.log(magnitude / linthresh, base)), value)


def read_charts(deck):
    """{series name: {'x': [...], 'y': [...]}} for every chart in the deck."""
    charts = {}
    with zipfile.ZipFile(deck) as archive:
        names = sorted(n for n in archive.namelist()
                       if re.match(r"ppt/charts/chart\d+\.xml$", n))
        for name in names:
            tree = etree.fromstring(archive.read(name))
            series = {}
            for element in tree.iter(f"{C}ser"):
                title = element.find(f".//{C}tx//{C}v")
                label = title.text if title is not None else "?"
                entry = {}
                for axis, tag in (("x", "xVal"), ("y", "yVal"), ("y", "val")):
                    node = element.find(f"{C}{tag}")
                    if node is None:
                        continue
                    entry[axis] = [float(v.text) for v in node.iter(f"{C}v")
                                   if v.getparent().tag == f"{C}pt"]
                series[label] = entry
            charts[name] = series
    return charts


def close(a, b, tol=TOL):
    return abs(a - b) <= tol * max(1.0, abs(b))


def check(label, got, want, failures, tol=TOL):
    if len(got) != len(want):
        failures.append(f"{label}: {len(got)} values, expected {len(want)}")
        return
    for index, (a, b) in enumerate(zip(got, want)):
        if not close(a, b, tol):
            failures.append(f"{label}[{index}]: {a!r} != {b!r}")
            return


def main():
    deck = (Path(sys.argv[1]).resolve() if len(sys.argv) > 1
            else DEFAULT)
    if not deck.exists():
        raise SystemExit(f"deck not found: {deck}")
    charts = read_charts(deck)
    merged = {}
    for series in charts.values():
        merged.update(series)
    failures = []
    checked = 0

    # ── Figure 4: marker series carry symlog(mean) against the row index ──────
    # The three panels reuse the same five series names, so each chart part is
    # matched on its own by the number of points it holds.
    effects = pd.read_csv(DATA / "figure04_effects.csv")
    effects = effects[effects.metric == "rmse"]
    expected = {}
    for effect in EFFECT_ORDER:
        block = effects[effects.effect == effect]
        expected[effect] = {
            stratum: sorted(symlog(float(v)) for v in
                            block[block.stratum == stratum]["mean"])
            for stratum in ("overall", "artifact_type", "surface_type")}
    by_size = {1: "overall", 6: "artifact_type", 3: "surface_type"}
    for part, series in charts.items():
        for effect in EFFECT_ORDER:
            label = EFFECT_LABEL[effect]
            if label not in series:
                continue
            got = sorted(series[label]["x"])
            stratum = by_size.get(len(got))
            if stratum is None:
                failures.append(f"figure 4 {label}: {len(got)} points in {part}")
                continue
            check(f"figure 4 {label} ({stratum})", got,
                  expected[effect][stratum], failures)
            checked += 1

    # Interval polylines: the extreme abscissae of each whisker must be the
    # published confidence bounds.
    for part, series in charts.items():
        for effect in EFFECT_ORDER:
            label = EFFECT_LABEL[effect] + " 95% CI"
            if label not in series:
                continue
            xs = series[part and label]["x"]
            got = sorted({round(v, 9) for v in xs})
            block = effects[effects.effect == effect]
            stratum = by_size.get(len(xs) // 6)
            if stratum is None:
                failures.append(f"figure 4 {label}: {len(xs)} points in {part}")
                continue
            rows = block[block.stratum == stratum]
            want = sorted({round(symlog(float(v)), 9)
                           for v in list(rows.ci_low) + list(rows.ci_high)})
            check(f"figure 4 {label} ({stratum})", got, want, failures)
            checked += 1

    # ── Figure 5B: failed-region RMSE by gap width ───────────────────────────
    bench = pd.read_csv(DATA / "figure05_benchmark.csv")
    gaps = bench[bench.case.isin(GAP_CASES)]
    for method in METHOD_ORDER:
        for mode, suffix in (("automatic", "blind"), ("oracle_mask", "known mask")):
            block = gaps[(gaps.method == method) & (gaps["mode"] == mode)]
            if block.empty:
                continue
            want = block.groupby("gap_width_lines").rmse_corrupted.mean()
            label = f"{METHOD_SHORT[method]} {suffix}"
            if label not in merged:
                failures.append(f"figure 5B/C: series {label!r} missing")
                continue
            entry = merged[label]
            # panels B and C share series names; B has six points, C has one.
            got_y = entry["y"]
            if len(got_y) == len(want):
                check(f"figure 5B {label}", got_y, list(want.values), failures)
                check(f"figure 5B {label} x", entry["x"],
                      [float(v) for v in want.index], failures)
                checked += 1

    # ── Figure 5C: one point per method and mode ─────────────────────────────
    raw_clean = gaps[gaps.method == "input"].groupby("mode").rmse_clean.mean()
    for method in METHOD_ORDER:
        for mode, suffix in (("automatic", "blind"), ("oracle_mask", "known mask")):
            block = gaps[(gaps.method == method) & (gaps["mode"] == mode)]
            if block.empty:
                continue
            label = f"{METHOD_SHORT[method]} {suffix}"
            candidates = [entry for name, entry in merged.items()
                          if name == label and len(entry["y"]) == 1]
            # both panels share the name, so read the chart parts separately
            for series in charts.values():
                if label in series and len(series[label]["y"]) == 1:
                    candidates = [series[label]]
            if not candidates:
                failures.append(f"figure 5C: point for {label!r} missing")
                continue
            entry = candidates[0]
            check(f"figure 5C {label} x", entry["x"],
                  [float(block.rmse_clean.mean() - raw_clean[mode])], failures)
            check(f"figure 5C {label} y", entry["y"],
                  [float(block.rmse_corrupted.mean())], failures)
            checked += 1

    # ── Figure 5D: spectral error bars and roughness-bias diamonds ───────────
    automatic = gaps[gaps["mode"] == "automatic"]
    want_psd = [float(automatic[automatic.method == m].psd_error.mean())
                for m in METHOD_ORDER]
    if "PSD error" in merged:
        check("figure 5D bars", merged["PSD error"]["y"], want_psd, failures)
        checked += 1
    else:
        failures.append("figure 5D: bar series missing")
    want_bias = []
    for method in METHOD_ORDER:
        block = automatic[automatic.method == method]
        if not block.sq_bias_rel.isna().all():
            want_bias.append(float(block.sq_bias_rel.mean() * 100.0))
    key = "Roughness Sq bias (%)"
    if key in merged:
        check("figure 5D diamonds", merged[key]["y"], want_bias, failures)
        checked += 1
    else:
        failures.append("figure 5D: roughness series missing")

    # ── Figure 5E: interval coverage ─────────────────────────────────────────
    coverage = pd.read_csv(DATA / "figure05_coverage.csv")
    coverage = coverage[(coverage.region == "all") & (coverage.split == "test")]
    for method, label in (("raw_gaussian", "Raw intervals"),
                          ("validation_calibrated", "Calibrated intervals")):
        block = coverage[coverage.method == method].sort_values("nominal")
        if label not in merged:
            failures.append(f"figure 5E: series {label!r} missing")
            continue
        check(f"figure 5E {label} x", merged[label]["x"],
              [float(v) for v in block.nominal], failures)
        check(f"figure 5E {label} y", merged[label]["y"],
              [float(v) for v in block.observed], failures)
        checked += 1

    try:
        shown = deck.relative_to(ROOT)
    except ValueError:
        shown = deck
    print(f"deck: {shown}")
    print(f"chart parts: {len(charts)}; series groups checked: {checked}")
    for line in failures:
        print("FAIL", line)
    print("editable_deck=" + ("FAIL" if failures else "PASS"))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
