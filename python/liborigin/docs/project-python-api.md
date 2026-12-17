Use the Python module liborigin (`import liborigin`): liborigin bindings.

Rules:
- f = liborigin.OriginFile(str(path)); f.parse() — call parse() once, before anything else. A missing file raises FileNotFoundError, a file that is not an Origin project ValueError.
- f.version() is the Origin version that saved the file (a float, e.g. 9.85).
- Counts: f.spreadCount(), f.excelCount() (workbooks), f.matrixCount(), f.graphCount(), f.noteCount(), f.functionCount(), f.datasetCount() (every column of every sheet). Get the windows by index from 0: f.spread(i), f.excel(i), f.matrix(i), f.graph(i), f.note(i), f.function(i), f.dataset(i); an index past the count raises IndexError.
- Every window (SpreadSheet, Excel, Matrix, Graph, Note) has name (the short name, e.g. 'Book1'), label (the long name, often empty), title (which of the two is shown: Window.Name, Window.Label or Window.Both), hidden, state, creationDate and modificationDate (Unix seconds).
- f.projectTree() is the project explorer as a list of (depth, node) pairs in pre-order: depth 0 is the project itself, each node.type is liborigin.ProjectNode.Folder for a folder or the kind of window (ProjectNode.SpreadSheet, Graph, Matrix, Excel, Note, Graph3D), node.name its name. The windows that follow a folder at depth+1 are inside it.
- To find the folder a window is in, walk projectTree() and remember the last folder name seen at each depth.
- f.resultsLogString() is the text of the project's Results Log ("" when it is empty).

Example:
```python
f = liborigin.OriginFile(str(EXAMPLES / '2folder-with-graphs.opj'))
f.parse()
print('Origin', f.version(), 'spreadsheets', f.spreadCount(), 'graphs', f.graphCount())
folders = {}
for depth, node in f.projectTree():
    if node.type == liborigin.ProjectNode.Folder:
        folders[depth] = node.name
    else:
        print('  ' * depth + node.name, node.type.name, 'in', folders.get(depth - 1))
```

### liborigin.OriginFile
- `parse() -> bool`
- `version() -> float`
- `datasetCount() -> int`
- `spreadCount() -> int`
- `matrixCount() -> int`
- `functionCount() -> int`
- `functionIndex(name: str) -> int`
- `graphCount() -> int`
- `noteCount() -> int`
- `excelCount() -> int`
- `resultsLogString() -> str`
- `dataset(index: int) -> SpreadColumn` — the dataset (a column of any spreadsheet) number index, from 0; IndexError past datasetCount()
- `spread(index: int) -> SpreadSheet` — the spreadsheet number index, from 0; IndexError past spreadCount()
- `matrix(index: int) -> Matrix` — the matrix window number index, from 0; IndexError past matrixCount()
- `function(index: int) -> Function` — the function number index, from 0; IndexError past functionCount()
- `graph(index: int) -> Graph` — the graph window number index, from 0; IndexError past graphCount()
- `note(index: int) -> Note` — the note window number index, from 0; IndexError past noteCount()
- `excel(index: int) -> Excel` — the workbook (Excel) window number index, from 0; IndexError past excelCount()
- `projectTree() -> list[tuple[int, ProjectNode]]` — the project explorer's tree in pre-order: (depth, ProjectNode) pairs, depth 0 the project itself; node.type is ProjectNode.NodeType.Folder for a folder, else a window (node.name names it)

### liborigin.ProjectNode
- enum `liborigin.ProjectNode.NodeType`: SpreadSheet, Matrix, Excel, Graph, Graph3D, Note, Folder
- attribute `type: ProjectNode.NodeType`
- attribute `name: str`
- attribute `creationDate: int`
- attribute `modificationDate: int`
- attribute `active: bool`
- `liborigin.ProjectNode(name: str = "", type: ProjectNode.NodeType = liborigin.ProjectNode.NodeType.Folder, creationDate: int = ..., modificationDate: int = ..., active: bool = False)`

### liborigin.Window
- enum `liborigin.Window.State`: Normal, Minimized, Maximized
- enum `liborigin.Window.Title`: Name, Label, Both
- attribute `name: str`
- attribute `label: str`
- attribute `objectID: int`
- attribute `hidden: bool`
- attribute `state: Window.State`
- attribute `title: Window.Title`
- attribute `frameRect: Rect`
- attribute `creationDate: int`
- attribute `modificationDate: int`
- attribute `windowBackgroundColorGradient: ColorGradientDirection`
- attribute `windowBackgroundColorBase: Color`
- attribute `windowBackgroundColorEnd: Color`
- `liborigin.Window(name: str = "", label: str = "", hidden: bool = False)`
