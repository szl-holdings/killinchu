# SPDX-License-Identifier: Apache-2.0
"""Require a complete answer before recording a grounded generation."""

import json

import pytest

import szl_governed_infer as governed


@pytest.mark.parametrize("reply, valid", [
    ({"response": "PARTIAL", "done": False}, False),
    ({"response": "PARTIAL", "done_reason": "length"}, False),
    ({"response": "PARTIAL", "error": "PRIVATE_DIAGNOSTIC"}, False),
    ({"response": "PARTIAL", "model": "unexpected"}, False),
    ({"response": "   "}, False),
    ({"response": " complete ", "done": True, "eval_count": 5}, True),
])
def test_grounded_inference_requires_complete_native_text(monkeypatch, reply, valid):
    import szl_provider_http as transport

    base = "https://generation.example.invalid"
    monkeypatch.setenv("SZL_LOCAL_LLM_URL", base)
    monkeypatch.setenv("SZL_LOCAL_LLM_MODEL", "fixture-model")
    calls = []

    def send(url, **kwargs):
        calls.append((url, kwargs["method"], kwargs["max_redirects"], kwargs["success_status"]))
        return reply, None

    monkeypatch.setattr(transport, "http_json", send)
    answer = governed._sovereign_answer("query", [])
    assert calls == [(base + "/api/generate", "POST", 0, 200)]
    assert answer["available"] is valid
    assert answer["text"] == ("complete" if valid else None)
    assert answer["tokens"] == (5 if valid else 0)
    assert "PARTIAL" not in json.dumps(answer)
    assert "PRIVATE_DIAGNOSTIC" not in json.dumps(answer)
