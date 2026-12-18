# **************************************************************************** #
# Project: liborigin-mcp
# License: GNU GPL Version 3 (see LICENSE)
# Copyright (C) by the authors:
#     2026 Vitaliy Pipich <v.pipich@fz-juelich.de>
# Description: the package: liborigin's classes and the helpers (text markup, colors, dates)
# **************************************************************************** #
"""liborigin: read OriginLab project files (.opj) — the liborigin library's classes (pybind11) and helpers;
liborigin.opj_to_qti converts a project into a QtiSAS project."""

# liborigin-mcp's Python helpers: Origin's text markup, palette colors, date/time display formats and date
# values. The markup, palette and format tables follow QtiPlot's Origin import (importOPJ.cpp, GPL-2.0-or-later,
# Ion Vasilief and Alex Kargovsky), with nested tags parsed properly and \g(...) turned into Unicode Greek letters
# instead of the Windows Symbol font.
import datetime as _datetime
import html as _html
import re as _re

from ._liborigin import *  # noqa: F401,F403

# Origin's regular colors: index = liborigin.Color.RegularColor value (Black = 0 ... DarkGray = 23)
_PALETTE = (
    (0, 0, 0),
    (255, 0, 0),
    (0, 255, 0),
    (0, 0, 255),
    (0, 255, 255),
    (255, 0, 255),
    (255, 255, 0),
    (128, 128, 0),
    (0, 0, 128),
    (128, 0, 128),
    (128, 0, 0),
    (0, 128, 0),
    (0, 128, 128),
    (0, 0, 160),
    (255, 128, 0),
    (128, 0, 255),
    (255, 0, 128),
    (255, 255, 255),
    (192, 192, 192),
    (128, 128, 128),
    (255, 255, 128),
    (128, 255, 255),
    (255, 128, 255),
    (64, 64, 64),
)

# \g(...): the Symbol font's Latin-to-Greek layout
_GREEK = dict(
    zip("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz", "ΑΒΧΔΕΦΓΗΙϑΚΛΜΝΟΠΘΡΣΤΥςΩΞΨΖαβχδεφγηιϕκλμνοπθρστυϖωξψζ")
)

_DATE_FORMATS = {
    "DATE_DD_MM_YYYY": "dd/MM/yyyy",
    "DATE_DDMMYYYY": "dd.MM.yyyy",
    "DATE_Y": "d MMMM yyyy",
    "DATE_MMM_D": "MMM d",
    "DATE_M_D": "M/d",
    "DATE_D": "d",
    "DATE_DDD": "ddd",
    "DATE_DAY_LETTER": "ddd",
    "DATE_YYYY": "yyyy",
    "DATE_YY": "yy",
    "DATE_DDMMYYYY_HH_MM": "dd.MM.yyyy HH:mm",
    "DATE_DD_MM_YYYY_HH_MM": "dd.MM.yyyy HH:mm",
    "DATE_DDMMYYYY_HH_MM_SS": "dd.MM.yyyy HH:mm:ss",
    "DATE_DD_MM_YYYY_HH_MM_SS": "dd.MM.yyyy HH:mm:ss",
    "DATE_YYMMDD": "yyMMdd",
    "DATE_YYMMDD_HH_MM": "yyMMdd HH:mm",
    "DATE_YYMMDD_HH_MM_SS": "yyMMdd HH:mm:ss",
    "DATE_YYMMDD_HHMM": "yyMMdd HHmm",
    "DATE_YYMMDD_HHMMSS": "yyMMdd HHmmss",
    "DATE_MMM": "MMM",
    "DATE_MONTH_LETTER": "MMM",
    "DATE_M_D_YYYY": "M-d-yyyy",
    "DATE_HH_MM_SS_ZZZZ": "HH:mm:ss.zzz",
}
_TIME_FORMATS = {
    "TIME_HH_MM": "HH:mm",
    "TIME_HH": "HH",
    "TIME_HH_MM_SS": "HH:mm:ss",
    "TIME_HH_MM_SS_ZZ": "HH:mm:ss.zzz",
    "TIME_HH_AP": "hh ap",
    "TIME_HH_MM_AP": "hh:mm ap",
    "TIME_MM_SS": "mm:ss",
    "TIME_MM_SS_ZZ": "mm:ss.zzz",
    "TIME_HHMM": "HHmm",
    "TIME_HHMMSS": "HHmmss",
    "TIME_HH_MM_SS_ZZZ": "HH:mm:ss.zzz",
}
_MONTH_FORMATS = {0: "MMM", 1: "MMMM", 2: "M"}
_DAY_FORMATS = {0: "ddd", 1: "dddd", 2: "d"}

# Origin's date value: the Julian day number minus 0.5 (0 = midnight, 1 January 4713 BC); time: a fraction of a day
_UNIX_EPOCH = 2440587.0


def palette_rgb(index: int) -> tuple[int, int, int]:
    """The RGB of Origin's regular color `index` (0-23, a liborigin.Color.RegularColor value: Black = 0, Red = 1,
    Green = 2, Blue = 3, ...); ValueError outside the palette."""
    index = int(index)
    if not 0 <= index < len(_PALETTE):
        raise ValueError(f"{index} is not one of Origin's 24 regular colors (0-23)")
    return _PALETTE[index]


def _color_rgb(self) -> tuple[int, int, int] | None:
    """The color as (r, g, b): a Regular color from Origin's palette, a Custom one (an RGB value the user picked)
    as stored, an Increment one as its starting palette color. None when there is no single color: None_,
    Automatic, and the colors taken per data point from the column number color.column (Indexing: palette
    indices, Mapping: a color map, RGB: RGB values)."""
    kind = self.type
    if kind == Color.Custom:
        return tuple(self.custom)
    if kind == Color.Regular:
        index = int(self.regular)
    elif kind == Color.Increment:
        index = int(self.starting)
    else:
        return None
    return _PALETTE[index] if 0 <= index < len(_PALETTE) else None


def _color_hex(self) -> str | None:
    """The color as "#rrggbb" (what Qt and HTML take), or None like rgb()."""
    rgb = self.rgb()
    return None if rgb is None else "#%02x%02x%02x" % rgb


Color.rgb = _color_rgb
Color.hex = _color_hex


def _closing(text, start):
    """The index of the ')' that closes the '(' at text[start], or -1."""
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "(":
            depth += 1
        elif text[i] == ")":
            depth -= 1
            if depth == 0:
                return i
    return -1


_TAG = _re.compile(r"\\\s*(l|b|i|u|g|\+|-|=|f:[^(]*|c\d+|p\d+|\(a?\d+\))\s*", _re.IGNORECASE)


def _markup(text, html, legend):
    """Origin's text markup to HTML (html=True) or plain text; legend(n) replaces \\l(n) (None: kept)."""
    out, i = [], 0
    while i < len(text):
        match = _TAG.match(text, i) if text[i] == "\\" else None
        if not match:
            j = text.find("\\", i + 1)
            j = len(text) if j < 0 else j
            out.append(_html.escape(text[i:j], quote=False) if html else text[i:j])
            i = j
            continue
        tag = match.group(1)
        if tag.startswith("("):  # \(176), \(a197): a character code (ANSI below 256)
            code = int(tag[1:-1].lstrip("aA"))
            out.append(bytes([code]).decode("cp1252", "replace") if code < 256 else chr(code))
            i = match.end()
            continue
        if match.end() >= len(text) or text[match.end()] != "(":
            out.append(text[i : match.end()])
            i = match.end()
            continue
        end = _closing(text, match.end())
        if end < 0:
            out.append(text[i:])
            break
        inner = text[match.end() + 1 : end]
        key = tag[0].lower()
        if key == "l":  # \l(n): the legend symbol of curve n
            out.append(legend(inner) if legend else f"\\l({inner})")
        elif key == "g":
            out.append("".join(_GREEK.get(c, c) for c in _markup(inner, html, legend)))
        elif key == "=":  # \=(sub,sup): a subscript and a superscript, one above the other
            depth, cut = 0, len(inner)
            for k, ch in enumerate(inner):
                depth += (ch == "(") - (ch == ")")
                if ch == "," and depth == 0:
                    cut = k
                    break
            low, high = _markup(inner[:cut], html, legend), _markup(inner[cut + 1 :], html, legend)
            out.append(f"<sub>{low}</sub><sup>{high}</sup>" if html else f"{low} {high}".strip())
        else:
            body = _markup(inner, html, legend)
            if not html or key == "p":  # \p150(...): a font size, dropped
                out.append(body)
            elif key == "f":
                out.append(f'<font face="{_html.escape(tag[2:].strip())}">{body}</font>')
            elif key == "c":
                index = int(tag[1:]) - 1
                color = "#%02x%02x%02x" % _PALETTE[index] if 0 <= index < len(_PALETTE) else None
                out.append(f'<font color="{color}">{body}</font>' if color else body)
            else:
                html_tag = {"b": "b", "i": "i", "u": "u", "+": "sup", "-": "sub"}[key]
                out.append(f"<{html_tag}>{body}</{html_tag}>")
        i = end + 1
    return "".join(out)


def text_to_html(text: str) -> str:
    """Origin's text markup (axis titles, legends, text labels) as Qt rich text: \\b() bold, \\i() italic,
    \\u() underline, \\+() superscript, \\-() subscript, \\f:Font() font, \\c2() palette color, \\g() Greek
    letters, \\(176) a character code; lines joined with <br>. \\l(n) and %(...) are kept: QtiSAS legends use the
    same syntax."""
    return "<br>".join(_markup(line, True, None) for line in text.strip().split("\n"))


def _long_name(comment: str) -> str:
    """A column's long name: the first line of its comment, without the storage Origin 9+ may append to it
    ('FE200-SIZE@${[0|4|TREE|...]}<UserInfo ...>' → 'FE200-SIZE')."""
    lines = (comment or "").replace("\r\n", "\n").split("\n")
    return lines[0].split("@${", 1)[0].strip() if lines else ""


def _column_label(file, sheet_name, column_name):
    """A column's long name (the first line of its comment) or its name, looked up in `file` when given."""
    if file is not None:
        for kind in ("spread", "excel"):
            for i in range(getattr(file, kind + "Count")()):
                window = getattr(file, kind)(i)
                if window.name != sheet_name:
                    continue
                sheets = window.sheets if kind == "excel" else [window]
                for sheet in sheets:
                    for column in sheet.columns:
                        if column.name == column_name:
                            label = _long_name(column.comment)
                            return label or column_name
    return column_name


def text_to_plain(text: str, layer: "GraphLayer | None" = None, file: "OriginFile | None" = None) -> str:
    """Origin's text markup as plain text: tags removed, \\g() as Greek letters, \\(176) as the character, \\l(n)
    (a legend symbol) dropped. With the graph `layer`, %(n) becomes curve n's Y column and %(?X) / %(?Y) the first
    curve's X / Y column; with the `file` too, a column's long name (first comment line) instead of its short name.
    Other %(...) stay as they are."""
    plain = "\n".join(_markup(line, False, lambda n: "").strip() for line in text.strip().split("\n"))
    curves = list(layer.curves) if layer is not None else []

    def column(curve, which):
        name = getattr(curve, which + "ColumnName")
        return _column_label(file, curve.dataName[2:], name) if name else ""

    def substitute(match):
        key = match.group(1).strip()
        if key.upper() in ("?X", "?Y") and curves:
            return column(curves[0], key[1].lower()) or match.group(0)
        if key.isdigit() and 1 <= int(key) <= len(curves):
            return column(curves[int(key) - 1], "y") or match.group(0)
        return match.group(0)

    return _re.sub(r"%\(([^)]*)\)", substitute, plain) if curves else plain


def qt_datetime_format(column: "SpreadColumn") -> str:
    """The display format of a Date, Time, Month or Day column as a Qt date/time format string (what
    QDateTime::toString and QtiSAS take, e.g. "dd.MM.yyyy HH:mm"); "" for numeric and text columns."""
    kind, spec = column.valueType, column.valueTypeSpecification
    try:
        if kind == ValueType.Date:
            return _DATE_FORMATS.get(DateFormat(spec).name, "dd.MM.yyyy")
        if kind == ValueType.Time:
            return _TIME_FORMATS.get(TimeFormat(spec).name, "HH:mm:ss")
    except ValueError:
        return "dd.MM.yyyy" if kind == ValueType.Date else "HH:mm:ss"
    if kind == ValueType.Month:
        return _MONTH_FORMATS.get(spec, "MMM")
    if kind == ValueType.Day:
        return _DAY_FORMATS.get(spec, "ddd")
    return ""


def origin_datetime(value: float) -> "datetime.datetime":
    """An Origin date value (a Date column's cell: the Julian day number minus 0.5, Origin's default date system)
    as a datetime; the fraction is the time of day."""
    return _datetime.datetime(1970, 1, 1) + _datetime.timedelta(days=float(value) - _UNIX_EPOCH)


def origin_time(value: float) -> "datetime.time":
    """An Origin time value (a Time column's cell: a fraction of a day) as a time of day (whole days dropped)."""
    seconds = round((float(value) % 1.0) * 86400.0, 6)
    return (_datetime.datetime(1970, 1, 1) + _datetime.timedelta(seconds=seconds)).time()


def _column_datetimes(self) -> "list[datetime.datetime | datetime.time | str | None]":
    """The cells of a Date column as datetime, of a Time column as time (None for an empty cell); ValueError for
    other columns."""
    if self.valueType == ValueType.Date:
        convert = origin_datetime
    elif self.valueType == ValueType.Time:
        convert = origin_time
    else:
        raise ValueError(f"column {self.name} is {self.valueType.name}, not Date or Time")
    return [convert(v) if isinstance(v, float) else v for v in self.values()]


SpreadColumn.datetimes = _column_datetimes


# Origin project → other formats (export/; from a terminal: origin-convert file.opj -f qti, or opj2qti file.opj)
from .export import convert, formats  # noqa: E402
from .export.qti import opj_to_qti  # noqa: E402
