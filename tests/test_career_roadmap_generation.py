from __future__ import annotations

import json
from types import SimpleNamespace

import httpx
import pytest
from fastapi import HTTPException

from app import roadmap_market, roadmap_service
from app.roadmap_market import _extract_sources
from app.roadmap_service import normalize_roadmap_payload
from app.routers import career_roadmap


def test_normalize_roadmap_uses_phase_duration_as_canonical_total():
    request = {
        "target_roles": ["Data Engineer"],
        "target_fields": ["Data"],
        "market_region": "India",
        "hours_per_week": 12,
        "desired_timeline_days": 60,
    }
    payload = {
        "title": "Data Engineer Roadmap",
        "estimated_days": 999,
        "market_snapshot": {
            "region": "India",
            "target_roles": ["Data Engineer"],
            "in_demand_skills": ["SQL", "Python"],
        },
        "weekly_hours": 12,
        "learning_pattern": {"weekly_cycle": "Learn, build, review"},
        "phases": [
            {"phase": 1, "name": "Foundations", "days": 30, "skills": ["SQL"]},
            {"phase": 2, "name": "Build", "days": 45, "skills": [{"name": "Python", "level": "working"}]},
        ],
    }
    result = normalize_roadmap_payload(payload, request_data=request)
    assert result["estimated_days"] == 75
    assert result["market_snapshot"]["in_demand_skills"] == ["SQL", "Python"]
    assert len(result["phases"]) == 2


def test_web_search_source_extraction_deduplicates_and_rejects_unsafe_urls():
    payload = {
        "output": [
            {
                "type": "web_search_call",
                "action": {
                    "sources": [
                        {"title": "Employer careers", "url": "https://example.com/jobs"},
                        {"title": "Employer careers duplicate", "url": "https://example.com/jobs"},
                        {"title": "Unsafe", "url": "javascript:alert(1)"},
                    ]
                },
            },
            {
                "type": "message",
                "content": [{
                    "type": "output_text",
                    "text": "{}",
                    "annotations": [{"type": "url_citation", "title": "Report", "url": "https://example.org/report"}],
                }],
            },
        ]
    }
    sources = _extract_sources(payload)
    assert sources == [
        {"title": "Employer careers", "url": "https://example.com/jobs"},
        {"title": "Report", "url": "https://example.org/report"},
    ]



def _market_payload(text: str, *, with_sources: bool = True) -> dict:
    output = []
    if with_sources:
        output.append({
            "type": "web_search_call",
            "action": {"sources": [{"title": "Market source", "url": "https://example.com/market"}]},
        })
    output.append({
        "type": "message",
        "content": [{"type": "output_text", "text": text, "annotations": []}],
    })
    return {"output_text": text, "output": output}


def _response(status_code: int, payload: dict) -> httpx.Response:
    return httpx.Response(
        status_code,
        json=payload,
        request=httpx.Request("POST", "https://api.openai.com/v1/responses"),
    )


def test_market_search_uses_web_search_and_strict_structured_output(monkeypatch):
    seen = []

    monkeypatch.setattr(roadmap_market, "_keys", lambda: ["test-key"])
    monkeypatch.setattr(roadmap_market, "_models", lambda: ["gpt-5.6-terra"])

    def fake_post(*args, **kwargs):
        seen.append(kwargs["json"])
        return _response(200, _market_payload(json.dumps({"phases": []})))

    monkeypatch.setattr(roadmap_market.httpx, "post", fake_post)
    text, sources, model = roadmap_market.search_current_market("research")

    assert json.loads(text) == {"phases": []}
    assert sources == [{"title": "Market source", "url": "https://example.com/market"}]
    assert model == "gpt-5.6-terra"
    assert seen[0]["tools"] == [{"type": "web_search", "search_context_size": "medium"}]
    assert seen[0]["tool_choice"] == "required"
    assert seen[0]["include"] == ["web_search_call.action.sources"]
    assert seen[0]["text"]["format"]["type"] == "json_schema"
    assert seen[0]["text"]["format"]["strict"] is True
    assert seen[0]["text"]["format"]["schema"]["additionalProperties"] is False


def test_market_search_falls_back_to_json_mode_on_non_retryable_format_rejection(monkeypatch):
    calls = []
    monkeypatch.setattr(roadmap_market, "_keys", lambda: ["test-key"])
    monkeypatch.setattr(roadmap_market, "_models", lambda: ["gpt-5.6-terra"])

    def fake_post(*args, **kwargs):
        calls.append(kwargs["json"])
        if len(calls) == 1:
            return _response(400, {"error": {"message": "request rejected"}})
        return _response(200, _market_payload(json.dumps({"phases": []})))

    monkeypatch.setattr(roadmap_market.httpx, "post", fake_post)
    roadmap_market.search_current_market("research")

    assert len(calls) == 2
    assert calls[0]["text"]["format"]["type"] == "json_schema"
    assert calls[1]["text"]["format"]["type"] == "json_object"


def test_market_search_retries_transient_provider_failure_once(monkeypatch):
    calls = []
    monkeypatch.setattr(roadmap_market, "_keys", lambda: ["test-key"])
    monkeypatch.setattr(roadmap_market, "_models", lambda: ["gpt-5.6-terra"])
    monkeypatch.setattr(roadmap_market.time, "sleep", lambda *_: None)

    def fake_post(*args, **kwargs):
        calls.append(kwargs["json"])
        if len(calls) == 1:
            return _response(429, {"error": {"message": "busy"}})
        return _response(200, _market_payload(json.dumps({"phases": []})))

    monkeypatch.setattr(roadmap_market.httpx, "post", fake_post)
    roadmap_market.search_current_market("research")

    assert len(calls) == 2
    assert all(call["text"]["format"]["type"] == "json_schema" for call in calls)


def test_market_search_classifies_provider_auth_failure_without_leaking_response(monkeypatch):
    monkeypatch.setattr(roadmap_market, "_keys", lambda: ["test-key"])
    monkeypatch.setattr(roadmap_market, "_models", lambda: ["gpt-5.6-terra"])
    monkeypatch.setattr(
        roadmap_market.httpx,
        "post",
        lambda *args, **kwargs: _response(401, {"error": {"message": "sensitive provider detail"}}),
    )

    with pytest.raises(HTTPException) as exc:
        roadmap_market.search_current_market("research")

    assert exc.value.status_code == 503
    assert exc.value.detail["code"] == "CURRENT_MARKET_PROVIDER_AUTH"
    assert "sensitive provider detail" not in str(exc.value.detail)


def test_market_search_requires_verifiable_sources(monkeypatch):
    monkeypatch.setattr(roadmap_market, "_keys", lambda: ["test-key"])
    monkeypatch.setattr(roadmap_market, "_models", lambda: ["gpt-5.6-terra"])
    monkeypatch.setattr(
        roadmap_market.httpx,
        "post",
        lambda *args, **kwargs: _response(
            200,
            _market_payload(json.dumps({"phases": []}), with_sources=False),
        ),
    )

    with pytest.raises(HTTPException) as exc:
        roadmap_market.search_current_market("research")

    assert exc.value.status_code == 503
    assert exc.value.detail["code"] == "CURRENT_MARKET_SOURCES_MISSING"



def test_market_search_recovers_from_invalid_success_payload(monkeypatch):
    calls = []
    monkeypatch.setattr(roadmap_market, "_keys", lambda: ["test-key"])
    monkeypatch.setattr(roadmap_market, "_models", lambda: ["gpt-5.6-terra"])

    def fake_post(*args, **kwargs):
        calls.append(kwargs["json"])
        if len(calls) == 1:
            return _response(200, _market_payload("not-json"))
        return _response(200, _market_payload(json.dumps({"phases": []})))

    monkeypatch.setattr(roadmap_market.httpx, "post", fake_post)
    text, _, _ = roadmap_market.search_current_market("research")

    assert json.loads(text) == {"phases": []}
    assert len(calls) == 2
    assert calls[0]["text"]["format"]["type"] == "json_schema"
    assert calls[1]["text"]["format"]["type"] == "json_object"


def test_market_search_recovers_from_incomplete_response(monkeypatch):
    calls = []
    monkeypatch.setattr(roadmap_market, "_keys", lambda: ["test-key"])
    monkeypatch.setattr(roadmap_market, "_models", lambda: ["gpt-5.6-terra"])

    def fake_post(*args, **kwargs):
        calls.append(kwargs["json"])
        if len(calls) == 1:
            payload = _market_payload(json.dumps({"phases": []}))
            payload["status"] = "incomplete"
            return _response(200, payload)
        return _response(200, _market_payload(json.dumps({"phases": []})))

    monkeypatch.setattr(roadmap_market.httpx, "post", fake_post)
    roadmap_market.search_current_market("research")

    assert len(calls) == 2



def test_market_search_uses_grounded_gemini_fallback_after_openai_failure(monkeypatch):
    monkeypatch.setattr(roadmap_market, "_keys", lambda: ["openai-key"])
    monkeypatch.setattr(roadmap_market, "_models", lambda: ["gpt-5.6-terra"])
    monkeypatch.setattr(roadmap_market, "_gemini_key", lambda: "gemini-key")
    monkeypatch.setattr(roadmap_market, "_gemini_models", lambda: ["gemini-3.8-flash"])
    monkeypatch.setattr(roadmap_market, "_gateway_token", lambda *_: "")
    monkeypatch.setattr(
        roadmap_market.httpx,
        "post",
        lambda *args, **kwargs: _response(401, {"error": {"message": "openai unavailable"}}),
    )

    research_response = SimpleNamespace(
        text="Grounded current-market evidence",
        candidates=[
            SimpleNamespace(
                grounding_metadata=SimpleNamespace(
                    grounding_chunks=[
                        SimpleNamespace(
                            web=SimpleNamespace(
                                title="Grounded source",
                                uri="https://example.org/grounded",
                            )
                        )
                    ]
                )
            )
        ],
    )
    structured_response = SimpleNamespace(text=json.dumps({"phases": []}))
    calls = []

    class FakeClient:
        def __init__(self, **kwargs):
            def generate_content(**kwargs):
                calls.append(kwargs)
                return research_response if len(calls) == 1 else structured_response
            self.models = SimpleNamespace(generate_content=generate_content)

    monkeypatch.setattr(roadmap_market, "genai", SimpleNamespace(Client=FakeClient))
    monkeypatch.setattr(
        roadmap_market,
        "genai_types",
        SimpleNamespace(
            GenerateContentConfig=lambda **kwargs: kwargs,
            Tool=lambda **kwargs: kwargs,
            GoogleSearch=lambda: {},
        ),
    )

    text, sources, model = roadmap_market.search_current_market("research")

    assert json.loads(text) == {"phases": []}
    assert sources == [{"title": "Grounded source", "url": "https://example.org/grounded"}]
    assert model == "gemini-3.8-flash"
    assert "tools" in calls[0]["config"]
    assert "response_json_schema" not in calls[0]["config"]
    assert "tools" not in calls[1]["config"]
    assert calls[1]["config"]["response_json_schema"] == roadmap_market.ROADMAP_OUTPUT_SCHEMA

def test_market_search_can_use_grounded_gemini_when_openai_is_not_configured(monkeypatch):
    monkeypatch.setattr(roadmap_market, "_keys", lambda: [])
    monkeypatch.setattr(roadmap_market, "_gemini_key", lambda: "gemini-key")
    monkeypatch.setattr(roadmap_market, "_gemini_models", lambda: ["gemini-3.8-flash"])
    monkeypatch.setattr(roadmap_market, "_gateway_token", lambda *_: "")

    research_response = SimpleNamespace(
        text="Grounded current-market evidence",
        candidates=[
            SimpleNamespace(
                grounding_metadata=SimpleNamespace(
                    grounding_chunks=[
                        SimpleNamespace(
                            web=SimpleNamespace(
                                title="Grounded source",
                                uri="https://example.org/grounded",
                            )
                        )
                    ]
                )
            )
        ],
    )
    structured_response = SimpleNamespace(text=json.dumps({"phases": []}))
    calls = []

    class FakeClient:
        def __init__(self, **kwargs):
            def generate_content(**kwargs):
                calls.append(kwargs)
                return research_response if len(calls) == 1 else structured_response
            self.models = SimpleNamespace(generate_content=generate_content)

    monkeypatch.setattr(roadmap_market, "genai", SimpleNamespace(Client=FakeClient))
    monkeypatch.setattr(
        roadmap_market,
        "genai_types",
        SimpleNamespace(
            GenerateContentConfig=lambda **kwargs: kwargs,
            Tool=lambda **kwargs: kwargs,
            GoogleSearch=lambda: {},
        ),
    )

    _, sources, model = roadmap_market.search_current_market("research")

    assert sources
    assert model == "gemini-3.8-flash"
    assert len(calls) == 2

def test_pinned_google_genai_supports_separate_grounding_and_structuring_configs():
    if roadmap_market.genai_types is None:
        pytest.skip("google-genai is not installed in this test environment")

    grounding = roadmap_market.genai_types.GenerateContentConfig(
        tools=[
            roadmap_market.genai_types.Tool(
                google_search=roadmap_market.genai_types.GoogleSearch()
            )
        ],
    )
    structuring = roadmap_market.genai_types.GenerateContentConfig(
        response_mime_type="application/json",
        response_json_schema=roadmap_market.ROADMAP_OUTPUT_SCHEMA,
    )

    assert grounding.tools
    assert structuring.response_mime_type == "application/json"
    assert structuring.response_json_schema["type"] == "object"
    assert structuring.response_json_schema["additionalProperties"] is False

def test_market_search_stops_format_churn_after_repeated_transient_failure(monkeypatch):
    calls = []
    monkeypatch.setattr(roadmap_market, "_keys", lambda: ["test-key"])
    monkeypatch.setattr(roadmap_market, "_models", lambda: ["gpt-5.6-terra", "gpt-5.6"])
    monkeypatch.setattr(roadmap_market, "_gemini_key", lambda: "")
    monkeypatch.setattr(roadmap_market.time, "sleep", lambda *_: None)

    def fake_post(*args, **kwargs):
        calls.append(kwargs["json"])
        return _response(503, {"error": {"message": "provider unavailable"}})

    monkeypatch.setattr(roadmap_market.httpx, "post", fake_post)

    with pytest.raises(HTTPException) as exc:
        roadmap_market.search_current_market("research")

    assert exc.value.status_code == 503
    assert len(calls) == 2
    assert all(call["model"] == "gpt-5.6-terra" for call in calls)
    assert all(call["text"]["format"]["type"] == "json_schema" for call in calls)



def test_market_search_moves_to_next_model_after_repeated_429(monkeypatch):
    calls = []
    monkeypatch.setattr(roadmap_market, "_keys", lambda: ["test-key"])
    monkeypatch.setattr(roadmap_market, "_models", lambda: ["gpt-5.6-terra", "gpt-5.5"])
    monkeypatch.setattr(roadmap_market, "_gemini_key", lambda: "")
    monkeypatch.setattr(roadmap_market.time, "sleep", lambda *_: None)

    def fake_post(*args, **kwargs):
        calls.append(kwargs["json"])
        if kwargs["json"]["model"] == "gpt-5.6-terra":
            return _response(429, {"error": {"type": "rate_limit_error", "code": "rate_limit_exceeded"}})
        return _response(200, _market_payload(json.dumps({"phases": []})))

    monkeypatch.setattr(roadmap_market.httpx, "post", fake_post)
    text, _, model = roadmap_market.search_current_market("research")

    assert json.loads(text) == {"phases": []}
    assert model == "gpt-5.5"
    assert [call["model"] for call in calls] == [
        "gpt-5.6-terra",
        "gpt-5.6-terra",
        "gpt-5.5",
    ]


def test_market_search_skips_retry_for_account_quota_and_moves_models(monkeypatch):
    calls = []
    monkeypatch.setattr(roadmap_market, "_keys", lambda: ["test-key"])
    monkeypatch.setattr(roadmap_market, "_models", lambda: ["gpt-5.6-terra", "gpt-5.5"])
    monkeypatch.setattr(roadmap_market, "_gemini_key", lambda: "")

    def fake_post(*args, **kwargs):
        calls.append(kwargs["json"])
        if kwargs["json"]["model"] == "gpt-5.6-terra":
            return _response(429, {"error": {"type": "insufficient_quota", "code": "insufficient_quota"}})
        return _response(200, _market_payload(json.dumps({"phases": []})))

    monkeypatch.setattr(roadmap_market.httpx, "post", fake_post)
    _, _, model = roadmap_market.search_current_market("research")

    assert model == "gpt-5.5"
    assert [call["model"] for call in calls] == ["gpt-5.6-terra", "gpt-5.5"]
    assert roadmap_market._failure_code(
        httpx.HTTPStatusError(
            "quota",
            request=httpx.Request("POST", "https://api.openai.com/v1/responses"),
            response=_response(429, {"error": {"type": "insufficient_quota", "code": "insufficient_quota"}}),
        )
    ) == "CURRENT_MARKET_PROVIDER_QUOTA"


def test_default_roadmap_model_fallbacks_include_search_capable_alternatives(monkeypatch):
    monkeypatch.delenv("OPENAI_WEB_SEARCH_MODEL", raising=False)
    monkeypatch.delenv("GEMINI_WEB_SEARCH_MODEL", raising=False)

    models = roadmap_market._models()
    assert "gpt-6.1-sol" in models
    assert "gpt-6-luna" in models
    assert "gpt-5.4-mini" in models
    assert "gpt-5.5" in models
    assert "gemini-3.7-flash" in roadmap_market._gemini_models()
    assert "gemini-3.5-flash" in roadmap_market._gemini_models()

def test_market_search_recovers_through_vercel_gateway(monkeypatch):
    calls = []
    monkeypatch.setattr(roadmap_market, "_keys", lambda: [])
    monkeypatch.setattr(roadmap_market, "_gemini_key", lambda: "")
    monkeypatch.setattr(
        roadmap_market,
        "_gateway_auth",
        lambda runtime_token=None: ((runtime_token or "oidc-test-token"), "oidc"),
    )
    monkeypatch.setattr(roadmap_market, "_gateway_models", lambda: ["xai/grok-4.5"])

    def fake_post(url, **kwargs):
        calls.append((url, kwargs))
        return httpx.Response(
            200,
            json=_market_payload(json.dumps({"phases": []})),
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr(roadmap_market.httpx, "post", fake_post)
    text, sources, model = roadmap_market.search_current_market("research")

    assert json.loads(text) == {"phases": []}
    assert sources == [{"title": "Market source", "url": "https://example.com/market"}]
    assert model == "gateway:xai/grok-4.5"
    assert calls[0][0] == "https://ai-gateway.vercel.sh/v1/responses"
    assert calls[0][1]["json"]["model"] == "xai/grok-4.5"
    assert calls[0][1]["json"]["tools"] == [{"type": "web_search"}]
    assert calls[0][1]["json"]["tool_choice"] == "required"
    assert calls[0][1]["json"]["include"] == ["web_search_call.action.sources"]
    assert calls[0][1]["json"]["text"]["format"]["type"] == "json_schema"
    assert calls[0][1]["headers"]["Authorization"] == "Bearer oidc-test-token"
    assert calls[0][1]["headers"]["ai-gateway-auth-method"] == "oidc"

def test_gateway_requires_sources_and_classifies_budget_without_leaking(monkeypatch):
    monkeypatch.setattr(
        roadmap_market,
        "_gateway_auth",
        lambda runtime_token=None: ((runtime_token or "oidc-test-token"), "oidc"),
    )
    monkeypatch.setattr(roadmap_market, "_gateway_models", lambda: ["xai/grok-4.5"])

    def no_sources(url, **kwargs):
        return httpx.Response(
            200,
            json=_market_payload(json.dumps({"phases": []}), with_sources=False),
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr(roadmap_market.httpx, "post", no_sources)
    with pytest.raises(roadmap_market._MarketSearchFailure) as exc:
        roadmap_market._search_current_market_gateway("research")
    assert exc.value.code == "CURRENT_MARKET_SOURCES_MISSING"

    def budget_exhausted(url, **kwargs):
        return httpx.Response(
            402,
            json={"error": {"message": "sensitive gateway billing detail"}},
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr(roadmap_market.httpx, "post", budget_exhausted)
    with pytest.raises(roadmap_market._MarketSearchFailure) as exc:
        roadmap_market._search_current_market_gateway("research")
    assert exc.value.code == "CURRENT_MARKET_GATEWAY_BUDGET"
    assert "sensitive gateway billing detail" not in str(exc.value)


def test_gateway_default_models_are_live_web_search_catalog_models(monkeypatch):
    monkeypatch.delenv("VERCEL_AI_GATEWAY_ROADMAP_MODEL", raising=False)
    assert roadmap_market._gateway_models() == ["xai/grok-4.5", "xai/grok-4.3"]



def test_gateway_token_accepts_runtime_vercel_oidc_header(monkeypatch):
    monkeypatch.delenv("AI_GATEWAY_API_KEY", raising=False)
    monkeypatch.delenv("VERCEL_OIDC_TOKEN", raising=False)

    assert roadmap_market._gateway_token("runtime-oidc-token") == "runtime-oidc-token"


def test_gateway_runtime_oidc_takes_precedence_over_static_credentials(monkeypatch):
    monkeypatch.setenv("AI_GATEWAY_API_KEY", "configured-gateway-key")
    monkeypatch.setenv("VERCEL_OIDC_TOKEN", "build-time-oidc")

    assert roadmap_market._gateway_token("runtime-oidc-token") == "runtime-oidc-token"
    assert roadmap_market._gateway_token(None) == "build-time-oidc"
    assert roadmap_market._gateway_auth("runtime-oidc-token") == ("runtime-oidc-token", "oidc")

def test_search_forwards_runtime_oidc_token_to_gateway(monkeypatch):
    monkeypatch.setattr(roadmap_market, "_keys", lambda: [])
    monkeypatch.setattr(roadmap_market, "_gemini_key", lambda: "")
    monkeypatch.delenv("AI_GATEWAY_API_KEY", raising=False)
    monkeypatch.delenv("VERCEL_OIDC_TOKEN", raising=False)
    seen = {}

    def gateway(prompt, *, gateway_token=None):
        seen["prompt"] = prompt
        seen["token"] = gateway_token
        return "{}", [{"title": "Source", "url": "https://example.com"}], "gateway:xai/grok-4.5"

    monkeypatch.setattr(roadmap_market, "_search_current_market_gateway", gateway)

    text, sources, model = roadmap_market.search_current_market(
        "research",
        gateway_token="runtime-oidc-token",
    )

    assert text == "{}"
    assert sources
    assert model == "gateway:xai/grok-4.5"
    assert seen == {"prompt": "research", "token": "runtime-oidc-token"}



def test_gateway_uses_runtime_oidc_bearer_even_when_static_key_exists(monkeypatch):
    calls = []
    monkeypatch.setenv("AI_GATEWAY_API_KEY", "configured-gateway-key")
    monkeypatch.setattr(roadmap_market, "_gateway_models", lambda: ["xai/grok-4.5"])

    def fake_post(url, **kwargs):
        calls.append(kwargs)
        return httpx.Response(
            200,
            json=_market_payload(json.dumps({"phases": []})),
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr(roadmap_market.httpx, "post", fake_post)
    roadmap_market._search_current_market_gateway("research", gateway_token="runtime-oidc-token")

    assert calls[0]["headers"]["Authorization"] == "Bearer runtime-oidc-token"
    assert calls[0]["headers"]["ai-gateway-auth-method"] == "oidc"




def test_gateway_uses_api_key_only_when_oidc_is_unavailable(monkeypatch):
    monkeypatch.delenv("VERCEL_OIDC_TOKEN", raising=False)
    monkeypatch.setenv("AI_GATEWAY_API_KEY", "configured-gateway-key")

    assert roadmap_market._gateway_auth(None) == ("configured-gateway-key", "api-key")


@pytest.mark.parametrize(("http_status", "error", "safe_type", "safe_code"), [
    (401, {"type": "invalid_api_key"}, "invalid_api_key", "CURRENT_MARKET_GATEWAY_AUTH"),
    (403, {"type": "customer_verification_required"}, "customer_verification_required",
     "CURRENT_MARKET_GATEWAY_VERIFICATION_REQUIRED"),
    (403, {"type": "invalid_request_error", "code": "customer_verification_required"},
     "customer_verification_required", "CURRENT_MARKET_GATEWAY_VERIFICATION_REQUIRED"),
    (403, {"type": "permission_denied"}, "permission_denied", "CURRENT_MARKET_GATEWAY_ACCESS_DENIED"),
    (403, {"type": "private upstream content"}, "other", "CURRENT_MARKET_GATEWAY_ACCESS_DENIED"),
    (402, {"type": "quota_for_entity_exceeded"}, "quota_for_entity_exceeded", "CURRENT_MARKET_GATEWAY_BUDGET"),
])
def test_gateway_failure_preserves_only_safe_diagnostics(monkeypatch, caplog, http_status, error, safe_type, safe_code):
    monkeypatch.setattr(roadmap_market, "_keys", lambda: [])
    monkeypatch.setattr(roadmap_market, "_gemini_key", lambda: "")
    monkeypatch.setattr(roadmap_market, "_gateway_models", lambda: ["xai/grok-4.5", "xai/grok-4.3"])
    calls = []

    def reject(url, **kwargs):
        calls.append(url)
        return httpx.Response(
            http_status,
            json={"error": {**error, "message": "secret upstream response and prompt"}},
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr(roadmap_market.httpx, "post", reject)
    with pytest.raises(HTTPException) as failure:
        roadmap_market.search_current_market("private student prompt", gateway_token="private-oidc-token")
    assert failure.value.detail["code"] == safe_code
    assert failure.value.detail["diagnostics"] == {
        "primary_code": "CURRENT_MARKET_SEARCH_UNAVAILABLE",
        "fallback_code": None,
        "gateway_code": safe_code,
        "gateway_http_status": http_status,
        "gateway_error_type": safe_type,
        "gateway_credential_source": "runtime_oidc",
    }
    assert len(calls) == 1
    recorded = str(failure.value.detail) + caplog.text
    for secret in ("private student prompt", "private-oidc-token", "secret upstream", "private upstream content"):
        assert secret not in recorded


def test_gateway_diagnostics_reject_arbitrary_values():
    assert roadmap_market.safe_gateway_diagnostics({
        "gateway_http_status": "403 secret",
        "gateway_error_type": ["customer_verification_required"],
        "gateway_credential_source": "token-secret",
        "response": "private response",
    }) == {}
    assert roadmap_market.safe_gateway_diagnostics(None) == {}


def test_roadmap_generation_prompt_separates_self_reported_skills_from_placeai_evidence(monkeypatch):
    seen = {}
    monkeypatch.setattr(roadmap_service, "_public_market_context", lambda db: {
        "public_placeai_jobs_sampled": 0,
        "frequent_public_role_titles": [],
        "frequent_required_skills": [],
    })

    payload = {
        "title": "Backend Engineer Career Roadmap",
        "market_snapshot": {
            "region": "India",
            "target_roles": ["Backend Engineer"],
            "demand_signals": ["Current signal"],
            "in_demand_skills": ["Python", "SQL"],
            "tools_and_technologies": ["Python"],
            "entry_level_expectations": ["Build practical projects"],
            "market_notes": ["Market changes over time"],
        },
        "weekly_hours": 10,
        "learning_pattern": {
            "recommended_style": "Project-first",
            "weekly_cycle": "Learn, build, review",
            "daily_session": "Focused practice",
            "revision_strategy": "Weekly review",
        },
        "phases": [{
            "phase": 1,
            "name": "Foundation",
            "days": 30,
            "outcomes": ["Build one backend exercise"],
            "skills": [{"name": "Python", "level": "working", "why": "Current market evidence"}],
            "projects": [],
            "practice": ["Write and test code"],
            "milestone": "Complete the exercise",
        }],
        "advanced_next_steps": [],
        "portfolio_plan": [],
        "interview_preparation": [],
    }

    def fake_search(prompt, *, gateway_token=None):
        seen["prompt"] = prompt
        seen["gateway_token"] = gateway_token
        return json.dumps(payload), [{"title": "Market source", "url": "https://example.com/market"}], "gpt-test"

    monkeypatch.setattr(roadmap_service, "search_current_market", fake_search)

    request_data = {
        "interests": [],
        "target_roles": ["Backend Engineer"],
        "target_fields": ["Software"],
        "current_skills": ["Python", "FastAPI"],
        "experience_level": "beginner",
        "market_region": "India",
        "hours_per_week": 10,
        "desired_timeline_days": 90,
        "learning_style": None,
        "goals_constraints": None,
    }
    snapshot = {
        "version": "placeai-roadmap-evidence-1",
        "supportable_record_count": 1,
        "counts": {
            "independently_assessed": 1,
            "simulated_workplace": 0,
            "practice_observed": 0,
            "project_contribution": 0,
        },
        "skill_tags": ["python", "variables"],
        "items": [{
            "evidence_class": "independently_assessed",
            "title": "Variables and expressions",
            "verification": "specific_placeai_assessment",
            "limitation": "Specific PlaceAI assessment evidence; not broad skill mastery.",
            "skill_tags": ["python", "variables"],
        }],
        "note": "No mastery score.",
    }
    profile = SimpleNamespace(
        degree="B.Tech",
        branch="CSE",
        graduation_year=2027,
        cgpa=None,
        skills=["Python", "FastAPI"],
        desired_roles=["Backend Engineer"],
        certifications=[],
        resume=None,
    )

    roadmap, sources, model = roadmap_service.generate_market_roadmap(
        db=object(),
        profile=profile,
        request_data=request_data,
        evidence_snapshot=snapshot,
        gateway_token="runtime-token",
    )

    prompt = seen["prompt"]
    assert '"current_skills": [' in prompt
    assert '"Python"' in prompt and '"FastAPI"' in prompt
    assert '"placeai_skill_passport_evidence"' in prompt
    assert "Specific PlaceAI assessment evidence; not broad skill mastery." in prompt
    assert "current_skills are SELF-REPORTED starting claims" in prompt
    assert "Do NOT remove or contradict a self-reported skill" in prompt
    assert "Do NOT infer broad mastery, employability, hiring readiness or job readiness" in prompt
    assert "MUST NOT be cited as evidence of current market demand" in prompt
    assert seen["gateway_token"] == "runtime-token"
    assert roadmap["title"] == "Backend Engineer Career Roadmap"
    assert sources == [{"title": "Market source", "url": "https://example.com/market"}]
    assert model == "gpt-test"


def test_saved_roadmap_serializes_server_evidence_snapshot_separately():
    snapshot = {
        "version": "placeai-roadmap-evidence-1",
        "supportable_record_count": 1,
        "counts": {"independently_assessed": 1},
        "skill_tags": ["python"],
        "items": [],
        "note": "Separate evidence.",
    }
    row = SimpleNamespace(
        id="roadmap-1",
        title="Backend Roadmap",
        target_role="Backend Engineer",
        target_field="Software",
        market_region="India",
        request_input={"current_skills": ["Python", "FastAPI"]},
        market_snapshot={"region": "India"},
        roadmap={
            "estimated_days": 90,
            "weekly_hours": 10,
            "phases": [],
            "disclaimer": "Guidance only.",
            "placeai_evidence_snapshot": snapshot,
        },
        sources=[{"title": "Source", "url": "https://example.com"}],
        ai_provider="openai",
        ai_model="gpt-test",
        created_at="2026-12-05T00:00:00Z",
        updated_at="2026-12-05T00:00:00Z",
    )

    serialized = career_roadmap._serialize(row)
    assert serialized["input"]["current_skills"] == ["Python", "FastAPI"]
    assert serialized["evidence_snapshot"] == snapshot
    assert "placeai_evidence_snapshot" not in serialized["roadmap"]
    assert serialized["sources"] == [{"title": "Source", "url": "https://example.com"}]
