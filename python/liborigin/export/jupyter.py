# **************************************************************************** #
# Project: liborigin-mcp
# License: GNU GPL Version 3 (see LICENSE)
# Copyright (C) by the authors:
#     2026 Vitaliy Pipich <v.pipich@fz-juelich.de>
# Description: the writer jupyter: a notebook with the data and the graphs as matplotlib code
# **************************************************************************** #
"""The writer "jupyter": a Jupyter notebook (.ipynb) of the project, its graphs redrawn with matplotlib.

One file, no other: the project's data is in the notebook, compressed (zlib, base64) in a cell of its own, read
with the standard library. The notebook's cells, in the order of Origin's project explorer:
- a title with the project's contents (folders and windows);
- the data and the helpers: table(name) gives a sheet as a pandas DataFrame, col(name, column) a column as a numpy
  array (dates as datetime64), matrix(name) a matrix sheet as (z, x, y);
- for each worksheet and workbook sheet: its columns (names, long names, units) and values; matrices likewise;
- notes and the Results Log as text;
- for each graph: matplotlib code that draws it: 2-D layers as axes at their places on the page (lines, symbols,
  steps, columns, bars, areas, stacks, histograms, pies, error bars, a matrix's image or contour, contours of XYZ
  columns; axis ranges and scales, ticks, grids, titles, legend, text labels), 3-D graphs as 3-D axes (points and
  lines of XYZ columns, a matrix's surface, wireframe or bars, a surface of XYZ columns, waterfalls).

Running the notebook needs numpy, pandas and matplotlib; writing it, nothing. Not drawn: ternary graphs, functions,
boxes, vectors and other curve types matplotlib has no counterpart for here; splines are drawn as straight lines.
"""

import base64 as _base64
import datetime as _datetime
import json as _json
import math as _math
import re as _re
import zlib as _zlib
from pathlib import Path as _Path

from ..interpret import read as _read
from .base import Writer, register

# Origin line style → matplotlib
_DASH = {
    0: "-",
    1: "--",
    2: ":",
    3: "-.",
    4: (0, (3, 1, 1, 1, 1, 1)),
    5: (0, (3, 2)),
    6: (0, (1, 2)),
    7: (0, (3, 1, 1, 1)),
}
# Origin symbol shape → matplotlib marker
_MARKER = {
    1: "s",
    2: "o",
    3: "^",
    4: "v",
    5: "D",
    6: "+",
    7: "x",
    8: "*",
    9: "_",
    10: "|",
    13: ">",
    14: "<",
    15: ">",
    16: "h",
    17: "p",
    18: "d",
    19: "o",
}
# Origin tick direction (0 none, 1 in, 2 out, 3 both)
_TICK = {1: "in", 2: "out", 3: "inout"}
_STEPS = {
    "StepHorizontal": "steps-post",
    "StepVertical": "steps-pre",
    "StepHCenter": "steps-mid",
    "StepVCenter": "steps-mid",
}
_LINES = {"Line", "LineSeries", "Scatter", "LineSymbol", "Line3D"}
_ERROR_BARS = {"ErrorBar": "yerr", "YErrorBar": "yerr", "XErrorBar": "xerr"}
_IMAGES = {"MatrixImage", "SurfaceColorMap", "SurfaceColorFill"}
_CONTOURS = {"Contour", "XYZContour"}
_SURFACES = {"Surface3D", "SurfaceColorMap", "SurfaceColorFill", "SurfaceWireframe", "SurfaceBars", "Mesh3D", "Bar3D"}
_POINTS_3D = {"Scatter3D", "ScatterAndErrorBar3D", "Line3D"}


def _finite(v):
    return isinstance(v, float) and _math.isfinite(v)


def _points(size, default=10):
    """Origin's text size (twice the points) as points."""
    return max(6, min(48, round(size / 2))) if size else default


def _q(value):
    """A Python literal of `value` for the generated code."""
    if isinstance(value, float):
        if not _math.isfinite(value):
            return "np.nan"
        return repr(float(f"{value:.12g}"))  # 12 significant digits: small limits (1e-11) stay what they are
    return repr(value)


_SPECIAL = str.maketrans({c: "\\" + c for c in "$"})


_REFERENCE = _re.compile(r"%\([^)]*\)|\$\([^)]*\)")


def _mpl_text(text):
    """A text label (model.Text) for matplotlib: plain text, with Origin's super- and subscripts as mathtext.
    References liborigin did not resolve (%(...), $(...)) are left out."""
    html = _REFERENCE.sub("", (text.html or "").replace("\r", ""))
    if not _re.search(r"<su[pb]>", html):
        plain = _REFERENCE.sub("", text.plain.replace("\r\n", "\n").replace("\r", "\n"))
        return plain.strip().translate(_SPECIAL)
    out = []
    for part in _re.split(r"(<su[pb]>.*?</su[pb]>|<br>)", html):
        if not part:
            continue
        if part == "<br>":
            out.append("\n")
            continue
        match = _re.match(r"<(su[pb])>(.*?)</su[pb]>", part)
        inner = _unhtml(match.group(2) if match else part)
        if match:
            inner = _re.sub(r"([\\{}_^%#&~$ ])", lambda m: "\\ " if m.group(1) == " " else "\\" + m.group(1), inner)
            out.append(f"$^{{\\mathrm{{{inner}}}}}$" if match.group(1) == "sup" else f"$_{{\\mathrm{{{inner}}}}}$")
        else:
            out.append(inner.translate(_SPECIAL))
    return "".join(out).strip()


def _unhtml(html):
    html = _re.sub(r"<[^>]+>", "", html)
    for entity, char in (
        ("&lt;", "<"),
        ("&gt;", ">"),
        ("&quot;", '"'),
        ("&#39;", "'"),
        ("&nbsp;", " "),
        ("&amp;", "&"),
    ):
        html = html.replace(entity, char)
    return html


def _legend_names(legend):
    """{curve number: its legend text}: the numbers from Origin's markup ('\\l(1) %(1)'), the texts from the same
    lines of the plain and HTML forms."""
    lines = legend.markup.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    plain = legend.plain.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out = {}
    if len(lines) != len(plain):
        return out
    for line, text in zip(lines, plain):
        match = _re.match(r"\s*\\l\((\d+)\)", line)
        if match and text.strip():
            out[int(match.group(1))] = _re.sub(r"\s+", " ", text).strip().translate(_SPECIAL)
    return out


def _palette(index):
    from .. import palette_rgb

    r, g, b = palette_rgb(index % 24)
    return f"#{r:02x}{g:02x}{b:02x}"


# the data ----------------------------------------------------------------------------------------------------------


def _cell(v):
    if isinstance(v, float):
        return v if _math.isfinite(v) else None
    if isinstance(v, (_datetime.datetime, _datetime.date, _datetime.time)):
        return v.isoformat()
    return v


class _Data:
    """The data the notebook carries, and where a curve's data name ('T_Book1', 'E_Book1@2') points in it."""

    _SHORT_NAME = 11

    def __init__(self):
        self.tables, self.matrices = {}, {}
        self.keys = {}  # ("T", window) / ("E", book, sheet index) / ("M", matrix, sheet index) → data name
        self.order = {}  # table name → [(column, is X)]

    @staticmethod
    def split(data_name):
        kind, rest = data_name[:2], data_name[2:]
        name, _, sheet = rest.partition("@")
        try:
            index = int(sheet) - 1 if sheet else 0
        except ValueError:
            index = 0
        return kind, name, index

    def table_of(self, data_name):
        kind, name, index = self.split(data_name)
        if kind == "T_":
            return self.keys.get(("T", name)) or self.keys.get(("E", name, index))
        if kind == "E_":
            return self.keys.get(("E", name, index)) or self.keys.get(("T", name))
        return None

    def matrix_of(self, data_name):
        kind, name, index = self.split(data_name)
        return self.keys.get(("M", name, index)) if kind == "M_" else None

    def column(self, data_name, column):
        """(table name, column name) of a curve's column, or None."""
        table = self.table_of(data_name)
        if not table or not column:
            return None
        names = [c["name"] for c in self.tables[table]["columns"]]
        if column in names:
            return table, column
        if len(column) > self._SHORT_NAME and column[: self._SHORT_NAME] in names:
            return table, column[: self._SHORT_NAME]
        return None

    def kind(self, ref):
        table, name = ref
        return next(c["kind"] for c in self.tables[table]["columns"] if c["name"] == name)

    def has_values(self, ref):
        table, name = ref
        return any(v is not None for c in self.tables[table]["columns"] if c["name"] == name for v in c["values"])

    def x_of(self, data_name, column):
        """The X column of a Y column for a curve that names none: the nearest X to its left, else the first."""
        table = self.table_of(data_name)
        order = self.order.get(table, [])
        names = [n for n, _ in order]
        left = names.index(column) if column in names else len(names)
        before = [n for n, is_x in order[:left] if is_x]
        return before[-1] if before else next((n for n, is_x in order if is_x), None)

    def add_table(self, key, name, sheet):
        self.keys[key] = name
        self.tables[name] = {
            "columns": [
                {
                    "name": c.name,
                    "long_name": c.long_name,
                    "units": c.units,
                    "comments": c.comments,
                    "role": c.role,
                    "kind": c.kind,
                    "format": c.datetime_format,
                    "formula": c.formula,
                    "values": [_cell(v) for v in c.values],
                }
                for c in sheet.columns
            ]
        }
        self.order[name] = [(c.name, c.role == "X") for c in sheet.columns]

    def add_matrix(self, key, name, sheet):
        self.keys[key] = name
        self.matrices[name] = {
            "rows": sheet.rows,
            "columns": sheet.columns,
            "x": list(sheet.x),
            "y": list(sheet.y),
            "formula": sheet.formula,
            "values": [_cell(v) for v in sheet.values[: sheet.rows * sheet.columns]],
        }

    def blob(self):
        raw = _json.dumps(
            {"tables": self.tables, "matrices": self.matrices}, ensure_ascii=False, separators=(",", ":")
        ).encode()
        return _base64.b64encode(_zlib.compress(raw, 9)).decode()


_HELPERS = '''import base64, json, zlib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import AutoMinorLocator, MultipleLocator

# 3-D data cut at the axes' limits, as Origin does (matplotlib 3.10 and newer)
CLIP = {"axlim_clip": True} if tuple(map(int, plt.matplotlib.__version__.split(".")[:2])) >= (3, 10) else {}

DATA = json.loads(zlib.decompress(base64.b64decode("".join(_DATA))))


def _values(column):
    v = column["values"]
    if column["kind"] == "date":
        return pd.to_datetime(pd.Series(v, dtype=object), errors="coerce").to_numpy()
    if column["kind"] == "time":
        return pd.to_datetime(pd.Series(["1900-01-01T" + t if isinstance(t, str) else None for t in v],
                                        dtype=object), errors="coerce").to_numpy()
    if column["kind"] in ("numeric", "month", "day"):
        return np.array([np.nan if x is None or isinstance(x, str) else x for x in v], dtype=float)
    return np.array(["" if x is None else str(x) for x in v], dtype=object)


def table(name):
    """A worksheet (or workbook sheet) as a DataFrame; its columns' long names and units in .attrs."""
    columns = DATA["tables"][name]["columns"]
    rows = max((len(c["values"]) for c in columns), default=0)
    frame = pd.DataFrame({c["name"]: pd.Series(_values(c)).reindex(range(rows)) for c in columns})
    frame.attrs = {c["name"]: {k: c[k] for k in ("long_name", "units", "comments", "role", "formula")}
                   for c in columns}
    return frame


def show(name):
    """A sheet with its header as Origin shows it: name (designation), long name, units."""
    columns = DATA["tables"][name]["columns"]
    frame = table(name)
    frame.columns = pd.MultiIndex.from_tuples([(f"{c['name']}({c['role']})", c["long_name"], c["units"])
                                               for c in columns], names=["name", "long name", "units"])
    return frame


def col(name, column):
    """A column as a numpy array: numbers (NaN: empty), dates as datetime64, text as str."""
    for c in DATA["tables"][name]["columns"]:
        if c["name"] == column:
            return _values(c)
    raise KeyError(f"{name}: no column {column}")


def matrix(name):
    """A matrix sheet as (z, x, y): z[row, column], x of the columns, y of the rows."""
    m = DATA["matrices"][name]
    z = np.array([np.nan if v is None else v for v in m["values"]], dtype=float).reshape(m["rows"], m["columns"])
    return z, np.linspace(*m["x"], m["columns"]), np.linspace(*m["y"], m["rows"])


def _num(a):
    """Numbers of an array; text that is no number: NaN."""
    a = np.asarray(a)
    return pd.to_numeric(pd.Series(a), errors="coerce").to_numpy(dtype=float) if a.dtype.kind == "O" else a


def _ok(*arrays):
    """The rows (of the shortest array) where every array has a finite number (or a date)."""
    n = min(len(a) for a in arrays)
    arrays = [np.asarray(a)[:n] for a in arrays]
    keep = np.ones(n, dtype=bool)
    for a in arrays:
        keep &= ~pd.isna(a) if a.dtype.kind in "OMm" else np.isfinite(a)
    return [a[keep] for a in arrays]


def _xy(x, y):
    """x and y of a curve, as long as the shorter: a missing value stays (NaN), a gap in the line as in Origin."""
    n = min(len(x), len(y))
    return np.asarray(x)[:n], _num(y)[:n]


def _labels(text):
    """A text column's labels, without its empty rows at the end."""
    filled = [i for i, t in enumerate(text) if t != ""]
    return text[:filled[-1] + 1] if filled else text[:0]


def _step(x):
    """The smallest distance of the x values (the width of a column's place); 1 for fewer than two."""
    x = np.unique(np.asarray(x, dtype=float)[np.isfinite(np.asarray(x, dtype=float))])
    return float(np.min(np.diff(x))) if len(x) > 1 else 1.0


def _reciprocal(v):
    """Origin's reciprocal axis scale, increasing to the right (and up): -1 / v is its own inverse."""
    with np.errstate(divide="ignore", invalid="ignore"):
        return -1 / np.asarray(v, dtype=float)


def _bar3d(ax, x, y, z, color):
    x, y, z = _ok(x, y, z)
    if not len(x):
        return
    dx = 0.8 * (np.ptp(x) / max(len(np.unique(x)) - 1, 1) or 1)
    dy = 0.8 * (np.ptp(y) / max(len(np.unique(y)) - 1, 1) or 1)
    ax.bar3d(x - dx / 2, y - dy / 2, np.zeros_like(z), dx, dy, z, color=color, shade=True)
'''


# graphs -----------------------------------------------------------------------------------------------------------


class _Graph:
    """The matplotlib code of one graph."""

    def __init__(self, writer, graph):
        self.w, self.graph = writer, graph
        self.data = writer.data
        self.lines = []
        self.curves = self.skipped = self.legends = self.texts = 0

    def emit(self, line):
        self.lines.append(line)

    def code(self):
        g = self.graph
        page_w, page_h = max(1, g.width), max(1, g.height)
        width = 8.0
        height = max(3.0, min(12.0, width * page_h / page_w))
        self.emit(f"fig = plt.figure(figsize=({width}, {round(height, 2)}))")
        three_d = g.is_3d or any(layer.is_3d for layer in g.layers)
        drawn = 0
        for n, layer in enumerate(g.layers, start=1):
            before = len(self.lines)
            if three_d and (layer.is_3d or g.is_3d) and self._is_3d_layer(layer):
                ok = self.layer3d(layer, n, (page_w, page_h))
            else:
                ok = self.layer2d(layer, n, (page_w, page_h))
            if ok:
                drawn += 1
            else:
                del self.lines[before:]
        if not drawn:
            return None
        self.emit("plt.show()")
        return "\n".join(self.lines)

    @staticmethod
    def _is_3d_layer(layer):
        return any(c.z_column or c.data.startswith("M_") for c in layer.curves)

    # 2-D ---------------------------------------------------------------------------------------------------

    def _rect(self, layer, page, default):
        r = layer.rect
        page_w, page_h = page
        if r and r.width > 0 and r.height > 0:
            left, top = max(0.0, r.left / page_w), max(0.0, r.top / page_h)
            w, h = min(1.0 - left, r.width / page_w), min(1.0 - top, r.height / page_h)
            if w > 0.05 and h > 0.05:
                return [round(left, 4), round(1 - top - h, 4), round(w, 4), round(h, 4)]
        return default

    def layer2d(self, layer, n, page):
        rect = self._rect(layer, page, [0.12, 0.12, 0.8, 0.8])
        ax = f"ax{n}"
        pie = any(c.type == "Pie" for c in layer.curves)
        self.emit(f"\n# layer {n}")
        self.emit(f"{ax} = fig.add_axes({rect})")
        if not pie and layer.background.hex and layer.background.hex.lower() != "#ffffff":
            self.emit(f"{ax}.set_facecolor({_q(layer.background.hex)})")
        legend = _legend_names(layer.legend) if layer.legend.shown and layer.legend.markup.strip() else {}
        masters = {}  # (table, Y column) → (x variable, y variable, color)
        drawn, index = 0, 0
        stack = {}  # stacked columns / areas: their bottom so far, by kind
        bars = [c for c in layer.curves if c.type in ("Column", "Bar") and not c.hidden]
        bar_place = 0
        categories, dates = None, False
        for k, c in enumerate(layer.curves, start=1):
            if c.hidden:
                self.skipped += 1
                continue
            label = legend.get(k, "_nolegend_")
            color = c.line_color.rgb(index) or "#000000"
            if c.type in _ERROR_BARS:
                continue
            if c.type == "Pie":
                if drawn:
                    self.skipped += 1
                    continue
                if self.pie(ax, c):
                    drawn += 1
                    index += 1
                else:
                    self.skipped += 1
                break
            if c.type in _IMAGES | _CONTOURS and c.data.startswith("M_"):
                m = self.data.matrix_of(c.data)
                if not m:
                    self.skipped += 1
                    continue
                self.emit(f"z, x, y = matrix({_q(m)})")
                if c.type in _CONTOURS:
                    self.emit(f"cs = {ax}.contour(x, y, z, levels=10, cmap='jet', linewidths=0.8)")
                else:
                    self.emit(
                        f"cs = {ax}.imshow(z, extent=(x[0], x[-1], y[0], y[-1]), origin='lower', "
                        f"aspect='auto', cmap='jet', interpolation='nearest')"
                    )
                self.emit(f"fig.colorbar(cs, ax={ax}, fraction=0.05, pad=0.02)")
                drawn += 1
                index += 1
                continue
            if c.type == "XYZContour" or (c.type in _CONTOURS and c.z_column):
                x = self.data.column(c.data, c.x_column)
                y = self.data.column(c.data, c.y_column)
                z = self.data.column(c.data, c.z_column)
                if not (x and y and z):
                    self.skipped += 1
                    continue
                self.emit(f"x, y, z = _ok(_num(col(*{x!r})), _num(col(*{y!r})), _num(col(*{z!r})))")
                self.emit(f"cs = {ax}.tricontourf(x, y, z, levels=10, cmap='jet')")
                self.emit(f"fig.colorbar(cs, ax={ax}, fraction=0.05, pad=0.02)")
                drawn += 1
                index += 1
                continue
            if c.type == "Histogram":
                y = self.data.column(c.data, c.y_column)
                if not y or not self.data.has_values(y):
                    self.skipped += 1
                    continue
                fill = c.fill_color.rgb(index) if c.fill_color.kind != "none" else None
                self.emit(
                    f"{ax}.hist(_ok(_num(col(*{y!r})))[0], bins='auto', color={_q(fill or color)}, "
                    f"edgecolor={_q(color)}, label={_q(label)})"
                )
                drawn += 1
                index += 1
                continue
            if c.type not in _LINES | {"Column", "ColumnStack", "ColumnFloat", "Bar", "BarStack", "Area", "AreaStack"}:
                self.skipped += 1
                continue
            x_name = c.x_column or self.data.x_of(c.x_data or c.data, c.y_column)
            x = self.data.column(c.x_data or c.data, x_name)
            y = self.data.column(c.data, c.y_column)
            if not (x and y and self.data.has_values(x) and self.data.has_values(y)):
                self.skipped += 1
                continue
            xv, yv = f"x{k}", f"y{k}"
            text_x = self.data.kind(x) == "text"
            if text_x:
                # text x (categories): Origin places them at 1, 2, 3, ...
                self.emit(f"labels{k} = _labels(col(*{x!r}))")
                self.emit(f"{xv}, {yv} = _xy(np.arange(1, len(labels{k}) + 1, dtype=float), col(*{y!r}))")
                categories = (f"labels{k}", xv)
            else:
                self.emit(f"{xv}, {yv} = _xy(col(*{x!r}), col(*{y!r}))")
            masters[(c.data, c.y_column)] = (x, y, text_x, color)
            if self.data.kind(x) in ("date", "time"):
                dates = True
            if c.type in ("Column", "ColumnStack", "ColumnFloat", "Bar", "BarStack"):
                self.bars(ax, c, xv, yv, color, index, label, stack, bars, bar_place)
                if c.type in ("Column", "Bar"):
                    bar_place += 1
            elif c.type in ("Area", "AreaStack"):
                self.area(ax, c, xv, yv, color, index, label, stack)
            else:
                self.line(ax, c, xv, yv, color, index, label)
            drawn += 1
            index += 1
        # error bars, with the curve they belong to (an error bar's "x" column is its curve's Y column)
        for c in layer.curves:
            if c.type not in _ERROR_BARS or c.hidden:
                continue
            err = self.data.column(c.data, c.y_column)
            master = masters.get((c.x_data or c.data, c.x_column))
            if not err or not master:
                self.skipped += 1
                continue
            x, y, text_x, mcolor = master
            ecolor = mcolor if c.line_color.kind == "automatic" else (c.line_color.rgb(0) or mcolor)
            xs = f"np.arange(1, len(col(*{y!r})) + 1, dtype=float)" if text_x else f"col(*{x!r})"
            self.emit(f"xe, ye, e = _ok({xs}, _num(col(*{y!r})), np.abs(_num(col(*{err!r}))))")
            self.emit(
                f"{ax}.errorbar(xe, ye, {_ERROR_BARS[c.type]}=e, fmt='none', "
                f"ecolor={_q(ecolor)}, elinewidth={_q(max(0.5, c.line_width))}, capsize=3)"
            )
            drawn += 1
        if not drawn:
            return False
        self.curves += drawn
        if any(c.type == "Pie" for c in layer.curves):
            self.emit(f"{ax}.set_aspect('equal')")
        else:
            self.axes2d(ax, layer, categories, dates)
        self.decorations(ax, layer, page, legend)
        return True

    def line(self, ax, c, xv, yv, color, index, label):
        no_line = c.type == "Scatter" or c.line_connect == "NoLine"
        symbols = c.type in ("Scatter", "LineSymbol") or (c.line_connect == "NoLine" and c.type != "Line")
        args = [f"{xv}", f"{yv}"]
        if no_line:
            args.append("linestyle='none'")
        else:
            args += [
                f"color={_q(color)}",
                f"linewidth={_q(max(0.5, c.line_width))}",
                f"linestyle={_q(_DASH.get(c.line_style, '-'))}",
            ]
            if c.line_connect in _STEPS:
                args.append(f"drawstyle={_q(_STEPS[c.line_connect])}")
        if symbols or no_line:
            marker = _MARKER.get(c.symbol_shape, "o")
            symbol = c.symbol_color.rgb(index) if c.symbol_color.kind != "none" else None
            symbol = symbol or color
            size = max(2.0, round((c.symbol_size or 9) * 0.65, 1))
            args += [
                f"marker={_q(marker)}",
                f"markersize={_q(size)}",
                f"markeredgecolor={_q(symbol)}",
                f"markerfacecolor={_q(symbol if c.symbol_interior == 0 else 'none')}",
            ]
        args.append(f"label={_q(label)}")
        self.emit(f"{ax}.plot({', '.join(args)})")

    def bars(self, ax, c, xv, yv, color, index, label, stack, bars, place):
        fill = c.fill_color.rgb(index) if c.fill_color.kind != "none" else None
        horizontal = c.type in ("Bar", "BarStack")
        alpha = f", alpha={_q(round(1 - c.fill_transparency / 100, 2))}" if c.fill_transparency else ""
        style = f"color={_q(fill or color)}, edgecolor={_q(color)}, linewidth={_q(max(0.5, c.line_width))}{alpha}"
        self.emit(f"step = _step({xv})")
        if c.type in ("ColumnStack", "BarStack"):
            key = "barh" if horizontal else "bar"
            bottom = stack.get(key)
            self.emit(f"bottom = {bottom if bottom else 'np.zeros(len(' + yv + '))'}")
            arg = "left" if horizontal else "bottom"
            self.emit(f"{ax}.{key}({xv}, {yv}, 0.8 * step, {arg}=bottom[:len({yv})], {style}, label={_q(label)})")
            self.emit(f"bottom_{key} = bottom[:len({yv})] + np.nan_to_num({yv})")
            stack[key] = f"bottom_{key}"
            return
        count = max(1, len([b for b in bars if b.type == c.type]))
        offset = (place - (count - 1) / 2) * 0.8 / count
        width = f"0.8 * step / {count}" if count > 1 else "0.8 * step"
        pos = f"{xv} + {_q(round(offset, 6))} * step" if count > 1 else xv
        self.emit(f"{ax}.{'barh' if horizontal else 'bar'}({pos}, {yv}, {width}, {style}, label={_q(label)})")

    def area(self, ax, c, xv, yv, color, index, label, stack):
        fill = c.fill_color.rgb(index) if c.fill_color.kind != "none" else None
        alpha = round(1 - c.fill_transparency / 100, 2) if c.fill_transparency else 1.0
        base = "0"
        if c.type == "AreaStack":
            if stack.get("area"):
                base = f"{stack['area']}[:len({yv})]"
                self.emit(f"{yv} = {yv} + {base}")
            stack["area"] = f"top{xv[1:]}"
            self.emit(f"{stack['area']} = {yv}")
        self.emit(
            f"{ax}.fill_between({xv}, {base}, {yv}, color={_q(fill or color)}, alpha={_q(alpha)}, "
            f"linewidth=0, label={_q(label)})"
        )
        self.emit(f"{ax}.plot({xv}, {yv}, color={_q(color)}, linewidth={_q(max(0.5, c.line_width))})")

    def pie(self, ax, c):
        y = self.data.column(c.data, c.y_column)
        if not y or not self.data.has_values(y):
            return False
        p = c.pie
        fill = c.fill_color
        start = fill.start if fill.kind == "increment" else fill.regular if fill.kind == "regular" else 0
        self.emit(f"values = np.nan_to_num(col(*{y!r}))")
        self.emit(f"colors = [{', '.join(_q(_palette(start + i)) for i in range(24))}]")
        args = [
            "values[values > 0]",
            "colors=(colors * (len(values) // 24 + 1))[:int((values > 0).sum())]",
            f"startangle={p.rotation if p else 0}",
            f"counterclock={not (p and p.clockwise)}",
            f"wedgeprops={{'edgecolor': {_q(c.line_color.rgb(0) or '#000000')}, 'linewidth': 0.5}}",
        ]
        if p and p.format_percentages:
            args.append("autopct='%1.0f%%'")
        x = self.data.column(c.x_data or c.data, c.x_column)
        if p and p.format_categories and x:
            args.append(f"labels=col(*{x!r})[values > 0]")
        self.emit(f"{ax}.pie({', '.join(args)})")
        return True

    def axes2d(self, ax, layer, categories, dates=False):
        horizontal = any(c.type in ("Bar", "BarStack") for c in layer.curves)
        pairs = (("y", layer.x_axis), ("x", layer.y_axis)) if horizontal else (("x", layer.x_axis), ("y", layer.y_axis))
        for name, axis in pairs:
            lo, hi = axis.min, axis.max
            if name == ("y" if horizontal else "x") and dates:
                lo = hi  # Origin's range of dates is in its day numbers: matplotlib's own range
            scale = axis.scale
            log = {"Log10": "10", "Ln": "np.e", "Log2": "2"}.get(scale)
            if log and lo > 0 and hi > 0:
                self.emit(f"{ax}.set_{name}scale('log', base={log})")
            elif scale in ("Reciprocal", "OffsetReciprocal") and lo * hi > 0:
                self.emit(f"{ax}.set_{name}scale('function', functions=(_reciprocal, _reciprocal))")
            elif scale == "Logit" and 0 < min(lo, hi) and max(lo, hi) < 1:
                self.emit(f"{ax}.set_{name}scale('logit')")
            if lo != hi:
                self.emit(f"{ax}.set_{name}lim({_q(lo)}, {_q(hi)})")
                if axis.step > 0 and scale == "Linear" and abs(hi - lo) / axis.step <= 50:
                    self.emit(f"{ax}.{name}axis.set_major_locator(MultipleLocator({_q(axis.step)}))")
                    if axis.minor_ticks > 0:
                        self.emit(f"{ax}.{name}axis.set_minor_locator(AutoMinorLocator({axis.minor_ticks + 1}))")
            for which, grid in (("major", axis.major_grid), ("minor", axis.minor_grid)):
                if not grid.hidden:
                    self.emit(
                        f"{ax}.grid(True, which={_q(which)}, axis={_q(name)}, "
                        f"color={_q(grid.color or '#c0c0c0')}, linestyle={_q(_DASH.get(grid.style, '-'))}, "
                        f"linewidth={_q(max(0.25, grid.width or 0.5))})"
                    )
            sides = axis.sides or []
            first = sides[0] if sides else None
            if first and first.label.shown and first.label.plain.strip():
                text = _mpl_text(first.label)
                self.emit(f"{ax}.set_{name}label({_q(text)}, fontsize={_points(first.label.font_size, 11)})")
            if len(sides) > 1 and sides[1].label.shown and sides[1].label.plain.strip() and not sides[1].hidden:
                text = _mpl_text(sides[1].label)
                twin = "secondary_xaxis('top')" if name == "x" else "secondary_yaxis('right')"
                self.emit(f"{ax}.{twin}.set_{name}label({_q(text)}, fontsize={_points(sides[1].label.font_size, 11)})")
        if categories:
            labels, xv = categories
            ticks = "set_yticks" if horizontal else "set_xticks"
            self.emit(f"{ax}.{ticks}({xv}, {labels}[({xv} - 1).astype(int)])")
        self.spines(ax, layer)

    def spines(self, ax, layer):
        x, y = layer.x_axis, layer.y_axis
        sides = {
            "bottom": x.sides[0] if x.sides else None,
            "top": x.sides[1] if len(x.sides) > 1 else None,
            "left": y.sides[0] if y.sides else None,
            "right": y.sides[1] if len(y.sides) > 1 else None,
        }
        opposite = {"top": x.opposite_line, "right": y.opposite_line}
        params = {}
        for where, side in sides.items():
            shown = side is not None and not side.hidden
            line = shown or opposite.get(where, False)
            if not line:
                self.emit(f"{ax}.spines[{_q(where)}].set_visible(False)")
            elif side is not None:
                width = max(0.5, side.thickness or 1.0)
                color = side.color or "#000000"
                if (width, color) != (0.8, "#000000"):
                    self.emit(f"{ax}.spines[{_q(where)}].set(linewidth={_q(width)}, color={_q(color)})")
            params[where] = shown
            params[f"label{where}"] = bool(shown and side.show_labels)
        directions = {}
        for where, side in sides.items():
            if side is not None and not side.hidden:
                directions.setdefault(_TICK.get(side.major_ticks_type, "out"), []).append(where)
        args = ", ".join(f"{k}={v}" for k, v in params.items())
        self.emit(f"{ax}.tick_params({args})")
        for direction, wheres in directions.items():
            if direction != "out":
                axes = {"x" if w in ("bottom", "top") else "y" for w in wheres}
                for a in sorted(axes):
                    self.emit(f"{ax}.tick_params(axis={_q(a)}, which='both', direction={_q(direction)})")
        for name, axis in (("x", x), ("y", y)):
            side = axis.sides[0] if axis.sides else None
            if side and side.labels_font_size:
                self.emit(f"{ax}.tick_params(axis={_q(name)}, labelsize={_points(side.labels_font_size)})")
            if side and side.labels_rotation:
                self.emit(f"{ax}.tick_params(axis={_q(name)}, labelrotation={side.labels_rotation})")

    def decorations(self, ax, layer, page, legend):
        page_w, page_h = page
        if legend:
            box = layer.legend
            options = [f"fontsize={_points(box.font_size)}", f"frameon={box.border not in ('None_', 'None')}"]
            r = box.rect
            if r and 0 <= r.left < page_w and 0 <= r.top < page_h:
                options += [
                    "loc='upper left'",
                    f"bbox_to_anchor=({round(r.left / page_w, 4)}, {round(1 - r.top / page_h, 4)})",
                    "bbox_transform=fig.transFigure",
                ]
            self.emit(f"{ax}.legend({', '.join(options)})")
            self.legends += 1
        for box in layer.texts:
            if not box.shown or not box.rect or not _mpl_text(box).strip():
                continue
            r = box.rect
            x, y = r.left / page_w, 1 - r.top / page_h
            if not (-0.1 <= x <= 1.1 and -0.1 <= y <= 1.1):
                continue
            options = [f"fontsize={_points(box.font_size)}", "va='top'", "ha='left'"]
            if box.color.hex and box.color.hex != "#000000":
                options.append(f"color={_q(box.color.hex)}")
            if box.rotation % 360:
                options.append(f"rotation={box.rotation % 360}")
            if box.border not in ("None_", "None"):
                options.append("bbox={'facecolor': 'white', 'edgecolor': 'black'}")
            self.emit(f"fig.text({_q(round(x, 4))}, {_q(round(y, 4))}, {_q(_mpl_text(box))}, {', '.join(options)})")
            self.texts += 1

    # 3-D ---------------------------------------------------------------------------------------------------

    def layer3d(self, layer, n, page):
        ax = f"ax{n}"
        rect = self._rect(layer, page, [0.05, 0.05, 0.9, 0.9])
        self.emit(f"\n# layer {n}")
        self.emit(f"{ax} = fig.add_axes({rect}, projection='3d')")
        waterfall = "WATER3D" in self.graph.template.upper()
        drawn, index, colorbar = 0, 0, False
        for k, c in enumerate(layer.curves, start=1):
            if c.hidden:
                self.skipped += 1
                continue
            color = c.line_color.rgb(index) or "#000000"
            if c.data.startswith("M_"):
                m = self.data.matrix_of(c.data)
                if not m or c.type not in _SURFACES:
                    self.skipped += 1
                    continue
                self.emit(f"z, x, y = matrix({_q(m)})")
                self.emit("X, Y = np.meshgrid(x, y)")
                kind = self._surface_kind(c)
                if kind == "bars":
                    self.emit(f"_bar3d({ax}, X.ravel(), Y.ravel(), z.ravel(), {_q(self._fill(c, index))})")
                elif kind == "wireframe":
                    self.emit(f"{ax}.plot_wireframe(X, Y, z, color={_q(color)}, linewidth=0.5)")
                elif kind == "fill":
                    self.emit(f"{ax}.plot_surface(X, Y, z, color={_q(self._fill(c, index))}, edgecolor='none')")
                else:
                    self.emit(f"cs = {ax}.plot_surface(X, Y, z, cmap='jet', edgecolor='none')")
                    if not colorbar:
                        self.emit(f"fig.colorbar(cs, ax={ax}, shrink=0.6, pad=0.1)")
                        colorbar = True
                drawn += 1
                index += 1
                continue
            x_name = c.x_column or self.data.x_of(c.x_data or c.data, c.y_column)
            x = self.data.column(c.x_data or c.data, x_name)
            y = self.data.column(c.data, c.y_column)
            z = self.data.column(c.data, c.z_column) if c.z_column else None
            if not (x and y) or self.data.kind(x) == "text" or self.data.kind(y) == "text":
                self.skipped += 1
                continue
            if waterfall:
                # Origin's 3-D waterfall: x across, y up, the curves one behind the other (z, or their place)
                depth = f"col(*{z!r})" if z else f"np.full(len(col(*{y!r})), {float(k)})"
                self.emit(f"x, y, z = _ok(_num(col(*{x!r})), _num(col(*{y!r})), {depth})")
                fill = self._fill(c, index) if c.fill_area or c.type == "Area" else None
                self.emit(f"{ax}.plot(x, z, y, color={_q(color)}, linewidth={_q(max(0.5, c.line_width))}, **CLIP)")
                if fill:
                    self.emit(
                        f"{ax}.add_collection3d({ax}.fill_between(x, z, y, x, z, np.zeros_like(y), "
                        f"color={_q(fill)}, alpha=0.5))"
                    )
                drawn += 1
                index += 1
                continue
            if not z or c.type not in _POINTS_3D | _SURFACES:
                self.skipped += 1
                continue
            self.emit(f"x, y, z = _ok(_num(col(*{x!r})), _num(col(*{y!r})), _num(col(*{z!r})))")
            if c.type in _POINTS_3D:
                symbol = c.symbol_color.rgb(index) if c.symbol_color.kind in ("regular", "custom") else None
                if c.type == "Line3D" and c.line_connect not in ("NoLine", "???"):
                    self.emit(f"{ax}.plot(x, y, z, color={_q(color)}, linewidth={_q(max(0.5, c.line_width))}, **CLIP)")
                elif symbol:
                    self.emit(f"{ax}.scatter(x, y, z, color={_q(symbol)}, s=12, depthshade=False, **CLIP)")
                else:
                    # Origin colors 3-D points by their z (the color map)
                    self.emit(f"cs = {ax}.scatter(x, y, z, c=z, cmap='jet', s=12, depthshade=False, **CLIP)")
                    if not colorbar:
                        self.emit(f"fig.colorbar(cs, ax={ax}, shrink=0.6, pad=0.1)")
                        colorbar = True
            else:
                kind = self._surface_kind(c)
                if kind == "bars":
                    self.emit(f"_bar3d({ax}, x, y, z, {_q(self._fill(c, index))})")
                elif kind == "wireframe":
                    self.emit(f"{ax}.plot_trisurf(x, y, z, color=(0, 0, 0, 0), edgecolor={_q(color)}, linewidth=0.5)")
                elif kind == "fill":
                    self.emit(f"{ax}.plot_trisurf(x, y, z, color={_q(self._fill(c, index))}, edgecolor='none')")
                else:
                    self.emit(f"cs = {ax}.plot_trisurf(x, y, z, cmap='jet', edgecolor='none')")
                    if not colorbar:
                        self.emit(f"fig.colorbar(cs, ax={ax}, shrink=0.6, pad=0.1)")
                        colorbar = True
            drawn += 1
            index += 1
        if not drawn:
            return False
        self.curves += drawn
        axes = (
            (("x", layer.x_axis), ("z", layer.y_axis), ("y", layer.z_axis))
            if waterfall
            else (("x", layer.x_axis), ("y", layer.y_axis), ("z", layer.z_axis))
        )
        for name, axis in axes:
            if axis.min != axis.max:
                self.emit(f"{ax}.set_{name}lim({_q(axis.min)}, {_q(axis.max)})")
            side = axis.sides[0] if axis.sides else None
            if side and side.label.shown and side.label.plain.strip():
                self.emit(f"{ax}.set_{name}label({_q(_mpl_text(side.label))})")
        self.decorations(ax, layer, page, {})
        return True

    @staticmethod
    def _surface_kind(c):
        if c.type in ("SurfaceBars", "Bar3D") or c.surface_type == "Bars":
            return "bars"
        if c.type in ("SurfaceWireframe",) or (c.type == "Mesh3D" and c.surface_type == "WireFrame"):
            return "wireframe"
        if c.type == "SurfaceColorFill" or c.surface_type == "ColorFill":
            return "fill"
        return "map"

    @staticmethod
    def _fill(c, index):
        for color in (c.surface_color, c.fill_color):
            if color.kind != "none":
                found = color.rgb(index)
                if found:
                    return found
        return "#4080c0"


def _ternary(graph):
    template = graph.template.upper()
    return "TERN" in template or template.startswith("GLCMAPTER")


def _drop_reason(graph):
    if _ternary(graph):
        return "ternary graph: not drawn"
    curves = [c for layer in graph.layers for c in layer.curves]
    if not curves:
        return "no curves"
    if all(not c.data for c in curves):
        return "plots a virtual matrix: the file does not say which worksheet data it uses"
    kinds = []
    for c in curves:
        if c.type not in kinds:
            kinds.append(c.type)
    return "no curve the notebook can draw (" + ", ".join(kinds) + ")"


# the notebook ------------------------------------------------------------------------------------------------------


def _source(text):
    lines = text.split("\n")
    return [s + "\n" for s in lines[:-1]] + [lines[-1]] if lines else []


class _Notebook:
    def __init__(self):
        self.cells = []

    def markdown(self, text):
        self.cells.append(
            {"cell_type": "markdown", "id": f"c{len(self.cells):04d}", "metadata": {}, "source": _source(text)}
        )

    def code(self, text, hidden=False):
        metadata = {"jupyter": {"source_hidden": True}} if hidden else {}
        self.cells.append(
            {
                "cell_type": "code",
                "id": f"c{len(self.cells):04d}",
                "metadata": metadata,
                "execution_count": None,
                "outputs": [],
                "source": _source(text),
            }
        )

    def document(self):
        return {
            "cells": self.cells,
            "metadata": {
                "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                "language_info": {"name": "python"},
            },
            "nbformat": 4,
            "nbformat_minor": 5,
        }


def _md(text):
    """Text for Markdown: its special characters escaped."""
    return _re.sub(r"([\\`*_{}\[\]<>#|])", r"\\\1", text or "")


def _note_block(text):
    body = (text or "").replace("\0", "").replace("\r\n", "\n").replace("\r", "\n").strip("\n")
    fence = "```"
    while fence in body:
        fence += "`"
    return f"{fence}text\n{body}\n{fence}"


class _Writer:
    def __init__(self, project):
        self.project = project
        self.data = _Data()
        self.summary = {
            "tables": 0,
            "matrices": 0,
            "notes": 0,
            "folders": 0,
            "graphs": 0,
            "graphs3d": 0,
            "curves": 0,
            "legends": 0,
            "texts": 0,
            "skipped": {
                "graphs": 0,
                "graphs3d": 0,
                "curves": 0,
                "functions": len(project.functions),
                "formulas": 0,
                "empty_sheets": 0,
            },
            "dropped": [],
        }


def write(source, target=None, results_log=True) -> dict:
    """Convert an Origin project into a Jupyter notebook (.ipynb)."""
    project = _read(source)
    if target is None:
        if not project.source:
            raise ValueError("jupyter: give the target path when the source is an OriginFile")
        target = str(_Path(project.source).with_suffix(".ipynb"))
    w = _Writer(project)
    summary, data = w.summary, w.data

    folders = {}

    def walk(folder, path):
        for item in folder.items:
            if isinstance(item, str):
                folders.setdefault(item, path)
            else:
                summary["folders"] += 1
                walk(item, f"{path}/{item.name}" if path else item.name)

    walk(project.folder, "")
    rank = {name: i for i, name in enumerate(folders)}

    # the data: every sheet with columns, every matrix sheet with values
    items = []  # (window name, kind, payload)
    for book in project.workbooks:
        sheets = [s for s in book.sheets if s.columns]
        summary["skipped"]["empty_sheets"] += len(book.sheets) - len(sheets)
        for s in sheets:
            name = book.window.name if len(sheets) == 1 or book.kind == "worksheet" else f"[{book.window.name}]{s.name}"
            key = ("T", book.window.name) if book.kind == "worksheet" else ("E", book.window.name, s.index)
            data.add_table(key, name, s)
            summary["skipped"]["formulas"] += sum(1 for c in s.columns if c.formula)
            items.append((book.window, "table", name))
            summary["tables"] += 1
    for matrix in project.matrices:
        sheets = [s for s in matrix.sheets if s.rows > 0 and s.columns > 0 and len(s.values) >= s.rows * s.columns]
        summary["skipped"]["empty_sheets"] += len(matrix.sheets) - len(sheets)
        for s in sheets:
            name = matrix.window.name if len(sheets) == 1 else f"[{matrix.window.name}]{s.name}"
            data.add_matrix(("M", matrix.window.name, s.index), name, s)
            summary["skipped"]["formulas"] += 1 if s.formula else 0
            items.append((matrix.window, "matrix", name))
            summary["matrices"] += 1
    for note in project.notes:
        items.append((note.window, "note", note))
        summary["notes"] += 1
    for graph in project.graphs:
        items.append((graph.window, "graph", graph))
    items.sort(key=lambda item: rank.get(item[0].name, len(rank)))

    nb = _Notebook()
    origin = f"Origin {project.origin_version:g}" if project.origin_version else "Origin"
    title = _Path(project.source).name if project.source else "Origin project"
    lines = [
        f"# {_md(title)}",
        "",
        f"Converted from an {origin} project by liborigin-mcp. Run the cells from the "
        "top: the second holds the data, the third the helpers (`table`, `show`, `col`, `matrix`); "
        "they need numpy, pandas and matplotlib.",
        "",
        "| folder | window | kind | label |",
        "|---|---|---|---|",
    ]
    for window, kind, _ in items:
        lines.append(f"| {_md(folders.get(window.name, ''))} | {_md(window.name)} | {kind} | {_md(window.label)} |")
    nb.markdown("\n".join(lines))
    blob = data.blob()
    chunks = [blob[i : i + 100] for i in range(0, len(blob), 100)]
    nb.code(
        "# the project's data: JSON, zlib, base64\n_DATA = [\n" + "".join(f'    "{c}",\n' for c in chunks) + "]",
        hidden=True,
    )
    nb.code(_HELPERS.rstrip())

    for window, kind, payload in items:
        where = folders.get(window.name, "")
        head = f"## {_md(window.name)}" + (f" — {_md(window.label)}" if window.label else "")
        sub = (
            f"*{kind}"
            + (f", folder {_md(where)}" if where else "")
            + ("; hidden in Origin" if window.hidden else "")
            + "*"
        )
        if kind == "table":
            if payload != window.name:
                head = f"## {_md(payload)}"
            nb.markdown(f"{head}\n\n{sub}")
            columns = data.tables[payload]["columns"]
            formulas = [f"- `{c['name']}`: `{c['formula']}`" for c in columns if c["formula"]]
            if formulas:
                nb.markdown("Origin's column formulas (not converted):\n\n" + "\n".join(formulas))
            nb.code(f"show({_q(payload)})")
        elif kind == "matrix":
            if payload != window.name:
                head = f"## {_md(payload)}"
            nb.markdown(f"{head}\n\n{sub}")
            nb.code(f"z, x, y = matrix({_q(payload)})\npd.DataFrame(z, index=y, columns=x)")
        elif kind == "note":
            nb.markdown(f"{head}\n\n{sub}\n\n{_note_block(payload.text)}")
        else:
            graph = payload
            three_d = graph.is_3d or any(layer.is_3d for layer in graph.layers)
            g = _Graph(w, graph)
            code = None if _ternary(graph) else g.code()
            counted = "graphs3d" if three_d else "graphs"
            if code:
                summary[counted] += 1
                summary["curves"] += g.curves
                summary["legends"] += g.legends
                summary["texts"] += g.texts
                summary["skipped"]["curves"] += g.skipped
                nb.markdown(
                    f"{head}\n\n*{'3-D graph' if three_d else 'graph'}"
                    + (f", folder {_md(where)}" if where else "")
                    + "*"
                )
                nb.code(code)
            else:
                summary["skipped"][counted] += 1
                summary["skipped"]["curves"] += sum(len(layer.curves) for layer in graph.layers)
                reason = _drop_reason(graph)
                summary["dropped"].append({"window": graph.window.name, "kind": counted, "reason": reason})
                nb.markdown(f"{head}\n\n*{'3-D graph' if three_d else 'graph'}: not converted — {_md(reason)}*")
    if results_log and project.results_log:
        nb.markdown(f"## Results Log\n\n{_note_block(project.results_log)}")
        summary["notes"] += 1

    with open(target, "w", encoding="utf-8", newline="\n") as handle:
        _json.dump(nb.document(), handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    return {"target": str(target), **summary}


register(
    Writer(
        name="jupyter",
        extensions=(".ipynb",),
        description="Jupyter notebook: the data (as pandas DataFrames and numpy arrays), notes, the Results Log and "
        "the folders; 2-D and 3-D graphs redrawn by matplotlib code",
        supports=("folders", "tables", "matrices", "notes", "results_log", "graphs", "graphs3d"),
        write=write,
        options={"results_log": "bool, default true: the Results Log as a Markdown cell"},
    )
)
