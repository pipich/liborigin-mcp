# **************************************************************************** #
# Project: liborigin-mcp
# License: GNU GPL Version 3 (see LICENSE)
# Copyright (C) by the authors:
#     2026 Vitaliy Pipich <v.pipich@fz-juelich.de>
# Description: tests: the writer xlsx
# **************************************************************************** #
"""The writer "xlsx": an Excel workbook of the project, read back from its XML."""

import datetime
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

import liborigin as m
import pytest
from liborigin import model
from liborigin.export import xlsx

pytest.importorskip("xlsxwriter")

_NS = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
_REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def _cells(path):
    """{sheet name: {cell ref: value}} of a workbook: numbers as float, text as str."""
    z = zipfile.ZipFile(path)
    strings = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("s:si", _NS):
            strings.append("".join(t.text or "" for t in si.iter(f"{{{_NS['s']}}}t")))
    rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    out = {}
    for sheet in ET.fromstring(z.read("xl/workbook.xml")).find("s:sheets", _NS):
        cells = {}
        for c in ET.fromstring(z.read("xl/" + rels[sheet.get(_REL)])).iter(f"{{{_NS['s']}}}c"):
            v = c.find("s:v", _NS)
            if v is not None:
                cells[c.get("r")] = strings[int(v.text)] if c.get("t") == "s" else float(v.text)
        out[sheet.get("name")] = cells
    return out


def _charts(path):
    z = zipfile.ZipFile(path)
    return [z.read(n).decode() for n in sorted(z.namelist()) if n.startswith("xl/charts/chart")]


def test_registered():
    info = {f["format"]: f for f in m.formats()}["xlsx"]
    assert info["extensions"] == [".xlsx"] and "graphs" in info["supports"] and "graphs3d" not in info["supports"]


def test_tables_contents_and_charts(examples, tmp_path):
    target = tmp_path / "a.xlsx"
    report = m.convert(str(examples / "2folder-with-graphs.opj"), target=str(target))
    assert report["format"] == "xlsx" and report["tables"] == 2 and report["graphs"] == 2
    assert report["charts"] == 2 and report["curves"] == 2 and report["folders"] == 2 and not report["dropped"]
    cells = _cells(target)
    # the contents first, then the windows in the explorer's order
    assert list(cells) == ["Contents", "Book1", "Graph1", "Book2", "Graph2"]
    contents = cells["Contents"]
    assert [contents[f"A{r}"] for r in (2, 3, 4, 5)] == ["Folder1", "Folder1", "Folder2", "Folder2"]
    assert contents["B2"] == "Book1" and contents["C2"] == "worksheet" and contents["E2"] == "Book1"
    # header rows: name (designation), long name; then the values
    book = cells["Book1"]
    assert book["A1"] == "A(X)" and book["B1"] == "B(Y)" and book["A2"] == "x  Axis"
    project = m.interpret.read(str(examples / "2folder-with-graphs.opj"))
    columns = project.workbooks[0].sheets[0].columns
    top = len(xlsx._header(columns))  # name, long name, units, comment
    assert top == 4 and book["B3"] == columns[1].units
    values = columns[1].values
    assert [book.get(f"B{top + 1 + i}") for i in range(len(values))] == values
    # a scatter chart of the sheet's columns, below the header rows
    chart = _charts(target)[0]
    assert "<c:scatterChart>" in chart
    refs = re.findall(r"<c:f>([^<]*)</c:f>", chart)
    last = top + max(i for i, v in enumerate(values) if v is not None) + 1
    assert f"Book1!$A${top + 1}:$A${last}" in refs and f"Book1!$B${top + 1}:$B${last}" in refs
    assert "<c:v>y  Axis</c:v>" in chart  # the series name: Origin's legend text


def test_command_and_results_log(examples, tmp_path):
    import subprocess

    run = subprocess.run(
        [
            sys.executable,
            "-m",
            "liborigin.cli",
            str(examples / "data+graph-7.0.opj"),
            "-o",
            str(tmp_path / "b.xlsx"),
            "--no-results-log",
        ],
        capture_output=True,
        text=True,
    )
    assert run.returncode == 0, run.stderr
    assert '"format": "xlsx"' in run.stdout and "ResultsLog" not in _cells(tmp_path / "b.xlsx")


def test_excel_format():
    assert xlsx._excel_format("yyyy-MM-dd HH:mm:ss", "date") == "yyyy-mm-dd hh:mm:ss"
    assert xlsx._excel_format("dd.MM.yy", "date") == "dd.mm.yy"
    assert xlsx._excel_format("h:mm AP", "time") == "h:mm AM/PM"
    assert xlsx._excel_format("HH:mm:ss.zzz", "time") == "hh:mm:ss.000"
    assert xlsx._excel_format("'Day' d", "date") == '"Day" d'
    assert xlsx._excel_format("", "time") == "hh:mm:ss"


def test_sheet_names():
    names = xlsx._SheetNames()
    assert names("Data1") == "Data1"
    assert names("data1") == "data1-2"  # Excel's names ignore case
    assert names("a/b:c") == "a-b-c" and names.renamed["a/b:c"] == "a-b-c"
    long = names("x" * 40)
    assert len(long) == 31 and len(names("x" * 40)) == 31 and names("History") == "History-2"


def test_month_day():
    assert xlsx._month_day("month", 3.0) == "March" and xlsx._month_day("day", 1.0) == "Sunday"
    assert xlsx._month_day("month", 13.0) == "13.0"


def test_three_d_dropped():
    def graph(template, z):
        curve = model.Curve(type="Line3D", data="T_Book1", x_column="A", y_column="B", z_column=z)
        return model.Graph(
            window=model.Window(name="G"),
            template=template,
            is_3d=True,
            layers=[model.Layer(is_3d=True, curves=[curve])],
        )

    assert not xlsx._flat(graph("gl3D", "C"))
    assert "3-D graph" in xlsx._drop_reason(graph("gl3D", "C"))
    assert xlsx._flat(graph("WATER3D", "C")) and xlsx._flat(graph("gl3D", ""))
    assert xlsx._ternary(graph("TERNARY", "")) and "ternary" in xlsx._drop_reason(graph("GLCMAPTER", "C"))


def test_dates_and_text(tmp_path):
    """Date and time columns as Excel dates with their format; text and empty cells."""
    when = datetime.datetime(2024, 5, 17, 12, 30)
    sheet = model.Sheet(
        name="S",
        index=0,
        columns=[
            model.Column(name="A", role="X", kind="date", datetime_format="dd.MM.yyyy", values=[when, None]),
            model.Column(name="B", kind="text", values=["x", "", "z"]),
            model.Column(name="C", kind="month", values=[2.0]),
        ],
    )
    project = model.Project(
        source="",
        folder=model.Folder(name="p"),
        workbooks=[model.Workbook(window=model.Window(name="Book1"), kind="worksheet", sheets=[sheet])],
    )
    import liborigin.export.xlsx as module

    original = module._read
    module._read = lambda source: project
    try:
        report = module.write("unused.opj", str(tmp_path / "d.xlsx"), results_log=False)
    finally:
        module._read = original
    assert report["tables"] == 1
    cells = _cells(tmp_path / "d.xlsx")["Book1"]
    assert cells["A2"] == pytest.approx((when - datetime.datetime(1899, 12, 30)).total_seconds() / 86400)
    assert cells["B2"] == "x" and "B3" not in cells and cells["B4"] == "z" and cells["C2"] == "February"
    styles = zipfile.ZipFile(tmp_path / "d.xlsx").read("xl/styles.xml").decode()
    assert 'formatCode="dd.mm.yyyy"' in styles


def test_needs_xlsxwriter(examples, tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "xlsxwriter", None)
    with pytest.raises(ValueError, match="XlsxWriter"):
        m.convert(str(examples / "crash.opj"), "xlsx", str(tmp_path / "c.xlsx"))
