import json
import subprocess
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

from demo_support import prepare


def main():
    with tempfile.TemporaryDirectory(prefix="systemic-smoke-") as directory:
        root = Path(directory)
        request = prepare(root)

        def call(value, expected=0):
            path = root / "request.json"
            path.write_text(json.dumps(value))
            process = subprocess.run(  # noqa: S603 — fixed installed CLI, no shell
                [
                    str(Path(sys.executable).parent / "systemic-risk-intelligence"),
                    "run",
                    "--file",
                    str(path),
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )  # noqa: S603 — fixed installed CLI, no shell
            assert process.returncode == expected, process.stderr
            return json.loads(process.stdout) if expected == 0 else process.stderr

        first = call(request)
        assert first == call(request)
        assert first["component_id"] == 55
        result = first["result"]
        assert (
            result["defaults"] == ["A", "B", "C"]
            and Decimal(result["contagion_loss"]) == 120
            and Decimal(result["accounting_residual"]) == 0
        )
        assert "must-not-leak" not in call({"private_secret": "must-not-leak"}, 2)
    print(
        "PASS: component 55 actual installed CLI, independent expected values, exact reproduction and redacted invalid input"
    )


if __name__ == "__main__":
    main()
