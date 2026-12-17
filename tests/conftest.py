from pathlib import Path

import pytest

EXAMPLES = Path(__file__).resolve().parents[1] / "cpp" / "tests" / "examples"


@pytest.fixture
def examples():
    return EXAMPLES
