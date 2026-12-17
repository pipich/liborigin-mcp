"""liborigin: liborigin bindings (import liborigin).

Rules:
- m = f.matrix(i): m.name, m.sheets (a list of MatrixSheet), m.activeSheet.
- sheet.rowCount and sheet.columnCount are the dimensions; list(sheet.data) the values row by row (rowCount * columnCount floats): the cell (r, c) is data[r * columnCount + c].
- sheet.coordinates is the list [x1, y1, x2, y2] (the x and y range the matrix spans); sheet.view is MatrixSheet.DataView or ImageView.
- sheet.colorMap.levels is a list of (value, ColorMapLevel) pairs.
- For numpy: numpy.array(list(sheet.data)).reshape(sheet.rowCount, sheet.columnCount).

Example:
    for path in sorted(EXAMPLES.glob('*.opj')):
        f = liborigin.OriginFile(str(path))
        f.parse()
        for i in range(f.matrixCount()):
            m = f.matrix(i)
            for sheet in m.sheets:
                print(path.name, m.name, sheet.name, sheet.rowCount, 'x', sheet.columnCount)
        print(path.name, f.matrixCount(), 'matrices')
"""
import enum
from typing import Sequence, List

class Matrix(Window):
    class HeaderViewType(enum.Enum):
        ColumnRow = 0
        XY = 1
    activeSheet: int
    header: Matrix.HeaderViewType
    sheets: list[MatrixSheet]
    def __init__(self, name: str = "") -> None: ...

class MatrixSheet:
    class ViewType(enum.Enum):
        DataView = 0
        ImageView = 1
    name: str
    rowCount: int
    columnCount: int
    valueTypeSpecification: int
    significantDigits: int
    decimalPlaces: int
    numericDisplayType: NumericDisplayType
    command: str
    width: int
    index: int
    view: MatrixSheet.ViewType
    colorMap: ColorMap
    data: list[float]
    coordinates: list[float]
    def __init__(self, name: str = "", index: int = 0) -> None: ...

class ColorMap:
    fillEnabled: bool
    levels: list[tuple[float, ColorMapLevel]]
    def __init__(self) -> None: ...

class ColorMapLevel:
    fillColor: Color
    fillPattern: int
    fillPatternColor: Color
    fillPatternLineWidth: float
    lineVisible: bool
    lineColor: Color
    lineStyle: int
    lineWidth: float
    labelVisible: bool
    def __init__(self) -> None: ...
