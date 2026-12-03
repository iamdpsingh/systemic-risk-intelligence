import copy
from decimal import Decimal

import pytest

from platform_systemic.engine import analyze


def test_exact_cascade_rounds_cycles_and_accounting(example):
    out = analyze(example)
    assert out["defaults"] == ["A", "B", "C"]
    nodes = {n["id"]: n for n in out["institutions"]}
    assert [nodes[n]["default_round"] for n in ["A", "B", "C"]] == [0, 1, 2]
    assert list(map(Decimal, [nodes[n]["remaining_equity"] for n in ["A", "B", "C"]])) == [
        -10,
        -10,
        -10,
    ]
    assert Decimal(out["direct_loss"]) == 100 and Decimal(out["contagion_loss"]) == 120
    assert Decimal(out["accounting_residual"]) == 0 and len(out["events"]) == 3
    assert "not known zero" in out["coverage_warning"]
    assert out == analyze(copy.deepcopy(example))


def test_disconnected_baseline_and_isolated_direct_shock(example):
    example["exposures"] = []
    example["shocks"] = []
    example["single_node_stress"] = False
    out = analyze(example)
    assert out["defaults"] == [] and Decimal(out["remaining_equity"]) == 190
    assert all(n["largest_debtor_share"] is None for n in out["institutions"])
    example["shocks"] = [{"id": "A", "loss": "100", "source_ids": ["synthetic"]}]
    assert analyze(example)["defaults"] == ["A"]


def test_boundary_recovery_sensitivity_and_complete_assertion(example):
    example["exposures"][0]["lgd"] = ".5"
    out = analyze(example)
    assert out["defaults"] == ["A"] and Decimal(out["contagion_loss"]) == 30
    example["exposures"][0]["amount"] = "100"
    assert analyze(example)["defaults"] == ["A", "B", "C"]
    example["coverage"]["status"] = "complete"
    assert "operator assertion" in analyze(example)["coverage_warning"]


def test_single_node_reruns_ignore_request_shocks_and_order(example):
    before = analyze(example)
    example["shocks"] = []
    assert analyze(example)["single_node_stress"] == before["single_node_stress"]
    example["shocks"] = [{"id": "A", "loss": "100", "source_ids": ["synthetic"]}]
    for key in ["institutions", "exposures"]:
        example[key].reverse()
    after = analyze(example)
    for key in ["institutions", "events", "single_node_stress", "defaults"]:
        assert before[key] == after[key]


def test_simultaneous_failures_lgd_zero_and_no_premature_propagation(example):
    example["institutions"][1]["capital"] = "100"
    example["exposures"][0]["lgd"] = "0"
    example["shocks"].append({"id": "C", "loss": "40", "source_ids": ["synthetic"]})
    out = analyze(example)
    assert out["defaults"] == ["A", "C"]
    assert Decimal(out["contagion_loss"]) == 10
    assert next(n for n in out["institutions"] if n["id"] == "B")["default_round"] is None


@pytest.mark.parametrize(
    "mutation",
    [
        lambda r: r.update(currency="US1"),
        lambda r: r["coverage"].update(status="inferred"),
        lambda r: r["institutions"][0].update(capital="0"),
        lambda r: r["exposures"][0].update(creditor="unknown"),
        lambda r: r["exposures"][0].update(creditor="A"),
        lambda r: r["exposures"].append(copy.deepcopy(r["exposures"][0])),
        lambda r: r["exposures"][0].update(amount="0"),
        lambda r: r["exposures"][0].update(lgd="1.1"),
        lambda r: r["shocks"][0].update(id="unknown"),
        lambda r: r["shocks"][0].update(loss="-1"),
        lambda r: r.update(single_node_stress="yes"),
    ],
)
def test_untrusted_network_inputs_rejected(example, mutation):
    mutation(example)
    with pytest.raises(ValueError):
        analyze(example)


def test_single_node_work_budget(example):
    example["institutions"] = [
        {"id": f"n{i}", "capital": "100", "source_ids": ["synthetic"]} for i in range(100)
    ]
    example["exposures"] = [
        {
            "creditor": f"n{i}",
            "debtor": f"n{j}",
            "amount": "1",
            "lgd": "1",
            "source_ids": ["synthetic"],
        }
        for i in range(20)
        for j in range(20, 40)
    ]
    example["shocks"] = []
    with pytest.raises(ValueError, match="budget"):
        analyze(example)
