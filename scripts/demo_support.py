import json
from pathlib import Path


def prepare(root):
    return json.loads((Path(__file__).resolve().parents[1] / "examples/request.json").read_text())
