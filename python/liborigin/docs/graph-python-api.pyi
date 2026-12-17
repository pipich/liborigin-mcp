"""liborigin: liborigin bindings (import liborigin).

Rules:
- g = f.graph(i): g.name, g.layers (a list of GraphLayer), g.width, g.height, g.is3D.
- layer.curves is a list of GraphCurve: curve.dataName is 'T_<Sheet>' for a spreadsheet ('M_<Matrix>' for a matrix), curve.xColumnName / yColumnName / zColumnName the plotted columns. The sheet is curve.dataName[2:].
- curve.type is an int: compare it with liborigin.GraphCurve.Line, Scatter, LineSymbol, Column, Bar, Area, ... or name it with liborigin.GraphCurve.Plot(curve.type).name.
- Curve style: lineStyle (an int: GraphCurve.LineStyle(curve.lineStyle).name), lineWidth, lineColor, symbolShape, symbolSize, symbolColor, fillArea.
- layer.xAxis, yAxis, zAxis are GraphAxis: min, max, step, scale. scale is an int: compare it with liborigin.GraphAxis.Linear, Log10, Ln, Log2, Reciprocal, Probability, ... or name it with liborigin.GraphAxis.Scale(axis.scale).name.
- axis.formatAxis and axis.tickAxis are lists of 2 (the bottom/left and the top/right side): formatAxis[k].label.text is the axis title, hidden whether that side is drawn; axis.majorGrid / minorGrid are GraphGrid (hidden, color, style, width).
- Texts (axis titles formatAxis[k].label.text, layer.legend.text, layer.texts[i].text) are in Origin's markup: liborigin.text_to_plain(text, layer, f) gives the readable text — tags removed, Greek letters and character codes converted, %(1) / %(?X) / %(?Y) replaced by the plotted columns (long names with f). liborigin.text_to_html(text) gives Qt rich text and keeps the legend codes.
- A Color (curve.lineColor, symbolColor, layer.backgroundColor, a TextBox's color) has color.rgb() -> (r, g, b) and color.hex() -> '#rrggbb'. color.type: liborigin.Color.Regular (Origin's palette), Color.Custom (an RGB color the user picked: a 'custom' or 'RGB' color in Origin's dialogs is this type), Color.Increment (successive palette colors per curve), Color.Automatic / None_ (rgb() None), and Color.Indexing / Mapping / RGB: colors per data point taken from column number color.column (rgb() None) — test color.type == liborigin.Color.Custom for a custom color, not Color.RGB.
- Some colors are a bare palette index (an int): GraphAxisFormat.color, GraphAxisTick.color, GraphGrid.color — liborigin.palette_rgb(index) gives the RGB (index 247 means: the axis's own color).

Example:
    f = liborigin.OriginFile(str(EXAMPLES / 'reciprocal-scale-x.opj'))
    f.parse()
    g = f.graph(0)
    for layer in g.layers:
        x, y = layer.xAxis, layer.yAxis
        print(g.name, 'x', x.min, x.max, liborigin.GraphAxis.Scale(x.scale).name, 'y', y.min, y.max, liborigin.GraphAxis.Scale(y.scale).name)
        for curve in layer.curves:
            print('  ', liborigin.GraphCurve.Plot(curve.type).name, curve.dataName[2:], curve.xColumnName, curve.yColumnName, curve.lineWidth)
        title = liborigin.text_to_plain(layer.xAxis.formatAxis[0].label.text, layer, f)
        print('x title', repr(title), 'curve colors', [c.lineColor.hex() for c in layer.curves])
"""
import enum
from typing import Sequence, List

def text_to_plain(text: str, layer: GraphLayer | None=None, file: OriginFile | None=None) -> str: ...  # Origin's text markup as plain text: tags removed, \g() as Greek letters, \(176) as the character, \l(n) (a legend symbol) dropped. With the graph `layer`, %(n) becomes curve n's Y column and %(?X) / %(?Y) the first curve's X / Y column; with the `file` too, a column's long name (first comment line) instead of its short name. Other %(...) stay as they are.

def text_to_html(text: str) -> str: ...  # Origin's text markup (axis titles, legends, text labels) as Qt rich text: \b() bold, \i() italic, \u() underline, \+() superscript, \-() subscript, \f:Font() font, \c2() palette color, \g() Greek letters, \(176) a character code; lines joined with <br>. \l(n) and %(...) are kept: QtiSAS legends use the same syntax.

def palette_rgb(index: int) -> tuple[int, int, int]: ...  # The RGB of Origin's regular color `index` (0-23, a liborigin.Color.RegularColor value: Black = 0, Red = 1, Green = 2, Blue = 3, ...); ValueError outside the palette.

class Graph(Window):
    layers: list[GraphLayer]
    width: int
    height: int
    is3D: bool
    isLayout: bool
    connectMissingData: bool
    templateName: str
    def __init__(self, name: str = "") -> None: ...

class GraphLayer:
    clientRect: Rect
    legend: TextBox
    backgroundColor: Color
    borderType: BorderType
    xAxis: GraphAxis
    yAxis: GraphAxis
    zAxis: GraphAxis
    xAxisBreak: GraphAxisBreak
    yAxisBreak: GraphAxisBreak
    zAxisBreak: GraphAxisBreak
    histogramBin: float
    histogramBegin: float
    histogramEnd: float
    percentile: PercentileProperties
    colorScale: ColorScale
    colorMap: ColorMap
    texts: list[TextBox]
    pieTexts: list[TextBox]
    lines: list[Line]
    figures: list[Figure]
    bitmaps: list[Bitmap]
    curves: list[GraphCurve]
    xAngle: float
    yAngle: float
    zAngle: float
    xLength: float
    yLength: float
    zLength: float
    imageProfileTool: int
    vLine: float
    hLine: float
    isWaterfall: bool
    xOffset: int
    yOffset: int
    gridOnTop: bool
    exchangedAxes: bool
    isXYY3D: bool
    orthographic3D: bool
    def __init__(self) -> None: ...
    def is3D(self) -> bool: ...

class GraphCurve:
    class Plot(enum.Enum):
        Scatter3D = 101
        Surface3D = 103
        Vector3D = 183
        ScatterAndErrorBar3D = 184
        TernaryContour = 185
        PolarXrYTheta = 186
        SmithChart = 191
        Polar = 192
        BubbleIndexed = 193
        BubbleColorMapped = 194
        Line = 200
        Scatter = 201
        LineSymbol = 202
        Column = 203
        Area = 204
        HiLoClose = 205
        Box = 206
        ColumnFloat = 207
        Vector = 208
        PlotDot = 209
        Wall3D = 210
        Ribbon3D = 211
        Bar3D = 212
        ColumnStack = 213
        AreaStack = 214
        Bar = 215
        BarStack = 216
        FlowVector = 218
        Histogram = 219
        MatrixImage = 220
        Pie = 225
        Contour = 226
        Unknown = 230
        ErrorBar = 231
        TextPlot = 232
        XErrorBar = 233
        SurfaceColorMap = 236
        SurfaceColorFill = 237
        SurfaceWireframe = 238
        SurfaceBars = 239
        Line3D = 240
        Text3D = 241
        Mesh3D = 242
        XYZContour = 243
        XYZTriangular = 245
        LineSeries = 246
        YErrorBar = 254
        XYErrorBar = 255
    class LineStyle(enum.Enum):
        Solid = 0
        Dash = 1
        Dot = 2
        DashDot = 3
        DashDotDot = 4
        ShortDash = 5
        ShortDot = 6
        ShortDashDot = 7
    class LineConnect(enum.Enum):
        NoLine = 0
        Straight = 1
        TwoPointSegment = 2
        ThreePointSegment = 3
        BSpline = 8
        Spline = 9
        StepHorizontal = 11
        StepVertical = 12
        StepHCenter = 13
        StepVCenter = 14
        Bezier = 15
    hidden: bool
    type: int
    dataName: str
    xDataName: str
    xColumnName: str
    yColumnName: str
    zColumnName: str
    lineColor: Color
    lineTransparency: int
    lineStyle: int
    lineConnect: int
    boxWidth: int
    lineWidth: float
    fillArea: bool
    fillAreaType: int
    fillAreaPattern: int
    fillAreaColor: Color
    fillAreaTransparency: int
    fillAreaWithLineTransparency: bool
    fillAreaPatternColor: Color
    fillAreaPatternWidth: float
    fillAreaPatternBorderStyle: int
    fillAreaPatternBorderColor: Color
    fillAreaPatternBorderWidth: float
    symbolInterior: int
    symbolShape: int
    symbolColor: Color
    symbolFillColor: Color
    symbolFillTransparency: int
    symbolSize: float
    symbolThickness: int
    pointOffset: int
    connectSymbols: bool
    pie: PieProperties
    vector: VectorProperties
    text: TextProperties
    surface: SurfaceProperties
    colorMap: ColorMap
    def __init__(self) -> None: ...

class GraphAxis:
    class AxisPosition(enum.Enum):
        Left = 0
        Bottom = 1
        Right = 2
        Top = 3
        Front = 4
        Back = 5
    class Scale(enum.Enum):
        Linear = 0
        Log10 = 1
        Probability = 2
        Probit = 3
        Reciprocal = 4
        OffsetReciprocal = 5
        Logit = 6
        Ln = 7
        Log2 = 8
    position: GraphAxis.AxisPosition
    zeroLine: bool
    oppositeLine: bool
    min: float
    max: float
    step: float
    anchor: float
    majorTicks: int
    minorTicks: int
    scale: int
    majorGrid: GraphGrid
    minorGrid: GraphGrid
    formatAxis: list[GraphAxisFormat]
    tickAxis: list[GraphAxisTick]
    def __init__(self) -> None: ...

class GraphAxisFormat:
    hidden: bool
    color: int
    thickness: float
    majorTickLength: float
    majorTicksType: int
    minorTicksType: int
    axisPosition: int
    axisPositionValue: float
    label: TextBox
    prefix: str
    suffix: str
    factor: str
    def __init__(self) -> None: ...

class GraphAxisTick:
    showMajorLabels: bool
    color: int
    valueType: ValueType
    valueTypeSpecification: int
    decimalPlaces: int
    fontSize: int
    fontBold: bool
    dataName: str
    columnName: str
    rotation: int
    def __init__(self) -> None: ...

class GraphGrid:
    hidden: bool
    color: int
    style: int
    width: float
    def __init__(self) -> None: ...

class GraphAxisBreak:
    show: bool
    log10: bool
    from_: float
    to: float
    position: float
    scaleIncrementBefore: float
    scaleIncrementAfter: float
    minorTicksBefore: int
    minorTicksAfter: int
    def __init__(self) -> None: ...

class GraphLayerRange:
    min: float
    max: float
    step: float
    def __init__(self, min: float = 0.0, max: float = 0.0, step: float = 0.0) -> None: ...

class Color:
    class ColorType(enum.Enum):
        None_ = 0
        Automatic = 1
        Regular = 2
        Custom = 3
        Increment = 4
        Indexing = 5
        RGB = 6
        Mapping = 7
    class RegularColor(enum.Enum):
        Black = 0
        Red = 1
        Green = 2
        Blue = 3
        Cyan = 4
        Magenta = 5
        Yellow = 6
        DarkYellow = 7
        Navy = 8
        Purple = 9
        Wine = 10
        Olive = 11
        DarkCyan = 12
        Royal = 13
        Orange = 14
        Violet = 15
        Pink = 16
        White = 17
        LightGray = 18
        Gray = 19
        LTYellow = 20
        LTCyan = 21
        LTMagenta = 22
        DarkGray = 23
        SpecialV7Axis = 247
    type: Color.ColorType
    regular: int
    custom: list[int]
    starting: int
    column: int
    def __init__(self) -> None: ...
    def rgb(self) -> tuple[int, int, int] | None: ...
    def hex(self) -> str | None: ...
