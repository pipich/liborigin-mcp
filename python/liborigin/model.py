"""The project model: an Origin project as plain Python data, with no output format's details. interpret.read()
builds it from a .opj file; writers read it; the writer "json" dumps it.

Text is plain (Origin's markup removed; a Text label keeps it as well) and fields of one line hold no tabs or line
breaks. Times are seconds since 1970 (None: unknown). Cell values: float, str, datetime.datetime (date columns),
datetime.time (time columns) or None (an empty cell).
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
class Rect:
    left: int
    top: int
    right: int
    bottom: int

    @property
    def width(self):
        return self.right - self.left

    @property
    def height(self):
        return self.bottom - self.top


@dataclass
class Color:
    """An Origin color: kind none, automatic, regular (a palette color), custom (any RGB), increment (from the
    palette color `start`, one further for each curve), indexing, rgb or mapping (by data)."""
    kind: str = "none"
    hex: "str | None" = None        # regular and custom: #rrggbb
    regular: int = 0                # the palette index of a regular color
    start: int = 0                  # the first palette index of an incrementing color

    def rgb(self, index=0):
        """#rrggbb of a color at the curve place `index` of its layer: regular and custom as they are, automatic and
        incrementing the palette color of the place (Origin's order: black, red, green, blue, ...); None for the
        others."""
        if self.kind in ("regular", "custom"):
            return self.hex
        if self.kind in ("increment", "automatic"):
            from . import palette_rgb
            r, g, b = palette_rgb(((self.start if self.kind == "increment" else 0) + index) % 24)
            return f"#{r:02x}{g:02x}{b:02x}"
        return None


@dataclass
class Text:
    """A text label: Origin's text (`markup`, its \\b(), \\+(), %(...) references) and its plain and HTML forms."""
    markup: str = ""
    plain: str = ""
    html: str = ""
    shown: bool = True
    font_size: int = 0              # Origin's: twice the points (its default 22); 0: unknown
    color: Color = field(default_factory=Color)
    rotation: int = 0               # degrees
    border: str = "None_"           # None_, BlackLine, Shadow, DarkMarble, WhiteOut or BlackOut
    rect: "Rect | None" = None      # its place on the page


@dataclass
class Grid:
    hidden: bool = True
    color: "str | None" = None      # #rrggbb; None: not of the palette
    style: int = 0                  # Origin's line style
    width: float = 0.0


@dataclass
class AxisSide:
    """One side of an axis (bottom / left: 0, top / right: 1): its line, ticks, numbers and title."""
    hidden: bool = False
    color: "str | None" = None
    thickness: float = 1.0
    major_ticks_type: int = 0       # Origin's tick direction
    minor_ticks_type: int = 0
    show_labels: bool = True        # the numbers
    labels_font_size: int = 0
    labels_type: str = "Numeric"    # the numbers' kind (liborigin ValueType): Text, Day, Month, ...
    labels_data: str = ""           # Text: the data ('T_<table>') of the column with the labels
    labels_column: str = ""
    labels_rotation: int = 0        # degrees counterclockwise, 0 to 359 (other values liborigin reads: 0)
    label: Text = field(default_factory=Text)   # the title


@dataclass
class Axis:
    min: float = 0.0
    max: float = 1.0
    step: float = 0.0
    # Linear, Log10, Ln, Log2, Reciprocal, OffsetReciprocal, Probability, Probit or Logit
    scale: str = "Linear"
    major_ticks: int = 0
    minor_ticks: int = 0
    opposite_line: bool = False
    major_grid: Grid = field(default_factory=Grid)
    minor_grid: Grid = field(default_factory=Grid)
    sides: list = field(default_factory=list)   # [AxisSide bottom / left, AxisSide top / right]


@dataclass
class Pie:
    radius: int = 0                 # % of the layer
    rotation: int = 0               # degrees from 3 o'clock
    view_angle: int = 0
    thickness: int = 0
    horizontal_offset: int = 0
    distance: int = 0               # of the labels from the edge
    clockwise: bool = False
    format_automatic: bool = False
    format_values: bool = False
    format_percentages: bool = False
    format_categories: bool = False


@dataclass
class Curve:
    """A curve: its data ('T_<worksheet>', 'E_<workbook>@<sheet from 1>', 'M_<matrix>@<sheet>', 'F_<function>')
    and columns, and its look. `type`: Origin's plot type (Line, Scatter, Column, Pie, Surface3D, ...)."""
    type: str
    data: str = ""
    x_data: str = ""                # the data of the X column, when not `data`
    x_column: str = ""
    y_column: str = ""
    z_column: str = ""
    hidden: bool = False
    line_color: Color = field(default_factory=Color)
    line_width: float = 1.0
    line_style: int = 0             # Origin's line style
    line_connect: str = "Straight"  # NoLine, Straight, Spline, BSpline, Bezier, StepHorizontal, ...
    symbol_shape: int = 0           # Origin's symbol shape
    symbol_size: float = 0.0
    symbol_color: Color = field(default_factory=Color)
    symbol_interior: int = 0        # Origin's: 0 solid
    fill_area: bool = False
    fill_color: Color = field(default_factory=Color)
    fill_transparency: int = 0      # %
    surface_type: str = "ColorMap3D"   # 3-D: ColorMap3D, ColorFill, WireFrame or Bars
    surface_color: Color = field(default_factory=Color)   # 3-D: the front color of a surface
    pie: "Pie | None" = None


@dataclass
class Layer:
    rect: "Rect | None" = None      # its frame on the page
    is_3d: bool = False
    background: Color = field(default_factory=Color)
    border: str = "None_"
    grid_on_top: bool = False
    x_axis: Axis = field(default_factory=Axis)
    y_axis: Axis = field(default_factory=Axis)
    z_axis: Axis = field(default_factory=Axis)
    legend: Text = field(default_factory=Text)
    texts: list = field(default_factory=list)
    curves: list = field(default_factory=list)


@dataclass
class Graph:
    window: Window
    template: str = ""              # Origin's template ('LINE', 'WATER3D', 'TERNARY', ...)
    width: int = 0                  # the page's size
    height: int = 0
    is_3d: bool = False
    layers: list = field(default_factory=list)


@dataclass
class Project:
    source: str
    origin_version: float = 0.0
    folder: Folder = None           # the project's own folder (the explorer's top)
    workbooks: list = field(default_factory=list)
    matrices: list = field(default_factory=list)
    graphs: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    functions: list = field(default_factory=list)
    results_log: str = ""
    file: object = field(default=None, repr=False, compare=False)   # the parsed OriginFile: not part of the model
