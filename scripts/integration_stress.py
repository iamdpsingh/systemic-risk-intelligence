"""Actual 63-component verification with a supplied scenario → portfolio → capital adapter."""

import argparse
import copy
import json
import subprocess
import tempfile
from decimal import Decimal
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", type=Path, default=Path(__file__).resolve().parents[2])
    workspace = parser.parse_args().workspace.resolve()
    own = Path(__file__).resolve().parents[1]
    prior = workspace / "prop-firm-intelligence"
    previous = subprocess.run(  # noqa: S603 — trusted installed sibling verification, no shell
        [
            str(prior / ".venv/bin/python"),
            str(prior / "scripts/integration_execution.py"),
            "--workspace",
            str(workspace),
        ],
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert previous.returncode == 0 and "PASS: sixty actual components" in previous.stdout, (
        previous.stderr
    )
    projects = {
        slug: workspace / slug for slug in ["economic-scenario-simulator", "stress-testing-engine"]
    }
    projects["systemic-risk-intelligence"] = own
    with tempfile.TemporaryDirectory(prefix="sixty-three-component-stress-") as directory:
        path = Path(directory) / "request.json"

        def fixture(slug):
            return json.loads((projects[slug] / "examples/request.json").read_text())

        def call(slug, request, expected=0):
            path.write_text(json.dumps(request))
            process = subprocess.run(  # noqa: S603 — explicit installed sibling CLI, no shell
                [str(projects[slug] / ".venv/bin" / slug), "run", "--file", str(path)],
                capture_output=True,
                text=True,
                timeout=30,
            )
            assert process.returncode == expected, f"{slug}: {process.stderr}"
            if expected:
                assert "must-not-leak" not in process.stderr
                return None
            result = json.loads(process.stdout)
            assert result["contract"] == "local-analysis-v1"
            return result["result"]

        scenario, stress, systemic = (
            "economic-scenario-simulator",
            "stress-testing-engine",
            "systemic-risk-intelligence",
        )
        scenario_request = fixture(scenario)
        generated = call(scenario, scenario_request)
        assert generated == call(scenario, scenario_request)
        baseline, adverse = generated["scenarios"]
        assert list(map(Decimal, adverse["paths"][0]["change"])) == [-20, -40]
        assert list(map(Decimal, adverse["paths"][1]["change"])) == [0, Decimal(".01")]
        stress_request = fixture(stress)
        # Explicit same-unit, same-date adapter. Fixture decimals fit both public input bounds.
        stress_request["scenarios"][0]["shocks"] = [
            {"id": p["id"], "unit": p["unit"], "change": p["change"][-1]} for p in adverse["paths"]
        ]
        stressed = call(stress, stress_request)
        assert stressed == call(stress, stress_request)
        portfolio = stressed["scenarios"][0]
        assert Decimal(portfolio["market_pnl"]) == -220
        assert Decimal(portfolio["liquidation_cost"]) == 15
        assert Decimal(portfolio["residual_gross"]) == 150
        assert Decimal(portfolio["stressed_nav"]) == 1765
        assert Decimal(portfolio["capital_shortfall"]) == 35
        # Institution A's supplied capital buffer is 200 against this synthetic 2000-NAV book.
        # The adapter assumes all book PnL reduces that buffer, with other liabilities fixed.
        systemic_request = fixture(systemic)
        systemic_request["institutions"][0]["capital"] = "200"
        systemic_request["shocks"][0]["loss"] = str(max(Decimal(0), -Decimal(portfolio["pnl"])))
        network = call(systemic, systemic_request)
        assert network == call(systemic, systemic_request)
        assert network["defaults"] == ["A", "B", "C"]
        assert Decimal(network["direct_loss"]) == 235 and Decimal(network["contagion_loss"]) == 120
        assert (
            Decimal(network["remaining_equity"]) == -65
            and Decimal(network["accounting_residual"]) == 0
        )
        assert [r["default_round"] for r in network["institutions"]] == [0, 1, 2]
        assert len(network["events"]) == 3 and "not known zero" in network["coverage_warning"]
        # Baseline identity deliberately disables liquidation costs, rather than hiding them.
        baseline_request = copy.deepcopy(stress_request)
        baseline_request["scenarios"][0]["shocks"] = [
            {"id": p["id"], "unit": p["unit"], "change": p["change"][-1]} for p in baseline["paths"]
        ]
        for position in baseline_request["positions"]:
            position["liquidity"]["haircut"] = "0"
        assert Decimal(call(stress, baseline_request)["scenarios"][0]["pnl"]) == 0
        systemic_request["shocks"] = []
        assert call(systemic, systemic_request)["defaults"] == []
        # Simultaneous supplied issuer defaults fully write down both marked claims.
        correlated = copy.deepcopy(stress_request)
        correlated["scenarios"][0]["defaults"] = [
            {"id": "issuer-A", "loss_fraction": "1"},
            {"id": "issuer-B", "loss_fraction": "1"},
        ]
        assert Decimal(call(stress, correlated)["scenarios"][0]["stressed_nav"]) == 500
        incomplete = copy.deepcopy(stress_request)
        incomplete["positions"][0]["sensitivities"].pop()
        call(stress, incomplete, 2)
        future = copy.deepcopy(scenario_request)
        future["sources"][0]["available_at"] = "2030-01-01T00:00:00Z"
        call(scenario, future, 2)
        systemic_request["exposures"][0]["debtor"] = "unknown"
        call(systemic, systemic_request, 2)
        for slug in projects:
            call(slug, {"private_secret": "must-not-leak"}, 2)
    print(
        "PASS: sixty-three actual components; supplied lagged economic scenario → same-unit portfolio stress (NAV 1765, cost 15, residual gross 150) → supplied capital-buffer shock 235 → finite default cascade (contagion 120, equity -65, residual 0). Baseline, correlated failures, deterministic reproduction and incomplete/future/unknown input rejection passed; previous sixty-component workflow passed. Synthetic conditional models only; no calibrated probabilities or real-world systemic-risk classification."
    )


if __name__ == "__main__":
    main()
