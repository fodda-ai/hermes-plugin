# Changelog

All notable changes to `fodda-ai/hermes-plugin` are documented in this file.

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
