Use the Python module liborigin (`import liborigin`): liborigin bindings.

Rules:
- m = f.matrix(i): m.name, m.sheets (a list of MatrixSheet), m.activeSheet.
- sheet.rowCount and sheet.columnCount are the dimensions; list(sheet.data) the values row by row (rowCount * columnCount floats): the cell (r, c) is data[r * columnCount + c].
- sheet.coordinates is the list [x1, y1, x2, y2] (the x and y range the matrix spans); sheet.view is MatrixSheet.DataView or ImageView.
- sheet.colorMap.levels is a list of (value, ColorMapLevel) pairs.
- For numpy: numpy.array(list(sheet.data)).reshape(sheet.rowCount, sheet.columnCount).

Example:
```python
for path in sorted(EXAMPLES.glob('*.opj')):
    f = liborigin.OriginFile(str(path))
    f.parse()
    for i in range(f.matrixCount()):
        m = f.matrix(i)
        for sheet in m.sheets:
            print(path.name, m.name, sheet.name, sheet.rowCount, 'x', sheet.columnCount)
    print(path.name, f.matrixCount(), 'matrices')
```

### liborigin.Matrix(Window)
- enum `liborigin.Matrix.HeaderViewType`: ColumnRow, XY
- attribute `activeSheet: int`
- attribute `header: Matrix.HeaderViewType`
- attribute `sheets: list[MatrixSheet]`
- `liborigin.Matrix(name: str = "")`

### liborigin.MatrixSheet
- enum `liborigin.MatrixSheet.ViewType`: DataView, ImageView
- attribute `name: str`
- attribute `rowCount: int`
- attribute `columnCount: int`
- attribute `valueTypeSpecification: int`
- attribute `significantDigits: int`
- attribute `decimalPlaces: int`
- attribute `numericDisplayType: NumericDisplayType`
- attribute `command: str`
- attribute `width: int`
- attribute `index: int`
- attribute `view: MatrixSheet.ViewType`
- attribute `colorMap: ColorMap`
- attribute `data: list[float]`
- attribute `coordinates: list[float]`
- `liborigin.MatrixSheet(name: str = "", index: int = 0)`

### liborigin.ColorMap
- attribute `fillEnabled: bool`
- attribute `levels: list[tuple[float, ColorMapLevel]]`
- `liborigin.ColorMap()`

### liborigin.ColorMapLevel
- attribute `fillColor: Color`
- attribute `fillPattern: int`
- attribute `fillPatternColor: Color`
- attribute `fillPatternLineWidth: float`
- attribute `lineVisible: bool`
- attribute `lineColor: Color`
- attribute `lineStyle: int`
- attribute `lineWidth: float`
- attribute `labelVisible: bool`
- `liborigin.ColorMapLevel()`
