Use the Python module liborigin (`import liborigin`): liborigin bindings.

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
```python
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
```

- `liborigin.text_to_plain(text: str, layer: GraphLayer | None=None, file: OriginFile | None=None) -> str` — Origin's text markup as plain text: tags removed, \g() as Greek letters, \(176) as the character, \l(n) (a legend symbol) dropped. With the graph `layer`, %(n) becomes curve n's Y column and %(?X) / %(?Y) the first curve's X / Y column; with the `file` too, a column's long name (first comment line) instead of its short name. Other %(...) stay as they are.
- `liborigin.text_to_html(text: str) -> str` — Origin's text markup (axis titles, legends, text labels) as Qt rich text: \b() bold, \i() italic, \u() underline, \+() superscript, \-() subscript, \f:Font() font, \c2() palette color, \g() Greek letters, \(176) a character code; lines joined with <br>. \l(n) and %(...) are kept: QtiSAS legends use the same syntax.
- `liborigin.palette_rgb(index: int) -> tuple[int, int, int]` — The RGB of Origin's regular color `index` (0-23, a liborigin.Color.RegularColor value: Black = 0, Red = 1, Green = 2, Blue = 3, ...); ValueError outside the palette.

### liborigin.Graph(Window)
- attribute `layers: list[GraphLayer]`
- attribute `width: int`
- attribute `height: int`
- attribute `is3D: bool`
- attribute `isLayout: bool`
- attribute `connectMissingData: bool`
- attribute `templateName: str`
- `liborigin.Graph(name: str = "")`

### liborigin.GraphLayer
- attribute `clientRect: Rect`
- attribute `legend: TextBox`
- attribute `backgroundColor: Color`
- attribute `borderType: BorderType`
- attribute `xAxis: GraphAxis`
- attribute `yAxis: GraphAxis`
- attribute `zAxis: GraphAxis`
- attribute `xAxisBreak: GraphAxisBreak`
- attribute `yAxisBreak: GraphAxisBreak`
- attribute `zAxisBreak: GraphAxisBreak`
- attribute `histogramBin: float`
- attribute `histogramBegin: float`
- attribute `histogramEnd: float`
- attribute `percentile: PercentileProperties`
- attribute `colorScale: ColorScale`
- attribute `colorMap: ColorMap`
- attribute `texts: list[TextBox]`
- attribute `pieTexts: list[TextBox]`
- attribute `lines: list[Line]`
- attribute `figures: list[Figure]`
- attribute `bitmaps: list[Bitmap]`
- attribute `curves: list[GraphCurve]`
- attribute `xAngle: float`
- attribute `yAngle: float`
- attribute `zAngle: float`
- attribute `xLength: float`
- attribute `yLength: float`
- attribute `zLength: float`
- attribute `imageProfileTool: int`
- attribute `vLine: float`
- attribute `hLine: float`
- attribute `isWaterfall: bool`
- attribute `xOffset: int`
- attribute `yOffset: int`
- attribute `gridOnTop: bool`
- attribute `exchangedAxes: bool`
- attribute `isXYY3D: bool`
- attribute `orthographic3D: bool`
- `liborigin.GraphLayer()`
- `is3D() -> bool` — bool threeDimensional;

### liborigin.GraphCurve
- enum `liborigin.GraphCurve.Plot`: Scatter3D, Surface3D, Vector3D, ScatterAndErrorBar3D, TernaryContour, PolarXrYTheta, SmithChart, Polar, BubbleIndexed, BubbleColorMapped, Line, Scatter, LineSymbol, Column, Area, HiLoClose, Box, ColumnFloat, Vector, PlotDot, Wall3D, Ribbon3D, Bar3D, ColumnStack, AreaStack, Bar, BarStack, FlowVector, Histogram, MatrixImage, Pie, Contour, Unknown, ErrorBar, TextPlot, XErrorBar, SurfaceColorMap, SurfaceColorFill, SurfaceWireframe, SurfaceBars, Line3D, Text3D, Mesh3D, XYZContour, XYZTriangular, LineSeries, YErrorBar, XYErrorBar
- enum `liborigin.GraphCurve.LineStyle`: Solid, Dash, Dot, DashDot, DashDotDot, ShortDash, ShortDot, ShortDashDot
- enum `liborigin.GraphCurve.LineConnect`: NoLine, Straight, TwoPointSegment, ThreePointSegment, BSpline, Spline, StepHorizontal, StepVertical, StepHCenter, StepVCenter, Bezier
- attribute `hidden: bool`
- attribute `type: int`
- attribute `dataName: str`
- attribute `xDataName: str`
- attribute `xColumnName: str`
- attribute `yColumnName: str`
- attribute `zColumnName: str`
- attribute `lineColor: Color`
- attribute `lineTransparency: int`
- attribute `lineStyle: int`
- attribute `lineConnect: int`
- attribute `boxWidth: int`
- attribute `lineWidth: float`
- attribute `fillArea: bool`
- attribute `fillAreaType: int`
- attribute `fillAreaPattern: int`
- attribute `fillAreaColor: Color`
- attribute `fillAreaTransparency: int`
- attribute `fillAreaWithLineTransparency: bool`
- attribute `fillAreaPatternColor: Color`
- attribute `fillAreaPatternWidth: float`
- attribute `fillAreaPatternBorderStyle: int`
- attribute `fillAreaPatternBorderColor: Color`
- attribute `fillAreaPatternBorderWidth: float`
- attribute `symbolInterior: int`
- attribute `symbolShape: int`
- attribute `symbolColor: Color`
- attribute `symbolFillColor: Color`
- attribute `symbolFillTransparency: int`
- attribute `symbolSize: float`
- attribute `symbolThickness: int`
- attribute `pointOffset: int`
- attribute `connectSymbols: bool`
- attribute `pie: PieProperties` — pie
- attribute `vector: VectorProperties` — vector
- attribute `text: TextProperties` — text
- attribute `surface: SurfaceProperties` — surface
- attribute `colorMap: ColorMap` — contour
- `liborigin.GraphCurve()`

### liborigin.GraphAxis
- enum `liborigin.GraphAxis.AxisPosition`: Left, Bottom, Right, Top, Front, Back
- enum `liborigin.GraphAxis.Scale`: Linear, Log10, Probability, Probit, Reciprocal, OffsetReciprocal, Logit, Ln, Log2
- attribute `position: GraphAxis.AxisPosition`
- attribute `zeroLine: bool`
- attribute `oppositeLine: bool`
- attribute `min: float`
- attribute `max: float`
- attribute `step: float`
- attribute `anchor: float`
- attribute `majorTicks: int`
- attribute `minorTicks: int`
- attribute `scale: int`
- attribute `majorGrid: GraphGrid`
- attribute `minorGrid: GraphGrid`
- attribute `formatAxis: list[GraphAxisFormat]`
- attribute `tickAxis: list[GraphAxisTick]` — bottom-top, left-right
- `liborigin.GraphAxis()`

### liborigin.GraphAxisFormat
- attribute `hidden: bool`
- attribute `color: int`
- attribute `thickness: float`
- attribute `majorTickLength: float`
- attribute `majorTicksType: int`
- attribute `minorTicksType: int`
- attribute `axisPosition: int`
- attribute `axisPositionValue: float`
- attribute `label: TextBox`
- attribute `prefix: str`
- attribute `suffix: str`
- attribute `factor: str`
- `liborigin.GraphAxisFormat()`

### liborigin.GraphAxisTick
- attribute `showMajorLabels: bool`
- attribute `color: int`
- attribute `valueType: ValueType`
- attribute `valueTypeSpecification: int`
- attribute `decimalPlaces: int`
- attribute `fontSize: int`
- attribute `fontBold: bool`
- attribute `dataName: str`
- attribute `columnName: str`
- attribute `rotation: int`
- `liborigin.GraphAxisTick()`

### liborigin.GraphGrid
- attribute `hidden: bool`
- attribute `color: int`
- attribute `style: int`
- attribute `width: float`
- `liborigin.GraphGrid()`

### liborigin.GraphAxisBreak
- attribute `show: bool`
- attribute `log10: bool`
- attribute `from_: float`
- attribute `to: float`
- attribute `position: float`
- attribute `scaleIncrementBefore: float`
- attribute `scaleIncrementAfter: float`
- attribute `minorTicksBefore: int`
- attribute `minorTicksAfter: int`
- `liborigin.GraphAxisBreak()`

### liborigin.GraphLayerRange
- attribute `min: float`
- attribute `max: float`
- attribute `step: float`
- `liborigin.GraphLayerRange(min: float = 0.0, max: float = 0.0, step: float = 0.0)`

### liborigin.Color
- enum `liborigin.Color.ColorType`: None_, Automatic, Regular, Custom, Increment, Indexing, RGB, Mapping
- enum `liborigin.Color.RegularColor`: Black, Red, Green, Blue, Cyan, Magenta, Yellow, DarkYellow, Navy, Purple, Wine, Olive, DarkCyan, Royal, Orange, Violet, Pink, White, LightGray, Gray, LTYellow, LTCyan, LTMagenta, DarkGray, SpecialV7Axis
- attribute `type: Color.ColorType`
- attribute `regular: int`
- attribute `custom: list[int]`
- attribute `starting: int`
- attribute `column: int`
- `liborigin.Color()`
- `rgb() -> tuple[int, int, int] | None` — The color as (r, g, b): a Regular color from Origin's palette, a Custom one (an RGB value the user picked)
- `hex() -> str | None` — The color as "#rrggbb" (what Qt and HTML take), or None like rgb().
