# **************************************************************************** #
# Project: liborigin-mcp
# License: GNU GPL Version 3 (see LICENSE)
# Copyright (C) by the authors:
#     2026 Vitaliy Pipich <v.pipich@fz-juelich.de>
# Description: tests: the writer registry and origin-convert
# **************************************************************************** #
"""The writer registry and the origin-convert command."""

import subprocess
import sys

import liborigin as m
import pytest
from liborigin import export


def test_formats():
    qti = {f["format"]: f for f in m.formats()}["qti"]
    assert qti["extensions"] == [".qti"] and "graphs3d" in qti["supports"] and "results_log" in qti["options"]


def test_convert_by_suffix(examples, tmp_path):
    report = m.convert(str(examples / "2folder-with-graphs.opj"), target=str(tmp_path / "a.qti"), results_log=False)
    assert report["format"] == "qti" and report["graphs"] == 2 and (tmp_path / "a.qti").exists()


def test_convert_errors(examples, tmp_path):
    opj = str(examples / "2folder-with-graphs.opj")
    with pytest.raises(ValueError, match="unknown format"):
        m.convert(opj, "nope", str(tmp_path / "a.x"))
    with pytest.raises(ValueError, match="no format writes .x"):
        m.convert(opj, target=str(tmp_path / "a.x"))
    with pytest.raises(ValueError, match="unknown options"):
        m.convert(opj, "qti", str(tmp_path / "a.qti"), colour=True)


def test_register_checks_content():
    with pytest.raises(ValueError, match="unknown content"):
        export.register(export.Writer("x", (".x",), "", ("tables", "pictures"), lambda s, t: {}))


def test_command_folder(examples, tmp_path):
    sources = [str(examples / "2folder-with-graphs.opj"), str(examples / "data+graph-7.0.opj")]
    run = subprocess.run(
        [sys.executable, "-m", "liborigin.cli", *sources, "-f", "qti", "-o", str(tmp_path)],
        capture_output=True,
        text=True,
    )
    assert run.returncode == 0, run.stderr
    assert sorted(p.name for p in tmp_path.iterdir()) == ["2folder-with-graphs.qti", "data+graph-7.0.qti"]


def test_command_needs_format(examples):
    run = subprocess.run(
        [sys.executable, "-m", "liborigin.cli", str(examples / "crash.opj")], capture_output=True, text=True
    )
    assert run.returncode == 2 and "give the format" in run.stderr
