# **************************************************************************** #
# Project: liborigin-mcp
# License: GNU GPL Version 3 (see LICENSE)
# Copyright (C) by the authors:
#     2026 Vitaliy Pipich <v.pipich@fz-juelich.de>
# Description: tests: the writer jupyter
# **************************************************************************** #
"""The writer "jupyter": a notebook of the project, its data in it, its graphs as matplotlib code."""

import base64
import json
import zlib

import liborigin as m
import pytest
from liborigin import model
from liborigin.export import jupyter


def _notebook(path):
    nb = json.loads(path.read_text(encoding="utf-8"))
    code = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    return nb, code


def _data(code):
    namespace = {}
    exec(code[0], namespace)
    return json.loads(zlib.decompress(base64.b64decode("".join(namespace["_DATA"]))))


def test_registered():
    info = {f["format"]: f for f in m.formats()}["jupyter"]
    assert info["extensions"] == [".ipynb"] and "graphs3d" in info["supports"]


def test_notebook(examples, tmp_path):
    target = tmp_path / "a.ipynb"
    report = m.convert(str(examples / "2folder-with-graphs.opj"), target=str(target))
    assert report["format"] == "jupyter" and report["tables"] == 2 and report["graphs"] == 2
    assert report["curves"] == 2 and report["folders"] == 2 and not report["dropped"]
    nb, code = _notebook(target)
    assert nb["nbformat"] == 4 and nb["nbformat_minor"] == 5 and all("id" in c for c in nb["cells"])
    assert nb["cells"][1]["metadata"] == {"jupyter": {"source_hidden": True}}  # the data
    # the data: every column of the project, its values as the model has them
    project = m.interpret.read(str(examples / "2folder-with-graphs.opj"))
    data = _data(code)
    for book in project.workbooks:
        columns = data["tables"][book.window.name]["columns"]
        assert [c["name"] for c in columns] == [c.name for c in book.sheets[0].columns]
        assert [c["values"] for c in columns] == [c.values for c in book.sheets[0].columns]
    assert columns[0]["long_name"] == project.workbooks[1].sheets[0].columns[0].long_name
    # the windows in the explorer's order, each graph as code that compiles
    headings = [c["source"][0] for c in nb["cells"] if c["cell_type"] == "markdown"][1:]
    assert [h.split()[1] for h in headings] == ["Book1", "Graph1", "Book2", "Graph2"]
    graphs = [c for c in code if "fig = plt.figure" in c]
    assert len(graphs) == 2 and "ax1.plot(x1, y1" in graphs[0] and "ax1.legend(" in graphs[0]
    for c in code:
        compile(c, "cell", "exec")


def test_runs(examples, tmp_path):
    """The notebook runs: its tables, matrices and graphs (headless)."""
    pytest.importorskip("pandas")
    matplotlib = pytest.importorskip("matplotlib")
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    for name in ("2folder-with-graphs", "data+graph-7.0", "reciprocal-scale-x"):
        target = tmp_path / f"{name}.ipynb"
        m.convert(str(examples / f"{name}.opj"), "jupyter", str(target))
        _, code = _notebook(target)
        namespace, figures = {}, []
        for c in code:
            namespace["plt"] = plt
            original = plt.show
            plt.show = lambda figures=figures: (figures.append(plt.gcf()), plt.close("all"))
            try:
                exec(c, namespace)
            finally:
                plt.show = original
        assert figures and namespace["table"]("Book1" if name != "data+graph-7.0" else "Data1").shape[1] == 2


def test_text():
    t = model.Text(plain="kJ mol-1", html="kJ mol<sup>-1</sup>")
    assert jupyter._mpl_text(t) == r"kJ mol$^{\mathrm{-1}}$"
    assert jupyter._mpl_text(model.Text(plain="t0.99 (s)", html="t<sub>0.99</sub> (s)")) == r"t$_{\mathrm{0.99}}$ (s)"
    assert jupyter._mpl_text(model.Text(plain="costs $5 %(1)", html="costs $5 %(1)")) == r"costs \$5"
    assert jupyter._q(1e-11) == "1e-11" and jupyter._q(float("nan")) == "np.nan"


def test_legend_names():
    legend = model.Text(markup="\\l(1) %(1)\n\\l(2) second", plain="first\nsecond")
    assert jupyter._legend_names(legend) == {1: "first", 2: "second"}


def test_ternary_dropped():
    graph = model.Graph(
        window=model.Window(name="G"),
        template="TERNARY",
        layers=[model.Layer(curves=[model.Curve(type="Scatter", data="T_Book1")])],
    )
    assert "ternary" in jupyter._drop_reason(graph)
