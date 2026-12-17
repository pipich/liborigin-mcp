Use the Python module liborigin (`import liborigin`): liborigin bindings.

Rules:
- layer.texts (TextBox: text, clientRect, color, fontSize, rotation), layer.lines (Line: begin and end are LineVertex with x, y and the arrow shape), layer.figures (Figure: type is Figure.Rectangle or Figure.Circle), layer.bitmaps (Bitmap), layer.colorScale (ColorScale).
- clientRect is a Rect: left, top, right, bottom, and width() / height() methods.
- attach says what the object's coordinates are relative to: liborigin.Attach.Frame, Page or Scale.
- Per-curve extras: curve.pie (PieProperties), curve.vector (VectorProperties), curve.surface (SurfaceProperties), curve.text (TextProperties); layer.percentile is the box-plot settings.

Example:
```python
f = liborigin.OriginFile(str(EXAMPLES / '2folder-with-graphs.opj'))
f.parse()
for i in range(f.graphCount()):
    g = f.graph(i)
    for layer in g.layers:
        print(g.name, 'texts', len(layer.texts), 'lines', len(layer.lines), 'figures', len(layer.figures), 'legend', repr(layer.legend.text))
```

- enum `liborigin.Attach`: Frame, Page, Scale, End_
- enum `liborigin.BorderType`: BlackLine, Shadow, DarkMarble, WhiteOut, BlackOut, None_
- enum `liborigin.FillPattern`: NoFill, BDiagDense, BDiagMedium, BDiagSparse, FDiagDense, FDiagMedium, FDiagSparse, DiagCrossDense, DiagCrossMedium, DiagCrossSparse, HorizontalDense, HorizontalMedium, HorizontalSparse, VerticalDense, VerticalMedium, VerticalSparse, CrossDense, CrossMedium, CrossSparse
- enum `liborigin.ColorGradientDirection`: NoGradient, TopLeft, Left, BottomLeft, Top, Center, Bottom, TopRight, Right, BottomRight

### liborigin.TextBox
- attribute `text: str`
- attribute `clientRect: Rect`
- attribute `color: Color`
- attribute `fontSize: int`
- attribute `rotation: int`
- attribute `tab: int`
- attribute `borderType: BorderType`
- attribute `attach: Attach`
- attribute `shown: bool`
- `liborigin.TextBox(text: str = "")`
- `liborigin.TextBox(text: str, clientRect: Rect, color: Color, fontSize: int, rotation: int, tab: int, borderType: BorderType, attach: Attach, shown: bool = True)`

### liborigin.TextProperties
- enum `liborigin.TextProperties.Justify`: Left, Center, Right
- attribute `color: Color`
- attribute `fontBold: bool`
- attribute `fontItalic: bool`
- attribute `fontUnderline: bool`
- attribute `whiteOut: bool`
- attribute `justify: TextProperties.Justify`
- attribute `rotation: int`
- attribute `xOffset: int`
- attribute `yOffset: int`
- attribute `fontSize: int`
- `liborigin.TextProperties()`

### liborigin.Figure
- enum `liborigin.Figure.FigureType`: Rectangle, Circle
- attribute `type: Figure.FigureType`
- attribute `clientRect: Rect`
- attribute `attach: Attach`
- attribute `color: Color`
- attribute `style: int`
- attribute `width: float`
- attribute `fillAreaColor: Color`
- attribute `fillAreaPattern: int`
- attribute `fillAreaPatternColor: Color`
- attribute `fillAreaPatternWidth: float`
- attribute `useBorderColor: bool`
- `liborigin.Figure(type: Figure.FigureType = liborigin.Figure.FigureType.Rectangle)`

### liborigin.Line
- attribute `clientRect: Rect`
- attribute `color: Color`
- attribute `attach: Attach`
- attribute `width: float`
- attribute `style: int`
- attribute `begin: LineVertex`
- attribute `end: LineVertex`
- `liborigin.Line()`

### liborigin.LineVertex
- attribute `shapeType: int`
- attribute `shapeWidth: float`
- attribute `shapeLength: float`
- attribute `x: float`
- attribute `y: float`
- `liborigin.LineVertex()`

### liborigin.Bitmap
- attribute `clientRect: Rect`
- attribute `attach: Attach`
- attribute `size: int`
- attribute `windowName: str`
- attribute `borderType: BorderType`
- `liborigin.Bitmap(name: str = "")`

### liborigin.ColorScale
- attribute `visible: bool`
- attribute `reverseOrder: bool`
- attribute `labelGap: int`
- attribute `colorBarThickness: int`
- attribute `labelsColor: Color`
- `liborigin.ColorScale()`

### liborigin.Rect
- attribute `left: int`
- attribute `top: int`
- attribute `right: int`
- attribute `bottom: int`
- `liborigin.Rect(width: int = 0, height: int = 0)`
- `height() -> int`
- `width() -> int`
- `isValid() -> bool`

### liborigin.PieProperties
- attribute `viewAngle: int`
- attribute `thickness: int`
- attribute `clockwiseRotation: bool`
- attribute `rotation: int`
- attribute `radius: int`
- attribute `horizontalOffset: int`
- attribute `displacedSectionCount: int` — maximum - 32 sections
- attribute `displacement: int`
- attribute `formatAutomatic: bool` — labels
- attribute `formatValues: bool`
- attribute `formatPercentages: bool`
- attribute `formatCategories: bool`
- attribute `positionAssociate: bool`
- attribute `distance: int`
- `liborigin.PieProperties()`

### liborigin.VectorProperties
- enum `liborigin.VectorProperties.VectorPosition`: Tail, Midpoint, Head
- attribute `color: Color`
- attribute `width: float`
- attribute `arrowLength: int`
- attribute `arrowAngle: int`
- attribute `arrowClosed: bool`
- attribute `endXColumnName: str`
- attribute `endYColumnName: str`
- attribute `position: VectorProperties.VectorPosition`
- attribute `angleColumnName: str`
- attribute `magnitudeColumnName: str`
- attribute `multiplier: float`
- attribute `constAngle: int`
- attribute `constMagnitude: int`
- `liborigin.VectorProperties()`

### liborigin.SurfaceProperties
- enum `liborigin.SurfaceProperties.Type`: ColorMap3D, ColorFill, WireFrame, Bars
- enum `liborigin.SurfaceProperties.Grids`: None_, X, Y, XY
- attribute `type: int`
- attribute `grids: SurfaceProperties.Grids`
- attribute `gridLineWidth: float`
- attribute `gridColor: Color`
- attribute `backColorEnabled: bool`
- attribute `frontColor: Color`
- attribute `backColor: Color`
- attribute `sideWallEnabled: bool`
- attribute `xSideWallColor: Color`
- attribute `ySideWallColor: Color`
- attribute `surface: SurfaceColoration`
- attribute `topContour: SurfaceColoration`
- attribute `bottomContour: SurfaceColoration`
- attribute `colorMap: ColorMap`
- `liborigin.SurfaceProperties()`

### liborigin.SurfaceColoration
- attribute `fill: bool`
- attribute `contour: bool`
- attribute `lineColor: Color`
- attribute `lineWidth: float`
- `liborigin.SurfaceColoration()`

### liborigin.PercentileProperties
- attribute `maxSymbolType: int`
- attribute `p99SymbolType: int`
- attribute `meanSymbolType: int`
- attribute `p1SymbolType: int`
- attribute `minSymbolType: int`
- attribute `symbolColor: Color`
- attribute `symbolFillColor: Color`
- attribute `symbolSize: int`
- attribute `boxRange: int`
- attribute `whiskersRange: int`
- attribute `boxCoeff: float`
- attribute `whiskersCoeff: float`
- attribute `diamondBox: bool`
- attribute `labels: int`
- `liborigin.PercentileProperties()`
