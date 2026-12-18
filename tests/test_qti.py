# **************************************************************************** #
# Project: liborigin-mcp
# License: GNU GPL Version 3 (see LICENSE)
# Copyright (C) by the authors:
#     2026 Vitaliy Pipich <v.pipich@fz-juelich.de>
# Description: tests: the writer qti and opj2qti
# **************************************************************************** #
"""opj_to_qti and the opj2qti command."""

import subprocess
import sys

import liborigin as m


def test_convert(examples, tmp_path):
    out = tmp_path / "2folder.qti"
    summary = m.opj_to_qti(str(examples / "2folder-with-graphs.opj"), str(out))
    assert (summary["tables"], summary["folders"], summary["graphs"], summary["curves"]) == (2, 2, 2, 2), summary
    qti = out.read_text().splitlines()
    assert qti[0].startswith("QtiPlot 0.9.8 project file") and qti.count("</folder>") == 2
    assert "header\tA[X]\tB[Y]" in qti and "Comments\tx  Axis [s]; Time\ty  Axis [m]; Length\t" in qti
    assert "0\t1.0\t1.0" in qti and "ColType\t0;0/14\t0;0/14" in qti
    assert qti.count("<multiLayer>") == 2 and any(s.startswith("curve\tBook1_A\tBook1_B\t2\t") for s in qti)
    assert "scale\t2\t0.0\t9.0\t1.0\t10\t1\t0\t0" in qti and "\\l(1)%(1)" in qti


def test_command(examples, tmp_path):
    out = tmp_path / "data.qti"
    run = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; from liborigin.cli import opj2qti; sys.exit(opj2qti())",
            str(examples / "data+graph-7.0.opj"),
            "-o",
            str(out),
        ],
        capture_output=True,
        text=True,
    )
    assert run.returncode == 0, run.stderr
    assert out.read_text().startswith("QtiPlot 0.9.8 project file")


def test_truncated_column_name():
    """A graph can name a column longer than its table stores it: the table keeps the first 11 characters."""
    from liborigin.export.qti.graphs import Sources

    sources = Sources()
    sources.tables[("T", "data")] = ("data", {"F": "F", "Fe200mineL0": "Fe200mineL0", "intVert486t": "intVert486t"})
    assert sources.column("T_data", "intVert486to4") == "data_intVert486t"
    assert sources.column("T_data", "Fe200mineL0.9") == "data_Fe200mineL0"  # 'F' also starts it
    assert sources.column("T_data", "F") == "data_F"
    assert sources.column("T_data", "Fe200") is None  # shorter than 11: no guess
    assert sources.column("T_data", "otherColumnName") is None


def test_ternary_graphs_detected():
    """Ternary graphs are skipped (QtiSAS has no ternary axes), found by their template; 'SCATTER' is not one."""
    from liborigin.export.qti.graphs import is_ternary
    from liborigin.model import Graph, Window

    for template, ternary in (
        ("TERNARY", True),
        ("TernaryCo", True),
        ("GLCMAPTER", True),
        ("glCMAP", False),
        ("SCATTER", False),
        ("LINE", False),
        ("", False),
    ):
        assert is_ternary(Graph(Window("Graph1"), template=template)) is ternary, template


def test_function_matrix_size_and_domain():
    """A function matrix holds more values than its size says (8 x 8 for 100 x 100) and default coordinates: a square
    of the values over the x / y range of the 3-D graph that plots it."""
    from types import SimpleNamespace

    from liborigin.export.qti.graphs import Sources
    from liborigin.export.qti.project import _matrix
    from liborigin.interpret import matrix_sheet
    from liborigin.model import Window

    origin = SimpleNamespace(
        name="Sheet1",
        rowCount=8,
        columnCount=8,
        data=[float(i) for i in range(100)],
        coordinates=[10.0, 10.0, 1.0, 1.0],
        numericDisplayType=SimpleNamespace(name="Decimal"),
        decimalPlaces=6,
        width=8,
        view=SimpleNamespace(name="DataView"),
        command="",
    )
    sheet = matrix_sheet("FUNC1", origin, 0, ((-2.0, 2.0), (-3.0, 3.0)))
    assert (sheet.rows, sheet.columns, sheet.x, sheet.y) == (10, 10, (-2.0, 2.0), (-3.0, 3.0))
    sources = Sources()
    block = _matrix("FUNC1", Window("FUNC1"), sheet, False, "date", sources, ("FUNC1", 0))
    assert sources.ranges["FUNC1"][:2] == ((-2.0, 2.0), (-3.0, 3.0))
    assert "FUNC1\t10\t10\tdate\n" in block and "Coordinates\t-2.0\t2.0\t-3.0\t3.0\n" in block


def test_category_positions_for_3d():
    """Text a 3-D graph plots as x or y (Origin's 3-D bars of categories) gets a column of positions 1, 2, ... in the
    order the categories come, and the step 1 for the width of bars; other text columns get none."""
    from liborigin.export.qti.graphs import Sources
    from liborigin.export.qti.project import _table
    from liborigin.model import Column, Sheet, Window

    sheet = Sheet(
        "Book1",
        0,
        [
            Column("A", role="X", kind="text", values=["1987", "1987", "1997"]),
            Column("B", role="Y", kind="text", values=["Winter", "Spring", "Winter"]),
            Column("C", role="Z", kind="numeric", values=[5.0, 15.0, 6.0]),
            Column("N", role="NONE", kind="text", values=["x", "y", "z"]),
        ],
    )
    sources = Sources()
    sources.categories |= {(("T", "Book1"), "A"), (("T", "Book1"), "B")}
    block = _table("Book1", Window("Book1"), sheet, "date", sources, ("T", "Book1"))
    assert "header\tA[X]\tA-pos[X]\tB[Y]\tB-pos[Y]\tC[Z]\tN\n" in block
    assert "0\t1987\t1\tWinter\t1\t5.0\tx\n" in block and "2\t1997\t2\tWinter\t1\t6.0\tz\n" in block
    assert sources.position("T_Book1", "A") == "Book1_A-pos" and sources.position("T_Book1", "N") is None
    assert sources.steps["Book1_B-pos"] == 1.0 and sources.ranges["Book1_A-pos"] == (1.0, 2.0)


def test_mask_matrix_recorded():
    """A matrix of at most two values (a 0 / 1 map) is recorded as a mask: a 3-D graph that draws worksheet data over
    it plots the data, not the flattened map; other matrices are not masks."""
    from liborigin.export.qti.graphs import Sources
    from liborigin.export.qti.project import _matrix
    from liborigin.model import MatrixSheet, Window

    sources = Sources()
    for name, data in (("Map", [0.0, 1.0, 1.0, 0.0]), ("Surface", [0.0, 1.0, 2.0, 3.0])):
        sheet = MatrixSheet(name, 0, 2, 2, values=data, x=(1.0, 2.0), y=(1.0, 2.0))
        _matrix(name, Window(name), sheet, False, "date", sources, (name, 0))
    assert sources.masks == {"Map"}


def test_xyz_surface_gridded():
    """A surface of scattered XYZ columns becomes a matrix (QtiSAS draws surfaces of matrices only): Delaunay
    triangles, linear on each, so a plane is exact at every grid node; empty outside the points' hull."""
    import math
    import random

    from liborigin.export.qti.graphs import _delaunay, _grid_xyz

    rng = random.Random(1)
    xs = [rng.uniform(0, 10) for _ in range(200)] + [0.0, 10.0, 0.0, 10.0]
    ys = [rng.uniform(-5, 5) for _ in range(200)] + [-5.0, -5.0, 5.0, 5.0]
    zs = [2 * x + 3 * y for x, y in zip(xs, ys)]
    rows, cols, data, (x1, x2, y1, y2) = _grid_xyz(xs, ys, zs)
    assert (x1, x2, y1, y2) == (0.0, 10.0, -5.0, 5.0) and rows == cols and len(data) == rows * cols
    for i in range(rows):
        for j in range(cols):
            x, y = x1 + j * (x2 - x1) / (cols - 1), y1 + i * (y2 - y1) / (rows - 1)
            assert abs(data[i * cols + j] - (2 * x + 3 * y)) < 1e-9, (i, j)  # the corners make the hull the box
    # a triangle of points: the grid's corner outside it stays empty
    rows, cols, data, _ = _grid_xyz([0.0, 1.0, 0.0], [0.0, 0.0, 1.0], [1.0, 1.0, 1.0])
    assert math.isnan(data[rows * cols - 1]) and data[0] == 1.0
    assert len(_delaunay([(0, 0), (1, 0), (0, 1), (1, 1)])) == 2
    assert _grid_xyz([1.0, 2.0], [1.0, 2.0], [1.0, 2.0]) is None  # too few points


def test_mesh_surface_by_surface_type():
    """Origin's mesh plot is a wireframe, or a surface filled with the color map or one color, by its surface type:
    the filled ones are filled meshes, the one color as a one-color map without a legend."""
    from liborigin.export.qti.graphs import Sources, graph3d_block
    from liborigin.model import Axis, AxisSide, Color, Curve, Graph, Layer, Window

    sources = Sources()
    sources.matrices[("Matrix1", 0)] = "Matrix1"
    sources.ranges["Matrix1"] = ((0.0, 1.0), (0.0, 1.0), (0.0, 2.0))
    axis = Axis(min=0.0, max=0.0, sides=[AxisSide(), AxisSide()])
    navy = Color(kind="regular", hex="#000080", regular=8)

    def block(surface_type):
        curve = Curve("Mesh3D", data="M_Matrix1", surface_type=surface_type, surface_color=navy)
        graph = Graph(
            Window("Graph1"), template="ORIGIN", layers=[Layer(curves=[curve], x_axis=axis, y_axis=axis, z_axis=axis)]
        )
        stats = {"curves": 0, "curves_skipped": 0}
        return graph3d_block(None, graph, "Graph1", "date", "geometry\n", "", sources, stats)

    color_map, color_fill, wire_frame = block("ColorMap3D"), block("ColorFill"), block("WireFrame")
    assert "\tfilledmesh\n" in color_map and "<ColorStops>63</ColorStops>" in color_map
    assert "options\t1\t1\t0\n" in color_map
    assert "\tfilledmesh\n" in color_fill and "<MinColor>#000080</MinColor>" in color_fill
    assert "<MaxColor>#000080</MaxColor>" in color_fill and "<ColorStops>0</ColorStops>" in color_fill
    assert "options\t0\t1\t0\n" in color_fill
    assert "\twireframe\n" in wire_frame and "<ColorStops>63</ColorStops>" in wire_frame


def test_pie_line():
    """An Origin pie becomes QtiSAS's PieCurve line (Graph::savePieCurveLayout's 22 fields): all rows, Origin's
    rotation, direction, radius, 3-D look and label format; slices from the fill's first increment color."""
    from liborigin.export.qti.graphs import _pie_line
    from liborigin.model import Color, Curve, Pie

    pie = Pie(
        radius=70,
        rotation=68,
        view_angle=33,
        thickness=33,
        horizontal_offset=0,
        distance=25,
        clockwise=False,
        format_automatic=True,
        format_values=False,
        format_percentages=True,
        format_categories=False,
    )
    curve = Curve(
        "Pie",
        pie=pie,
        fill_color=Color(kind="increment", start=1),
        line_color=Color(kind="regular", hex="#000000"),
        line_width=0.5,
    )
    fields = _pie_line("Book1_B", curve).rstrip("\n").split("\t")
    assert len(fields) == 22 and fields[:4] == ["PieCurve", "Book1_B", "0.5", "#000000"]
    assert fields[6:12] == ["70", "1", "0", "-1", "1", "68"] and fields[16:] == ["1", "1", "0", "1", "0", "1"]


def test_drop_reason():
    """A graph not converted gets a reason: ternary, a virtual matrix (curves without data), or the plot types."""
    from liborigin.export.qti.graphs import drop_reason
    from liborigin.model import Curve, Graph, Layer, Window

    def graph(template, *curves):
        return Graph(Window("Graph1"), template=template, layers=[Layer(curves=list(curves))])

    box = Curve("Box", data="T_Book1")
    assert drop_reason(graph("TERNARY", box)).startswith("ternary graph")
    assert "virtual matrix" in drop_reason(graph("glCMAP", Curve("Surface3D", data="")))
    assert drop_reason(graph("BOX", box, box)) == "no curve QtiSAS can draw (Box)"


def test_columns_side_by_side():
    """A layer's columns stand side by side as in Origin (the group 80 % of the step): QtiSAS's per-bar gap and
    offset in bar widths; one column keeps the gap of 20 %."""
    from liborigin.export.qti.graphs import _VBARS, _curve_line
    from liborigin.model import Curve

    curve = Curve("Column", fill_area=True)

    def gap_offset(bar):
        return _curve_line("T_A", "T_B", _VBARS, curve, "#000000", 0, bar).split("\t")[15:17]

    assert gap_offset((0, 1)) == ["20", "0"]
    assert gap_offset((0, 2)) == ["60", "-50"] and gap_offset((1, 2)) == ["60", "50"]
    assert gap_offset((2, 3)) == ["73", "100"]


def test_x_column_of_a_y_column():
    """A curve without an X column (Origin's 3-D waterfall lines name Y and Z) plots its Y against the nearest X column
    to its left, else the table's first X column."""
    from liborigin.export.qti.graphs import Sources

    sources = Sources()
    sources.order[("T", "Book1")] = [("A", True), ("B", False), ("C", True), ("D", False), ("E", False)]
    sources.order[("T", "Book2")] = [("Y", False), ("X", True)]
    assert sources.x_of("T_Book1", "B") == "A" and sources.x_of("T_Book1", "E") == "C"
    assert sources.x_of("T_Book2", "Y") == "X" and sources.x_of("T_Book3", "Y") is None


def test_waterfall_depths():
    """Origin's 3-D waterfall: the k-th curve without Z (an area) and the k-th with Z (a 3-D line) are at depth k,
    front first; other graphs, and a waterfall of one depth, have none."""
    from liborigin.export.qti.graphs import _waterfall_depths
    from liborigin.model import Curve, Graph, Layer, Window

    def graph(template, zs):
        return Graph(
            Window("Graph1"), template=template, layers=[Layer(curves=[Curve("Line3D", z_column=z) for z in zs])]
        )

    assert _waterfall_depths(graph("WATER3D", ["", "", "", "A", "B", "C"])) == [[0, 3], [1, 4], [2, 5]]
    assert _waterfall_depths(graph("glWater3D", ["", "", ""])) == [[0], [1], [2]]
    assert _waterfall_depths(graph("LINE", ["", ""])) is None and _waterfall_depths(graph("WATER3D", [""])) is None


def test_legend_without_error_bar_symbols():
    from liborigin.export.qti.graphs import _legend_text

    text = "\\l(1) %(1)\r\n\\l(2) %(2)\r\n\\l(3)\r\n\\l(4) errors"
    out = _legend_text(text, {1: 1, 2: 2, 3: 3, 4: 4}, error_bars={3, 4})
    assert "\\l(1)%(1)" in out and "\\l(2)%(2)" in out and "\\l(3)" not in out and "\\l(4)errors" in out


def test_text_axis():
    from liborigin.export.qti.graphs import Sources, _axis_type

    sources = Sources()
    sources.tables[("T", "Endo")] = ("Endo", {"A": "A"})
    from liborigin.model import AxisSide

    side = AxisSide(labels_type="Text", labels_data="T_Endo", labels_column="A")
    assert _axis_type(side, sources) == "1;Endo_A"
    assert _axis_type(AxisSide(), sources) == "0"
