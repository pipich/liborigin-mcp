# **************************************************************************** #
# Project: liborigin-mcp
# License: GNU GPL Version 3 (see LICENSE)
# Copyright (C) by the authors:
#     2026 Vitaliy Pipich <v.pipich@fz-juelich.de>
# Description: tests: liborigin's classes and the helpers
# **************************************************************************** #
"""The liborigin classes and helpers on the sample projects in examples/."""

from pathlib import Path

import liborigin as m
import pytest


def test_spreadsheet(examples):
    f = m.OriginFile(str(examples / "data+graph-7.0.opj"))
    assert f.parse()
    assert f.spreadCount() == 1 and f.spread(0).columns[1].values()[:5] == [2.0, 4.0, 5.0, 6.0, None]


def test_folders_and_helpers(examples):
    f = m.OriginFile(str(examples / "2folder-with-graphs.opj"))
    assert f.parse()
    folders = [n.name for d, n in f.projectTree() if d > 1 and n.type == m.ProjectNode.Folder]
    assert folders == ["Folder1", "Folder2"]
    layer = f.graph(1).layers[0]
    assert m.text_to_plain(layer.legend.text, layer, f) == "B"
    assert m.text_to_html(r"x\+(2) \g(m)") == "x<sup>2</sup> μ"
    assert layer.curves[0].lineColor.hex() == "#00a0ff" and m.palette_rgb(1) == (255, 0, 0)
    assert m.origin_datetime(2440587.25).isoformat() == "1970-01-01T06:00:00"
    with pytest.raises(IndexError):
        f.spread(f.spreadCount())


@pytest.mark.parametrize("name,error", [("missing.opj", FileNotFoundError), (None, ValueError)])
def test_bad_files(examples, name, error):
    path = examples / name if name else Path(m.__file__)
    with pytest.raises(error):
        m.OriginFile(str(path))


def test_all_examples_parse(examples):
    for path in sorted(examples.glob("*.opj")):
        assert m.OriginFile(str(path)).parse(), path.name
