"""Fodda plugin for Hermes Agent.

Exposes 6 consolidated market intelligence tools backed by https://api.fodda.ai:
- fodda_discover
- fodda_search
- fodda_brand_intel
- fodda_consult_expert
- fodda_verify_claim
- fodda_research
"""

from __future__ import annotations

import json
import urllib.parse
from typing import Any, Dict

from . import client, schemas


def _json_str(payload: Dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False)


def _err(message: str, code: str = "invalid_arguments") -> str:
    return _json_str({"error": True, "code": code, "retryable": False, "message": message})


def handle_fodda_discover(args: Dict[str, Any], **kwargs: Any) -> str:
    mode = str(args.get("mode", "")).strip().lower()
    if mode == "capabilities":
        return _json_str(client.request_fodda("GET", "/v1/capabilities"))
    if mode == "recon":
        topic = str(args.get("topic", "")).strip()
        if not topic:
            return _err("Parameter 'topic' is required when mode='recon'.")
        return _json_str(client.request_fodda("GET", "/v1/capabilities/recon", params={"topic": topic}))
    if mode == "graphs":
        view = str(args.get("view", "mcp")).strip() or "mcp"
        return _json_str(client.request_fodda("GET", "/v1/graphs", params={"view": view}))
    if mode == "experts":
        return _json_str(client.request_fodda("GET", "/v1/human-agents"))
    if mode == "account":
        return _json_str(client.request_fodda("GET", "/v1/account"))
    return _err(f"Unsupported mode '{mode}'. Expected one of: capabilities, recon, graphs, experts, account.")


def handle_fodda_search(args: Dict[str, Any], **kwargs: Any) -> str:
    scope = str(args.get("scope", "")).strip().lower()
    query = str(args.get("query", "")).strip()
    domain = args.get("domain")
    limit = args.get("limit")

    if scope in ("domain", "report", "expert"):
        if not query:
            return _err(f"Parameter 'query' is required when scope='{scope}'.")
        body: Dict[str, Any] = {"query": query}
        if domain:
            body["domain"] = domain
        if limit is not None:
            body["limit"] = limit
        return _json_str(client.request_fodda("POST", f"/v1/search/{scope}", body=body))

    if scope == "batch":
        queries = args.get("queries")
        if not isinstance(queries, list) or not queries:
            return _err("Parameter 'queries' (non-empty list of up to 10 strings) is required when scope='batch'.")
        body = {"queries": queries[:10]}
        if domain:
            body["domain"] = domain
        if limit is not None:
            body["limit"] = limit
        return _json_str(client.request_fodda("POST", "/v1/search/batch", body=body))

    if scope == "statistics":
        if not query:
            return _err("Parameter 'query' is required when scope='statistics'.")
        params: Dict[str, Any] = {"q": query, "query": query}
        if domain:
            params["domain"] = domain
        if limit is not None:
            params["limit"] = limit
        return _json_str(client.request_fodda("GET", "/v1/statistics", params=params))

    if scope == "supplemental":
        if not query and not args.get("brands"):
            return _err("Provide 'query' or 'brands' when scope='supplemental'.")
        body = {
            "query": query or None,
            "domain": domain,
            "brands": args.get("brands"),
            "geo": args.get("geo"),
        }
        return _json_str(client.request_fodda("POST", "/v1/supplemental/context", body=body))

    return _err(f"Unsupported scope '{scope}'. Expected one of: domain, report, expert, batch, statistics, supplemental.")


def handle_fodda_brand_intel(args: Dict[str, Any], **kwargs: Any) -> str:
    mode = str(args.get("mode", "")).strip().lower()

    if mode == "dossier":
        brand = str(args.get("brand", "")).strip()
        if not brand:
            return _err("Parameter 'brand' is required when mode='dossier'.")
        encoded_brand = urllib.parse.quote(brand, safe="")
        body: Dict[str, Any] = {}
        if args.get("compare_brands"):
            body["compare_brands"] = args["compare_brands"]
        if args.get("sector"):
            body["sector"] = args["sector"]
        return _json_str(
            client.request_fodda(
                "POST",
                f"/v1/brand-intelligence/{encoded_brand}",
                body=body or None,
                timeout=client.LONG_TIMEOUT,
            )
        )

    if mode == "earnings":
        params: Dict[str, Any] = {
            "ticker": args.get("ticker"),
            "sector": args.get("sector"),
            "activity": args.get("activity"),
            "brand": args.get("brand"),
        }
        return _json_str(client.request_fodda("GET", "/v1/supplemental/earnings/snapshot", params=params))

    if mode == "divergence":
        params = {
            "ticker": args.get("ticker"),
            "sector": args.get("sector"),
            "brand": args.get("brand"),
            "topic": args.get("topic"),
        }
        return _json_str(client.request_fodda("GET", "/v1/earnings/divergence", params=params))

    if mode == "validated_trends":
        params = {
            "topic": args.get("topic") or args.get("activity"),
            "sector": args.get("sector"),
            "brand": args.get("brand"),
            "ticker": args.get("ticker"),
        }
        return _json_str(client.request_fodda("GET", "/v1/earnings/validated-trends", params=params))

    return _err(f"Unsupported mode '{mode}'. Expected one of: dossier, earnings, divergence, validated_trends.")


def handle_fodda_consult_expert(args: Dict[str, Any], **kwargs: Any) -> str:
    expert_type = str(args.get("type", "")).strip().lower()

    if expert_type == "find":
        query = str(args.get("query", "")).strip()
        if query:
            return _json_str(client.request_fodda("GET", "/v1/capabilities/recon", params={"topic": query}))
        return _json_str(client.request_fodda("GET", "/v1/human-agents"))

    if expert_type == "human_agent":
        analyst_id = str(args.get("analyst_id", "")).strip()
        query = str(args.get("query", "")).strip()
        if not analyst_id or not query:
            return _err("Parameters 'analyst_id' and 'query' are required when type='human_agent'.")
        body: Dict[str, Any] = {
            "analyst_id": analyst_id,
            "query": query,
            "session_id": args.get("session_id"),
            "deep": args.get("deep"),
        }
        return _json_str(
            client.request_fodda(
                "POST",
                "/v1/human-agents/consult",
                body=body,
                timeout=client.LONG_TIMEOUT,
            )
        )

    if expert_type == "analyst":
        analyst_id = str(args.get("analyst_id", "")).strip()
        query = str(args.get("query", "")).strip()
        if not analyst_id or not query:
            return _err("Parameters 'analyst_id' and 'query' are required when type='analyst'.")
        body = {
            "analyst_id": analyst_id,
            "query": query,
        }
        return _json_str(
            client.request_fodda(
                "POST",
                "/v1/analysts/consult",
                body=body,
                timeout=client.LONG_TIMEOUT,
            )
        )

    return _err(f"Unsupported type '{expert_type}'. Expected one of: find, human_agent, analyst.")


def handle_fodda_verify_claim(args: Dict[str, Any], **kwargs: Any) -> str:
    claim = str(args.get("claim", "")).strip()
    if not claim:
        return _err("Parameter 'claim' is required.")
    body: Dict[str, Any] = {
        "claim": claim,
        "analyst_id": args.get("analyst_id"),
    }
    return _json_str(client.request_fodda("POST", "/v1/verify/claim", body=body))


def handle_fodda_research(args: Dict[str, Any], **kwargs: Any) -> str:
    mode = str(args.get("mode", "")).strip().lower()

    if mode == "deep_dive":
        topic = str(args.get("topic", "")).strip()
        if not topic:
            return _err("Parameter 'topic' is required when mode='deep_dive'.")
        return _json_str(
            client.request_fodda(
                "POST",
                "/v1/research/deep-dive",
                body={"topic": topic},
                timeout=client.LONG_TIMEOUT,
            )
        )

    if mode == "comms_plan":
        brand = str(args.get("brand", "")).strip()
        if not brand:
            return _err("Parameter 'brand' is required when mode='comms_plan'.")
        body: Dict[str, Any] = {
            "brand": brand,
            "objective": args.get("objective"),
            "audience": args.get("audience"),
        }
        return _json_str(
            client.request_fodda(
                "POST",
                "/v1/planning/comms-plan",
                body=body,
                timeout=client.LONG_TIMEOUT,
            )
        )

    if mode == "status":
        job_id = str(args.get("job_id", "")).strip()
        if not job_id:
            return _err("Parameter 'job_id' is required when mode='status'.")
        encoded_id = urllib.parse.quote(job_id, safe="")
        return _json_str(client.request_fodda("GET", f"/v1/research/deep-dive/status/{encoded_id}"))

    return _err(f"Unsupported mode '{mode}'. Expected one of: deep_dive, comms_plan, status.")


TOOL_HANDLERS = {
    "fodda_discover": handle_fodda_discover,
    "fodda_search": handle_fodda_search,
    "fodda_brand_intel": handle_fodda_brand_intel,
    "fodda_consult_expert": handle_fodda_consult_expert,
    "fodda_verify_claim": handle_fodda_verify_claim,
    "fodda_research": handle_fodda_research,
}


def register(ctx: Any) -> None:
    """Register all 6 consolidated Fodda tools with the Hermes Agent runtime."""
    for tool_name, handler in TOOL_HANDLERS.items():
        ctx.register_tool(
            name=tool_name,
            toolset="fodda",
            schema=schemas.ALL_SCHEMAS[tool_name],
            handler=handler,
        )
