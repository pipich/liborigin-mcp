"""liborigin: liborigin bindings (import liborigin).

Rules:
- layer.texts (TextBox: text, clientRect, color, fontSize, rotation), layer.lines (Line: begin and end are LineVertex with x, y and the arrow shape), layer.figures (Figure: type is Figure.Rectangle or Figure.Circle), layer.bitmaps (Bitmap), layer.colorScale (ColorScale).
- clientRect is a Rect: left, top, right, bottom, and width() / height() methods.
- attach says what the object's coordinates are relative to: liborigin.Attach.Frame, Page or Scale.
- Per-curve extras: curve.pie (PieProperties), curve.vector (VectorProperties), curve.surface (SurfaceProperties), curve.text (TextProperties); layer.percentile is the box-plot settings.

Example:
    f = liborigin.OriginFile(str(EXAMPLES / '2folder-with-graphs.opj'))
    f.parse()
    for i in range(f.graphCount()):
        g = f.graph(i)
        for layer in g.layers:
            print(g.name, 'texts', len(layer.texts), 'lines', len(layer.lines), 'figures', len(layer.figures), 'legend', repr(layer.legend.text))
"""
import enum
from typing import Sequence, List

class Attach(enum.Enum):
    Frame = 0
    Page = 1
    Scale = 2
    End_ = 3

class BorderType(enum.Enum):
    BlackLine = 0
    Shadow = 1
    DarkMarble = 2
    WhiteOut = 3
    BlackOut = 4
    None_ = -1

class FillPattern(enum.Enum):
    NoFill = 0
    BDiagDense = 1
    BDiagMedium = 2
    BDiagSparse = 3
    FDiagDense = 4
    FDiagMedium = 5
    FDiagSparse = 6
    DiagCrossDense = 7
    DiagCrossMedium = 8
    DiagCrossSparse = 9
    HorizontalDense = 10
    HorizontalMedium = 11
    HorizontalSparse = 12
    VerticalDense = 13
    VerticalMedium = 14
    VerticalSparse = 15
    CrossDense = 16
    CrossMedium = 17
    CrossSparse = 18

class ColorGradientDirection(enum.Enum):
    NoGradient = 0
    TopLeft = 1
    Left = 2
    BottomLeft = 3
    Top = 4
    Center = 5
    Bottom = 6
    TopRight = 7
    Right = 8
    BottomRight = 9

class TextBox:
    text: str
    clientRect: Rect
    color: Color
    fontSize: int
    rotation: int
    tab: int
    borderType: BorderType
    attach: Attach
    shown: bool
    def __init__(self, text: str = "") -> None: ...
    def __init__(self, text: str, clientRect: Rect, color: Color, fontSize: int, rotation: int, tab: int, borderType: BorderType, attach: Attach, shown: bool = True) -> None: ...

class TextProperties:
    class Justify(enum.Enum):
        Left = 0
        Center = 1
        Right = 2
    color: Color
    fontBold: bool
    fontItalic: bool
    fontUnderline: bool
    whiteOut: bool
    justify: TextProperties.Justify
    rotation: int
    xOffset: int
    yOffset: int
    fontSize: int
    def __init__(self) -> None: ...

class Figure:
    class FigureType(enum.Enum):
        Rectangle = 0
        Circle = 1
    type: Figure.FigureType
    clientRect: Rect
    attach: Attach
    color: Color
    style: int
    width: float
    fillAreaColor: Color
    fillAreaPattern: int
    fillAreaPatternColor: Color
    fillAreaPatternWidth: float
    useBorderColor: bool
    def __init__(self, type: Figure.FigureType = liborigin.Figure.FigureType.Rectangle) -> None: ...

class Line:
    clientRect: Rect
    color: Color
    attach: Attach
    width: float
    style: int
    begin: LineVertex
    end: LineVertex
    def __init__(self) -> None: ...

class LineVertex:
    shapeType: int
    shapeWidth: float
    shapeLength: float
    x: float
    y: float
    def __init__(self) -> None: ...

class Bitmap:
    clientRect: Rect
    attach: Attach
    size: int
    windowName: str
    borderType: BorderType
    def __init__(self, name: str = "") -> None: ...

class ColorScale:
    visible: bool
    reverseOrder: bool
    labelGap: int
    colorBarThickness: int
    labelsColor: Color
    def __init__(self) -> None: ...

class Rect:
    left: int
    top: int
    right: int
    bottom: int
    def __init__(self, width: int = 0, height: int = 0) -> None: ...
    def height(self) -> int: ...
    def width(self) -> int: ...
    def isValid(self) -> bool: ...

class PieProperties:
    viewAngle: int
    thickness: int
    clockwiseRotation: bool
    rotation: int
    radius: int
    horizontalOffset: int
    displacedSectionCount: int
    displacement: int
    formatAutomatic: bool
    formatValues: bool
    formatPercentages: bool
    formatCategories: bool
    positionAssociate: bool
    distance: int
    def __init__(self) -> None: ...

class VectorProperties:
    class VectorPosition(enum.Enum):
        Tail = 0
        Midpoint = 1
        Head = 2
    color: Color
    width: float
    arrowLength: int
    arrowAngle: int
    arrowClosed: bool
    endXColumnName: str
    endYColumnName: str
    position: VectorProperties.VectorPosition
    angleColumnName: str
    magnitudeColumnName: str
    multiplier: float
    constAngle: int
    constMagnitude: int
    def __init__(self) -> None: ...

class SurfaceProperties:
    class Type(enum.Enum):
        ColorMap3D = 0
        ColorFill = 1
        WireFrame = 2
        Bars = 3
    class Grids(enum.Enum):
        None_ = 0
        X = 1
        Y = 2
        XY = 3
    type: int
    grids: SurfaceProperties.Grids
    gridLineWidth: float
    gridColor: Color
    backColorEnabled: bool
    frontColor: Color
    backColor: Color
    sideWallEnabled: bool
    xSideWallColor: Color
    ySideWallColor: Color
    surface: SurfaceColoration
    topContour: SurfaceColoration
    bottomContour: SurfaceColoration
    colorMap: ColorMap
    def __init__(self) -> None: ...

class SurfaceColoration:
    fill: bool
    contour: bool
    lineColor: Color
    lineWidth: float
    def __init__(self) -> None: ...

class PercentileProperties:
    maxSymbolType: int
    p99SymbolType: int
    meanSymbolType: int
    p1SymbolType: int
    minSymbolType: int
    symbolColor: Color
    symbolFillColor: Color
    symbolSize: int
    boxRange: int
    whiskersRange: int
    boxCoeff: float
    whiskersCoeff: float
    diamondBox: bool
    labels: int
    def __init__(self) -> None: ...
