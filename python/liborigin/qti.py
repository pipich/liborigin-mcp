"""Origin project (.opj) → QtiSAS project (.qti): folders, worksheets, matrices, notes, 2-D graphs and 3-D graphs,
written in the text format QtiSAS saves and opens (the QtiPlot 0.9.8 project format); the graphs in qti_graphs.py.

Not converted (counted in the summary's "skipped"): curves QtiSAS cannot draw (functions, pie, box, vector, ...;
graphs with none of the others), ternary graphs (QtiSAS has no ternary axes), function windows, and column / matrix
formulas (Origin's syntax is not QtiSAS's).
Added for QtiSAS: a 3-D surface of scattered XYZ columns plots a hidden matrix of them gridded ('<graph>-grid'), text
plotted as 3-D x / y a column of its categories' positions ('<column>-pos').
Window names follow QtiSAS's rule (letters, digits and '-', unique in the project): a changed name is listed in the
summary's "renamed".
"""

import datetime as _datetime
import math as _math
import re as _re
import sys
import time as _time
from pathlib import Path as _Path

from . import OriginFile, ProjectNode, ValueType, Window, origin_datetime, origin_time, qt_datetime_format, \
    text_to_plain
from .qti_graphs import Sources as _Sources, graph3d_block as _graph3d_block, graph_block as _graph_block, \
    is_ternary as _is_ternary, drop_reason as _drop_reason

_ONAN = -1.23456789e-300  # liborigin's empty cell
_HEADER = "QtiPlot 0.9.8 project file structure saved in liborigin-mcp (opj2qti)\n"

# SpreadColumn.ColumnType → QtiSAS Table::PlotDesignation suffix in the "header" line
_DESIGNATION = {"X": "[X]", "Y": "[Y]", "Z": "[Z]", "XErr": "[xEr]", "YErr": "[yEr]", "Label": "[L]", "NONE": ""}
# QtiSAS Table::ColType
_NUMERIC, _TEXT, _DATE, _TIME = 0, 1, 2, 3

_QT_TOKEN = _re.compile(r"'[^']*'|yyyy|yy|MMMM|MMM|MM|M|dddd|ddd|dd|d|HH|H|hh|h|mm|m|ss|s|zzz|z|AP|ap|A|a")


def _qt_format(value, fmt):
    """`value` (datetime or time) as text in Qt's date/time format `fmt` (what QtiSAS reads a Date / Time cell
    with)."""
    def token(match):
        t = match.group(0)
        if t.startswith("'"):
            return t[1:-1] if len(t) > 2 else "'"
        hour = getattr(value, "hour", 0)
        twelve = (hour % 12) or 12
        table = {
            "yyyy": lambda: f"{value.year:04d}", "yy": lambda: f"{value.year % 100:02d}",
            "MMMM": lambda: value.strftime("%B"), "MMM": lambda: value.strftime("%b"),
            "MM": lambda: f"{value.month:02d}", "M": lambda: str(value.month),
            "dddd": lambda: value.strftime("%A"), "ddd": lambda: value.strftime("%a"),
            "dd": lambda: f"{value.day:02d}", "d": lambda: str(value.day),
            "HH": lambda: f"{hour:02d}", "H": lambda: str(hour),
            "hh": lambda: f"{twelve:02d}" if _re.search("ap", fmt, _re.I) else f"{hour:02d}",
            "h": lambda: str(twelve) if _re.search("ap", fmt, _re.I) else str(hour),
            "mm": lambda: f"{value.minute:02d}", "m": lambda: str(value.minute),
            "ss": lambda: f"{value.second:02d}", "s": lambda: str(value.second),
            "zzz": lambda: f"{value.microsecond // 1000:03d}", "z": lambda: str(value.microsecond // 1000),
            "AP": lambda: "AM" if hour < 12 else "PM", "A": lambda: "AM" if hour < 12 else "PM",
            "ap": lambda: "am" if hour < 12 else "pm", "a": lambda: "am" if hour < 12 else "pm",
        }
        try:
            return table[t]()
        except (AttributeError, ValueError):  # a date field asked of a time
            return ""
    return _QT_TOKEN.sub(token, fmt)


def _line(text):
    """One line of a .qti field: no tabs, no line breaks, no NUL bytes."""
    return _re.sub(r"[\t\r\n\0]+", " ", text or "").strip()


def _date(stamp):
    """A window's or folder's time (time_t; 0 = unknown: now) in QtiSAS's birth-date form."""
    when = _time.localtime(stamp) if stamp and stamp > 0 else _time.localtime()
    return _time.strftime("%d %b %Y %H:%M:%S", when)


class _Names:
    """Unique QtiSAS window names: letters, digits and '-' only, unique in the project."""

    def __init__(self):
        self.used = set()
        self.renamed = {}

    def __call__(self, wanted, fallback="Window"):
        base = _re.sub(r"[^A-Za-z0-9-]+", "-", wanted).strip("-") or fallback
        name, n = base, 1
        while name.lower() in self.used:
            n += 1
            name = f"{base}-{n}"
        self.used.add(name.lower())
        if name != wanted:
            self.renamed[wanted] = name
        return name


def _geometry(window):
    """The window's "geometry" line: position and size from Origin's frame, minimized / maximized / hidden (None:
    a window of its own size)."""
    if window is None:
        return "geometry\t0\t0\t500\t400\t\n"
    if window.state == Window.State.Maximized and not window.hidden:
        return "geometry\tmaximized\n"
    r = window.frameRect
    x, y, w, h = (r.left, r.top, r.width(), r.height()) if r.isValid() else (0, 0, 500, 400)
    x, y = max(0, x), max(0, y)
    # a window at the workspace's top-left corner (e.g. 8, 5 or 0, 4) made QtiSAS loop on its Move events while it
    # loaded the table (seen offscreen, 2026-12-08): kept below that corner
    if x < 30 and y < 25:
        y = 25
    w, h = (w, h) if w >= 100 and h >= 80 else (500, 400)
    s = f"geometry\t{x}\t{y}\t{w}\t{h}\t"
    if window.state == Window.State.Minimized:
        s += "minimized\t"
    return s + ("hidden\n" if window.hidden else "\n")


def _caption(window):
    """The "WindowLabel" line: Origin's label and title policy (Name / Label / Both, the same values in QtiSAS)."""
    if window is None:
        return "WindowLabel\t\t0\n"
    label = _line(text_to_plain(window.label)) if window.label else ""
    policy = int(window.title.value) if label else 0   # no label: the name (Label alone would be an empty title)
    return f"WindowLabel\t{label}\t{policy}\n"


def _comment(column):
    """A column's comment for QtiSAS (one line): Origin's long name, [units] and comment lines, markup removed."""
    # Origin 9+ may append its storage to a line ('name@${[0|4|TREE|...]}<UserInfo ...>'): cut off
    lines = [_line(text_to_plain(s.split("@${", 1)[0])) for s in column.comment.replace("\r\n", "\n").split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    if not lines:
        return ""
    text = lines[0]
    if len(lines) > 1 and lines[1]:
        text = f"{text} [{lines[1]}]" if text else f"[{lines[1]}]"
    rest = [s for s in lines[2:] if s]
    return "; ".join([text] + rest) if text else "; ".join(rest)


def _number(value):
    return repr(float(value))


def _column_cells(column):
    """(QtiSAS column type, format, cells as text) for one Origin column."""
    values = column.values()
    kind = column.valueType
    if kind in (ValueType.Date, ValueType.Time):
        fmt = qt_datetime_format(column)
        convert = origin_datetime if kind == ValueType.Date else origin_time
        cells = []
        for v in values:
            if isinstance(v, float) and _math.isfinite(v):
                try:
                    cells.append(_qt_format(convert(v), fmt))
                except (OverflowError, ValueError):
                    cells.append(_number(v))
            else:
                cells.append(_line(v) if isinstance(v, str) else "")
        return (_DATE if kind == ValueType.Date else _TIME), fmt, cells
    if kind in (ValueType.Month, ValueType.Day):
        fmt = qt_datetime_format(column)
        cells = []
        for v in values:
            if isinstance(v, float) and _math.isfinite(v):
                i = int(v)
                if kind == ValueType.Month and 1 <= i <= 12:
                    cells.append(_qt_format(_datetime.date(2001, i, 1), fmt))
                elif kind == ValueType.Day and 1 <= i <= 7:   # Origin: 1 = Sunday; 2001-01-07 is a Sunday
                    cells.append(_qt_format(_datetime.date(2001, 1, 6 + i), fmt))
                else:
                    cells.append(_number(v))
            else:
                cells.append(_line(v) if isinstance(v, str) else "")
        return _TEXT, "0/6", cells
    numeric = kind in (ValueType.Numeric, ValueType.TextNumeric) and \
        all(v is None or isinstance(v, float) for v in values)
    if numeric:
        cells = [_number(v) if isinstance(v, float) and _math.isfinite(v) else "" for v in values]
        # QtiSAS keeps a numeric cell as its text in the column's format: Origin's display format (e.g. 2 decimal
        # places) would cut the data, so 14 significant digits (QtiSAS's most) for every numeric column
        return _NUMERIC, "0/14", cells
    cells = [_number(v) if isinstance(v, float) else (_line(v) if isinstance(v, str) else "") for v in values]
    return _TEXT, "0/6", cells


def _range(values):
    finite = [v for v in values if isinstance(v, float) and _math.isfinite(v) and v != _ONAN]
    return (min(finite), max(finite)) if finite else ()


def _table(name, window, sheet, date, sources=None, key=None):
    """A worksheet as a .qti <table> block; None when it has no columns. With `sources`: the table's name, its column
    labels and the numeric columns' ranges, recorded under `key` for the graphs."""
    columns = list(sheet.columns)
    if not columns:
        return None
    labels, types, cells, widths, comments = [], [], [], [], []
    used = set()
    for c in columns:
        label = _re.sub(r"[^A-Za-z0-9-]+", "-", c.name).strip("-") or f"C{len(labels) + 1}"
        base, n = label, 1
        while label.lower() in used:
            n += 1
            label = f"{base}-{n}"
        used.add(label.lower())
        kind, fmt, column_cells = _column_cells(c)
        labels.append(label + _DESIGNATION.get(c.type.name, ""))
        types.append(f"{kind};{fmt}")
        cells.append(column_cells)
        widths.append(c.width)
        comments.append(_comment(c))
        if sources is not None:
            sources.tables.setdefault(key, (name, {}))[1].setdefault(c.name, label)
            sources.order.setdefault(key, []).append((c.name, c.type.name == "X"))
            if kind == _NUMERIC:
                sources.ranges[f"{name}_{label}"] = _range(c.values())
                if (key, c.name) in sources.categories:
                    # a 3-D graph's x or y: its mean step (a grid's step; scattered points: their typical distance),
                    # for the width of bars; the smallest gap made bars of scattered points hairlines
                    points = {v for v in c.values() if isinstance(v, float) and _math.isfinite(v)}
                    if len(points) > 1:
                        sources.steps[f"{name}_{label}"] = (max(points) - min(points)) / (len(points) - 1)
            elif kind == _TEXT and (key, c.name) in sources.categories:
                # text a 3-D graph plots as x or y: QtiSAS needs numbers, Origin places each category at 1, 2, 3, ...
                # in the order they come; a column of these positions follows the column
                order = {}
                positions = [str(order.setdefault(v, len(order) + 1)) if v else "" for v in column_cells]
                position_label, n = f"{label}-pos", 1
                while position_label.lower() in used:
                    n += 1
                    position_label = f"{label}-pos{n}"
                used.add(position_label.lower())
                labels.append(position_label + _DESIGNATION.get(c.type.name, ""))
                types.append(f"{_NUMERIC};0/14")
                cells.append(positions)
                widths.append(c.width)
                comments.append(f"positions of the categories in {label}")
                sources.positions[(name, c.name)] = position_label
                sources.steps[f"{name}_{position_label}"] = 1.0
                sources.ranges[f"{name}_{position_label}"] = (1.0, float(len(order))) if order else ()
    rows = max([i + 1 for col in cells for i, v in enumerate(col) if v] or [1])
    out = ["<table>\n", f"{name}\t{rows}\t{len(labels)}\t{date}\n", _geometry(window),
           "header\t" + "\t".join(labels) + "\n",
           "ColWidth\t" + "".join(f"{max(60, min(400, w * 12))}\t" for w in widths) + "\n",
           "<com>\n</com>\n",
           "ColType\t" + "\t".join(types) + "\n",
           "ReadOnlyColumn\t" + "\t".join("0" for _ in labels) + "\n",
           "HiddenColumn\t" + "\t".join("0" for _ in labels) + "\n",
           "Comments\t" + "".join(comment + "\t" for comment in comments) + "\n",
           _caption(window), "<data>\n"]
    for i in range(rows):
        row = [col[i] if i < len(col) else "" for col in cells]
        if any(row):
            out.append(f"{i}\t" + "\t".join(row) + "\n")
    out += ["</data>\n", "</table>\n"]
    return "".join(out)


def _matrix(name, window, sheet, header, date, sources=None, key=None):
    """A matrix sheet as a .qti <matrix> block; None when it holds no data. With `sources`: its name and x / y / z
    ranges, recorded under `key` for the graphs."""
    rows, cols = sheet.rowCount, sheet.columnCount
    data = list(sheet.data)
    y2, x2, y1, x1 = list(sheet.coordinates)[:4]
    side = _math.isqrt(len(data))
    if len(data) > rows * cols and side * side == len(data):
        # a function matrix (Origin 9: a matrix computed from a formula) holds more values than its size says
        # (8 x 8 for 100 x 100 values): a square of them; and default coordinates (1 to 10): the x / y range of
        # the 3-D graph that plots it, if one does
        rows = cols = side
        domain = sources.domains.get(key) if sources is not None else None
        if domain:
            (x1, x2), (y1, y2) = domain
    if rows <= 0 or cols <= 0 or len(data) < rows * cols:
        return None
    if sources is not None:
        sources.matrices[key] = name
        sources.ranges[name] = ((min(x1, x2), max(x1, x2)), (min(y1, y2), max(y1, y2)), _range(data))
        sources.steps[name] = (abs(x2 - x1) / max(cols - 1, 1), abs(y2 - y1) / max(rows - 1, 1))
        distinct = set()
        for v in data:
            if _math.isfinite(v) and v != _ONAN:
                distinct.add(v)
                if len(distinct) > 2:
                    break
        if distinct and len(distinct) <= 2:
            sources.masks.add(name)
    if sheet.numericDisplayType.name == "DecimalPlaces":
        text_format = f"f\t{max(0, min(14, sheet.decimalPlaces))}"
    else:
        text_format = "f\t6"
    out = ["<matrix>\n", f"{name}\t{rows}\t{cols}\t{date}\n", _geometry(window),
           f"ColWidth\t{max(60, min(400, sheet.width * 12))}\n",
           "<formula>\n\n</formula>\n",
           f"TextFormat\t{text_format}\n",
           _caption(window),
           f"Coordinates\t{x1!r}\t{x2!r}\t{y1!r}\t{y2!r}\n",
           f"ViewType\t{1 if sheet.view.name == 'ImageView' else 0}\n",
           f"HeaderViewType\t{int(header)}\n",
           "ColorPolicy\t0\n", "<data>\n"]
    for i in range(rows):
        row = data[i * cols:(i + 1) * cols]
        texts = ["" if v == _ONAN or not _math.isfinite(v) else repr(v) for v in row]
        if any(texts):
            out.append(f"{i}\t" + "\t".join(texts) + "\n")
    out += ["</data>\n", "</matrix>\n"]
    return "".join(out)


def _note(name, window, text, date):
    """A note as a .qti <note> block with one tab."""
    body = (text or "").replace("\0", "").replace("\r\n", "\n").replace("\r", "\n").strip()
    # a line that is one of the reader's end tags would end the note early
    body = "\n".join(s + " " if s.strip() in ("</note>", "</content>", "</tab>") else s for s in body.split("\n"))
    return "".join(["<note>\n", f"{name}\t{date}\n", _geometry(window), _caption(window),
                    "AutoExec\t0\n", "<LineNumbers>0</LineNumbers>\n",
                    "<tab>\n<active>1</active>\n<title>Tab 1</title>\n<content>\n", body, "\n</content>\n</tab>\n",
                    "</note>\n"])


def opj_to_qti(source: "str | OriginFile", target: "str | None" = None, results_log: bool = True) -> dict:
    """Convert an Origin project into a QtiSAS project file and return a summary.

    `source`: a .opj path, or an OriginFile already parsed. `target`: the .qti path (default: the source's path
    with the suffix .qti; required for an OriginFile). Converted: the project's folders, worksheets (an Origin 7
    worksheet and each sheet of a workbook with columns: one QtiSAS table each, named "<book>-<sheet>" when a
    workbook has several), matrices (one QtiSAS matrix per matrix sheet with data, with its x/y coordinates),
    notes, and the Results Log as a note "ResultsLog" (`results_log`). Column designations (X, Y, Z, error bars,
    labels), text, numeric, date and time columns, long names / units / comments (as the column comment), window
    labels and hidden / minimized / maximized windows are kept. Graphs: 2-D graphs as QtiSAS graphs (layers at
    their places, curves — lines, symbols, columns / bars, areas, splines, steps — with their colors, line and
    symbol styles; error bars; a matrix's image or contour plot as a color map; axis ranges, scales, titles,
    ticks and grids; the legend and text labels), 3-D graphs as QtiSAS 3-D plots (a matrix as a surface, X/Y/Z
    columns as points; a 3-D graph of curves without Z as a 2-D graph), pies as QtiSAS pies. Not converted: curves
    QtiSAS cannot draw (functions, boxes, vectors, ...), ternary graphs, function windows and formulas.

    Summary: {"target", "tables", "matrices", "notes", "folders", "graphs", "graphs3d", "curves", "legends",
    "texts", "skipped": {"graphs", "graphs3d", "curves", "functions", "formulas", "empty_sheets"}, "dropped":
    [{"window", "kind", "reason"}: the graphs not converted, and why], "renamed": {origin name: QtiSAS name}};
    ValueError when the file does not parse.
    """
    if isinstance(source, OriginFile):
        file = source
        if target is None:
            raise ValueError("opj_to_qti: give the target .qti path when the source is an OriginFile")
    else:
        file = OriginFile(str(source))
        if not file.parse():
            raise ValueError(f"opj_to_qti: {source} could not be parsed")
        target = target or str(_Path(source).with_suffix(".qti"))

    names = _Names()
    blocks = {}   # Origin window name → list of .qti blocks
    sources = _Sources()
    for i in range(file.graphCount()):  # before the matrices: their domain for function matrices
        for layer in file.graph(i).layers:
            if layer.is3D():
                sources.add_domains(layer)
                sources.add_categories(layer)
    summary = {"target": str(target), "tables": 0, "matrices": 0, "notes": 0, "folders": 0, "graphs": 0,
               "graphs3d": 0, "curves": 0, "legends": 0, "texts": 0,
               "skipped": {"graphs": 0, "graphs3d": 0, "curves": 0, "functions": file.functionCount(),
                           "formulas": 0, "empty_sheets": 0},
               "dropped": [], "renamed": names.renamed}

    def add(window_name, block, kind, reason=None):
        if block is None:
            summary["skipped"][kind if kind in ("graphs", "graphs3d") else "empty_sheets"] += 1
            if reason:
                summary["dropped"].append({"window": window_name, "kind": kind, "reason": reason})
            return
        blocks.setdefault(window_name, []).append(block)
        summary[kind] += 1

    for i in range(file.spreadCount()):
        sheet = file.spread(i)
        summary["skipped"]["formulas"] += sum(1 for c in sheet.columns if c.command.strip())
        add(sheet.name, _table(names(sheet.name, "Table"), sheet, sheet, _date(sheet.creationDate), sources,
                               ("T", sheet.name)) if len(sheet.columns) else None, "tables")
    for i in range(file.excelCount()):
        book = file.excel(i)
        sheets = [s for s in book.sheets if s.columns]
        summary["skipped"]["empty_sheets"] += len(book.sheets) - len(sheets)
        for index, sheet in enumerate(book.sheets):   # a graph names a sheet by its place in the book
            if not sheet.columns:
                continue
            summary["skipped"]["formulas"] += sum(1 for c in sheet.columns if c.command.strip())
            wanted = book.name if len(sheets) == 1 else f"{book.name}-{sheet.name}"
            add(book.name, _table(names(wanted, "Table"), book, sheet, _date(book.creationDate), sources,
                                  ("E", book.name, index)), "tables")
    for i in range(file.matrixCount()):
        matrix = file.matrix(i)
        sheets = [s for s in matrix.sheets if s.rowCount > 0 and s.columnCount > 0 and len(s.data)]
        summary["skipped"]["empty_sheets"] += len(matrix.sheets) - len(sheets)
        for index, sheet in enumerate(matrix.sheets):
            if not (sheet.rowCount > 0 and sheet.columnCount > 0 and len(sheet.data)):
                continue
            summary["skipped"]["formulas"] += 1 if sheet.command.strip() else 0
            wanted = matrix.name if len(sheets) == 1 else f"{matrix.name}-{sheet.name}"
            add(matrix.name, _matrix(names(wanted, "Matrix"), matrix, sheet, matrix.header.value,
                                     _date(matrix.creationDate), sources, (matrix.name, index)), "matrices")
    for i in range(file.noteCount()):
        note = file.note(i)
        add(note.name, _note(names(note.name, "Note"), note, note.text, _date(note.creationDate)), "notes")
    # graphs last: they plot the tables and matrices above (QtiSAS itself reads tables and matrices first)
    stats = {"curves": 0, "curves_skipped": 0, "legends": 0, "texts": 0}
    for i in range(file.graphCount()):
        graph = file.graph(i)
        three_d = graph.is3D or any(layer.is3D() for layer in graph.layers)
        kind = "graphs3d" if three_d else "graphs"
        if _is_ternary(graph):
            stats["curves_skipped"] += sum(len(layer.curves) for layer in graph.layers)
            add(graph.name, None, kind, _drop_reason(graph))
            continue
        name, args = names(graph.name, "Graph"), (_date(graph.creationDate), _geometry(graph), _caption(graph))
        counted = dict(stats)
        block = (_graph3d_block if three_d else _graph_block)(file, graph, name, *args, sources, counted)
        if block is None and three_d:
            # a graph Origin calls 3-D of 2-D curves, or curves without Z (3-D waterfalls, 3-D column templates):
            # the 2-D graph of the curves
            counted = dict(stats)
            block = _graph_block(file, graph, name, *args, sources, counted)
            kind = "graphs" if block else kind
        stats.update(counted)
        add(graph.name, block, kind, None if block else _drop_reason(graph))
    summary["curves"], summary["skipped"]["curves"] = stats["curves"], stats["curves_skipped"]
    summary["legends"], summary["texts"] = stats["legends"], stats["texts"]

    # the project explorer: depth 0 is the root, depth 1 the project's own folder (QtiSAS's project folder)
    out, written, open_folders = [], set(), []
    for depth, node in file.projectTree():
        if depth < 2:
            continue
        while open_folders and open_folders[-1] >= depth:
            out.append("</folder>\n")
            open_folders.pop()
        if node.type == ProjectNode.NodeType.Folder:
            date = _date(node.creationDate)
            out.append(f"<folder>\t{_line(node.name) or 'Folder'}\t{date}\t{_date(node.modificationDate)}\n")
            out.append("<open>1</open>\n")
            open_folders.append(depth)
            summary["folders"] += 1
        elif node.name in blocks and node.name not in written:
            out += blocks[node.name]
            written.add(node.name)
    out += ["</folder>\n"] * len(open_folders)
    for name, window_blocks in blocks.items():   # windows the explorer does not list: in the project folder
        if name not in written:
            out += window_blocks

    if results_log:
        log = file.resultsLogString().replace("\0", "").strip()
        if log:
            out.append(_note(names("ResultsLog", "Note"), None, log, _date(0)))
            summary["notes"] += 1

    windows = sum(summary[k] for k in ("tables", "matrices", "notes", "graphs", "graphs3d"))
    text = _HEADER + "<scripting-lang>\tPython\n" + f"<windows>\t{windows}\n" + "".join(out) + "<open>1</open>\n"
    with open(target, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    return summary


def _main(argv=None):
    import argparse
    import json
    parser = argparse.ArgumentParser(prog="opj2qti", description="Convert Origin projects (.opj) to QtiSAS "
                                     "projects (.qti): folders, worksheets, matrices, notes and graphs.")
    parser.add_argument("source", nargs="+", help=".opj files")
    parser.add_argument("-o", "--output", help="the .qti file (one source) or folder (several sources)")
    parser.add_argument("--no-results-log", action="store_true", help="leave out the Results Log note")
    args = parser.parse_args(argv)
    failed = 0
    for source in args.source:
        target = None
        if args.output:
            out = _Path(args.output)
            target = str(out / (_Path(source).stem + ".qti")) if len(args.source) > 1 or out.is_dir() else str(out)
        try:
            summary = opj_to_qti(source, target, results_log=not args.no_results_log)
            print(json.dumps(summary, ensure_ascii=False))
            for dropped in summary["dropped"]:
                print(f"opj2qti: {source}: {dropped['window']} not converted: {dropped['reason']}", file=sys.stderr)
        except (OSError, ValueError) as error:
            failed += 1
            print(f"opj2qti: {source}: {error}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(_main())
