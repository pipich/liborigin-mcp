"""The project model (interpret.read) and the writer "json"."""
import json

import liborigin as m
from liborigin import interpret, model


def test_read(examples):
    project = interpret.read(examples / "2folder-with-graphs.opj")
    assert project.origin_version == 9.85
    folder = project.folder
    assert folder.name == "2folder-with-graphs" and [f.name for f in folder.items] == ["Folder1", "Folder2"]
    assert folder.items[0].items == ["Book1", "Graph1"]
    book = project.workbooks[0]
    assert (book.kind, book.window.name, book.window.title, book.window.state) == ("worksheet", "Book1", "Label",
                                                                                   "normal")
    a, b = book.sheets[0].columns
    assert (a.name, a.long_name, a.units, a.comments, a.role, a.kind) == ("A", "x  Axis", "s", ["Time"], "X",
                                                                          "numeric")
    assert b.role == "Y" and len(a.values) == 32 and a.values[0] == 1.0


def test_label_lines():
    lines = interpret._label_lines("Size@${[0|4|TREE|12]}<UserInfo/>\r\nnm\r\n\r\nfirst\r\n\r\nsecond\r\n")
    assert lines == ("Size", "nm", ["first", "second"])
    assert interpret._label_lines("") == ("", "", [])


def test_json(examples, tmp_path):
    out = tmp_path / "p.json"
    report = m.convert(str(examples / "2folder-with-graphs.opj"), "json", str(out))
    assert report["format"] == "json" and report["tables"] == 2 and report["folders"] == 2
    assert report["skipped"]["graphs"] == 2
    document = json.loads(out.read_text())
    assert document["model"] == "liborigin" and document["version"] == model.MODEL_VERSION
    column = document["project"]["workbooks"][0]["sheets"][0]["columns"][0]
    assert column["units"] == "s" and column["values"][:2] == [1.0, 2.0]
    m.convert(str(examples / "2folder-with-graphs.opj"), "json", str(out), values=False)
    column = json.loads(out.read_text())["project"]["workbooks"][0]["sheets"][0]["columns"][0]
    assert "values" not in column and column["count"] == 32


def test_json_values():
    import datetime
    from liborigin.export.json import _plain
    assert _plain([float("nan"), datetime.datetime(2001, 2, 3, 4, 5), (1.0, 2.0)]) == [
        None, "2001-02-03T04:05:00", [1.0, 2.0]]
