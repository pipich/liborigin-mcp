# **************************************************************************** #
# Project: liborigin-mcp
# License: GNU GPL Version 3 (see LICENSE)
# Copyright (C) by the authors:
#     2026 Vitaliy Pipich <v.pipich@fz-juelich.de>
# Description: test fixtures: the sample projects of cpp/tests/examples
# **************************************************************************** #
from pathlib import Path

import pytest

EXAMPLES = Path(__file__).resolve().parents[1] / "cpp" / "tests" / "examples"


@pytest.fixture
def examples():
    return EXAMPLES
