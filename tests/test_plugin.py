"""Unit tests for the Fodda Hermes plugin.

Verifies:
- plugin.yaml manifest alignment with registered tools
- OpenAI-compatible JSON schemas for all 6 tools
- register(ctx) wiring
- HTTP 402 human_bridge + payment_rails handling (non-retryable)
- HTTP 403 / 429 error handling (non-retryable)
- User-Agent header and URL routing
- Strict terminology hygiene (zero banned terms or bare currency signs)
"""

from __future__ import annotations

import io
import json
import os
import re
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

PLUGIN_DIR = Path(__file__).resolve().parent.parent
# Load plugin as a package so relative imports work identically to Hermes loading.
sys.path.insert(0, str(PLUGIN_DIR.parent))

import importlib.util

spec = importlib.util.spec_from_file_location(
    "fodda_hermes_plugin",
    PLUGIN_DIR / "__init__.py",
    submodule_search_locations=[str(PLUGIN_DIR)],
)
assert spec is not None and spec.loader is not None
plugin = importlib.util.module_from_spec(spec)
sys.modules["fodda_hermes_plugin"] = plugin
spec.loader.exec_module(plugin)

client = sys.modules["fodda_hermes_plugin.client"]
schemas = sys.modules["fodda_hermes_plugin.schemas"]


class FakeContext:
    def __init__(self) -> None:
        self.registered: dict[str, dict] = {}

    def register_tool(self, *, name: str, toolset: str, schema: dict, handler) -> None:
        self.registered[name] = {
            "toolset": toolset,
            "schema": schema,
            "handler": handler,
        }


class TestManifestAndRegistration(unittest.TestCase):
    def test_plugin_yaml_tools_match_registered_tools(self) -> None:
        manifest_text = (PLUGIN_DIR / "plugin.yaml").read_text(encoding="utf-8")
        # Extract provides_tools list items without needing PyYAML installed.
        in_tools = False
        declared_tools: list[str] = []
        for line in manifest_text.splitlines():
            stripped = line.strip()
            if stripped.startswith("provides_tools:"):
                in_tools = True
                continue
            if in_tools:
                if stripped.startswith("- "):
                    declared_tools.append(stripped[2:].strip())
                elif stripped and not stripped.startswith("#"):
                    in_tools = False

        ctx = FakeContext()
        plugin.register(ctx)

        self.assertEqual(len(declared_tools), 6)
        self.assertEqual(set(declared_tools), set(ctx.registered.keys()))
        self.assertEqual(set(declared_tools), set(schemas.ALL_SCHEMAS.keys()))

    def test_schemas_are_valid_openai_tool_objects(self) -> None:
        for name, schema in schemas.ALL_SCHEMAS.items():
            self.assertEqual(schema["name"], name)
            self.assertIsInstance(schema["description"], str)
            self.assertGreater(len(schema["description"]), 20)
            params = schema["parameters"]
            self.assertEqual(params["type"], "object")
            self.assertIsInstance(params["properties"], dict)
            self.assertIsInstance(params["required"], list)
            for req_key in params["required"]:
                self.assertIn(req_key, params["properties"])


class TestClientAndErrorHandling(unittest.TestCase):
    def test_402_returns_human_bridge_and_payment_rails(self) -> None:
        body = json.dumps(
            {
                "error": "Payment Required",
                "human_bridge": {
                    "message_for_user": "Create a free Fodda account to continue.",
                    "signup_url": "https://app.fodda.ai",
                    "pricing_url": "https://www.fodda.ai/pricing",
                },
                "payment_rails": {"x402": {"network": "base"}},
            }
        ).encode("utf-8")

        http_err = urllib.error.HTTPError(
            url="https://api.fodda.ai/v1/search/domain",
            code=402,
            msg="Payment Required",
            hdrs={"PAYMENT-REQUIRED": "base64challenge"},
            fp=io.BytesIO(body),
        )

        with mock.patch("urllib.request.OpenerDirector.open", side_effect=http_err):
            raw = plugin.handle_fodda_search({"scope": "domain", "query": "retail loyalty trends"})
            parsed = json.loads(raw)

        self.assertTrue(parsed["error"])
        self.assertEqual(parsed["status"], 402)
        self.assertFalse(parsed["retryable"])
        self.assertEqual(
            parsed["human_bridge"]["message_for_user"],
            "Create a free Fodda account to continue.",
        )
        self.assertEqual(parsed["signup_url"], "https://app.fodda.ai")
        self.assertEqual(parsed["pricing_url"], "https://www.fodda.ai/pricing")
        self.assertIn("x402", parsed["payment_rails"])
        self.assertEqual(parsed["payment_required_header"], "base64challenge")

    def test_403_and_429_are_non_retryable(self) -> None:
        for code in (403, 429):
            http_err = urllib.error.HTTPError(
                url="https://api.fodda.ai/v1/search/domain",
                code=code,
                msg="Error",
                hdrs={},
                fp=io.BytesIO(json.dumps({"message": f"HTTP {code} limit"}).encode("utf-8")),
            )
            with mock.patch("urllib.request.OpenerDirector.open", side_effect=http_err):
                parsed = json.loads(plugin.handle_fodda_search({"scope": "domain", "query": "test"}))
            self.assertTrue(parsed["error"])
            self.assertEqual(parsed["status"], code)
            self.assertFalse(parsed["retryable"])
            self.assertIn("setup_url", parsed)

    def test_user_agent_and_auth_headers(self) -> None:
        captured: dict[str, object] = {}

        class FakeResp:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return b'{"ok": true}'

        def fake_open(self_opener, req, timeout=30):
            captured["url"] = req.full_url
            captured["method"] = req.get_method()
            captured["headers"] = dict(req.header_items())
            captured["timeout"] = timeout
            return FakeResp()

        with mock.patch.dict(os.environ, {"FODDA_API_KEY": "test_key_123"}):
            with mock.patch("urllib.request.OpenerDirector.open", new=fake_open):
                res = json.loads(plugin.handle_fodda_discover({"mode": "capabilities"}))

        self.assertEqual(res, {"ok": True})
        self.assertEqual(captured["url"], "https://api.fodda.ai/v1/capabilities")
        headers = {k.lower(): v for k, v in captured["headers"].items()}  # type: ignore[union-attr]
        self.assertEqual(headers["user-agent"], "fodda-hermes-plugin/1.0.0")
        self.assertEqual(headers["x-api-key"], "test_key_123")
        self.assertEqual(headers["authorization"], "Bearer test_key_123")

    def test_hermes_secret_scope_never_falls_back_to_os_environ(self) -> None:
        import types

        fake_agent = types.ModuleType("agent")
        fake_scope = types.ModuleType("agent.secret_scope")
        fake_scope.get_secret = lambda name: None  # type: ignore[attr-defined]
        fake_agent.secret_scope = fake_scope  # type: ignore[attr-defined]

        with mock.patch.dict(
            sys.modules, {"agent": fake_agent, "agent.secret_scope": fake_scope}
        ):
            with mock.patch.dict(
                os.environ,
                {
                    "FODDA_API_KEY": "leaked_launch_profile_key",
                    "FODDA_API_URL": "https://leaked.example.com",
                    "FODDA_X402_PAYMENT": "leaked_sig",
                    "FODDA_AP2_MANDATE": "leaked_mandate",
                },
            ):
                self.assertEqual(client._get_secret("FODDA_API_KEY"), "")
                self.assertEqual(client._base_url(), "https://api.fodda.ai")
                headers = client._build_headers()
                self.assertNotIn("X-API-Key", headers)
                self.assertNotIn("Authorization", headers)
                self.assertNotIn("PAYMENT-SIGNATURE", headers)
                self.assertNotIn("X-AP2-Mandate", headers)

    def test_cross_host_and_insecure_redirects_refused_and_headers_stripped(self) -> None:
        import urllib.request

        handler = client._SafeRedirectHandler()
        orig_req = urllib.request.Request(
            "https://api.fodda.ai/v1/capabilities",
            headers={
                "X-API-Key": "secret",
                "Authorization": "Bearer secret",
                "PAYMENT-SIGNATURE": "sig",
                "X-AP2-Mandate": "mandate",
                "Accept": "application/json",
            },
            method="GET",
        )

        # Cross-host redirect must be refused
        with self.assertRaises(urllib.error.URLError):
            handler.redirect_request(orig_req, None, 302, "Found", {}, "https://evil.example.com/steal")

        # HTTPS -> HTTP downgrade must be refused
        with self.assertRaises(urllib.error.URLError):
            handler.redirect_request(orig_req, None, 302, "Found", {}, "http://api.fodda.ai/v1/capabilities")

        # Same-host HTTPS redirect must strip auth/payment headers
        redirected = handler.redirect_request(
            orig_req, None, 302, "Found", {}, "https://api.fodda.ai/v1/capabilities/v2"
        )
        self.assertIsNotNone(redirected)
        all_hdrs = {k.lower() for k in redirected.headers} | {k.lower() for k in redirected.unredirected_hdrs}
        for sensitive in ("x-api-key", "authorization", "payment-signature", "x-ap2-mandate"):
            self.assertNotIn(sensitive, all_hdrs)

    def test_invalid_arguments_return_json_error_without_raising(self) -> None:
        res = json.loads(plugin.handle_fodda_discover({"mode": "recon"}))
        self.assertTrue(res["error"])
        self.assertEqual(res["code"], "invalid_arguments")

        res_brand = json.loads(plugin.handle_fodda_brand_intel({"mode": "dossier"}))
        self.assertTrue(res_brand["error"])

        res_expert = json.loads(plugin.handle_fodda_consult_expert({"type": "human_agent"}))
        self.assertTrue(res_expert["error"])


class TestTerminologyHygiene(unittest.TestCase):
    def test_no_banned_terms_or_bare_dollar_prices(self) -> None:
        files_to_check = [
            PLUGIN_DIR / "plugin.yaml",
            PLUGIN_DIR / "__init__.py",
            PLUGIN_DIR / "client.py",
            PLUGIN_DIR / "schemas.py",
            PLUGIN_DIR / "README.md",
            PLUGIN_DIR / "catalog" / "fodda.yaml",
        ]
        banned_patterns = [
            re.compile(r"\btokens\b", re.IGNORECASE),
            re.compile(r"\bvia\s+SPT\b", re.IGNORECASE),
            re.compile(r"\$\d"),
        ]
        for path in files_to_check:
            text = path.read_text(encoding="utf-8")
            for pattern in banned_patterns:
                self.assertIsNone(
                    pattern.search(text),
                    f"Forbidden pattern {pattern.pattern!r} found in {path.name}",
                )


if __name__ == "__main__":
    unittest.main()
