# **************************************************************************** #
# Project: liborigin-mcp
# License: GNU GPL Version 3 (see LICENSE)
# Copyright (C) by the authors:
#     2026 Vitaliy Pipich <v.pipich@fz-juelich.de>
# Description: tests: the project model against the golden files
# **************************************************************************** #
"""The project model of liborigin's sample projects against tests/golden/*.json: a change of what interpret reads
shows as a diff of these files. After an intended change: LIBORIGIN_GOLDEN=update pytest tests/test_golden.py"""

import json
import os
from pathlib import Path

import pytest
from liborigin.export.json import project_dict
from liborigin.interpret import read

GOLDEN = Path(__file__).resolve().parent / "golden"
SAMPLES = ["2folder-with-graphs", "data+graph-7.0", "reciprocal-scale-x"]  # crash.opj: upstream's test, the corpus


@pytest.mark.parametrize("name", SAMPLES)
def test_golden(examples, name):
    data = project_dict(read(examples / f"{name}.opj"))
    data.pop("source")  # the path on this machine
    text = json.dumps(data, indent=1, ensure_ascii=False) + "\n"
    golden = GOLDEN / f"{name}.json"
    if os.environ.get("LIBORIGIN_GOLDEN") == "update":
        GOLDEN.mkdir(exist_ok=True)
        golden.write_text(text, encoding="utf-8")
    assert text == golden.read_text(encoding="utf-8")
