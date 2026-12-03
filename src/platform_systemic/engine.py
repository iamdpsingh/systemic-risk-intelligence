"""Synchronous fixed-LGD default cascades on explicitly supplied claims."""

from decimal import Decimal

from .common import digest, num, obj, precision, rows, text
from .evidence import identified, references, sources


def cascade(capital, edges, direct):
    remaining = {node: value - direct.get(node, Decimal(0)) for node, value in capital.items()}
    default_round = {node: 0 for node in capital if remaining[node] <= 0}
    frontier = set(default_round)
    events = []
    losses = {node: Decimal(0) for node in capital}
    round_number = 0
    while frontier:
        round_number += 1
        for creditor, debtor, amount, lgd in edges:
            if debtor in frontier:
                loss = amount * lgd
                remaining[creditor] -= loss
                losses[creditor] += loss
                events.append(
                    {
                        "round": round_number,
                        "creditor": creditor,
                        "debtor": debtor,
                        "loss": str(loss),
                    }
                )
        frontier = {node for node in capital if node not in default_round and remaining[node] <= 0}
        default_round.update({node: round_number for node in frontier})
    return remaining, losses, default_round, events


@precision
def analyze(request):
    obj(
        request,
        [
            "as_of",
            "sources",
            "currency",
            "coverage",
            "institutions",
            "exposures",
            "shocks",
            "single_node_stress",
        ],
    )
    as_of, evidence = sources(request)
    currency = text(request["currency"], 3)
    if (
        len(currency) != 3
        or not currency.isascii()
        or not currency.isupper()
        or not currency.isalpha()
    ):
        raise ValueError("Three-letter base currency required")
    coverage = obj(request["coverage"], ["status", "description", "source_ids"])
    if coverage["status"] not in {"complete", "partial"}:
        raise ValueError("Explicit network coverage assertion required")
    text(coverage["description"], 2000)
    references(coverage["source_ids"], evidence)
    institutions = identified(request["institutions"], 100)
    capital = {}
    for identity, institution in institutions.items():
        obj(institution, ["id", "capital", "source_ids"])
        references(institution["source_ids"], evidence)
        value = num(institution["capital"], 0)
        if value == 0:
            raise ValueError("Positive starting capital required")
        capital[identity] = value
    capital = dict(sorted(capital.items()))
    edges = []
    seen = set()
    for exposure in rows(request["exposures"], 1000, empty=True):
        obj(exposure, ["creditor", "debtor", "amount", "lgd", "source_ids"])
        creditor, debtor = exposure["creditor"], exposure["debtor"]
        if (
            creditor not in capital
            or debtor not in capital
            or creditor == debtor
            or (creditor, debtor) in seen
        ):
            raise ValueError("Unique directed claims between known distinct institutions required")
        references(exposure["source_ids"], evidence)
        seen.add((creditor, debtor))
        amount, lgd = num(exposure["amount"], 0), num(exposure["lgd"], 0, 1)
        if amount == 0:
            raise ValueError("Omit zero-sized edges")
        edges.append((creditor, debtor, amount, lgd))
    edges.sort()
    shocks = identified(request["shocks"], 100, empty=True)
    direct = {}
    for node, shock in shocks.items():
        obj(shock, ["id", "loss", "source_ids"])
        if node not in capital:
            raise ValueError("Unknown shocked institution")
        references(shock["source_ids"], evidence)
        direct[node] = num(shock["loss"], 0)
    if type(request["single_node_stress"]) is not bool:
        raise ValueError("Boolean single-node stress flag required")
    if request["single_node_stress"] and len(capital) ** 2 * max(1, len(edges)) > 1000000:
        raise ValueError("Single-node sensitivity work budget exceeded")
    remaining, losses, defaults, events = cascade(capital, edges, direct)
    details = []
    for node in capital:
        claims = [(debtor, amount) for creditor, debtor, amount, _ in edges if creditor == node]
        gross_claims = sum((amount for _, amount in claims), Decimal(0))
        details.append(
            {
                "id": node,
                "initial_capital": str(capital[node]),
                "direct_loss": str(direct.get(node, Decimal(0))),
                "contagion_loss": str(losses[node]),
                "remaining_equity": str(remaining[node]),
                "default_round": defaults.get(node),
                "gross_claims": str(gross_claims),
                "claims_to_capital": str(gross_claims / capital[node]),
                "largest_debtor_share": str(
                    max((amount for _, amount in claims), default=Decimal(0)) / gross_claims
                )
                if gross_claims
                else None,
            }
        )
    sensitivities = []
    if request["single_node_stress"]:
        for node in capital:
            _, scenario_losses, scenario_defaults, _ = cascade(
                capital, edges, {node: capital[node]}
            )
            sensitivities.append(
                {
                    "seed": node,
                    "default_count": len(scenario_defaults),
                    "additional_defaults": sorted(set(scenario_defaults) - {node}),
                    "contagion_loss": str(sum(scenario_losses.values(), Decimal(0))),
                }
            )
    direct_total, contagion_total = (
        sum(direct.values(), Decimal(0)),
        sum(losses.values(), Decimal(0)),
    )
    warning = (
        "Partial supplied network: unobserved links are not known zero exposures"
        if coverage["status"] == "partial"
        else "Completeness is an operator assertion, not verified external coverage"
    )
    return {
        "model": "fixed-lgd-default-cascade-v1",
        "as_of": as_of,
        "currency": currency,
        "assumptions_sha256": digest(request),
        "coverage": coverage,
        "coverage_warning": warning,
        "institutions": details,
        "defaults": sorted(defaults),
        "direct_loss": str(direct_total),
        "contagion_loss": str(contagion_total),
        "remaining_equity": str(sum(remaining.values(), Decimal(0))),
        "accounting_residual": str(
            sum(capital.values(), Decimal(0))
            - direct_total
            - contagion_total
            - sum(remaining.values(), Decimal(0))
        ),
        "events": events,
        "single_node_stress": sensitivities,
        "interpretation": "Conditional supplied-network vulnerabilities; no default probabilities or real-world systemic-risk classification",
    }
