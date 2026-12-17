"""The project model: an Origin project as plain Python data, with no output format's details. interpret.read()
builds it from a .opj file; writers read it; the writer "json" dumps it.

Text is plain (Origin's markup removed) and fields of one line hold no tabs or line breaks. Times are seconds since
1970 (None: unknown). Cell values: float, str, datetime.datetime (date columns), datetime.time (time columns) or None
(an empty cell).
"""

from dataclasses import dataclass, field

MODEL_VERSION = 1


@dataclass
class Window:
    """What every window has: its name, label, times, state and place."""
    name: str
    label: str = ""                 # one line
    title: str = "Name"             # what its title bar shows: Name, Label or Both
    created: "float | None" = None
    modified: "float | None" = None
    state: str = "normal"           # normal, minimized or maximized
    hidden: bool = False
    frame: "tuple | None" = None    # (x, y, width, height) in Origin's workspace pixels; None: unknown


@dataclass
class Column:
    name: str
    long_name: str = ""
    units: str = ""
    comments: list = field(default_factory=list)   # the comment's lines after long name and units, non-empty
    role: str = "Y"                 # X, Y, Z, XErr, YErr, Label or NONE
    kind: str = "numeric"           # numeric, text, date, time, month or day
    datetime_format: str = ""       # date, time, month and day columns: Qt's pattern (yyyy-MM-dd, HH:mm, MMM, ...)
    values: list = field(default_factory=list)
    width: int = 8                  # in characters
    formula: str = ""               # Origin's syntax


@dataclass
class Sheet:
    name: str
    index: int                      # its place in the book, from 0
    columns: list = field(default_factory=list)


@dataclass
class Workbook:
    """An Origin 7 worksheet (kind "worksheet", one sheet named as the window) or a workbook of sheets."""
    window: Window
    kind: str = "workbook"
    sheets: list = field(default_factory=list)


@dataclass
class MatrixSheet:
    name: str
    index: int
    rows: int
    columns: int
    values: list = field(default_factory=list)     # row by row; float or None; may hold more than rows * columns
    x: tuple = (1.0, 10.0)          # the x of the first and the last column
    y: tuple = (1.0, 10.0)          # the y of the first and the last row
    formula: str = ""
    decimal_places: "int | None" = None   # None: Origin's default display
    width: int = 8                  # column width in characters
    image_view: bool = False        # shown as an image, not as numbers


@dataclass
class Matrix:
    window: Window
    xy_header: bool = False         # the header shows x / y values, not column / row numbers
    sheets: list = field(default_factory=list)


@dataclass
class Note:
    window: Window
    text: str = ""


@dataclass
class Function:
    name: str
    formula: str = ""


@dataclass
class Folder:
    """A folder of the project explorer; items: its folders and the names of its windows, in Origin's order."""
    name: str
    created: "float | None" = None
    modified: "float | None" = None
    items: list = field(default_factory=list)


@dataclass
class Project:
    source: str
    origin_version: float = 0.0
    folder: Folder = None           # the project's own folder (the explorer's top)
    workbooks: list = field(default_factory=list)
    matrices: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    functions: list = field(default_factory=list)
    results_log: str = ""
    file: object = field(default=None, repr=False, compare=False)   # the parsed OriginFile: not part of the model;
    # for what the model does not hold yet (graphs)
