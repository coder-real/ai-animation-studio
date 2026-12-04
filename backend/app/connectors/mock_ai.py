"""Mock reasoning connector (blueprint §15 rule 4).

SIMULATION ONLY — clearly labelled everywhere it appears. Lets the
orchestrator, queue and UI be developed and tested without spending real
credits. Real reasoning connectors (Arena, Anthropic) land in Milestone 2/3
behind the same interface.
"""

from __future__ import annotations

import time
from typing import Any

from .base import (
    Capability,
    ProviderError,
    ReasoningConnector,
    ReasoningRequest,
    ReasoningResult,
    UsageInfo,
)


class MockAIConnector(ReasoningConnector):
    provider_type = "mock-ai"
    display_name = "Mock Reasoning Provider"
    is_mock = True
    auth_method = "optional_api_key"

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        config = config or {}
        self.latency_s = float(config.get("latency_s", 0.05))
        self.fail_next = int(config.get("fail_next", 0))
        self.calls = 0

    def capabilities(self) -> dict[str, Capability]:
        return {
            "connection_test": Capability(True, "Simulated."),
            "reasoning": Capability(True, "MOCK — deterministic canned output, no real model."),
            "model_discovery": Capability(True, "MOCK model list."),
            "usage_query": Capability(True, "Estimated from a local call counter (simulated)."),
        }

    def test_connection(self, config: dict[str, Any], secret: str | None) -> dict[str, Any]:
        time.sleep(self.latency_s)
        if secret == "invalid":
            return {
                "ok": False,
                "message": "Simulated authentication failure (secret was 'invalid').",
                "account_info": {},
                "error_class": "auth",
            }
        return {
            "ok": True,
            "message": "Mock reasoning provider reachable (simulation).",
            "account_info": {"account": "mock-account", "mode": "simulation"},
        }

    def list_models(self) -> list[dict[str, Any]]:
        return [
            {"id": "mock-reasoner-1", "display_name": "Mock Reasoner 1", "mock": True},
            {"id": "mock-reasoner-fast", "display_name": "Mock Reasoner Fast", "mock": True},
        ]

    def complete(self, request: ReasoningRequest) -> ReasoningResult:
        time.sleep(self.latency_s)
        self.calls += 1
        if self.fail_next > 0:
            self.fail_next -= 1
            raise ProviderError(
                "Simulated reasoning failure (fail_next injection).",
                error_class="generation",
                retryable=True,
            )
        text = (
            "[MOCK OUTPUT — no real AI model was called]\n"
            f"Task received: {request.prompt[:400]}\n"
            "Structured outline:\n"
            "1. Acknowledge the production instruction.\n"
            "2. Break the request into scenes and clips.\n"
            "3. Attach continuity references.\n"
            "4. Queue generation within provider capacity."
        )
        return ReasoningResult(
            text=text,
            model="mock-reasoner-1",
            input_tokens=max(1, len(request.prompt) // 4),
            output_tokens=max(1, len(text) // 4),
            raw={"mock": True},
        )

    def get_usage(self) -> UsageInfo:
        return UsageInfo(
            confidence="estimated",
            unit="calls",
            consumed=float(self.calls),
            remaining=None,
            source="mock local counter",
            notes="Simulated usage — not a real provider balance.",
        )
