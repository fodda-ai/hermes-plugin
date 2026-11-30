# Changelog

All notable changes to `fodda-ai/hermes-plugin` are documented in this file.

## [1.0.1] - 2026-11-30

### Security
- **Strict Hermes profile secret isolation (`client.py`):** `_get_secret()` now returns `agent.secret_scope.get_secret(name)` exclusively when running inside Hermes (never swallowing errors or falling back to `os.environ`, including for `FODDA_API_URL`), preventing cross-profile credential leakage on multi-profile gateways.
- **Redirect protection (`client.py`):** Replaced bare `urllib.request.urlopen` with an opener using `_SafeRedirectHandler` that refuses cross-host and HTTPS→HTTP downgrade redirects and strips `X-API-Key`, `Authorization`, `PAYMENT-SIGNATURE`, and `X-AP2-Mandate` on redirects.
- Added unit tests in `tests/test_plugin.py` verifying profile secret isolation and redirect safety.

## [1.0.0] - 2026-11-28

### Added
- Initial Hermes Agent standalone plugin (`plugin.yaml`, `__init__.py`, `client.py`, `schemas.py`).
- 6 consolidated tools backed by `https://api.fodda.ai`:
  - `fodda_discover` (`capabilities`, `recon`, `graphs`, `experts`, `account`)
  - `fodda_search` (`domain`, `report`, `expert`, `batch`, `statistics`, `supplemental`)
  - `fodda_brand_intel` (`dossier`, `earnings`, `divergence`, `validated_trends`)
  - `fodda_consult_expert` (`find`, `human_agent`, `analyst`)
  - `fodda_verify_claim`
  - `fodda_research` (`deep_dive`, `comms_plan`, `status`)
- Standard-library-only HTTP client (`User-Agent: fodda-hermes-plugin/1.0.0`) with Hermes `agent.secret_scope.get_secret()` integration and structured non-retryable `402` (`human_bridge` + `payment_rails`), `403`, and `429` handling.
- Unit test suite (`tests/test_plugin.py`) and Hermes Plugin Catalog entry template (`catalog/fodda.yaml`).
