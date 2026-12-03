import json
from pathlib import Path

import pytest


@pytest.fixture
def example():
    return json.loads((Path(__file__).resolve().parents[1] / "examples/request.json").read_text())
