# Local v0.1 verification — 2026-12-03

Tested source: `39ee3e509d500cd08788f8130831a281aedefb94`. Later evidence/CI-only commits do not change runtime, tests, scripts or dependencies. [Acceptance gate](ACCEPTANCE.md) and [specification](SPECIFICATION.md) define this release. Original fixtures are synthetic.

| Check | Observed result |
| --- | --- |
| Unit/contract tests | 21 passed |
| Statement coverage | 100.00% (required ≥90%) |
| Locked lint/format | Passed |
| Actual installed CLI smoke | Passed; known results, exact reproduction, redacted invalid input |
| Benchmark | 100 stateless example analyses in 5.572 ms / 15,000 ms predeclared budget |
| Resolved dependency audit | No known vulnerabilities reported at verification time |
| Wheel/source build | Passed; MIT license expression/file and owner metadata verified |

```sh
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pytest -q --cov=platform_systemic --cov-report=term-missing --cov-fail-under=90
uv run python scripts/smoke.py
uv run python scripts/benchmark.py
uv run pip-audit --skip-editable --format json
uv build
```

Raw evidence: [tests](test-results.txt), [CLI smoke](smoke-results.txt), [benchmark/environment](benchmark.json), [audit JSON](dependency-audit.json), [audit output](dependency-audit-results.txt), [build](build-results.txt), [lint](lint-results.txt), [format](format-results.txt). Local tests ran on the Python version recorded in the benchmark. GitHub Actions repeats the locked gate on Python 3.12 and 3.13; successful exact-commit CI is separately recorded in the private registry upon completion.

Evidence validates the supplied numerical contracts, knowledge gates and rejection behavior. Statement coverage is not branch coverage or economic/model validation. Source timestamps/completeness/coefficients are operator assertions. Decimal arithmetic is rounded to the declared 60-digit context when necessary. Audits do not exclude unknown vulnerabilities. No external dataset/model calibration, regulatory certification, live trading or production deployment is claimed.

## Actual sixty-three-component integration

[Raw local result](integration-results.txt) · [62 pinned public sibling revisions](integration-versions.json).

```sh
uv run python scripts/integration_stress.py --workspace ..
```

Actual installed CLIs exchange 62 lagged same-unit factor changes → 63 supplied portfolio sensitivities (NAV 1765, market PnL -220, exit cost 15, residual gross 150) → 55 supplied capital shock 235 (A capital buffer 200, other liabilities assumed fixed). The cascade charges three directed claims once, defaults A/B/C in rounds 0/1/2, recognizes contagion loss 120 and remaining equity -65, with zero accounting residual in this fixture. Baseline identity disables exit costs explicitly; simultaneous issuer losses, missing sensitivity, future source and unknown link are tested. The previous sixty-component verification runs first. No sibling is replaced by a mock. CI repeats these scenarios at pinned sibling revisions.

The portfolio-to-capital adapter is a supplied hypothetical assumption, not an inferred balance sheet. Historical scenario labels/provenance are operator assertions, not verified history. Finite fixed-LGD cascades do not model endogenous recoveries, clearing payments, funding/fire-sale channels or real-world systemic-risk probabilities. See the public specification for remaining limits.
