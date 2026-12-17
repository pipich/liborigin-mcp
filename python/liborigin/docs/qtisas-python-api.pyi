"""liborigin: liborigin bindings (import liborigin).

Rules:
- liborigin.opj_to_qti(path, target=None) writes the QtiSAS project and returns a summary dict: target (the .qti path; default: the .opj path with the suffix .qti), tables, matrices, notes, folders, graphs, graphs3d, curves, legends, texts, skipped (graphs, graphs3d, curves, functions, formulas, empty_sheets) and renamed (Origin name -> QtiSAS name).
- Pass target to write somewhere else, e.g. a temporary folder: the default writes next to the .opj file.
- Each sheet of a workbook with columns becomes its own table, named '<book>-<sheet>' when the workbook has several; each matrix sheet with data becomes a matrix. Window names keep letters, digits and '-' only (QtiSAS's rule): others become '-'.
- 2-D graphs become QtiSAS graphs: layers at their places, curves (lines, symbols, line + symbol, columns / bars, areas, splines, steps) with colors, line and symbol styles, error bars, a matrix's image or contour plot as a color map, axis ranges / scales / titles / ticks / grids, the legend and text labels. 3-D graphs become QtiSAS 3-D plots: a matrix as a surface, X/Y/Z columns as points.
- Not converted, counted under skipped: curves QtiSAS cannot draw (functions, pies, boxes, vectors, curves of empty columns; a graph without any other is skipped as a whole), function windows and column / matrix formulas.
- Numeric columns keep 14 significant digits; date and time columns become QtiSAS Date / Time columns in Origin's display format; long name, units and comment become the column comment.
- From a terminal: pixi run opj2qti file.opj [more.opj] [-o target.qti or folder].

Example:
    import tempfile, pathlib
    out = pathlib.Path(tempfile.mkdtemp()) / '2folder-with-graphs.qti'
    summary = liborigin.opj_to_qti(str(EXAMPLES / '2folder-with-graphs.opj'), str(out))
    print('tables', summary['tables'], 'folders', summary['folders'], 'graphs', summary['graphs'], 'curves', summary['curves'])
    print('not converted:', summary['skipped'])
    print(out.read_text().splitlines()[0])
"""
import enum
from typing import Sequence, List

def opj_to_qti(source: str | OriginFile, target: str | None=None, results_log: bool=True) -> dict: ...  # Convert an Origin project into a QtiSAS project file and return a summary.
