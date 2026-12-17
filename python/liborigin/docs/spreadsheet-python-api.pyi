"""liborigin: liborigin bindings (import liborigin).

Rules:
- sheet = f.spread(i): sheet.name, sheet.columns (a list of SpreadColumn), sheet.maxRows. A workbook f.excel(i) has sheets: book.sheets[k] is a SpreadSheet with its own columns.
- column.values() is the column as a Python list: float for a number, str for text, None for an empty cell. Strip the empty cells before arithmetic: [v for v in column.values() if v is not None].
- column.numRows and sheet.maxRows are the rows Origin allocated, not the rows with data: count the data from values().
- column.name is the short name ('A', 'B'), column.comment the comment, column.type its designation: liborigin.SpreadColumn.X, Y, Z, XErr, YErr, Label or NONE. column.dataset_name is '<Sheet>_<Column>', the name graph curves use.
- column.data is the raw list of Variant cells: cell.type is liborigin.Variant.V_DOUBLE or V_STRING, cell.value() the float or str. values() is simpler.
- column.valueType is a liborigin.ValueType (Numeric, Text, TextNumeric, Time, Date, ...); numericDisplayType, decimalPlaces and significantDigits are the display format.
- liborigin.ONAN is the raw number Origin stores for an empty cell; values() already turns it into None.
- For numpy: numpy.array([v if v is not None else numpy.nan for v in column.values()], dtype=float).
- Date and Time columns (column.valueType liborigin.ValueType.Date / Time) hold numbers: column.datetimes() converts the cells to datetime / time (None stays None); liborigin.origin_datetime(v) and origin_time(v) convert one value (Origin's date value is the Julian day number minus 0.5).
- liborigin.qt_datetime_format(column) is a Date / Time / Month / Day column's display format as a Qt format string ('dd.MM.yyyy HH:mm'); '' for numeric and text columns.

Example:
    f = liborigin.OriginFile(str(EXAMPLES / 'data+graph-7.0.opj'))
    f.parse()
    sheet = f.spread(0)
    for column in sheet.columns:
        data = [v for v in column.values() if v is not None]
        print(sheet.name, column.name, column.type.name, len(data), 'rows', 'sum', sum(data))
"""
import enum
from typing import Sequence, List

class ValueType(enum.Enum):
    Numeric = 0
    Text = 1
    Time = 2
    Date = 3
    Month = 4
    Day = 5
    ColumnHeading = 6
    TickIndexedDataset = 7
    TextNumeric = 9
    Categorical = 10

class NumericFormat(enum.Enum):
    Decimal = 0
    Scientific = 1
    Engineering = 2
    DecimalWithMarks = 3

class TimeFormat(enum.Enum):
    TIME_HH_MM = 0
    TIME_HH = 1
    TIME_HH_MM_SS = 2
    TIME_HH_MM_SS_ZZ = 3
    TIME_HH_AP = 4
    TIME_HH_MM_AP = 5
    TIME_MM_SS = 6
    TIME_MM_SS_ZZ = 7
    TIME_HHMM = 8
    TIME_HHMMSS = 9
    TIME_HH_MM_SS_ZZZ = 10

class DateFormat(enum.Enum):
    DATE_DD_MM_YYYY = -128
    DATE_DD_MM_YYYY_HH_MM = -119
    DATE_DD_MM_YYYY_HH_MM_SS = -118
    DATE_DDMMYYYY = 0
    DATE_Y = 1
    DATE_MMM_D = 2
    DATE_M_D = 3
    DATE_D = 4
    DATE_DDD = 5
    DATE_DAY_LETTER = 6
    DATE_YYYY = 7
    DATE_YY = 8
    DATE_DDMMYYYY_HH_MM = 9
    DATE_DDMMYYYY_HH_MM_SS = 10
    DATE_YYMMDD = 11
    DATE_YYMMDD_HH_MM = 12
    DATE_YYMMDD_HH_MM_SS = 13
    DATE_YYMMDD_HHMM = 14
    DATE_YYMMDD_HHMMSS = 15
    DATE_MMM = 16
    DATE_MONTH_LETTER = 17
    DATE_Q = 18
    DATE_M_D_YYYY = 19
    DATE_HH_MM_SS_ZZZZ = 20

class MonthFormat(enum.Enum):
    MONTH_MMM = 0
    MONTH_MMMM = 1
    MONTH_LETTER = 2

class DayOfWeekFormat(enum.Enum):
    DAY_DDD = 0
    DAY_DDDD = 1
    DAY_LETTER = 2

class NumericDisplayType(enum.Enum):
    DefaultDecimalDigits = 0
    DecimalPlaces = 1
    SignificantDigits = 2

def qt_datetime_format(column: SpreadColumn) -> str: ...  # The display format of a Date, Time, Month or Day column as a Qt date/time format string (what QDateTime::toString and QtiSAS take, e.g. "dd.MM.yyyy HH:mm"); "" for numeric and text columns.

def origin_datetime(value: float) -> datetime.datetime: ...  # An Origin date value (a Date column's cell: the Julian day number minus 0.5, Origin's default date system) as a datetime; the fraction is the time of day.

def origin_time(value: float) -> datetime.time: ...  # An Origin time value (a Time column's cell: a fraction of a day) as a time of day (whole days dropped).

class SpreadSheet(Window):
    maxRows: int
    loose: bool
    sheets: int
    columns: list[SpreadColumn]
    def __init__(self, name: str = "") -> None: ...

class Excel(Window):
    maxRows: int
    loose: bool
    sheets: list[SpreadSheet]
    def __init__(self, name: str = "", label: str = "", maxRows: int = 0, hidden: bool = False, loose: bool = True) -> None: ...

class SpreadColumn:
    class ColumnType(enum.Enum):
        X = 0
        Y = 1
        Z = 2
        XErr = 3
        YErr = 4
        Label = 5
        NONE = 6
    name: str
    dataset_name: str
    type: SpreadColumn.ColumnType
    valueType: ValueType
    valueTypeSpecification: int
    significantDigits: int
    decimalPlaces: int
    numericDisplayType: NumericDisplayType
    command: str
    comment: str
    width: int
    index: int
    colIndex: int
    sheet: int
    numRows: int
    beginRow: int
    endRow: int
    data: list[Variant]
    def __init__(self, name: str = "", index: int = 0) -> None: ...
    def values(self) -> list[float | str | None]: ...
    def datetimes(self) -> list[datetime.datetime | datetime.time | str | None]: ...

class Variant:
    class vtype(enum.Enum):
        V_DOUBLE = 0
        V_STRING = 1
    def __init__(self) -> None: ...
    def __init__(self, d: float) -> None: ...
    def __init__(self, s: str) -> None: ...
    def type(self) -> Variant.vtype: ...
    def as_double(self) -> float: ...
    def as_string(self) -> str: ...
    def __lt__(self, v: Variant) -> bool: ...
    def value(self) -> float | str: ...
