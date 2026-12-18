# **************************************************************************** #
# Project: liborigin-mcp
# License: GNU GPL Version 3 (see LICENSE)
# Copyright (C) by the authors:
#     2026 Vitaliy Pipich <v.pipich@fz-juelich.de>
# Description: Origin graphs as QtiSAS 2-D and 3-D graphs
# **************************************************************************** #
"""Origin graphs → QtiSAS graphs, for opj_to_qti (project.py): 2-D graphs as <multiLayer> blocks (layers, curves, error
bars, color maps of matrices, axes, grids, legends and text labels) and 3-D graphs as <SurfacePlot> blocks (a matrix
surface or an XYZ table), in the text format QtiSAS saves and opens.

QtiSAS reads a 2-D layer line by line (ApplicationWindow::openGraph) and a 3-D plot by line position
(Graph3D::restore): the 3-D block keeps every line in its place.
"""

import math as _math
import re as _re
from dataclasses import replace as _replace

from ... import text_to_html, text_to_plain

# QtiSAS Graph::CurveType
_LINE, _SCATTER, _LINE_SYMBOLS, _VBARS, _AREA, _SPLINE, _HSTEPS, _HBARS, _ERRORBARS, _VSTEPS, _BSPLINE, _BEZIER = (
    0,
    1,
    2,
    3,
    4,
    7,
    8,
    10,
    12,
    15,
    23,
    24,
)
_CURVE_TYPE = {
    "Line": _LINE,
    "LineSeries": _LINE,
    "Scatter": _SCATTER,
    "LineSymbol": _LINE_SYMBOLS,
    "Column": _VBARS,
    "ColumnStack": _VBARS,
    "ColumnFloat": _VBARS,
    "Bar": _HBARS,
    "BarStack": _HBARS,
    "Area": _AREA,
    "AreaStack": _AREA,
    "Line3D": _LINE,
}  # in a 2-D graph: a 3-D graph's line drawn in 2-D (a 3-D waterfall)
_ERROR_BARS = {"ErrorBar": 1, "YErrorBar": 1, "XErrorBar": 0}  # → ErrorBarsCurve orientation
_COLOR_MAPS = {"MatrixImage", "Contour", "SurfaceColorMap", "SurfaceColorFill", "XYZContour"}
# Origin's 3-D plot types → QtiSAS Graph3D style ("Style" line)
_STYLE_3D = {
    "Surface3D": "filledmesh",
    "SurfaceColorMap": "filledmesh",
    "SurfaceColorFill": "filled",
    "SurfaceWireframe": "wireframe",
    "Mesh3D": "wireframe",
    "SurfaceBars": "bars\t0.007\t1\t1",
    "Bar3D": "bars\t0.007\t1\t1",
    "Scatter3D": "points\t5\t1",
    "ScatterAndErrorBar3D": "points\t5\t1",
    "Line3D": "points\t3\t1",
}
_SURFACE_COLOR_MAP, _SURFACE_COLOR_FILL, _SURFACE_BARS = "ColorMap3D", "ColorFill", "Bars"  # Curve.surface_type
_SURFACE_TYPE = ["Surface3D", "SurfaceColorMap", "SurfaceColorFill", "SurfaceWireframe", "SurfaceBars"]

# a line's connection → a QtiSAS curve type of its own (splines, steps), or a scatter (no line)
_CONNECT_TYPE = {
    "Spline": _SPLINE,
    "BSpline": _BSPLINE,
    "Bezier": _BEZIER,
    "StepHorizontal": _HSTEPS,
    "StepHCenter": _HSTEPS,
    "StepVertical": _VSTEPS,
    "StepVCenter": _VSTEPS,
    "NoLine": _SCATTER,
}
# Origin line style → QtiSAS pen style index (Qt::PenStyle - 1)
_PEN = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 1, 6: 2, 7: 3}
# Origin symbol shape → QtiSAS SymbolBox index (0 none, 1 ellipse, 2 rect, 3 diamond, 4 triangle, 5 down triangle,
# 6 left, 7 right, 8 cross, 9 x, 10 -, 11 |, 12 star, 13 star 2, 14 hexagon)
_SYMBOL = {
    0: 0,
    1: 2,
    2: 1,
    3: 4,
    4: 5,
    5: 3,
    6: 8,
    7: 9,
    8: 12,
    9: 10,
    10: 11,
    13: 7,
    14: 6,
    15: 7,
    16: 14,
    17: 13,
    18: 3,
    19: 1,
}
# Origin axis scale → QtiSAS ScaleTransformation::Type
_SCALE = {
    "Linear": 0,
    "Log10": 1,
    "Ln": 2,
    "Log2": 3,
    "Reciprocal": 4,
    "OffsetReciprocal": 4,
    "Probability": 5,
    "Probit": 5,
    "Logit": 6,
}
# Origin tick direction → QtiSAS ScaleDraw::TicksStyle (None 0, Out 1, Both 2, In 3)
_TICKS = {0: 0, 1: 3, 2: 1, 3: 2}
_FONT = "Arial"
_LEFT, _RIGHT, _BOTTOM, _TOP = 0, 1, 2, 3  # QwtPlot axes


def _jet_stops():
    """QtiSAS's default color map (the one it writes for a new color map): 63 stops of 'jet'."""
    out = []
    for i in range(1, 64):
        p = i / 64
        r = min(1.0, max(0.0, 1.5 - abs(4 * p - 3)))
        g = min(1.0, max(0.0, 1.5 - abs(4 * p - 2)))
        b = min(1.0, max(0.0, 1.5 - abs(4 * p - 1)))
        out.append(f"\t<Stop>{p}\t#{round(r * 255):02x}{round(g * 255):02x}{round(b * 255):02x}</Stop>\n")
    return out


_COLOR_MAP = (
    [
        "<ColorMap>\n",
        "\t<Mode>1</Mode>\n",
        "\t<MinColor>#00007f</MinColor>\n",
        "\t<MaxColor>#7f0000</MaxColor>\n",
        "\t<ColorStops>63</ColorStops>\n",
    ]
    + _jet_stops()
    + ["</ColorMap>\n"]
)


def _one_color_map(color):
    """A color map of one color: a surface Origin fills with a color, not the map."""
    return [
        "<ColorMap>\n",
        "\t<Mode>1</Mode>\n",
        f"\t<MinColor>{color}</MinColor>\n",
        f"\t<MaxColor>{color}</MaxColor>\n",
        "\t<ColorStops>0</ColorStops>\n",
        "</ColorMap>\n",
    ]


def _line(text):
    return _re.sub(r"[\t\r\n\0]+", " ", text or "").strip()


def _hex(color, index=0, default="#000000"):
    """A curve's color (model.Color) as #rrggbb at the curve's place `index` in the layer; else `default`."""
    return color.rgb(index) or default


def _points(size):
    """Origin's text size (twice the points: its default 22) as points, QtiSAS's default being 11."""
    return max(6, min(48, round(size / 2))) if size else 11


def _rich(text):
    """A text label (model.Text: axis title, label) for QtiSAS: plain text, or Qt rich text when it has formatting
    (super- and subscripts, bold, Greek); Origin's %(...) references stay for QtiSAS to fill in where it can."""
    if _re.search(r"<(sup|sub|b|i|u|font)\b", text.html):
        return _qtisas_text(text.html)
    return text.plain


def _qtisas_text(html):
    """Qt rich text as QtiSAS's labels take it: its tags (<sup>, <b>, ...), but characters as they are (it shows
    '&amp;' as it is) and lines on lines of their own."""
    for entity, char in (("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'), ("&amp;", "&")):
        html = html.replace(entity, char)
    return html.replace("<br>", "\n")


def _scale_position(axis, page, lo, hi, end=0.8):
    """A page coordinate (between `lo` and `hi`, the layer's frame) as a value on `axis` (linear, logarithmic or
    reciprocal). Kept inside the frame (at most `end` of its length): Origin often puts the legend in the page's
    margin, where QtiSAS does not show it."""
    t = (page - lo) / (hi - lo) if hi != lo else 0.0
    t = min(end, max(0.02, t))
    a, b = axis.min, axis.max
    kind = _SCALE.get(axis.scale, 0)
    if kind in (1, 2, 3) and a > 0 and b > 0:
        return 10 ** (_math.log10(a) + t * (_math.log10(b) - _math.log10(a)))
    if kind == 4 and a != 0 and b != 0:
        return 1 / (1 / a + t * (1 / b - 1 / a))
    return a + t * (b - a)


_SHORT_NAME = 11  # the length a table keeps of a column name that a graph names in full


class Sources:
    """Where Origin's data went in the QtiSAS project: worksheets and workbook sheets (tables, with their column
    labels) and matrix sheets, filled by opj_to_qti while it writes them."""

    def __init__(self):
        self.tables = {}  # ("T", window) or ("E", book, sheet index) → (table name, {Origin column: label})
        self.matrices = {}  # (matrix, sheet index) → matrix name
        self.ranges = {}  # a column's QtiSAS name or a matrix name → (min, max) of its values; a matrix: x, y, z
        self.categories = set()  # (table key, Origin column) of the columns a 3-D graph plots as x or y
        self.positions = {}  # (table name, Origin column) → the label of the column of its categories' positions
        self.steps = {}  # a 3-D x / y column's QtiSAS name → its mean step; a matrix name → (x step, y step)
        self.masks = set()  # matrix names with at most two values (0 / 1: a map, as the base of a 3-D graph)
        self.order = {}  # table key → [(Origin column, is an X column)] in the table's order

    @staticmethod
    def _split(data_name):
        kind, rest = data_name[:2], data_name[2:]
        name, _, sheet = rest.partition("@")
        try:
            index = int(sheet) - 1 if sheet else 0
        except ValueError:
            index = 0
        return kind, name, index

    def table(self, data_name):
        """(table name, column labels) of a curve's data ('T_Data1', 'E_Book1@2'); None when it is not a table."""
        kind, name, index = self._split(data_name)
        if kind == "T_":
            return self.tables.get(("T", name)) or self.tables.get(("E", name, index))
        if kind == "E_":
            return self.tables.get(("E", name, index)) or self.tables.get(("T", name))
        return None

    def column(self, data_name, column):
        """A curve's column as QtiSAS names it ('<table>_<label>'); None when it was not converted."""
        found = self.table(data_name)
        if not found or not column:
            return None
        table, labels = found
        label = labels.get(column)
        if label is None and len(column) > _SHORT_NAME:
            # a graph can name a column longer than its table stores it: the table keeps the first 11 characters
            # (Origin 7.0 and 8.5: 'intVert486to4' for the column 'intVert486t')
            label = labels.get(column[:_SHORT_NAME])
        return f"{table}_{label}" if label else None

    def x_of(self, data_name, column):
        """The Origin X column of a Y column, for a curve that names none (Origin's 3-D lines of a waterfall): the
        nearest X column to its left, else the table's first; None without one."""
        kind, name, index = self._split(data_name)
        order = self.order.get(("T", name)) or self.order.get(("E", name, index)) or []
        names = [n for n, _ in order]
        left = names.index(column) if column in names else len(names)
        to_the_left = [n for n, is_x in order[:left] if is_x]
        if to_the_left:
            return to_the_left[-1]
        return next((n for n, is_x in order if is_x), None)

    def has_data(self, column):
        """False for a numeric column without a value (liborigin gives some formula columns empty): QtiSAS leaves
        out a curve of it."""
        return self.ranges.get(column) != ()

    def add_categories(self, layer):
        """The columns a 3-D layer plots as x and y (text columns among them get a column of positions)."""
        for curve in layer.curves:
            kind, name, index = self._split(curve.data)
            if kind not in ("T_", "E_"):
                continue
            for column in (curve.x_column, curve.y_column):
                if column:
                    self.categories |= {(("T", name), column), (("E", name, index), column)}

    def position(self, data_name, column):
        """The column of a text column's category positions ('<table>_<label>'), if _table wrote one."""
        found = self.table(data_name)
        label = found and self.positions.get((found[0], column))
        return f"{found[0]}_{label}" if label else None

    def matrix(self, data_name):
        kind, name, index = self._split(data_name)
        return self.matrices.get((name, index)) if kind == "M_" else None


def _axis_range(axis):
    lo, hi = axis.min, axis.max
    inverted = lo > hi
    if inverted:
        lo, hi = hi, lo
    if hi == lo:
        hi = lo + 1
    return lo, hi, inverted


def _scale_lines(layer, color_range=None):
    """The four "scale" lines: Origin's x axis on bottom and top, y on left and right; with a color map, the right
    axis is its color bar and gets the matrix's value range (`color_range`)."""
    out = []
    for qaxis, axis in ((_LEFT, layer.y_axis), (_RIGHT, layer.y_axis), (_BOTTOM, layer.x_axis), (_TOP, layer.x_axis)):
        if qaxis == _RIGHT and color_range:
            lo, hi = color_range
            out.append(f"scale\t{qaxis}\t{lo!r}\t{hi!r}\t0\t5\t4\t0\t0\n")
            continue
        lo, hi, inverted = _axis_range(axis)
        kind = _SCALE.get(axis.scale, 0)
        if kind == 0 and axis.step > 0 and (hi - lo) / axis.step <= 40:
            step, major = axis.step, int(round((hi - lo) / axis.step)) + 1
        else:
            step, major = 0, max(2, min(20, axis.major_ticks or 5))
        minor = max(0, min(20, axis.minor_ticks))
        out.append(f"scale\t{qaxis}\t{lo!r}\t{hi!r}\t{step!r}\t{major}\t{minor}\t{kind}\t{int(inverted)}\n")
    return out


def _grid_line(layer):
    x, y = layer.x_axis, layer.y_axis

    def pen(grid, default):
        return f"{grid.color or default}\t{_PEN.get(grid.style, 0)}\t{max(0.1, grid.width or 0.5)}"

    return (
        "grid\t"
        + "\t".join(str(int(not g.hidden)) for g in (x.major_grid, x.minor_grid, y.major_grid, y.minor_grid))
        + f"\t{pen(x.major_grid, '#a0a0a4')}\t{pen(x.minor_grid, '#d0d0d0')}"
        + f"\t{pen(y.major_grid, '#a0a0a4')}\t{pen(y.minor_grid, '#d0d0d0')}\t0\t0\t{_BOTTOM}\t{_LEFT}\t0\n"
    )


def _text_widget(text, box, layer, frame, auto_update=False):
    """A <Legend> block (QtiSAS's text label; the legend when `auto_update`) at the Origin box's place."""
    r = frame
    x = _scale_position(layer.x_axis, box.rect.left, r.left, r.right) if r else layer.x_axis.min
    y = _scale_position(layer.y_axis, box.rect.top, r.bottom, r.top) if r else layer.y_axis.max
    border = {"None_": 0, "Shadow": 2}.get(box.border, 1)
    color = box.color.hex
    return [
        "<Legend>\n",
        f"<Frame>{border}</Frame>\n",
        "<Color>#000000</Color>\n",
        "<FrameWidth>1</FrameWidth>\n",
        "<LineStyle>0</LineStyle>\n",
        f"<x>{x!r}</x>\n",
        f"<y>{y!r}</y>\n",
        "<attachTo>1</attachTo>\n",
        "<onTop>1</onTop>\n",
        "<visible>1</visible>\n",
        "<Text>\n",
        text,
        "\n</Text>\n",
        f"<Font>{_FONT}\t{_points(box.font_size)}\t400\t0\t0\t0</Font>\n",
        f"<TextColor>{color or '#000000'}</TextColor>\n",
        "<Background>#ffffff</Background>\n",
        f"<Alpha>{0 if border == 0 else 255}</Alpha>\n",
        f"<Angle>{box.rotation % 360}</Angle>\n",
        f"<AutoUpdate>{int(auto_update)}</AutoUpdate>\n",
        "<TeXOutput>0</TeXOutput>\n",
        "</Legend>\n",
    ]


def _legend_text(text, numbers, error_bars=()):
    """Origin's legend text with its curve numbers (\\l(n), %(n)) changed to the QtiSAS curves' numbers; a line of a
    curve that was not converted is left out, and so is a bare symbol of error bars (`error_bars`: their Origin
    numbers), which QtiSAS would draw as a line with no name."""
    out = []
    for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        refs = [int(a or b) for a, b in _re.findall(r"\\l\((\d+)\)|%\((\d+)\)", line)]
        if refs and any(n not in numbers for n in refs):
            continue
        if refs and set(refs) <= set(error_bars) and not _re.sub(r"\\l\(\d+\)", "", line).strip():
            continue
        line = _re.sub(r"\\l\((\d+)\)", lambda m: f"\\l({numbers[int(m.group(1))]})", line)
        line = _re.sub(r"%\((\d+)\)", lambda m: f"%({numbers[int(m.group(1))]})", line)
        line = _re.sub(r"\\l\((\d+)\)\s+", r"\\l(\1)", line)  # QtiSAS puts its own space after the symbol
        out.append(line)
    return _qtisas_text(text_to_html("\n".join(out)))


def _curve_line(x_name, y_name, kind, curve, color, index, bar=(0, 1)):
    """A "curve" line: columns, type and layout (Graph::saveCurveLayout's order), axes, rows, visibility. `bar`: the
    curve's place among the layer's side-by-side columns (or bars) and their number."""
    symbol = _SYMBOL.get(curve.symbol_shape, 1) if kind in (_SCATTER, _LINE_SYMBOLS) else 0
    if kind == _SCATTER and symbol == 0:
        symbol = 1
    connect = {_SCATTER: 0, _HSTEPS: 3, _VSTEPS: 5, _SPLINE: 4}.get(kind, 1)
    width = max(1.0, curve.line_width)
    symbol_color = _hex(curve.symbol_color, index, color) if curve.symbol_color.kind != "none" else color
    fill = symbol_color if curve.symbol_interior == 0 else "-1"
    size = max(3, round(curve.symbol_size * 0.75)) if curve.symbol_size else 7
    area, area_color, pattern = 0, "#000000", 0
    if kind in (_VBARS, _HBARS, _AREA) or curve.fill_area:
        area = round(1 - curve.fill_transparency / 100, 3) if curve.fill_transparency else 1
        area_color = _hex(curve.fill_color, index, color)
    line_color = color if kind != _SCATTER else symbol_color
    fields = [
        x_name,
        y_name,
        kind,
        connect,
        line_color,
        _PEN.get(curve.line_style, 0),
        width,
        size,
        symbol,
        symbol_color,
        fill,
        area,
        area_color,
        pattern,
    ]
    if kind <= _LINE_SYMBOLS:
        fields.append(max(1.0, min(width, 3.0)))
    if kind in (_VBARS, _HBARS):
        # Origin sets a layer's columns side by side, the group 80 % of the step (a gap of 20 %); QtiSAS's gap is per
        # bar, its offset in bar widths (Graph::updateCurveLayout's arrangement): one bar on the other hid the first
        place, count = bar
        fields += [round(100 - 80 / count), round(-50 * (count - 1) + place * 100)]
    fields += [_BOTTOM, _LEFT, 0, -1, int(not curve.hidden)]
    return "curve\t" + "\t".join(str(f) for f in fields) + "\n"


def _axis_type(side, sources):
    """QtiSAS's AxisType of an axis: numbers (0), or the texts of a column (1;<table>_<column>) for Origin's tick
    labels from a text column."""
    if side.labels_type == "Text" and side.labels_column:
        column = sources.column(side.labels_data, side.labels_column)
        if column:
            return f"1;{column}"
    return "0"


def _spectrogram(matrix, contour, z_range=None):
    """A matrix's color map or contour lines. Contour levels are written out, 10 from the matrix's z range, as QtiSAS
    saves them: QtiPlot reads <Levels> lines of <z> after <Levels> whether they are there or not."""
    out = [
        "<spectrogram>\n",
        f"\t<matrix>{matrix}</matrix>\n",
        "\t<useMatrixFormula>0</useMatrixFormula>\n",
        f"\t<xAxis>{_BOTTOM}</xAxis>\n",
        f"\t<yAxis>{_LEFT}</yAxis>\n",
    ] + _COLOR_MAP
    out += [f"\t<Image>{int(not contour)}</Image>\n", f"\t<ContourLines>{int(contour)}</ContourLines>\n"]
    if contour:
        levels = []
        if z_range:
            low, high = z_range
            levels = [low + i * (high - low) / 9 for i in range(10)] if high > low else [low]
        out += [f"\t<Levels>{len(levels)}</Levels>\n"] + [f"\t<z>{z:.6g}</z>\n" for z in levels]
        out += ["\t<DefaultPen>0</DefaultPen>\n"]
    out += [
        "\t<ColorBar>\n",
        f"\t\t<axis>{_RIGHT}</axis>\n",
        "\t\t<width>12</width>\n",
        "\t</ColorBar>\n",
        "\t<Visible>1</Visible>\n",
        "</spectrogram>\n",
    ]
    return out


def _layer(
    layer, page, window_size, sources, stats, offset=(0, 0), need=None, bounds=None, depth=None, waterfall=False
):
    """One <graph> block, or None when the layer has nothing QtiSAS can draw. The canvas is Origin's layer frame
    moved by `offset`; `need` (a list) gets the pixels its axes lack at the window's left, top, right and bottom;
    `bounds`: the window's size when it is larger than `window_size` (the size Origin's page is scaled to).
    `depth` (d, n): the layer is depth d of a waterfall of n (_waterfall_depths): a canvas without background,
    shifted up and right by its depth; the layers behind the front one (d > 0) without axes, grid and labels.
    `waterfall`: the layer is QtiSAS's own waterfall of its curves (one curve at each depth)."""
    page_w, page_h = page
    win_w, win_h = window_size
    sx, sy = win_w / page_w, win_h / page_h
    r = layer.rect
    if r and r.width > 0 and r.height > 0:
        cx, cy, cw, ch = round(r.left * sx), round(r.top * sy), round(r.width * sx), round(r.height * sy)
    else:
        cx, cy, cw, ch = 70, 30, win_w - 100, win_h - 90
    if depth:
        d, n = depth
        shift_x, shift_y = round(cw * _WATERFALL[0]), round(ch * _WATERFALL[1])
        cw, ch = cw - shift_x, ch - shift_y
        cx, cy = cx + round(shift_x * d / (n - 1)), cy + shift_y - round(shift_y * d / (n - 1))
    back = bool(depth and depth[0] > 0)
    cx, cy = cx + offset[0], cy + offset[1]
    x, y = layer.x_axis, layer.y_axis
    shown = {
        _BOTTOM: not x.sides[0].hidden,
        _TOP: not x.sides[1].hidden,
        _LEFT: not y.sides[0].hidden,
        _RIGHT: not y.sides[1].hidden,
    }
    labels = {
        _BOTTOM: shown[_BOTTOM] and x.sides[0].show_labels,
        _TOP: shown[_TOP] and x.sides[1].show_labels,
        _LEFT: shown[_LEFT] and y.sides[0].show_labels,
        _RIGHT: shown[_RIGHT] and y.sides[1].show_labels,
    }
    # Origin has no frame around the plot area of its own (the layer border is a box drawn as such, None in every
    # file seen): what looks like a frame are the axes on all four sides. An axis's "opposite line" is a bare line on
    # the other side. So: axis lines for the axes Origin shows (and opposite lines), a canvas frame only for a border.
    bare = {
        _TOP: x.opposite_line and not shown[_TOP],
        _RIGHT: y.opposite_line and not shown[_RIGHT],
        _BOTTOM: False,
        _LEFT: False,
    }
    lined = {a: shown[a] or bare[a] for a in shown}
    thickness = {
        _BOTTOM: x.sides[0].thickness,
        _TOP: x.sides[1].thickness,
        _LEFT: y.sides[0].thickness,
        _RIGHT: y.sides[1].thickness,
    }
    shown_widths = [thickness[a] for a in lined if lined[a] and thickness[a] > 0]
    axis_width = round(max(0.5, min(5.0, max(shown_widths))) if shown_widths else 1.0, 2)
    border = layer.border not in ("None_", "None")

    curves, numbers, masters, spectrogram, right_bar, color_range, pie = [], {}, [], [], False, None, False
    # columns and bars Origin sets side by side (not stacked or floating): each kind its own group
    side_by_side = {"Column": _VBARS, "Bar": _HBARS}
    groups = {
        kind: [k for k, c in enumerate(layer.curves) if side_by_side.get(c.type) == kind] for kind in (_VBARS, _HBARS)
    }
    for k, c in enumerate(layer.curves, start=1):
        kind = _CURVE_TYPE.get(c.type)
        color = _hex(c.line_color, len(numbers))
        if c.type == "Pie":
            # a pie is a layer of its own in QtiSAS: one pie, no other curves, no axes
            column = sources.column(c.data, c.y_column)
            if column and sources.has_data(column) and not numbers:
                curves.append(_pie_line(column, c))
                numbers[k], pie = 1, True
                break
        elif c.type in _COLOR_MAPS and c.data.startswith("M_"):
            matrix = sources.matrix(c.data)
            if matrix and not spectrogram:
                color_range = (sources.ranges.get(matrix) or ((), (), ()))[2] or None
                spectrogram = _spectrogram(matrix, c.type in ("Contour", "XYZContour"), color_range)
                right_bar = True
                numbers[k] = len(numbers) + 1
                continue
        elif c.type in _ERROR_BARS:
            # an error bar's "x" column is its curve's Y column (liborigin: ErrorBar 'B' 'C' for the curve A, B)
            err = sources.column(c.data, c.y_column)
            of = sources.column(c.x_data or c.data, c.x_column)
            master = next((m for m in reversed(masters) if m[2] == of), None) or next(
                (m for m in reversed(masters) if m[1] == of), masters[-1] if masters else None
            )
            if err and master and sources.has_data(err):
                # an automatic color: its curve's (Origin draws the bars as their curve)
                if c.line_color.kind == "automatic":
                    color = master[3]
                curves.append(
                    f"ErrorBars\t{_ERROR_BARS[c.type]}\t{master[1]}\t{master[2]}\t{err}\t"
                    f"{max(1.0, c.line_width)}\t8\t{color}\t1\t1\t1\t{master[0]}\n"
                )
                numbers[k] = len(numbers) + 1
                continue
        elif kind is not None:
            if kind in (_LINE, _LINE_SYMBOLS) and c.line_connect in _CONNECT_TYPE:
                kind = _CONNECT_TYPE[c.line_connect] if kind == _LINE or c.line_connect != "NoLine" else _SCATTER
            # no X column named: the Y column's X (Origin's 3-D waterfall lines name their Y and Z only)
            xcol = sources.column(c.x_data or c.data, c.x_column or sources.x_of(c.x_data or c.data, c.y_column))
            ycol = sources.column(c.data, c.y_column)
            if xcol and ycol and sources.has_data(xcol) and sources.has_data(ycol):
                masters.append((len(numbers), xcol, ycol, color))
                group = groups.get(side_by_side.get(c.type), [])
                bar = (group.index(k - 1), len(group)) if k - 1 in group else (0, 1)
                curves.append(_curve_line(xcol, ycol, kind, c, color, len(numbers), bar))
                numbers[k] = len(numbers) + 1
                continue
        stats["curves_skipped"] += 1
    if not numbers:
        return None
    stats["curves"] += len(numbers)
    if pie:
        stats["curves_skipped"] += len(layer.curves) - 1
    if pie or back:
        border = False
        shown = dict.fromkeys(shown, False)
        bare, lined, labels = dict(shown), dict(shown), dict(shown)

    # the layer's widget: the canvas (Origin's layer frame) with room for the axes' numbers and titles
    titles = {}
    for qaxis, axis, side in ((_BOTTOM, x, 0), (_LEFT, y, 0), (_TOP, x, 1), (_RIGHT, y, 1)):
        label = axis.sides[side].label
        titles[qaxis] = _line(_rich(label)) if label.shown and label.markup.strip() and not (pie or back) else ""
    axis_colors = [a.sides[s].color or "#000000" for a, s in ((y, 0), (y, 1), (x, 0), (x, 1))]
    title_size = _points(x.sides[0].label.font_size)
    tick_size = {
        _BOTTOM: _points(x.sides[0].labels_font_size),
        _TOP: _points(x.sides[1].labels_font_size),
        _LEFT: _points(y.sides[0].labels_font_size),
        _RIGHT: _points(y.sides[1].labels_font_size),
    }

    # room for an axis: its numbers (about 4 characters wide, one high) and its title, in pixels from points
    def room(axis, across):
        numbers = (tick_size[axis] * (4.5 if across else 1.8)) if labels[axis] else 0
        return round(16 + numbers + (title_size * 2.2 if titles[axis].strip() else 0))

    left, top = room(_LEFT, True), max(15, room(_TOP, False))
    right, bottom = max(20, room(_RIGHT, True), 70 if right_bar else 0), room(_BOTTOM, False)
    if need is not None:
        lack = (left - cx, top - cy, cx + cw + right - win_w, cy + ch + bottom - win_h)
        need[:] = [max(a, b) for a, b in zip(need, lack)]
    gx, gy = max(0, cx - left), max(0, cy - top)
    bound_w, bound_h = bounds or (win_w, win_h)
    gr, gb = min(bound_w, cx + cw + right), min(bound_h, cy + ch + bottom)
    sides = ((_LEFT, y, 0), (_RIGHT, y, 1), (_BOTTOM, x, 0), (_TOP, x, 1))
    major = [0 if bare[q] else _TICKS.get(a.sides[s].major_ticks_type, 3) for q, a, s in sides]
    minor = [0 if bare[q] else _TICKS.get(a.sides[s].minor_ticks_type, 3) for q, a, s in sides]
    bg = layer.background.hex or "#ffffff"

    out = [
        "<graph>\n",
        f"ggeometry\t{gx}\t{gy}\t{gr - gx}\t{gb - gy}\n",
        "PlotTitle\t\t#000000\t4228\n",
        "<Antialiasing>1</Antialiasing>\n",
        "<Autoscaling>0</Autoscaling>\n",
        "<ScaleFonts>0</ScaleFonts>\n",
        f"<GridOnTop>{int(layer.grid_on_top)}</GridOnTop>\n",
        "<MissingDataGap>1</MissingDataGap>\n",
        "Background\t#ffffff\t0\n",
        "Margin\t0\n",
        "Border\t0\t#000000\n",
        _re.sub(r"^grid(\t\d){4}", "grid\t0\t0\t0\t0", _grid_line(layer)) if back else _grid_line(layer),
        "EnabledAxes\t"
        + "".join(f"{int(lined[a] or (a == _RIGHT and right_bar))}\t" for a in (_LEFT, _RIGHT, _BOTTOM, _TOP))
        + "\n",
        "AxesTitles\t"
        + "\t".join(titles[a] or ("" if a in (_BOTTOM, _LEFT) else " ") for a in (_BOTTOM, _LEFT, _TOP, _RIGHT))
        + "\n",
        "AxesTitleColors\t" + "".join(f"{c}\t" for c in axis_colors) + "\n",
        "AxesTitleAlignment\t5124\t5124\t5124\t5124\n",
        "AxesTitleDistance\t2\t2\t2\t2\n",
        "InvertedTitle\t0\t0\t0\t0\n",
        f"TitleFont\t{_FONT}\t{title_size + 2}\t700\t0\t0\t0\n",
    ]
    out += [f"ScaleFont{a}\t{_FONT}\t{title_size}\t400\t0\t0\t0\n" for a in range(4)]
    out += [f"AxisFont{a}\t{_FONT}\t{tick_size[a]}\t400\t0\t0\t0\n" for a in range(4)]
    out += [
        "AxesColors\t" + "\t".join(axis_colors) + "\n",
        "AxesNumberColors\t" + "\t".join(axis_colors) + "\n",
        "AxesBaseline\t0\t0\t0\t0\t\n",
        f"CanvasFrame\t{int(border)}\t#000000\n",
        f"CanvasBackground\t{bg}\t{0 if depth else 255}\n",
    ]
    out += spectrogram + curves + _scale_lines(layer, color_range)
    sides = {_LEFT: y.sides[0], _RIGHT: y.sides[1], _BOTTOM: x.sides[0], _TOP: x.sides[1]}
    axis_types = [_axis_type(sides[a], sources) for a in (_LEFT, _RIGHT, _BOTTOM, _TOP)]
    # QtiSAS turns labels clockwise, from -180 to 180 degrees; Origin counterclockwise
    rotation = "\t".join(str(-((sides[a].labels_rotation + 180) % 360 - 180)) for a in (_BOTTOM, _TOP, _LEFT, _RIGHT))
    out += [
        "LabelsFormat\t0\t6\t0\t6\t0\t6\t0\t6\n",
        "AxisType\t" + "\t".join(axis_types) + "\t\n",
        "MajorTicks\t" + "\t".join(map(str, major)) + "\n",
        "MinorTicks\t" + "\t".join(map(str, minor)) + "\n",
        "TicksLength\t5\t9\n",
        "DrawAxesBackbone\t1\t" + "\t".join(str(int(lined[a])) for a in (_LEFT, _RIGHT, _BOTTOM, _TOP)) + "\n",
        f"AxesLineWidth\t{axis_width}\n",
        f"LabelsRotation\t{rotation}\n",
        "LabelsPrefix\t\t\t\t\n",
        "LabelsSuffix\t\t\t\t\n",
        "TickLabelsSpace\t4\t4\t4\t4\n",
        "ShowTicksPolicy\t0\t0\t0\t0\n",
        "EnabledTickLabels\t"
        + "\t".join(str(int(labels[a] or (a == _RIGHT and right_bar))) for a in (_LEFT, _RIGHT, _BOTTOM, _TOP))
        + "\n",
    ]

    legend = layer.legend
    if legend.markup.strip() and legend.shown and not back:
        error_bars = {k for k, c in enumerate(layer.curves, 1) if c.type in _ERROR_BARS}
        out += _text_widget(_legend_text(legend.markup, numbers, error_bars), legend, layer, r, auto_update=False)
        stats["legends"] += 1
    for box in layer.texts:
        text = _rich(box)
        if text.strip() and box.shown and not back:
            out += _text_widget(text, box, layer, r)
            stats["texts"] += 1
    if waterfall:
        # Graph::saveToString: the offsets of the back curve, % of the canvas; no side lines
        out.append(f"<waterfall>{round(_WATERFALL[0] * 100)},{round(_WATERFALL[1] * 100)},0</waterfall>\n")
    out += [f"<CanvasGeometry>{cx}\t{cy}\t{cw}\t{ch}</CanvasGeometry>\n", "</graph>\n"]
    return out


def _pie_line(column, curve):
    """QtiSAS's PieCurve line (Graph::savePieCurveLayout) of an Origin pie: its rotation (degrees from 3 o'clock) and
    direction, radius (% of the canvas), the 3-D look (view angle, thickness), the slices' first color and the
    labels' format; all the rows (end row -1)."""
    p = curve.pie
    fill = curve.fill_color
    first = fill.start if fill.kind == "increment" else fill.regular if fill.kind == "regular" else 0
    width = round(max(0.5, curve.line_width), 2)
    fields = [
        "PieCurve",
        column,
        width,
        _hex(curve.line_color),
        "SolidLine",
        0,
        max(10, min(100, p.radius)),
        first,
        0,
        -1,
        1,
        p.rotation % 360,
        p.view_angle,
        p.thickness,
        p.horizontal_offset,
        p.distance,
        int(not p.clockwise),
        int(p.format_automatic),
        int(p.format_values),
        int(p.format_percentages),
        int(p.format_categories),
        1,
    ]
    return "\t".join(map(str, fields)) + "\n"


def drop_reason(graph):
    """Why a graph was not converted: a ternary graph, a virtual matrix's plot or curves QtiSAS cannot draw."""
    if is_ternary(graph):
        return "ternary graph: QtiSAS has no ternary axes"
    curves = [c for layer in graph.layers for c in layer.curves]
    if not curves:
        return "no curves"
    if all(not c.data for c in curves):
        return "plots a virtual matrix: the file does not say which worksheet data it uses"
    kinds = []
    for c in curves:
        if c.type not in kinds:
            kinds.append(c.type)
    return "no curve QtiSAS can draw (" + ", ".join(kinds) + ")"


def is_ternary(graph):
    """A ternary graph (2-D, contour or 3-D color map surface), by its template: QtiSAS has no ternary axes and drew
    two of its three components as x and y. 'TERNARY', 'TernaryCo', 'GLCMAPTER' (not every '...TER': 'SCATTER')."""
    template = graph.template.upper()
    return "TERN" in template or template.startswith("GLCMAPTER")


_WATERFALL = (0.1, 0.2)  # a waterfall's shift from the front to the back, of the canvas (QtiSAS's default)


def _waterfall_depths(graph):
    """The curves at each depth of Origin's 3-D waterfall ('WATER3D', 'glWater3D'), front first: [[curve index]]; None
    for other graphs. A waterfall's curves with a Z column (3-D lines, at Z 1, 2, ...) and those without (areas) are
    each in depth order, so the k-th of each is at depth k: a simulation's area and the data's line together."""
    if len(graph.layers) != 1 or "WATER3D" not in graph.template.upper():
        return None
    groups = {}
    for k, c in enumerate(graph.layers[0].curves):
        groups.setdefault(bool(c.z_column), []).append(k)
    n = max((len(g) for g in groups.values()), default=0)
    if n < 2:
        return None
    return [[g[d] for g in groups.values() if d < len(g)] for d in range(n)]


def graph_block(project, graph, name, date, geometry, caption, sources, stats):
    """A 2-D Origin graph (model.Graph) as a <multiLayer> block, or None when none of its layers has a curve QtiSAS
    can draw."""
    page_w, page_h = max(1, graph.width), max(1, graph.height)
    frame = graph.window.frame
    win_w = max(500, frame[2]) if frame else 600
    win_h = round(win_w * page_h / page_w)
    # a first pass for the room the axes need: when Origin's layer frame leaves too little for their numbers and
    # titles (QtiSAS would cut them), the window grows by it and the layers move with it
    need = [0, 0, 0, 0]
    # a waterfall of one curve at each depth: QtiSAS's own (its curves in order, the first in front); of more (a
    # simulation's area and the data's line): a layer for each depth, the back first (QtiSAS draws later layers over
    # earlier ones), since QtiSAS's waterfall shifts each curve by its own place
    depths = _waterfall_depths(graph)
    native = bool(depths) and all(len(curves) == 1 for curves in depths)
    if native:
        depths = None
    views = (
        [
            (_replace(graph.layers[0], curves=[graph.layers[0].curves[k] for k in depths[d]]), (d, len(depths)))
            for d in reversed(range(len(depths)))
        ]
        if depths
        else [(layer, None) for layer in graph.layers]
    )
    for layer, depth in views:
        _layer(
            layer,
            (page_w, page_h),
            (win_w, win_h),
            sources,
            dict.fromkeys(stats, 0),
            need=need,
            depth=depth,
            waterfall=native,
        )
    dx, dy = max(0, need[0]), max(0, need[1])
    win_w, win_h = win_w + dx + max(0, need[2]), win_h + dy + max(0, need[3])
    layers = []
    for layer, depth in views:
        block = _layer(
            layer,
            (page_w, page_h),
            (win_w - dx - max(0, need[2]), win_h - dy - max(0, need[3])),
            sources,
            stats,
            offset=(dx, dy),
            bounds=(win_w, win_h),
            depth=depth,
            waterfall=native,
        )
        if block:
            layers.append(block)
    if not layers:
        return None
    geometry = _re.sub(r"^(geometry\t\d+\t\d+\t)\d+\t\d+", rf"\g<1>{win_w}\t{win_h + 30}", geometry)
    out = [
        "<multiLayer>\n",
        f"{name}\t1\t{len(layers)}\t{date}\n",
        geometry,
        caption,
        "Margins\t5\t5\t5\t5\n",
        "Spacing\t5\t5\n",
        f"LayerCanvasSize\t{win_w}\t{win_h}\n",
        "Alignement\t0\t0\n",
        "<AlignPolicy>0</AlignPolicy>\n",
        "<CommonAxes>0</CommonAxes>\n",
    ]
    for block in layers:
        out += block
    if native:
        out.append("<waterfall>1</waterfall>\n")  # MultiLayer::saveToString: the window's waterfall buttons
    out += [
        "<LinkXAxes>0</LinkXAxes>\n",
        "<ScaleLayers>1</ScaleLayers>\n",
        "<KeepAligned>0</KeepAligned>\n",
        "</multiLayer>\n",
    ]
    return "".join(out)


_GRID_MAX_POINTS = 2000  # a triangulation in Python: O(n^2); more points stay points


def _delaunay(points):
    """Delaunay triangles (index triples) of distinct 2-D points (Bowyer-Watson)."""
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    size = max(max(xs) - min(xs), max(ys) - min(ys)) or 1.0
    # a super triangle far outside: a near one cut off triangles at the hull (grid nodes on its edge stayed empty)
    big = 1e5 * size
    pts = list(points) + [(cx - big, cy - big), (cx + big, cy - big), (cx, cy + big)]
    n = len(points)

    def circle(t):
        (ax, ay), (bx, by), (qx, qy) = pts[t[0]], pts[t[1]], pts[t[2]]
        d = 2 * (ax * (by - qy) + bx * (qy - ay) + qx * (ay - by))
        if d == 0:
            return ax, ay, float("inf")
        ux = ((ax * ax + ay * ay) * (by - qy) + (bx * bx + by * by) * (qy - ay) + (qx * qx + qy * qy) * (ay - by)) / d
        uy = ((ax * ax + ay * ay) * (qx - bx) + (bx * bx + by * by) * (ax - qx) + (qx * qx + qy * qy) * (bx - ax)) / d
        return ux, uy, (ax - ux) ** 2 + (ay - uy) ** 2

    triangles = {(n, n + 1, n + 2): circle((n, n + 1, n + 2))}
    for i in range(n):
        px, py = pts[i]
        bad = [t for t, (ux, uy, r2) in triangles.items() if (px - ux) ** 2 + (py - uy) ** 2 < r2]
        edges = {}
        for t in bad:
            for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                key = tuple(sorted(e))
                edges[key] = None if key in edges else e
            del triangles[t]
        for e in edges.values():
            if e is not None:
                t = (e[0], e[1], i)
                triangles[t] = circle(t)
    return [t for t in triangles if max(t) < n]


def _grid_xyz(xs, ys, zs):
    """Scattered x, y, z → (rows, cols, data row by row, (x1, x2, y1, y2)) on a regular grid: Origin draws a surface
    of XYZ columns over their triangulation, QtiSAS only of a matrix; linear on each triangle, empty outside the
    points' hull. None for too few or too many points."""
    seen, points, values = set(), [], []
    for x, y, z in zip(xs, ys, zs):
        if all(isinstance(v, float) and _math.isfinite(v) for v in (x, y, z)) and (x, y) not in seen:
            seen.add((x, y))
            points.append((x, y))
            values.append(z)
    if not 3 <= len(points) <= _GRID_MAX_POINTS:
        return None
    x1, x2 = min(p[0] for p in points), max(p[0] for p in points)
    y1, y2 = min(p[1] for p in points), max(p[1] for p in points)
    if x2 == x1 or y2 == y1:
        return None
    # unit square: the triangulation does not depend on the units of x and y
    unit = [((x - x1) / (x2 - x1), (y - y1) / (y2 - y1)) for x, y in points]
    side = max(30, min(100, round(3 * _math.sqrt(len(points)))))
    data = [float("nan")] * (side * side)
    step = 1.0 / (side - 1)
    for a, b, c in _delaunay(unit):
        (ax, ay), (bx, by), (cx, cy) = unit[a], unit[b], unit[c]
        det = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if det == 0:
            continue
        i0, i1 = _math.ceil(min(ay, by, cy) / step - 1e-9), _math.floor(max(ay, by, cy) / step + 1e-9)
        j0, j1 = _math.ceil(min(ax, bx, cx) / step - 1e-9), _math.floor(max(ax, bx, cx) / step + 1e-9)
        for i in range(max(i0, 0), min(i1, side - 1) + 1):
            for j in range(max(j0, 0), min(j1, side - 1) + 1):
                px, py = j * step, i * step
                wa = ((by - cy) * (px - cx) + (cx - bx) * (py - cy)) / det
                wb = ((cy - ay) * (px - cx) + (ax - cx) * (py - cy)) / det
                wc = 1 - wa - wb
                if min(wa, wb, wc) >= -1e-9:
                    data[i * side + j] = wa * values[a] + wb * values[b] + wc * values[c]
    return side, side, data, (x1, x2, y1, y2)


def _sheet_values(project, data_name, column):
    """The values of a worksheet column a curve names ('T_Data1', 'E_Book1@2'), or None."""
    kind, name, index = Sources._split(data_name)
    sheets = []
    if kind in ("T_", "E_"):
        books = [b for b in project.workbooks if b.window.name == name]
        sheets += [b.sheets[0] for b in books if b.kind == "worksheet"]
        sheets += [b.sheets[index] for b in books if b.kind == "workbook" and 0 <= index < len(b.sheets)]
    for sheet in sheets:
        for c in sheet.columns:
            if c.name == column:
                return c.values
    return None


def _limits(axis, values):
    lo, hi, _ = _axis_range(axis)
    if axis.min == axis.max and values:
        lo, hi = min(values), max(values)
        if hi == lo:
            hi = lo + 1
    return lo, hi


def _gridded_matrix(project, curve, graph_name, date, sources):
    """(a hidden .qti <matrix> block, its name) of a surface of XYZ worksheet columns, gridded (_grid_xyz); None when
    they cannot be."""
    from ...interpret import one_line
    from ...model import MatrixSheet, Window
    from .project import _matrix  # project imports this module

    columns = [
        _sheet_values(project, curve.x_data or curve.data, curve.x_column),
        _sheet_values(project, curve.data, curve.y_column),
        _sheet_values(project, curve.data, curve.z_column),
    ]
    gridded = _grid_xyz(*columns) if all(columns) else None
    if not gridded:
        return None
    rows, cols, data, (x1, x2, y1, y2) = gridded
    taken = {n.lower() for n in sources.matrices.values()} | {t[0].lower() for t in sources.tables.values()}
    name, n = f"{graph_name}-grid", 1
    while name.lower() in taken:
        n += 1
        name = f"{graph_name}-grid{n}"
    sheet = MatrixSheet(
        name=name,
        index=0,
        rows=rows,
        columns=cols,
        x=(x1, x2),
        y=(y1, y2),
        values=[v if _math.isfinite(v) else None for v in data],
    )
    label = f"{curve.z_column} of {curve.data[2:]}, gridded for {graph_name}"
    window = Window(name=name, label=one_line(text_to_plain(label)), title="Both", hidden=True)
    block = _matrix(name, window, sheet, False, date, sources, ("grid", name))
    return (block, name) if block else None


def graph3d_block(project, graph, name, date, geometry, caption, sources, stats):
    """A 3-D Origin graph as a <SurfacePlot> block: its first curve QtiSAS can draw — a matrix as a surface, or a
    table's X, Y and Z columns as points; None when it has none."""
    for layer in graph.layers:
        for k, c in enumerate(layer.curves):
            matrix_block = ""
            matrix = sources.matrix(c.data)
            if matrix in sources.masks and any(d.data[:2] in ("T_", "E_") for d in layer.curves[k + 1 :]):
                # a 0 / 1 matrix under worksheet data: Origin's map drawn flat as the base of the data (3-D bars or
                # a scatter over a map); QtiSAS draws one dataset and cannot lay a surface flat: the data
                continue
            if matrix:
                association = f"matrix<{matrix}>"
                values = sources.ranges.get(matrix, ((), (), ()))
                steps = sources.steps.get(matrix, ())
            else:
                # text x / y (categories): the positions _table wrote for them, as Origin places them
                xdata = c.x_data or c.data
                cols = [
                    sources.position(xdata, c.x_column) or sources.column(xdata, c.x_column),
                    sources.position(c.data, c.y_column) or sources.column(c.data, c.y_column),
                    sources.column(c.data, c.z_column),
                ]
                if not all(cols):
                    continue
                association = f"{cols[0]}(X),{cols[1]}(Y),{cols[2]}(Z)"
                values = tuple(sources.ranges.get(col, ()) for col in cols)
                steps = tuple(sources.steps[col] for col in cols[:2] if col in sources.steps)
                if (c.type in _SURFACE_TYPE or c.type == "Mesh3D") and c.surface_type != _SURFACE_BARS:
                    gridded = _gridded_matrix(project, c, name, date, sources)
                    if gridded:
                        matrix_block, matrix = gridded
                        association = f"matrix<{matrix}>"
                        values = sources.ranges[matrix]
            style = _STYLE_3D.get(c.type, "filledmesh" if matrix else "points\t5\t1")
            if c.surface_type == _SURFACE_BARS or "3DBARS" in graph.template.upper():
                # 3-D bars (the curve's surface type, or the template '3DBARS', 'gl3DBars'): the curve is a Mesh3D,
                # which would be a wireframe; from worksheet columns QtiSAS draws a wireframe as a few loose lines
                style = _STYLE_3D["Bar3D"]
            elif c.type == "Mesh3D" and c.surface_type in (_SURFACE_COLOR_MAP, _SURFACE_COLOR_FILL):
                # Origin draws one plot type, the mesh, as a wireframe or as a surface filled with the color map or
                # one color, by its surface type: all mesh plots were grey wireframes
                style = "filledmesh"
            fill = None
            if style.startswith("filled") and c.surface_type == _SURFACE_COLOR_FILL:
                fill = _hex(c.surface_color, default="#808080")
            if style.startswith("points"):
                # Origin's symbol size (points), as for 2-D curves; a fixed 3 pixels hid 3-D scatters
                size = max(3, round(c.symbol_size * 0.75)) if c.symbol_size >= 1 else 5
                style = f"points\t{size}\t1"
            stats["curves"] += 1
            stats["curves_skipped"] += len(layer.curves) - 1
            return matrix_block + _surface(
                name,
                date,
                geometry,
                caption,
                association,
                layer,
                values,
                style,
                min((x for x in steps if x > 0), default=None),
                fill,
            )
        stats["curves_skipped"] += len(layer.curves)
    return None


def _surface(name, date, geometry, caption, association, layer, values, style, step=None, fill=None):
    """A <SurfacePlot> block; `fill`: the one color of a surface Origin fills with a color, else the color map."""
    axes = (layer.x_axis, layer.y_axis, layer.z_axis)
    limits = [_limits(a, v) for a, v in zip(axes, values)]
    log = [int(_SCALE.get(a.scale, 0) == 1 and lo > 0) for a, (lo, hi) in zip(axes, limits)]
    span = [((_math.log10(hi) - _math.log10(lo)) if lg else (hi - lo)) or 1 for (lo, hi), lg in zip(limits, log)]
    titles = [_line(a.sides[0].label.plain) or t for a, t in zip(axes, ("X axis", "Y axis", "Z axis"))]
    font = f"{_FONT}\t9\t400\t0"
    if style.startswith("bars") and step:
        # qwtplot3d draws a bar radius x the diagonal of the data's box wide (Bar::configure): a fixed radius was a
        # thin line or covered the plot, depending on the z range; bars 80 % of the grid step wide, as Origin's
        box = [v if len(v) == 2 else lim for v, lim in zip(values, limits)]
        diagonal = _math.sqrt(sum((hi - lo) ** 2 for lo, hi in box))
        if diagonal > 0:
            style = f"bars\t{min(0.5, 0.4 * step / diagonal)!r}\t1\t1"
    out = [
        "<SurfacePlot>\n",
        f"{name}\t{date}\n",
        geometry,
        f"SurfaceFunction\t{association}\t" + "\t".join(f"{v!r}" for lim in limits for v in lim) + "\n",
        f"Style\tbox\tnofloor\t{style}\n",
        "grids\t0\n",
        f"title\t\t#000000\t{_FONT}\t11\t400\t0\n",
        "colors\t#000000\t#000000\t#000000\t#000000\t#ffffff\t#000000\t#00007f\t#7f0000\t1\t\n",
        "axesLabels\t" + "\t".join(titles) + "\n",
        "tics\t5\t5\t5\t5\t5\t5\n",
        "tickLengths\t0.05\t0.025\t0.05\t0.025\t0.05\t0.025\n",
        # the color legend (first option): none for a surface of one color
        f"options\t{int(not fill)}\t1\t0\n",
        f"numbersFont\t{font}\n",
        f"xAxisLabelFont\t{font}\n",
        f"yAxisLabelFont\t{font}\n",
        f"zAxisLabelFont\t{font}\n",
        "rotation\t30\t0\t15\n",
        # QtiSAS's best layout (Graph3D::findBestLayout): each axis scaled to length 1, zoom = the unscaled box
        # diagonal / sqrt(3); a fixed zoom drew real data (ranges of hundreds) as a dot
        f"zoom\t{_math.sqrt(sum(s * s for s in span) / 3)!r}\n",
        "scaling\t" + "\t".join(f"{1 / s!r}" for s in span) + "\n",
        "shift\t0\t0\t0\n",
        "LineWidth\t1\n",
        caption,
        "Orthogonal\t0\n",
    ] + (_one_color_map(fill) if fill else _COLOR_MAP)
    out += ["axisType\t" + "\t".join(map(str, log)) + "\n", "</SurfacePlot>\n"]
    return "".join(out)
