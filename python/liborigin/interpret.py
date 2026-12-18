# **************************************************************************** #
# Project: liborigin-mcp
# License: GNU GPL Version 3 (see LICENSE)
# Copyright (C) by the authors:
#     2026 Vitaliy Pipich <v.pipich@fz-juelich.de>
# Description: an Origin project read by liborigin as the project model
# **************************************************************************** #
"""Origin project → the project model (model.py): what liborigin reads, made plain. Origin's ways are decoded here,
once for every writer: a column's label lines (long name, units, comments) without the storage Origin 9+ appends,
date and time cells as dates and times, a function matrix's real size and the x / y range a 3-D graph gives it.
"""

import math as _math
import re as _re

from . import (
    GraphAxis,
    GraphCurve,
    OriginFile,
    ProjectNode,
    SurfaceProperties,
    ValueType,
    Window as _OriginWindow,
    model as m,
    origin_datetime,
    origin_time,
    palette_rgb,
    qt_datetime_format,
    text_to_html,
    text_to_plain,
)

_STATES = {_OriginWindow.State.Minimized: "minimized", _OriginWindow.State.Maximized: "maximized"}
_KINDS = {ValueType.Date: "date", ValueType.Time: "time", ValueType.Month: "month", ValueType.Day: "day"}


def one_line(text):
    """Text for a field of one line: no tabs, line breaks or NUL bytes."""
    return _re.sub(r"[\t\r\n\0]+", " ", text or "").strip()


def _time(stamp):
    return float(stamp) if stamp and stamp > 0 else None


def window(w) -> m.Window:
    """The model's Window of a liborigin window (worksheet, workbook, matrix, graph, note)."""
    r = w.frameRect
    return m.Window(
        name=w.name,
        label=one_line(text_to_plain(w.label)) if w.label else "",
        title=w.title.name,
        created=_time(w.creationDate),
        modified=_time(w.modificationDate),
        state=_STATES.get(w.state, "normal"),
        hidden=bool(w.hidden),
        frame=(r.left, r.top, r.width(), r.height()) if r.isValid() else None,
    )


def _label_lines(comment):
    """(long name, units, comments) from a column's comment: its first line, its second, the rest. Origin 9+ may
    append its storage to a line ('name@${[0|4|TREE|...]}<UserInfo ...>'): cut off."""
    lines = [one_line(text_to_plain(s.split("@${", 1)[0])) for s in (comment or "").replace("\r\n", "\n").split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    if not lines:
        return "", "", []
    return lines[0], lines[1] if len(lines) > 1 else "", [s for s in lines[2:] if s]


def _finite(v):
    return isinstance(v, float) and _math.isfinite(v)


def _missing(v):
    """A text cell Origin shows for a missing value ('--'), or an empty one."""
    return isinstance(v, str) and v.strip() in ("", "--")


def column(c) -> m.Column:
    values, kind = c.values(), _KINDS.get(c.valueType)
    fmt = qt_datetime_format(c) if kind else ""
    if kind in ("date", "time"):
        convert = origin_datetime if kind == "date" else origin_time
        cells = []
        for v in values:
            if _finite(v):
                try:
                    v = convert(v)
                except (OverflowError, ValueError):  # out of the calendar: kept as the number
                    pass
                cells.append(v)
            else:
                cells.append(v if isinstance(v, str) else None)
        values = cells
    elif kind in ("month", "day"):
        values = [v if _finite(v) or isinstance(v, str) else None for v in values]
    elif c.valueType in (ValueType.Numeric, ValueType.TextNumeric) and all(
        v is None or isinstance(v, float) or _missing(v) for v in values
    ):
        # Origin's missing values ('--'), as a numeric column's empty cells
        kind, values = "numeric", [v if _finite(v) else None for v in values]
    else:
        kind = "text"
    long_name, units, comments = _label_lines(c.comment)
    return m.Column(
        name=c.name,
        long_name=long_name,
        units=units,
        comments=comments,
        role=c.type.name,
        kind=kind,
        datetime_format=fmt,
        values=values,
        width=c.width,
        formula=c.command.strip(),
    )


def _split(data_name):
    """A curve's data name ('M_Matrix1@2') → (kind 'T_' / 'E_' / 'M_' / ..., window name, sheet index)."""
    kind, rest = data_name[:2], data_name[2:]
    name, _, sheet = rest.partition("@")
    try:
        index = int(sheet) - 1 if sheet else 0
    except ValueError:
        index = 0
    return kind, name, index


def _matrix_domains(file):
    """(matrix, sheet index) → the x / y axis ranges of the first 3-D layer that plots it."""
    domains = {}
    for i in range(file.graphCount()):
        for layer in file.graph(i).layers:
            if not layer.is3D():
                continue
            for curve in layer.curves:
                kind, name, index = _split(curve.dataName)
                if kind == "M_":
                    domains.setdefault(
                        (name, index), ((layer.xAxis.min, layer.xAxis.max), (layer.yAxis.min, layer.yAxis.max))
                    )
    return domains


_ONAN = -1.23456789e-300  # liborigin's empty cell


def matrix_sheet(name, sheet, index, domain=None) -> m.MatrixSheet:
    rows, cols = sheet.rowCount, sheet.columnCount
    data = list(sheet.data)
    y2, x2, y1, x1 = list(sheet.coordinates)[:4]
    side = _math.isqrt(len(data))
    if rows > 0 and cols > 0 and len(data) > rows * cols and side * side == len(data):
        # a function matrix (Origin 9: a matrix computed from a formula) holds more values than its size says
        # (8 x 8 for 100 x 100 values): a square of them; and default coordinates (1 to 10): the x / y range of
        # the 3-D graph that plots it, if one does
        rows = cols = side
        if domain:
            (x1, x2), (y1, y2) = domain
    places = sheet.decimalPlaces if sheet.numericDisplayType.name == "DecimalPlaces" else None
    return m.MatrixSheet(
        name=sheet.name,
        index=index,
        rows=rows,
        columns=cols,
        values=[None if v == _ONAN or not _math.isfinite(v) else v for v in data],
        x=(x1, x2),
        y=(y1, y2),
        formula=sheet.command.strip(),
        decimal_places=places,
        width=sheet.width,
        image_view=sheet.view.name == "ImageView",
    )


def _folder(file):
    """The explorer's tree: depth 0 is the root, depth 1 the project's own folder."""
    top, stack = None, []
    for depth, node in file.projectTree():
        if depth < 1:
            continue
        while stack and stack[-1][0] >= depth:
            stack.pop()
        if node.type == ProjectNode.NodeType.Folder:
            folder = m.Folder(
                name=one_line(node.name), created=_time(node.creationDate), modified=_time(node.modificationDate)
            )
            if stack:
                stack[-1][1].items.append(folder)
            else:
                top = folder
            stack.append((depth, folder))
        elif stack:
            stack[-1][1].items.append(node.name)
    return top or m.Folder(name="")


def _name(enum, value):
    """An Origin enum value's name; a value liborigin does not know: its number."""
    try:
        return enum(value).name
    except ValueError:
        return str(value)


def _rect(r):
    return m.Rect(r.left, r.top, r.right, r.bottom) if r.isValid() else None


def color(c) -> m.Color:
    kind = c.type.name.rstrip("_").lower()
    return m.Color(
        kind=kind, hex=(c.hex() or None) if kind in ("regular", "custom") else None, regular=c.regular, start=c.starting
    )


def _palette(index):
    """A bare palette index (axis, tick and grid colors) as #rrggbb; out of the palette (247 ...): None."""
    try:
        r, g, b = palette_rgb(index)
        return f"#{r:02x}{g:02x}{b:02x}"
    except (ValueError, TypeError):
        return None


def text(box, layer=None, file=None) -> m.Text:
    """A text label; its %(...) references to the layer's curves resolved in the plain form."""
    return m.Text(
        markup=box.text,
        plain=text_to_plain(box.text, layer, file),
        html=text_to_html(box.text),
        shown=bool(box.shown),
        font_size=box.fontSize,
        color=color(box.color),
        rotation=box.rotation,
        border=box.borderType.name,
        rect=_rect(box.clientRect),
    )


def _axis_label(label, layer, file):
    return m.Text(
        markup=label.text,
        plain=text_to_plain(label.text, layer, file),
        html=text_to_html(label.text),
        shown=bool(label.shown),
        font_size=label.fontSize,
    )


def axis(a, layer, file) -> m.Axis:
    def grid(g):
        return m.Grid(hidden=bool(g.hidden), color=_palette(g.color), style=g.style, width=g.width)

    sides = [
        m.AxisSide(
            hidden=bool(f.hidden),
            color=_palette(f.color),
            thickness=f.thickness,
            major_ticks_type=f.majorTicksType,
            minor_ticks_type=f.minorTicksType,
            show_labels=bool(t.showMajorLabels),
            labels_font_size=t.fontSize,
            labels_type=_name(ValueType, t.valueType),
            labels_data=t.dataName,
            labels_column=t.columnName,
            labels_rotation=t.rotation if 0 <= t.rotation < 360 else 0,
            label=_axis_label(f.label, layer, file),
        )
        for f, t in zip(a.formatAxis, a.tickAxis)
    ]
    return m.Axis(
        min=a.min,
        max=a.max,
        step=a.step,
        scale=_name(GraphAxis.Scale, a.scale),
        major_ticks=a.majorTicks,
        minor_ticks=a.minorTicks,
        opposite_line=bool(a.oppositeLine),
        major_grid=grid(a.majorGrid),
        minor_grid=grid(a.minorGrid),
        sides=sides,
    )


def curve(c) -> m.Curve:
    p = c.pie
    return m.Curve(
        type=_name(GraphCurve.Plot, c.type),
        data=c.dataName,
        x_data=c.xDataName,
        x_column=c.xColumnName,
        y_column=c.yColumnName,
        z_column=c.zColumnName,
        hidden=bool(c.hidden),
        line_color=color(c.lineColor),
        line_width=c.lineWidth,
        line_style=c.lineStyle,
        line_connect=_name(GraphCurve.LineConnect, c.lineConnect),
        symbol_shape=c.symbolShape,
        symbol_size=c.symbolSize,
        symbol_color=color(c.symbolColor),
        symbol_interior=c.symbolInterior,
        fill_area=bool(c.fillArea),
        fill_color=color(c.fillAreaColor),
        fill_transparency=c.fillAreaTransparency,
        surface_type=_name(SurfaceProperties.Type, c.surface.type),
        surface_color=color(c.surface.frontColor),
        pie=m.Pie(
            radius=p.radius,
            rotation=p.rotation,
            view_angle=p.viewAngle,
            thickness=p.thickness,
            horizontal_offset=p.horizontalOffset,
            distance=p.distance,
            clockwise=bool(p.clockwiseRotation),
            format_automatic=bool(p.formatAutomatic),
            format_values=bool(p.formatValues),
            format_percentages=bool(p.formatPercentages),
            format_categories=bool(p.formatCategories),
        )
        if c.type == GraphCurve.Plot.Pie.value
        else None,
    )


def layer(lay, file) -> m.Layer:
    return m.Layer(
        rect=_rect(lay.clientRect),
        is_3d=bool(lay.is3D()),
        background=color(lay.backgroundColor),
        border=lay.borderType.name,
        grid_on_top=bool(lay.gridOnTop),
        x_axis=axis(lay.xAxis, lay, file),
        y_axis=axis(lay.yAxis, lay, file),
        z_axis=axis(lay.zAxis, lay, file),
        legend=text(lay.legend, lay, file),
        texts=[text(t, lay, file) for t in lay.texts],
        curves=[curve(c) for c in lay.curves],
    )


def graph(g, file) -> m.Graph:
    return m.Graph(
        window=window(g),
        template=g.templateName,
        width=g.width,
        height=g.height,
        is_3d=bool(g.is3D),
        layers=[layer(lay, file) for lay in g.layers],
    )


def read(source) -> m.Project:
    """The model of an Origin project: `source` is a .opj path or a parsed OriginFile. ValueError when the file
    does not parse."""
    if isinstance(source, OriginFile):
        file, path = source, ""
    else:
        path = str(source)
        file = OriginFile(path)
        if not file.parse():
            raise ValueError(f"{path} could not be parsed")
    project = m.Project(
        source=path,
        origin_version=file.version(),
        folder=_folder(file),
        file=file,
        results_log=file.resultsLogString().replace("\0", "").strip(),
    )
    for i in range(file.spreadCount()):
        s = file.spread(i)
        project.workbooks.append(
            m.Workbook(
                window=window(s),
                kind="worksheet",
                sheets=[m.Sheet(name=s.name, index=0, columns=[column(c) for c in s.columns])],
            )
        )
    for i in range(file.excelCount()):
        book = file.excel(i)
        project.workbooks.append(
            m.Workbook(
                window=window(book),
                kind="workbook",
                sheets=[
                    m.Sheet(name=s.name, index=k, columns=[column(c) for c in s.columns])
                    for k, s in enumerate(book.sheets)
                ],
            )
        )
    domains = _matrix_domains(file)
    for i in range(file.matrixCount()):
        matrix = file.matrix(i)
        project.matrices.append(
            m.Matrix(
                window=window(matrix),
                xy_header=matrix.header.name == "XY",
                sheets=[
                    matrix_sheet(matrix.name, s, k, domains.get((matrix.name, k))) for k, s in enumerate(matrix.sheets)
                ],
            )
        )
    for i in range(file.graphCount()):
        project.graphs.append(graph(file.graph(i), file))
    for i in range(file.noteCount()):
        note = file.note(i)
        project.notes.append(m.Note(window=window(note), text=note.text))
    for i in range(file.functionCount()):
        f = file.function(i)
        project.functions.append(m.Function(name=f.name, formula=f.formula))
    return project
