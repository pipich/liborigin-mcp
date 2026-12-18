# **************************************************************************** #
# Project: liborigin-mcp
# License: GNU GPL Version 3 (see LICENSE)
# Copyright (C) by the authors:
#     2026 Vitaliy Pipich <v.pipich@fz-juelich.de>
# Description: the writer xlsx: an Excel workbook with the data, notes and charts
# **************************************************************************** #
"""The writer "xlsx": an Excel workbook (needs the package XlsxWriter: pip install 'liborigin-mcp[xlsx]').

Sheets, in the order of Origin's project explorer:
- "Contents": every window with its folder, kind, label and sheet (a link), and why a window was left out;
- a worksheet or workbook sheet: header rows (column name with its designation, long name, units, comments), then
  the values: numbers, text, dates and times (Excel dates in the column's format); Origin's formulas as a cell note;
- a matrix sheet: the values, the x of each column above them and the y of each row to their left;
- a note (and the Results Log): one line of text per row;
- a 2-D graph: a chart for each layer, at the layer's place on the page (the plot area at Origin's layer frame), and
  its text labels as text boxes. Lines, scatters, line + symbols, splines (smoothed lines), columns, bars, areas
  (also stacked), pies; error bars; axis ranges, log scales, tick steps, ticks, grids and titles; the legend.

Not converted, as Excel cannot draw them: 3-D graphs of XYZ data and surfaces, ternary graphs, contours and color
maps, vectors, boxes, functions and other curve types. Steps are drawn as straight lines, a 3-D waterfall as its lines
overlaid. Hidden Origin windows are hidden sheets.
"""

import datetime as _datetime
import math as _math
import re as _re
from pathlib import Path as _Path

from ..interpret import read as _read
from .base import Writer, register

# Excel's limits
_ROWS, _COLUMNS, _TEXT, _SHEET_NAME = 1_048_576, 16_384, 32_767, 31
_FONT = "Arial"

# Origin plot type → (chart kind, subtype); the chart kinds of a layer: "xy" (scatter chart: numeric x), "column",
# "bar", "area" (categories: the x column's values), "pie"
_KIND = {
    "Line": "xy",
    "LineSeries": "xy",
    "Scatter": "xy",
    "LineSymbol": "xy",
    "Line3D": "xy",
    "Column": "column",
    "ColumnStack": "column",
    "ColumnFloat": "column",
    "Bar": "bar",
    "BarStack": "bar",
    "Area": "area",
    "AreaStack": "area",
    "Pie": "pie",
}
_STACKED = {"ColumnStack", "BarStack", "AreaStack"}
_ERROR_BARS = {"ErrorBar": "y", "YErrorBar": "y", "XErrorBar": "x"}
# Origin line style → Excel dash type
_DASH = {
    0: "solid",
    1: "dash",
    2: "round_dot",
    3: "dash_dot",
    4: "long_dash_dot_dot",
    5: "dash",
    6: "square_dot",
    7: "dash_dot",
}
# Origin symbol shape → Excel marker
_MARKER = {
    1: "square",
    2: "circle",
    3: "triangle",
    4: "triangle",
    5: "diamond",
    6: "plus",
    7: "x",
    8: "star",
    9: "short_dash",
    10: "long_dash",
    13: "triangle",
    14: "triangle",
    15: "triangle",
    16: "circle",
    17: "star",
    18: "diamond",
    19: "circle",
}
# Origin tick direction (0 none, 1 in, 2 out, 3 both) → Excel tick mark
_TICK = {0: "none", 1: "inside", 2: "outside", 3: "cross"}
# Origin axis scale → Excel log base (others: linear)
_LOG = {"Log10": 10, "Ln": 10, "Log2": 2}

_QT_TOKEN = _re.compile(r"'[^']*'|yyyy|yy|MMMM|MMM|MM|M|dddd|ddd|dd|d|HH|H|hh|h|mm|m|ss|s|zzz|z|AP|ap|A|a")
_EXCEL_TOKEN = {
    "yyyy": "yyyy",
    "yy": "yy",
    "MMMM": "mmmm",
    "MMM": "mmm",
    "MM": "mm",
    "M": "m",
    "dddd": "dddd",
    "ddd": "ddd",
    "dd": "dd",
    "d": "d",
    "HH": "hh",
    "H": "h",
    "hh": "hh",
    "h": "h",
    "mm": "mm",
    "m": "m",
    "ss": "ss",
    "s": "s",
    "zzz": "000",
    "z": "0",
    "AP": "AM/PM",
    "ap": "am/pm",
    "A": "AM/PM",
    "a": "am/pm",
}


def _excel_format(qt, kind):
    """A column's Qt date / time pattern (yyyy-MM-dd, HH:mm, ...) as an Excel number format."""
    if not qt:
        return "yyyy-mm-dd hh:mm:ss" if kind == "date" else "hh:mm:ss"

    def token(match):
        t = match.group(0)
        if t.startswith("'"):
            return '"' + t[1:-1].replace('"', "") + '"' if len(t) > 2 else "'"
        return _EXCEL_TOKEN[t]

    out, last = [], 0
    for match in _QT_TOKEN.finditer(qt):
        literal = qt[last : match.start()]
        out.append("".join(c if c.isspace() or c in "-/:.,()" else "\\" + c for c in literal))
        out.append(token(match))
        last = match.end()
    out.append("".join(c if c.isspace() or c in "-/:.,()" else "\\" + c for c in qt[last:]))
    return "".join(out)


def _finite(v):
    return isinstance(v, float) and _math.isfinite(v)


def _points(size, default=10):
    """Origin's text size (twice the points) as points."""
    return max(6, min(48, round(size / 2))) if size else default


def _line(text):
    return _re.sub(r"[\t\r\n\0]+", " ", text or "").strip()


class _SheetNames:
    """Excel sheet names: at most 31 characters, none of []:*?/\\, unique (case does not count)."""

    def __init__(self):
        self.used = {"history"}  # Excel's own
        self.renamed = {}

    def __call__(self, wanted, fallback="Sheet"):
        base = _re.sub(r"[\[\]:*?/\\\0]+", "-", wanted).strip().strip("'") or fallback
        base = base[:_SHEET_NAME]
        name, n = base, 1
        while name.lower() in self.used:
            n += 1
            suffix = f"-{n}"
            name = base[: _SHEET_NAME - len(suffix)] + suffix
        self.used.add(name.lower())
        if name != wanted:
            self.renamed[wanted] = name
        return name


class _Data:
    """Where Origin's columns went: (sheet key, Origin column) → (sheet, column index, first row, last row)."""

    _SHORT_NAME = 11  # a graph can name a column longer than its table stores it (the first 11 characters)

    def __init__(self):
        self.columns = {}
        self.order = {}

    @staticmethod
    def split(data_name):
        kind, rest = data_name[:2], data_name[2:]
        name, _, sheet = rest.partition("@")
        try:
            index = int(sheet) - 1 if sheet else 0
        except ValueError:
            index = 0
        return kind, name, index

    def _keys(self, data_name):
        kind, name, index = self.split(data_name)
        if kind == "T_":
            return [("T", name), ("E", name, index)]
        if kind == "E_":
            return [("E", name, index), ("T", name)]
        return []

    def find(self, data_name, column):
        """(sheet, column index, first row, last row, kind) of a curve's column; None when it is not there."""
        if not column:
            return None
        for key in self._keys(data_name):
            found = self.columns.get((key, column))
            if found is None and len(column) > self._SHORT_NAME:
                found = self.columns.get((key, column[: self._SHORT_NAME]))
            if found:
                return found
        return None

    def x_of(self, data_name, column):
        """The X column of a Y column for a curve that names none: the nearest X column to its left, else the
        first."""
        for key in self._keys(data_name):
            order = self.order.get(key)
            if order:
                names = [n for n, _ in order]
                left = names.index(column) if column in names else len(names)
                before = [n for n, is_x in order[:left] if is_x]
                return before[-1] if before else next((n for n, is_x in order if is_x), None)
        return None


def _range(sheet, col, first, last):
    from xlsxwriter.utility import quote_sheetname, xl_range_abs

    return f"={quote_sheetname(sheet)}!{xl_range_abs(first, col, last, col)}"


class _Writer:
    def __init__(self, project, book, results_log):
        self.project, self.book, self.results_log = project, book, results_log
        self.names = _SheetNames()
        self.data = _Data()
        self.formats = {}
        self.sheets = {}  # Origin window name → [(sheet name, worksheet)]
        self.contents = []  # (window, kind, label, sheet names, remark)
        self.summary = {
            "tables": 0,
            "matrices": 0,
            "notes": 0,
            "folders": 0,
            "graphs": 0,
            "graphs3d": 0,
            "charts": 0,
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
            "truncated": [],
            "renamed": self.names.renamed,
        }

    def format(self, **props):
        key = tuple(sorted(props.items()))
        if key not in self.formats:
            self.formats[key] = self.book.add_format({"font_name": _FONT, "font_size": 10, **props})
        return self.formats[key]

    # data ------------------------------------------------------------------------------------------------------

    def plan(self, sheet, name, key):
        """Where a sheet's columns will be (the charts refer to them before the sheet is written)."""
        columns = sheet.columns[:_COLUMNS]
        top = len(_header(columns))
        for j, c in enumerate(columns):
            filled = [i for i, v in enumerate(c.values[: _ROWS - top]) if v is not None]
            self.data.columns[(key, c.name)] = (name, j, top, top + filled[-1] if filled else top - 1)
        self.data.order[key] = [(c.name, c.role == "X") for c in columns]

    def table(self, window, sheet, wanted, name):
        columns = sheet.columns[:_COLUMNS]
        if len(sheet.columns) > _COLUMNS:
            self.summary["truncated"].append(
                {"window": wanted, "reason": f"{len(sheet.columns)} columns: Excel keeps {_COLUMNS}"}
            )
        ws = self.book.add_worksheet(name)
        head = self.format(bold=True, bottom=1, bg_color="#f0f0f0")
        sub = self.format(italic=True, bg_color="#f0f0f0")
        rows = _header(columns)
        top = len(rows)
        # the header: the names row in bold, the others in italics (the last of them with the line under it)
        for r, values in enumerate(rows):
            style = head if r == top - 1 else sub if r else self.format(bold=True, bg_color="#f0f0f0")
            for j, text in enumerate(values):
                ws.write_string(r, j, _line(text)[:_TEXT], style)
        ws.freeze_panes(top, 0)
        dates = {}
        numbers = self.format()
        for j, c in enumerate(columns):
            values = c.values[: _ROWS - top]
            if len(c.values) > len(values):
                self.summary["truncated"].append(
                    {"window": wanted, "reason": f"column {c.name}: {len(c.values)} rows; Excel keeps {_ROWS - top}"}
                )
            if c.formula:
                self.summary["skipped"]["formulas"] += 1
                ws.write_comment(0, j, f"Origin's formula (not converted):\n{c.formula}"[:_TEXT])
            if c.kind in ("date", "time"):
                dates[j] = self.format(num_format=_excel_format(c.datetime_format, c.kind))
            for i, v in enumerate(values):
                row = top + i
                if v is None:
                    continue
                if isinstance(v, float) and c.kind in ("month", "day"):
                    ws.write_string(row, j, _month_day(c.kind, v))
                elif isinstance(v, float):
                    if _math.isfinite(v):
                        ws.write_number(row, j, v, numbers)
                elif isinstance(v, (_datetime.datetime, _datetime.time)):
                    if isinstance(v, _datetime.datetime) and not 1900 <= v.year <= 9999:
                        ws.write_string(row, j, v.isoformat(sep=" "))
                    else:
                        ws.write_datetime(row, j, v, dates.get(j, numbers))
                elif isinstance(v, str):
                    text = v.replace("\0", "")
                    if text:
                        ws.write_string(row, j, text[:_TEXT])
            width = max(len(rows[0][j]) + 2, min(c.width, 40), 12 if j in dates else 6)
            ws.set_column(j, j, min(width, 60))
        if window.hidden:
            ws.hide()
        return name, ws

    def matrix(self, window, sheet, wanted):
        rows, cols = sheet.rows, sheet.columns
        values = sheet.values[: rows * cols]
        (x1, x2), (y1, y2) = sheet.x, sheet.y
        keep_rows, keep_cols = min(rows, _ROWS - 1), min(cols, _COLUMNS - 1)
        if (keep_rows, keep_cols) != (rows, cols):
            self.summary["truncated"].append(
                {"window": wanted, "reason": f"{rows} x {cols} values; Excel keeps {keep_rows} x {keep_cols}"}
            )
        name = self.names(wanted, "Matrix")
        ws = self.book.add_worksheet(name)
        head = self.format(bold=True, bg_color="#f0f0f0")
        places = sheet.decimal_places
        cell = (
            self.format(num_format="0" + ("." + "0" * min(places, 15) if places else ""))
            if places is not None
            else self.format()
        )
        ws.write_string(0, 0, "y \\ x", head)
        for j in range(keep_cols):
            ws.write_number(0, j + 1, x1 + j * (x2 - x1) / (cols - 1) if cols > 1 else x1, head)
        for i in range(keep_rows):
            ws.write_number(i + 1, 0, y1 + i * (y2 - y1) / (rows - 1) if rows > 1 else y1, head)
            for j in range(keep_cols):
                v = values[i * cols + j]
                if v is not None and _math.isfinite(v):
                    ws.write_number(i + 1, j + 1, v, cell)
        ws.freeze_panes(1, 1)
        if sheet.formula:
            self.summary["skipped"]["formulas"] += 1
            ws.write_comment(0, 0, f"Origin's formula (not converted):\n{sheet.formula}"[:_TEXT])
        if window.hidden:
            ws.hide()
        return name, ws

    def note(self, wanted, text, hidden=False):
        name = self.names(wanted, "Note")
        ws = self.book.add_worksheet(name)
        body = (text or "").replace("\0", "").replace("\r\n", "\n").replace("\r", "\n").strip("\n")
        lines = body.split("\n")[:_ROWS]
        style = self.format(font_name="Courier New")
        for i, s in enumerate(lines):
            if s:
                ws.write_string(i, 0, s.replace("\t", "    ")[:_TEXT], style)
        ws.set_column(0, 0, 120)
        if hidden:
            ws.hide()
        return name, ws

    # graphs ----------------------------------------------------------------------------------------------------

    def graph(self, graph, wanted):
        """A worksheet with a chart for each layer of the graph, at the layer's place; None when no layer has a
        curve Excel can draw."""
        if _ternary(graph) or (_three_d(graph) and not _flat(graph)):
            self.summary["skipped"]["curves"] += sum(len(layer.curves) for layer in graph.layers)
            return None
        page_w, page_h = max(1, graph.width), max(1, graph.height)
        frame = graph.window.frame
        width = max(480, min(1200, frame[2])) if frame else 640
        height = round(width * page_h / page_w)
        if not 200 <= height <= 1600:
            height = max(200, min(1600, height))
        charts = []
        for layer in graph.layers:
            chart = self.layer(layer, (page_w, page_h), first=not charts)
            if chart:
                charts.append((chart, layer))
        if not charts:
            return None
        name = self.names(wanted, "Graph")
        ws = self.book.add_worksheet(name)
        ws.hide_gridlines(2)
        for chart, _ in charts:
            chart.set_size({"width": width, "height": height})
            ws.insert_chart(1, 1, chart, {"x_offset": 0, "y_offset": 0, "object_position": 3})
        self.summary["charts"] += len(charts)
        sx, sy = width / page_w, height / page_h
        for _, layer in charts:
            for box in layer.texts:
                text = box.plain.strip()
                if not text or not box.shown or not box.rect:
                    continue
                r = box.rect
                rotation = {90: 270, 270: 90}.get(box.rotation % 360, 0)
                options = {
                    "x_offset": max(0, round(r.left * sx)),
                    "y_offset": max(0, round(r.top * sy)),
                    "width": max(30, round(r.width * sx) + 12),
                    "height": max(18, round(r.height * sy) + 8),
                    "font": {"name": _FONT, "size": _points(box.font_size), "color": box.color.hex or "#000000"},
                    "border": {"none": True} if box.border in ("None_", "None") else {"color": "#000000"},
                    "fill": {"none": True},
                    "object_position": 3,
                }
                if rotation:
                    options["text_rotation"] = rotation
                ws.insert_textbox(1, 1, text[:_TEXT], options)
                self.summary["texts"] += 1
        if graph.window.hidden:
            ws.hide()
        return name, ws

    def layer(self, layer, page, first):
        """A chart of a layer's curves, or None when it has none Excel can draw."""
        kinds = [_KIND[c.type] for c in layer.curves if c.type in _KIND and not c.hidden]
        if not kinds:
            self.summary["skipped"]["curves"] += len(layer.curves)
            return None
        primary = kinds[0]
        stacked = any(c.type in _STACKED for c in layer.curves if _KIND.get(c.type) == primary)
        options = {"type": "scatter" if primary == "xy" else primary}
        if primary in ("column", "bar", "area") and stacked:
            options["subtype"] = "stacked"
        chart = self.book.add_chart(options)
        # xy curves in a chart of categories: a line chart over the same categories
        secondary = self.book.add_chart({"type": "line"}) if primary in ("column", "area") else None

        # error bars: (data, Y column of their curve) → {"x" / "y": (plus range, minus range)}
        errors, error_curves = {}, 0
        for c in layer.curves:
            if c.type in _ERROR_BARS:
                error_curves += 1
                err = self.data.find(c.data, c.y_column)
                if err and not c.hidden and err[3] >= err[2]:
                    ref = _range(err[0], err[1], err[2], err[3])
                    errors.setdefault((c.x_data or c.data, c.x_column), {})[_ERROR_BARS[c.type]] = (
                        ref,
                        ref,
                        c.line_color,
                        c.line_width,
                    )
        attached = 0
        legend_names = _legend_names(layer.legend)

        index, added, second = 0, 0, 0
        for k, c in enumerate(layer.curves, start=1):
            kind = _KIND.get(c.type)
            if c.type in _ERROR_BARS:
                continue  # with their curve
            if kind is None or c.hidden or (kind != primary and not (kind == "xy" and secondary)):
                self.summary["skipped"]["curves"] += 1
                continue
            if kind == "pie" and added:
                self.summary["skipped"]["curves"] += 1
                continue
            x_name = c.x_column or self.data.x_of(c.x_data or c.data, c.y_column)
            x = self.data.find(c.x_data or c.data, x_name) if x_name else None
            y = self.data.find(c.data, c.y_column)
            if not y or y[3] < y[2] or (kind != "pie" and not x):
                # an x / y chart needs the x values (Excel leaves out a series without them)
                self.summary["skipped"]["curves"] += 1
                continue
            first_row = y[2]
            last_row = max(y[3], x[3] if x else y[3])
            series = {
                "values": _range(y[0], y[1], first_row, last_row),
                "name": legend_names.get(k) or self._series_name(c),
            }
            if x:
                series["categories"] = _range(x[0], x[1], first_row, last_row)
            color = c.line_color.rgb(index) or "#000000"
            series.update(_look(c, kind, color, index, layer.curves, k))
            for axis, (plus, minus, ecolor, ewidth) in errors.get((c.data, c.y_column), {}).items():
                if axis == "x" and kind != "xy":
                    continue
                attached += 1
                series[f"{axis}_error_bars"] = {
                    "type": "custom",
                    "plus_values": plus,
                    "minus_values": minus,
                    "end_style": 1,
                    "line": {"color": ecolor.rgb(index) or color, "width": max(0.5, ewidth)},
                }
            if kind == "pie":
                series["points"] = _pie_points(c, last_row - first_row + 1)
            if kind == primary:
                chart.add_series(series)
            else:
                secondary.add_series(series)
                second += 1
            index += 1
            added += 1
        if not added:
            self.summary["skipped"]["curves"] += error_curves
            return None
        # error bars are drawn with their curve's series: counted as curves, as Origin has them
        self.summary["curves"] += added + attached
        self.summary["skipped"]["curves"] += error_curves - attached
        if second:
            chart.combine(secondary)

        r = layer.rect
        page_w, page_h = page
        if r and r.width > 0 and r.height > 0 and primary != "pie":
            x0, y0 = max(0.0, r.left / page_w), max(0.0, r.top / page_h)
            w, h = min(1.0 - x0, r.width / page_w), min(1.0 - y0, r.height / page_h)
            if w > 0.05 and h > 0.05:
                chart.set_plotarea(
                    {"layout": {"x": x0, "y": y0, "width": w, "height": h}, **_fill(layer.background.hex)}
                )
        chart.set_chartarea({"border": {"none": True}, "fill": {"color": "#ffffff"} if first else {"none": True}})
        chart.set_title({"none": True})
        if primary != "pie":
            self._axes(chart, layer, primary)
        legend = layer.legend
        if legend.shown and legend.plain.strip():
            options = {"font": {"name": _FONT, "size": _points(legend.font_size)}}
            lr = legend.rect
            if lr and lr.width > 0 and lr.height > 0 and 0 <= lr.left < page_w and 0 <= lr.top < page_h:
                x0, y0 = lr.left / page_w, lr.top / page_h
                options["layout"] = {
                    "x": x0,
                    "y": y0,
                    "width": max(0.02, min(1.0 - x0, lr.width / page_w)),
                    "height": max(0.02, min(1.0 - y0, lr.height / page_h)),
                }
            else:
                options["position"] = "right"
            if legend.border not in ("None_", "None"):
                options["border"] = {"color": "#000000"}
            chart.set_legend(options)
            self.summary["legends"] += 1
        else:
            chart.set_legend({"none": True})
        return chart

    def _series_name(self, c):
        for book in self.project.workbooks:
            if book.window.name == self.data.split(c.data)[1]:
                for sheet in book.sheets:
                    for column in sheet.columns:
                        if column.name == c.y_column:
                            return _line(column.long_name) or column.name
        return c.y_column

    def _axes(self, chart, layer, primary):
        categories = primary in ("column", "bar", "area")
        x_axis, y_axis = layer.x_axis, layer.y_axis
        if primary == "bar":
            # Excel's bar chart: categories on the vertical axis, values on the horizontal one
            x_axis, y_axis = layer.y_axis, layer.x_axis
        chart.set_x_axis(_axis(x_axis, category=categories, swap=primary == "bar"))
        chart.set_y_axis(_axis(y_axis, category=False, swap=primary == "bar"))


def _header(columns):
    """The header rows of a sheet: the names with their designation; long names, units and comment lines (each row
    only when a column has one)."""
    rows = [[f"{c.name}({c.role})" if c.role in ("X", "Y", "Z", "XErr", "YErr", "Label") else c.name for c in columns]]
    if any(c.long_name for c in columns):
        rows.append([c.long_name for c in columns])
    if any(c.units for c in columns):
        rows.append([c.units for c in columns])
    for i in range(max((len(c.comments) for c in columns), default=0)):
        rows.append([c.comments[i] if i < len(c.comments) else "" for c in columns])
    return rows


def _fill(color):
    return {"fill": {"color": color}} if color else {"fill": {"none": True}}


def _axis(axis, category, swap=False):
    """Excel axis options of an Origin axis (its bottom / left side)."""
    side = axis.sides[0] if axis.sides else None
    out = {
        "num_font": {"name": _FONT, "size": _points(side.labels_font_size if side else 0)},
        "line": {
            "color": (side.color if side and side.color else "#000000"),
            "width": max(0.5, side.thickness if side else 1.0),
        },
    }
    if side:
        out["major_tick_mark"] = _TICK.get(side.major_ticks_type, "outside")
        out["minor_tick_mark"] = _TICK.get(side.minor_ticks_type, "none") if axis.minor_ticks else "none"
        label = side.label
        if label.shown and label.plain.strip():
            out["name"] = _line(label.plain)
            out["name_font"] = {"name": _FONT, "size": _points(label.font_size, 11), "bold": False}
        if side.hidden:
            out["visible"] = False
        if not side.show_labels:
            out["num_format"] = ";;;"
        if side.labels_rotation:
            out["num_font"]["rotation"] = max(-90, min(90, -((side.labels_rotation + 180) % 360 - 180)))
    for which, grid in (("major_gridlines", axis.major_grid), ("minor_gridlines", axis.minor_grid)):
        if not grid.hidden:
            out[which] = {
                "visible": True,
                "line": {
                    "color": grid.color or "#c0c0c0",
                    "width": max(0.25, grid.width or 0.5),
                    "dash_type": _DASH.get(grid.style, "solid"),
                },
            }
    if category:
        out["position_axis"] = "between"
        return out
    lo, hi = axis.min, axis.max
    if lo > hi:
        lo, hi = hi, lo
        out["reverse"] = True
    log = _LOG.get(axis.scale)
    if log and lo > 0:
        out["log_base"] = log
    if hi > lo:
        out["min"], out["max"] = lo, hi
        if axis.step > 0 and not log and (hi - lo) / axis.step <= 50:
            out["major_unit"] = axis.step
            if axis.minor_ticks > 0:
                out["minor_unit"] = axis.step / (axis.minor_ticks + 1)
    # the other axis crosses at this one's start: Origin's axes are at the frame, Excel's at 0
    out["crossing"] = "max" if out.get("reverse") else "min"
    return out


def _look(c, kind, color, index, curves, k):
    """Line, marker and fill options of a series."""
    width = max(0.25, c.line_width or 0.5)
    line = {"color": color, "width": width, "dash_type": _DASH.get(c.line_style, "solid")}
    if kind in ("column", "bar", "area", "pie"):
        fill = c.fill_color.rgb(index) if c.fill_color.kind != "none" else None
        out = {"fill": {"color": fill or color}, "border": {"color": color, "width": width}}
        if c.fill_transparency:
            out["fill"]["transparency"] = max(0, min(100, c.fill_transparency))
        if kind in ("column", "bar"):
            out["gap"] = 25  # Origin's columns: 80 % of the step
        if kind == "pie":
            out.pop("fill")
        return out
    symbols = c.type in ("Scatter", "LineSymbol") or c.line_connect == "NoLine"
    no_line = c.type == "Scatter" or c.line_connect == "NoLine"
    out = {"line": {"none": True} if no_line else line}
    if symbols:
        shape = _MARKER.get(c.symbol_shape, "circle" if c.symbol_shape else "none")
        if c.type == "Scatter" and shape == "none":
            shape = "circle"
        symbol_color = c.symbol_color.rgb(index) if c.symbol_color.kind != "none" else None
        symbol_color = symbol_color or color
        out["marker"] = {
            "type": shape,
            "size": max(2, min(72, round((c.symbol_size or 7) * 0.6))),
            "border": {"color": symbol_color},
            "fill": {"color": symbol_color} if c.symbol_interior == 0 else {"none": True},
        }
    else:
        out["marker"] = {"type": "none"}
    if c.line_connect in ("Spline", "BSpline", "Bezier") and not no_line:
        out["smooth"] = True
    return out


def _pie_points(c, count):
    """The slices' colors: Origin's palette from the fill color's first index, one further for each slice."""
    from .. import palette_rgb

    fill = c.fill_color
    start = fill.start if fill.kind == "increment" else fill.regular if fill.kind == "regular" else 0
    out = []
    for i in range(min(count, 255)):
        r, g, b = palette_rgb((start + i) % 24)
        out.append({"fill": {"color": f"#{r:02x}{g:02x}{b:02x}"}})
    return out


def _legend_names(legend):
    """{curve number: its legend text}: the curve numbers from Origin's markup ('\\l(1) %(1)'), the texts from the
    same lines of the plain form (its references resolved)."""
    lines = [s for s in legend.markup.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    plain = legend.plain.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out = {}
    if len(lines) != len(plain):
        return out
    for line, text in zip(lines, plain):
        match = _re.match(r"\s*\\l\((\d+)\)", line)
        if match and text.strip():
            out[int(match.group(1))] = _line(text)
    return out


def _month_day(kind, v):
    """A month (1-12) or weekday (1 = Sunday) as its English name; other values as they are."""
    if isinstance(v, float) and v.is_integer():
        i = int(v)
        if kind == "month" and 1 <= i <= 12:
            return _datetime.date(2001, i, 1).strftime("%B")
        if kind == "day" and 1 <= i <= 7:
            return _datetime.date(2001, 1, 6 + i).strftime("%A")  # 2001-01-07 is a Sunday
    return v if isinstance(v, str) else ("" if v is None else repr(v))


def _three_d(graph):
    return graph.is_3d or any(layer.is_3d for layer in graph.layers)


def _flat(graph):
    """A 3-D graph of curves Origin draws flat: a 3-D waterfall ('WATER3D'), or curves without Z (3-D column
    templates); the others (XYZ scatters, surfaces) Excel cannot draw."""
    curves = [c for layer in graph.layers for c in layer.curves]
    return "WATER3D" in graph.template.upper() or not any(c.z_column for c in curves)


def _ternary(graph):
    """A ternary graph (its template: 'TERNARY', 'TernaryCo', 'GLCMAPTER'): Excel has no ternary axes, and drew two of
    the three components as x and y."""
    template = graph.template.upper()
    return "TERN" in template or template.startswith("GLCMAPTER")


def _drop_reason(graph):
    if _ternary(graph):
        return "ternary graph: Excel has no ternary axes"
    curves = [c for layer in graph.layers for c in layer.curves]
    if not curves:
        return "no curves"
    kinds = []
    for c in curves:
        if c.type not in kinds:
            kinds.append(c.type)
    if _three_d(graph) and (not _flat(graph) or not any(_KIND.get(c.type) for c in curves)):
        return "3-D graph: Excel has no 3-D charts of XYZ data (" + ", ".join(kinds) + ")"
    return "no curve Excel can draw (" + ", ".join(kinds) + ")"


def write(source, target=None, results_log=True) -> dict:
    """Convert an Origin project into an Excel workbook (.xlsx); the report as for every writer, with "charts" (the
    Excel charts: one per layer) and "truncated" (what went beyond Excel's limits)."""
    try:
        import xlsxwriter
    except ImportError:
        raise ValueError(
            "xlsx: needs the package XlsxWriter (pip install 'liborigin-mcp[xlsx]' or pip install XlsxWriter)"
        ) from None
    project = _read(source)
    if target is None:
        if not project.source:
            raise ValueError("xlsx: give the target path when the source is an OriginFile")
        target = str(_Path(project.source).with_suffix(".xlsx"))
    book = xlsxwriter.Workbook(
        str(target), {"nan_inf_to_errors": True, "strings_to_formulas": False, "strings_to_urls": False}
    )
    try:
        w = _Writer(project, book, results_log)
        contents = book.add_worksheet(w.names("Contents"))
        summary = w.summary

        # the explorer's folders: each window's path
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
        entries = []  # (rank, window, kind, label, [sheet names], remark)

        def add(window, kind, sheets, remark=""):
            entries.append((rank.get(window.name, len(rank)), window.name, kind, window.label, sheets, remark))

        tables = []
        for book_ in project.workbooks:
            if book_.kind == "worksheet":
                if book_.sheets[0].columns:
                    tables.append((book_, book_.sheets[0], book_.window.name, ("T", book_.window.name)))
                else:
                    summary["skipped"]["empty_sheets"] += 1
                continue
            sheets = [s for s in book_.sheets if s.columns]
            summary["skipped"]["empty_sheets"] += len(book_.sheets) - len(sheets)
            for s in sheets:
                wanted = book_.window.name if len(sheets) == 1 else f"{book_.window.name}-{s.name}"
                tables.append((book_, s, wanted, ("E", book_.window.name, s.index)))
        matrices = []
        for matrix in project.matrices:
            sheets = [s for s in matrix.sheets if s.rows > 0 and s.columns > 0 and len(s.values) >= s.rows * s.columns]
            summary["skipped"]["empty_sheets"] += len(matrix.sheets) - len(sheets)
            for s in sheets:
                wanted = matrix.window.name if len(sheets) == 1 else f"{matrix.window.name}-{s.name}"
                matrices.append((matrix, s, wanted))

        # Excel keeps the sheets in the order they are added: every window in the explorer's order (a window it
        # does not list after those), the sheets of a workbook in theirs; the charts refer to the data sheets, whose
        # places are planned first
        items = (
            [(t[0].window.name, "table", t) for t in tables]
            + [(x[0].window.name, "matrix", x) for x in matrices]
            + [(n.window.name, "note", n) for n in project.notes]
            + [(g.window.name, "graph", g) for g in project.graphs]
        )
        items.sort(key=lambda item: rank.get(item[0], len(rank)))
        table_names = {}
        for _, kind, item in items:
            if kind == "table":
                book_, s, wanted, key = item
                table_names[id(s)] = w.names(wanted, "Table")
                w.plan(s, table_names[id(s)], key)
        written = {}
        for _, kind, item in items:
            if kind == "table":
                book_, s, wanted, key = item
                name, _ = w.table(book_.window, s, wanted, table_names[id(s)])
                written.setdefault(
                    book_.window.name, (book_.window, "workbook" if book_.kind == "workbook" else "worksheet", [])
                )[2].append(name)
                summary["tables"] += 1
            elif kind == "matrix":
                matrix, s, wanted = item
                name, _ = w.matrix(matrix.window, s, wanted)
                written.setdefault(matrix.window.name, (matrix.window, "matrix", []))[2].append(name)
                summary["matrices"] += 1
            elif kind == "note":
                name, _ = w.note(item.window.name, item.text, item.window.hidden)
                written[item.window.name] = (item.window, "note", [name])
                summary["notes"] += 1
            else:
                graph = item
                three_d = _three_d(graph)
                done = w.graph(graph, graph.window.name)
                kind = "graph3d" if three_d else "graph"
                if done:
                    summary["graphs"] += 1
                    add(graph.window, kind, [done[0]], "drawn as a 2-D chart" if three_d else "")
                else:
                    summary["skipped"]["graphs3d" if three_d else "graphs"] += 1
                    reason = _drop_reason(graph)
                    summary["dropped"].append(
                        {"window": graph.window.name, "kind": "graphs3d" if three_d else "graphs", "reason": reason}
                    )
                    add(graph.window, kind, [], "not converted: " + reason)
        for window, kind, sheets in written.values():
            add(window, kind, sheets)
        if results_log and project.results_log:
            name, _ = w.note("ResultsLog", project.results_log)
            summary["notes"] += 1
            entries.append((len(rank) + 1, "ResultsLog", "note", "Results Log", [name], ""))

        # the contents: every window, in the explorer's order
        from xlsxwriter.utility import quote_sheetname

        head = w.format(bold=True, bottom=1, bg_color="#f0f0f0")
        link = w.format(font_color="#0000ff", underline=1)
        for j, title in enumerate(("Folder", "Window", "Kind", "Label", "Sheet", "Remark")):
            contents.write_string(0, j, title, head)
        row = 1
        for _, window, kind, label, sheets, remark in sorted(entries, key=lambda e: e[0]):
            for sheet in sheets or [""]:
                contents.write_string(row, 0, folders.get(window, ""))
                contents.write_string(row, 1, window)
                contents.write_string(row, 2, kind)
                contents.write_string(row, 3, _line(label))
                if sheet:
                    contents.write_url(row, 4, f"internal:{quote_sheetname(sheet)}!A1", link, sheet)
                contents.write_string(row, 5, remark)
                row += 1
        for j, width in enumerate((24, 24, 12, 36, 28, 60)):
            contents.set_column(j, j, width)
        contents.freeze_panes(1, 0)
        contents.activate()
    finally:
        book.close()
    return {"target": str(target), **summary}


register(
    Writer(
        name="xlsx",
        extensions=(".xlsx",),
        description="Excel workbook (needs XlsxWriter): worksheets and workbook sheets, matrices, notes, the Results "
        "Log and a contents sheet with the folders; 2-D graphs as Excel charts (lines, symbols, columns, bars, "
        "areas, pies, error bars), one per layer",
        supports=("folders", "tables", "matrices", "notes", "results_log", "graphs"),
        write=write,
        options={"results_log": "bool, default true: the Results Log as a sheet"},
    )
)
