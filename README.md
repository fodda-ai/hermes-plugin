# Fodda Plugin for Hermes Agent

Query Fodda's 381+ expert-curated market intelligence knowledge graphs, 100+ live institutional data feeds, corporate earnings Q&A, and 75+ living Human Agents directly from [Hermes Agent](https://hermes-agent.nousresearch.com).

## Features

Exposes **6 consolidated tools** designed for low context overhead and reliable scheduled runs:

| Tool | Modes / Scopes | Purpose |
|---|---|---|
| `fodda_discover` | `capabilities`, `recon`, `graphs`, `experts`, `account` | Unbilled discovery of Fodda coverage, curated graphs, living Human Agents, and account status. |
| `fodda_search` | `domain`, `report`, `expert`, `batch`, `statistics`, `supplemental` | Semantic search across curated trend graphs, industry reports, expert graphs, up to 10 batched queries, verified statistics, and live institutional feeds. |
| `fodda_brand_intel` | `dossier`, `earnings`, `divergence`, `validated_trends` | Cross-graph brand dossiers, corporate earnings Q&A snapshots, management deflection reads, and earnings-corroborated trends. |
| `fodda_consult_expert` | `find`, `human_agent`, `analyst` | Discover and consult living **Human Agents** (kept strictly distinct from Classic Agents and Synthetic Analysts). |
| `fodda_verify_claim` | — | Fact-check market, brand, or consumer claims against curated knowledge graphs and earnings disclosures. |
| `fodda_research` | `deep_dive`, `comms_plan`, `status` | Launch and poll autonomous Deep Dive reports and audience-led Brand Connections Plans. |

## Installation

### From the Hermes Plugin Catalog (once listed)

```bash
hermes plugins install fodda
hermes plugins enable fodda
```

### From GitHub (immediate)

```bash
git clone https://github.com/fodda-ai/hermes-plugin ~/.hermes/plugins/fodda
hermes plugins enable fodda
```

### Alternative: Native Streamable HTTP MCP (zero-code)

If you want Fodda's full hosted MCP surface immediately without installing a Python plugin, add this to `~/.hermes/config.yaml`:

```yaml
mcp_servers:
  fodda:
    url: "https://mcp.fodda.ai/mcp"
    transport: "streamable"
    headers:
      Authorization: "Bearer YOUR_FODDA_API_KEY"
```

## Configuration & Authentication

During `hermes plugins install`, Hermes prompts for `FODDA_API_KEY` and stores it in your profile's secret scope.

- **Account API key (recommended for headless & scheduled runs):** Create a free key at [app.fodda.ai](https://app.fodda.ai). The Base Free Plan includes 100 API calls per month (50 calls/day burst cap). See current published plans at [www.fodda.ai/pricing](https://www.fodda.ai/pricing).
- **Optional environment overrides:**
  - `FODDA_API_BASE_URL` — override the default `https://api.fodda.ai` endpoint.
  - `FODDA_X402_PAYMENT` — optional `PAYMENT-SIGNATURE` header for autonomous x402 Base USDC settlement.
  - `FODDA_AP2_MANDATE` — optional `X-AP2-Mandate` header for Google AP2 mandates.
- **Unattended / scheduled run safety:** If an account reaches its allowance or lacks a key, billable endpoints return a structured non-retryable `402` response containing Fodda's `human_bridge` message, `signup_url`, `pricing_url`, and `payment_rails` so Hermes surfaces the upgrade link cleanly without spinning in a retry loop.

## Disclosure (External Network & Credentials)

- **External API calls:** All tool calls send HTTPS requests exclusively to `https://api.fodda.ai` (or the user-configured `FODDA_API_BASE_URL`) using Python's standard library `urllib` with `User-Agent: fodda-hermes-plugin/1.0.0`.
- **Credentials:** Reads `FODDA_API_KEY` (and optional payment/base-URL overrides) strictly through Hermes `agent.secret_scope.get_secret()` (falling back to environment variables only when run outside Hermes). Never reads local credential files, never executes shell commands, and never modifies Hermes core state.
- **Zero third-party Python dependencies:** Runs purely on Python's standard library.

## Local Validation & Testing

```bash
python3 -m unittest discover -s tests -v
hermes plugins validate . --install-deps
hermes plugins doctor .
```

## License

MIT — see [LICENSE](LICENSE).
