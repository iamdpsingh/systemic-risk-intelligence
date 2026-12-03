# Systemic Risk Intelligence

Component **55** of the Global Financial Intelligence & Quantitative Trading Platform. Independent, stateless Python library and JSON CLI; documented local v0.1 scope.

```sh
uv sync --locked
uv run systemic-risk-intelligence run --file examples/request.json
uv run pytest -q --cov=platform_systemic --cov-fail-under=90
```

Use `from platform_systemic.engine import analyze` for the library. Requests are strict JSON; results use `local-analysis-v1`, component ID and input SHA-256. Decimal values are strings/integers; binary JSON floats are rejected. The [specification](docs/SPECIFICATION.md), [acceptance gate](docs/ACCEPTANCE.md) and [security limits](SECURITY.md) define supported behavior. The bundled example is original synthetic data. No external dataset is redistributed.

Shared planning is in the separate private context repository, used at revision `c72895a`. Existing local parsing/CLI utilities were reused from this owner's component 54; the model implementation and tests here are new. No sibling is a required runtime dependency. Inspiration is product-level, not feature parity or vendor integration.

## Verification

[Recorded test/build/CLI evidence](docs/TEST_REPORT.md).

## Owner and license

Owned and maintained by **Dhruv Pratap Singh**. [GitHub](https://github.com/iamdpsingh) · [LinkedIn](https://in.linkedin.com/in/dhruvpratapsingh30) · [Portfolio](https://iamdpsingh.vercel.app/).

[MIT License](LICENSE). Profile links are informational attribution, not additional license terms. Dependencies retain their own licenses.
