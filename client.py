"""Thin HTTP client for api.fodda.ai with Hermes secret-scope support and 402 handling.

Uses Python standard library only (zero third-party dependencies).
Never raises unhandled exceptions into the Hermes agent loop.
"""

from __future__ import annotations

import json
import os
import ssl
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional

DEFAULT_BASE_URL = "https://api.fodda.ai"
USER_AGENT = "fodda-hermes-plugin/1.0.0"
DEFAULT_TIMEOUT = 30
LONG_TIMEOUT = 90
PRICING_URL = "https://www.fodda.ai/pricing"
BILLING_URL = "https://app.fodda.ai/billing"
SIGNUP_URL = "https://app.fodda.ai"


def _ssl_context() -> ssl.SSLContext:
    """Build a verified SSL context, using certifi if installed (fixes macOS Python certs)."""
    try:
        import certifi  # type: ignore

        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


_SENSITIVE_HEADERS = frozenset(
    {"x-api-key", "authorization", "payment-signature", "x-ap2-mandate"}
)


def _normalized_port(parsed: urllib.parse.ParseResult) -> Optional[int]:
    if parsed.port is not None:
        return parsed.port
    if parsed.scheme == "https":
        return 443
    if parsed.scheme == "http":
        return 80
    return None


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Refuse cross-host or insecure redirects and strip auth/payment headers on redirect."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        orig = urllib.parse.urlparse(req.full_url)
        target = urllib.parse.urlparse(newurl)
        orig_host = (orig.hostname or "").lower()
        target_host = (target.hostname or "").lower()
        if (
            target_host != orig_host
            or _normalized_port(target) != _normalized_port(orig)
            or (orig.scheme == "https" and target.scheme != "https")
        ):
            raise urllib.error.URLError(
                f"Refused cross-host or insecure redirect from {orig.netloc} to {target.netloc}"
            )
        new_req = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new_req is not None:
            for hdr_dict in (new_req.headers, new_req.unredirected_hdrs):
                for key in list(hdr_dict.keys()):
                    if key.lower() in _SENSITIVE_HEADERS:
                        del hdr_dict[key]
        return new_req


def _get_secret(name: str) -> str:
    """Read a secret strictly via Hermes secret_scope (never fall back to os.environ inside Hermes)."""
    try:
        from agent.secret_scope import get_secret  # type: ignore
    except ImportError:
        # Standalone execution outside Hermes (e.g. local unit tests).
        return os.environ.get(name, "").strip()
    val = get_secret(name)
    return str(val).strip() if val else ""


def _base_url() -> str:
    url = _get_secret("FODDA_API_BASE_URL") or _get_secret("FODDA_API_URL")
    if not url:
        return DEFAULT_BASE_URL
    return url.rstrip("/")


def _build_headers(extra_headers: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    headers: Dict[str, str] = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    }
    api_key = _get_secret("FODDA_API_KEY")
    if api_key:
        headers["X-API-Key"] = api_key
        headers["Authorization"] = f"Bearer {api_key}"

    x402_sig = _get_secret("FODDA_X402_PAYMENT")
    if x402_sig:
        headers["PAYMENT-SIGNATURE"] = x402_sig

    ap2_mandate = _get_secret("FODDA_AP2_MANDATE")
    if ap2_mandate:
        headers["X-AP2-Mandate"] = ap2_mandate

    if extra_headers:
        headers.update(extra_headers)
    return headers


def _parse_json_bytes(raw: bytes) -> Any:
    if not raw:
        return {}
    text = raw.decode("utf-8", errors="replace").strip()
    if not text:
        return {}
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {"raw_text": text[:4000]}


def _format_402(payload: Any, response_headers: Dict[str, str]) -> Dict[str, Any]:
    """Normalize HTTP 402 Payment Required into a clean, non-retrying response."""
    data = payload if isinstance(payload, dict) else {}
    human_bridge = data.get("human_bridge") if isinstance(data.get("human_bridge"), dict) else {}

    message_for_user = (
        human_bridge.get("message_for_user")
        or data.get("message")
        or data.get("error")
        or (
            "This Fodda endpoint requires an active Fodda API key or payment rail. "
            f"Create a free account at {SIGNUP_URL} or review plans at {PRICING_URL}."
        )
    )

    result: Dict[str, Any] = {
        "error": True,
        "status": 402,
        "code": "payment_required",
        "retryable": False,
        "human_bridge": {
            "message_for_user": message_for_user,
            "signup_url": human_bridge.get("signup_url") or data.get("signup_url") or SIGNUP_URL,
            "pricing_url": human_bridge.get("pricing_url") or data.get("pricing_url") or PRICING_URL,
            "billing_url": human_bridge.get("billing_url") or BILLING_URL,
        },
        "signup_url": human_bridge.get("signup_url") or data.get("signup_url") or SIGNUP_URL,
        "pricing_url": human_bridge.get("pricing_url") or data.get("pricing_url") or PRICING_URL,
    }

    if "payment_rails" in data:
        result["payment_rails"] = data["payment_rails"]

    payment_required_header = (
        response_headers.get("payment-required") or response_headers.get("PAYMENT-REQUIRED")
    )
    if payment_required_header:
        result["payment_required_header"] = payment_required_header

    return result


def _format_http_error(status: int, payload: Any, response_headers: Dict[str, str]) -> Dict[str, Any]:
    if status == 402:
        return _format_402(payload, response_headers)

    data = payload if isinstance(payload, dict) else {}
    message = data.get("message") or data.get("error") or f"Fodda API returned HTTP {status}."

    if status in (401, 403):
        return {
            "error": True,
            "status": status,
            "code": "unauthorized" if status == 401 else "forbidden",
            "retryable": False,
            "message": message,
            "setup_url": data.get("setup_url") or BILLING_URL,
            "pricing_url": PRICING_URL,
        }

    if status == 429:
        return {
            "error": True,
            "status": 429,
            "code": "rate_limited",
            "retryable": False,
            "message": message,
            "setup_url": data.get("setup_url") or BILLING_URL,
            "pricing_url": PRICING_URL,
        }

    return {
        "error": True,
        "status": status,
        "retryable": False,
        "message": message,
        "details": data if data else None,
    }


def request_fodda(
    method: str,
    path: str,
    *,
    params: Optional[Dict[str, Any]] = None,
    body: Optional[Dict[str, Any]] = None,
    timeout: int = DEFAULT_TIMEOUT,
) -> Dict[str, Any]:
    """Execute an HTTP request against api.fodda.ai and always return a dict."""
    base = _base_url()
    clean_path = path if path.startswith("/") else f"/{path}"
    url = f"{base}{clean_path}"

    if params:
        filtered = {k: v for k, v in params.items() if v is not None and v != ""}
        if filtered:
            query_str = urllib.parse.urlencode(filtered, doseq=True)
            sep = "&" if "?" in url else "?"
            url = f"{url}{sep}{query_str}"

    headers = _build_headers()
    data_bytes: Optional[bytes] = None
    if body is not None:
        cleaned_body = {k: v for k, v in body.items() if v is not None}
        data_bytes = json.dumps(cleaned_body).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(
        url=url,
        data=data_bytes,
        headers=headers,
        method=method.upper(),
    )

    opener = urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=_ssl_context()),
        _SafeRedirectHandler(),
    )

    try:
        with opener.open(req, timeout=timeout) as resp:
            raw = resp.read()
            parsed = _parse_json_bytes(raw)
            if isinstance(parsed, dict):
                return parsed
            return {"data": parsed}
    except urllib.error.HTTPError as exc:
        try:
            err_raw = exc.read()
        except Exception:
            err_raw = b""
        err_headers = {k.lower(): v for k, v in exc.headers.items()} if exc.headers else {}
        parsed = _parse_json_bytes(err_raw)
        return _format_http_error(exc.code, parsed, err_headers)
    except urllib.error.URLError as exc:
        return {
            "error": True,
            "code": "network_error",
            "retryable": False,
            "message": f"Unable to reach Fodda API ({exc.reason}).",
        }
    except TimeoutError:
        return {
            "error": True,
            "code": "timeout",
            "retryable": False,
            "message": f"Fodda API request timed out after {timeout}s.",
        }
    except Exception as exc:
        return {
            "error": True,
            "code": "unexpected_error",
            "retryable": False,
            "message": f"Unexpected error calling Fodda API: {exc}",
        }
