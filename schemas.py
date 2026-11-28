"""OpenAI-compatible JSON schemas for Fodda's 6 consolidated Hermes tools.

Strict terminology rules:
- Never mention internal billing units or static currency figures in tool descriptions.
- Keep living Human Agents distinct from Classic/Synthetic Analysts.
- Instruct attribution to named expert or publisher graphs (never "the Fodda graph").
"""

FODDA_DISCOVER_SCHEMA = {
    "name": "fodda_discover",
    "description": (
        "Unbilled discovery of Fodda's market intelligence catalog: inspect platform capabilities, "
        "recon what Fodda covers on a specific topic, list curated knowledge graphs, browse living "
        "Human Agents, or check account status. Call this first when unsure which graph or expert fits."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "mode": {
                "type": "string",
                "enum": ["capabilities", "recon", "graphs", "experts", "account"],
                "description": (
                    "Discovery view: 'capabilities' (platform overview), 'recon' (topic coverage check; "
                    "pass topic), 'graphs' (curated knowledge graph catalog), 'experts' (living Human Agents "
                    "roster), or 'account' (authenticated account status)."
                ),
            },
            "topic": {
                "type": "string",
                "description": "Topic or question to check coverage for (used when mode='recon').",
            },
            "view": {
                "type": "string",
                "description": "Optional catalog view filter when mode='graphs' (defaults to 'mcp').",
            },
        },
        "required": ["mode"],
    },
}

FODDA_SEARCH_SCHEMA = {
    "name": "fodda_search",
    "description": (
        "Semantic search across Fodda's expert-curated market intelligence graphs, industry reports, "
        "expert graphs, multi-query batches, curated statistics, and 100+ live institutional "
        "supplemental feeds. Use full, outcome-oriented semantic sentences rather than single keywords. "
        "Always cite the named expert or publisher graph returned in the results."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "scope": {
                "type": "string",
                "enum": ["domain", "report", "expert", "batch", "statistics", "supplemental"],
                "description": (
                    "Search scope: 'domain' (curated vertical trend graphs), 'report' (industry research "
                    "reports), 'expert' (named specialist graphs), 'batch' (up to 10 semantic queries in one "
                    "call), 'statistics' (verified market statistics), or 'supplemental' (live institutional "
                    "feeds such as census, trends, and macroeconomic context)."
                ),
            },
            "query": {
                "type": "string",
                "description": "Semantic search query (full sentence recommended). Used for all scopes except 'batch'.",
            },
            "queries": {
                "type": "array",
                "items": {"type": "string"},
                "description": "List of up to 10 semantic queries (required when scope='batch').",
            },
            "domain": {
                "type": "string",
                "description": "Optional vertical/domain filter (e.g. 'retail', 'beauty', 'food', 'marketing', 'sport').",
            },
            "brands": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Optional brand names for supplemental context (used when scope='supplemental').",
            },
            "geo": {
                "type": "string",
                "description": "Optional geography filter (e.g. 'US', 'UK') for supplemental feeds.",
            },
            "limit": {
                "type": "integer",
                "description": "Maximum number of results to return.",
            },
        },
        "required": ["scope"],
    },
}

FODDA_BRAND_INTEL_SCHEMA = {
    "name": "fodda_brand_intel",
    "description": (
        "Cross-graph brand and competitor intelligence, corporate earnings Q&A snapshots, management "
        "deflection vs. analyst pressure divergence reads, and earnings-corroborated market trends. "
        "Attribute insights to the named graphs and company filings returned."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "mode": {
                "type": "string",
                "enum": ["dossier", "earnings", "divergence", "validated_trends"],
                "description": (
                    "Intelligence mode: 'dossier' (full cross-graph brand profile), 'earnings' "
                    "(sector/activity earnings snapshot), 'divergence' (management vs. analyst Q&A "
                    "divergence), or 'validated_trends' (trends corroborated across earnings calls)."
                ),
            },
            "brand": {
                "type": "string",
                "description": "Target brand name (required when mode='dossier').",
            },
            "ticker": {
                "type": "string",
                "description": "Public stock ticker symbol (optional for mode='earnings' or 'divergence').",
            },
            "sector": {
                "type": "string",
                "description": "Industry sector filter (e.g. 'apparel', 'retail', 'beauty', 'restaurants').",
            },
            "activity": {
                "type": "string",
                "description": "Strategic activity or theme filter (e.g. 'pricing', 'loyalty', 'sustainability').",
            },
            "topic": {
                "type": "string",
                "description": "Trend or theme to validate across earnings transcripts (used when mode='validated_trends').",
            },
            "compare_brands": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Optional competitor brands to compare alongside the primary brand.",
            },
        },
        "required": ["mode"],
    },
}

FODDA_CONSULT_EXPERT_SCHEMA = {
    "name": "fodda_consult_expert",
    "description": (
        "Discover and consult Fodda's specialists. Keeps living Human Agents (real-world practitioners "
        "queried via their curated knowledge graphs) strictly separate from Classic Agents and "
        "Synthetic Analysts. Never fabricate direct quotes inside quotation marks for living Human "
        "Agents; attribute perspectives explicitly to querying their Human Agent through Fodda."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "type": {
                "type": "string",
                "enum": ["find", "human_agent", "analyst"],
                "description": (
                    "Consultation mode: 'find' (discover matching living Human Agents and Analysts for a "
                    "topic), 'human_agent' (consult an active living Human Agent), or 'analyst' (consult a "
                    "Classic Agent or Synthetic Analyst)."
                ),
            },
            "analyst_id": {
                "type": "string",
                "description": "Specialist slug or ID (required when type='human_agent' or 'analyst').",
            },
            "query": {
                "type": "string",
                "description": "Question or brief to pose to the specialist (or topic to match when type='find').",
            },
            "session_id": {
                "type": "string",
                "description": "Optional session ID to continue a multi-turn Human Agent consultation.",
            },
            "deep": {
                "type": "boolean",
                "description": "Optional flag for deeper synthesis during a Human Agent consultation.",
            },
        },
        "required": ["type"],
    },
}

FODDA_VERIFY_CLAIM_SCHEMA = {
    "name": "fodda_verify_claim",
    "description": (
        "Verify a factual, market, or consumer trend claim against Fodda's curated knowledge graphs "
        "and corporate earnings disclosures. Returns supporting or contradicting evidence with named "
        "graph citations."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "claim": {
                "type": "string",
                "description": "The specific market, consumer, or brand claim to fact-check.",
            },
            "analyst_id": {
                "type": "string",
                "description": "Optional specialist ID to scope verification to a specific expert's graph.",
            },
        },
        "required": ["claim"],
    },
}

FODDA_RESEARCH_SCHEMA = {
    "name": "fodda_research",
    "description": (
        "Launch or check high-value multi-call Fodda deliverables: autonomous Deep Dive market "
        "research reports and audience-led Brand Connections / Communications Plans. Launch once and "
        "poll with mode='status' using the returned job_id—never retry-loop a launch."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "mode": {
                "type": "string",
                "enum": ["deep_dive", "comms_plan", "status"],
                "description": (
                    "Research workflow: 'deep_dive' (autonomous multi-graph research report), "
                    "'comms_plan' (audience-led brand connections plan), or 'status' (poll an active job_id)."
                ),
            },
            "topic": {
                "type": "string",
                "description": "Research topic or brief (required when mode='deep_dive').",
            },
            "brand": {
                "type": "string",
                "description": "Brand name (required when mode='comms_plan').",
            },
            "objective": {
                "type": "string",
                "description": "Campaign or strategic objective (used when mode='comms_plan').",
            },
            "audience": {
                "type": "string",
                "description": "Target audience description (used when mode='comms_plan').",
            },
            "job_id": {
                "type": "string",
                "description": "Async job identifier returned by a prior launch (required when mode='status').",
            },
        },
        "required": ["mode"],
    },
}

ALL_SCHEMAS = {
    "fodda_discover": FODDA_DISCOVER_SCHEMA,
    "fodda_search": FODDA_SEARCH_SCHEMA,
    "fodda_brand_intel": FODDA_BRAND_INTEL_SCHEMA,
    "fodda_consult_expert": FODDA_CONSULT_EXPERT_SCHEMA,
    "fodda_verify_claim": FODDA_VERIFY_CLAIM_SCHEMA,
    "fodda_research": FODDA_RESEARCH_SCHEMA,
}
