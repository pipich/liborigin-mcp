"""liborigin: liborigin bindings (import liborigin).

Rules:
- f = liborigin.OriginFile(str(path)); f.parse() — call parse() once, before anything else. A missing file raises FileNotFoundError, a file that is not an Origin project ValueError.
- f.version() is the Origin version that saved the file (a float, e.g. 9.85).
- Counts: f.spreadCount(), f.excelCount() (workbooks), f.matrixCount(), f.graphCount(), f.noteCount(), f.functionCount(), f.datasetCount() (every column of every sheet). Get the windows by index from 0: f.spread(i), f.excel(i), f.matrix(i), f.graph(i), f.note(i), f.function(i), f.dataset(i); an index past the count raises IndexError.
- Every window (SpreadSheet, Excel, Matrix, Graph, Note) has name (the short name, e.g. 'Book1'), label (the long name, often empty), title (which of the two is shown: Window.Name, Window.Label or Window.Both), hidden, state, creationDate and modificationDate (Unix seconds).
- f.projectTree() is the project explorer as a list of (depth, node) pairs in pre-order: depth 0 is the project itself, each node.type is liborigin.ProjectNode.Folder for a folder or the kind of window (ProjectNode.SpreadSheet, Graph, Matrix, Excel, Note, Graph3D), node.name its name. The windows that follow a folder at depth+1 are inside it.
- To find the folder a window is in, walk projectTree() and remember the last folder name seen at each depth.
- f.resultsLogString() is the text of the project's Results Log ("" when it is empty).

Example:
    f = liborigin.OriginFile(str(EXAMPLES / '2folder-with-graphs.opj'))
    f.parse()
    print('Origin', f.version(), 'spreadsheets', f.spreadCount(), 'graphs', f.graphCount())
    folders = {}
    for depth, node in f.projectTree():
        if node.type == liborigin.ProjectNode.Folder:
            folders[depth] = node.name
        else:
            print('  ' * depth + node.name, node.type.name, 'in', folders.get(depth - 1))
"""
import enum
from typing import Sequence, List

class OriginFile:
    def parse(self) -> bool: ...
    def version(self) -> float: ...
    def datasetCount(self) -> int: ...
    def spreadCount(self) -> int: ...
    def matrixCount(self) -> int: ...
    def functionCount(self) -> int: ...
    def functionIndex(self, name: str) -> int: ...
    def graphCount(self) -> int: ...
    def noteCount(self) -> int: ...
    def excelCount(self) -> int: ...
    def resultsLogString(self) -> str: ...
    def dataset(self, index: int) -> SpreadColumn: ...
    def spread(self, index: int) -> SpreadSheet: ...
    def matrix(self, index: int) -> Matrix: ...
    def function(self, index: int) -> Function: ...
    def graph(self, index: int) -> Graph: ...
    def note(self, index: int) -> Note: ...
    def excel(self, index: int) -> Excel: ...
    def projectTree(self) -> list[tuple[int, ProjectNode]]: ...

class ProjectNode:
    class NodeType(enum.Enum):
        SpreadSheet = 0
        Matrix = 1
        Excel = 2
        Graph = 3
        Graph3D = 4
        Note = 5
        Folder = 6
    type: ProjectNode.NodeType
    name: str
    creationDate: int
    modificationDate: int
    active: bool
    def __init__(self, name: str = "", type: ProjectNode.NodeType = liborigin.ProjectNode.NodeType.Folder, creationDate: int = ..., modificationDate: int = ..., active: bool = False) -> None: ...

class Window:
    class State(enum.Enum):
        Normal = 0
        Minimized = 1
        Maximized = 2
    class Title(enum.Enum):
        Name = 0
        Label = 1
        Both = 2
    name: str
    label: str
    objectID: int
    hidden: bool
    state: Window.State
    title: Window.Title
    frameRect: Rect
    creationDate: int
    modificationDate: int
    windowBackgroundColorGradient: ColorGradientDirection
    windowBackgroundColorBase: Color
    windowBackgroundColorEnd: Color
    def __init__(self, name: str = "", label: str = "", hidden: bool = False) -> None: ...
