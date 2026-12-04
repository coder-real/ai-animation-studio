"""Provider catalog + connector registry.

The catalog is the single source of truth shown in the Account Centre. It
records, per provider: integration status, auth method, verified capabilities,
known limitations and cost notes. Facts were verified against official
documentation on 2026-12-04 — see docs/INTEGRATIONS.md for sources.

Statuses:
* ``available_mock`` — implemented connector, SIMULATED behaviour (M1).
* ``planned``        — researched, official API verified, connector lands in
                       the stated milestone. Connection attempts return 501.
* ``unsupported``    — no supported integration path exists today.
"""

from __future__ import annotations

from typing import Any

from .base import (
    Capability,
    ProviderConnector,
    ProviderError,
    UnsupportedOperation,
)
from .mock_ai import MockAIConnector
from .mock_video import MockVideoConnector

IMPLEMENTED: dict[str, type[ProviderConnector]] = {
    MockAIConnector.provider_type: MockAIConnector,
    MockVideoConnector.provider_type: MockVideoConnector,
}


def _cap(supported: bool, note: str = "") -> dict[str, Any]:
    return Capability(supported, note).to_dict()


PROVIDER_CATALOG: list[dict[str, Any]] = [
    {
        "provider_type": "mock-ai",
        "display_name": "Mock Reasoning Provider",
        "category": "reasoning",
        "integration_status": "available_mock",
        "milestone": "M1",
        "is_mock": True,
        "auth_method": "optional_api_key",
        "docs_url": None,
        "summary": (
            "Simulated reasoning provider for architecture testing. Deterministic "
            "canned output, injectable failures, local call counter. No real model "
            "is called and no credits are spent."
        ),
        "capabilities": {
            "connection_test": _cap(True, "Simulated."),
            "reasoning": _cap(True, "MOCK output."),
            "model_discovery": _cap(True, "MOCK model list."),
            "usage_query": _cap(True, "Estimated local counter."),
        },
        "limitations": ["Simulation only — never use for real production output."],
        "cost_notes": "Free (local simulation).",
    },
    {
        "provider_type": "mock-video",
        "display_name": "Mock Video Provider",
        "category": "video",
        "integration_status": "available_mock",
        "milestone": "M1",
        "is_mock": True,
        "auth_method": "optional_api_key",
        "docs_url": None,
        "summary": (
            "Simulated video provider exercising submit → poll → download, quota "
            "exhaustion, generation failure and download-retry semantics. Renders "
            "real test clips when ffmpeg is installed, labelled placeholders "
            "otherwise."
        ),
        "capabilities": {
            "connection_test": _cap(True, "Simulated."),
            "video_generation": _cap(True, "MOCK clips."),
            "reference_images": _cap(True, "Recorded, not visually honoured."),
            "first_last_frame": _cap(True, "Recorded, not visually honoured."),
            "usage_query": _cap(True, "Estimated simulated quota."),
        },
        "limitations": ["Simulation only — output is not real animation."],
        "cost_notes": "Free (local simulation).",
    },
    {
        "provider_type": "arena",
        "display_name": "Arena AI",
        "category": "reasoning",
        "integration_status": "planned",
        "milestone": "M2",
        "is_mock": False,
        "auth_method": "api_key",
        "docs_url": "https://platform.arena.ai/docs/api",
        "summary": (
            "Official Arena API (verified 2026-12-04). OpenAI-compatible base "
            "https://api.arena.ai/v1 and Anthropic-compatible /v1/messages. "
            "GET /v1/models lists callable models. Billed per request against the "
            "workspace balance; direct models need paid or promotional funds."
        ),
        "capabilities": {
            "connection_test": _cap(True, "Via GET /v1/models with the API key."),
            "reasoning": _cap(True, "Chat Completions / Messages formats."),
            "model_discovery": _cap(True, "GET /v1/models."),
            "usage_query": _cap(False, "Spend is shown in the Arena dashboard; no public usage API documented. Local usage will be ESTIMATED."),
        },
        "limitations": [
            "All keys in a workspace share one rate limit; 429 returns Retry-After.",
            "No automatic model fallback on failure — the engine must retry or switch models.",
            "coding-router-preview is tuned for coding tools; the studio should call direct models.",
        ],
        "cost_notes": "Per-request billing from workspace balance (model-dependent).",
    },
    {
        "provider_type": "anthropic",
        "display_name": "Anthropic Claude",
        "category": "reasoning",
        "integration_status": "planned",
        "milestone": "M2",
        "is_mock": False,
        "auth_method": "api_key",
        "docs_url": "https://platform.claude.com/docs/en/api/overview",
        "summary": (
            "Official Claude API (verified 2026-12-04): https://api.anthropic.com, "
            "POST /v1/messages, GET /v1/models. Current models include "
            "claude-sonnet-5-5 ($2/$10 per MTok) and claude-haiku-5-5 "
            "(from $0.10/$0.50). A consumer Claude subscription is NOT API credit."
        ),
        "capabilities": {
            "connection_test": _cap(True, "Via GET /v1/models with the API key."),
            "reasoning": _cap(True, "Messages API; tool use and structured output."),
            "model_discovery": _cap(True, "GET /v1/models."),
            "usage_query": _cap(False, "Per-request token usage is returned; account balance is in the Console. Admin API may expose org usage — verify in M2."),
        },
        "limitations": [
            "Rate limits and monthly spend limits are tier-based.",
            "Batch API gives 50% discount for asynchronous work (useful for planning).",
        ],
        "cost_notes": (
            "Token billing. Sonnet 5.5: $2 in / $10 out per MTok; Haiku 5.5 from "
            "$0.10 / $0.50. Episode planning is text-only and inexpensive compared "
            "to video generation."
        ),
    },
    {
        "provider_type": "google-gemini-omni",
        "display_name": "Google Gemini Omni Flash (video)",
        "category": "video",
        "integration_status": "planned",
        "milestone": "M6",
        "is_mock": False,
        "auth_method": "api_key",
        "docs_url": "https://aistudio.google.com/docs/omni",
        "summary": (
            "Official Gemini API video route (verified 2026-12-04). Model "
            "gemini-omni-1.2-flash via the Interactions API: 3–15s clips with "
            "native audio, up to 6 reference images, first/last-frame "
            "interpolation (3–10s), conversational editing and extension up to "
            "30s total. Veo 3.1 preview models on the Gemini API were shut down "
            "2026-10-22 — this is the supported replacement."
        ),
        "capabilities": {
            "connection_test": _cap(True, "Via models list with the AI Studio key."),
            "video_generation": _cap(True, "Text/image → video with audio."),
            "reference_images": _cap(True, "Up to 6 reference images."),
            "first_last_frame": _cap(True, "Interpolation, 3–10s durations."),
            "video_extension": _cap(True, "Multi-turn extension, up to 30s total."),
            "usage_query": _cap(False, "Token usage per response; spend in AI Studio / Cloud billing. Local ledger will be ESTIMATED."),
        },
        "limitations": [
            "Paid tier only — no free tier for video generation.",
            "1080p and 4K outputs are upscaled.",
            "16:9 or 9:16 only; durations are whole seconds (3–15).",
        ],
        "cost_notes": (
            "Token billing: output $12/MTok ≈ $0.07/s at 720p (5,792 tok/s), "
            "≈ $0.023/s at 360p, ≈ $0.104/s at 1080p; input $1.50/MTok. "
            "A 10-minute episode at 720p ≈ $42 of video output before retries. "
            "Re-verify rates at implementation time."
        ),
    },
    {
        "provider_type": "google-vertex-veo",
        "display_name": "Google Veo 3.1 (Gemini Enterprise Agent Platform)",
        "category": "video",
        "integration_status": "planned",
        "milestone": "M6",
        "is_mock": False,
        "auth_method": "google_cloud_adc",
        "docs_url": "https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/veo/3-1-generate",
        "summary": (
            "Official Veo 3.1 GA models on Google Cloud's Gemini Enterprise Agent "
            "Platform (formerly Vertex AI), verified 2026-12-04: "
            "veo-3.1-generate-001 / veo-3.1-fast-generate-001 (GA), "
            "veo-3.1-lite-generate-001 (preview). 4/6/8s clips, 720p/1080p/4K, "
            "24fps, reference images, first/last frame, extension, native audio."
        ),
        "capabilities": {
            "connection_test": _cap(True, "Via Cloud auth + model metadata."),
            "video_generation": _cap(True, "Long-running operation: submit → poll → fetch."),
            "reference_images": _cap(True, "Asset images (8s clips)."),
            "first_last_frame": _cap(True, "Supported."),
            "video_extension": _cap(True, "Supported."),
            "usage_query": _cap(True, "Cloud quotas/billing APIs — CONFIRMED data where permitted."),
        },
        "limitations": [
            "Requires a Google Cloud project with billing; auth via service account / ADC.",
            "Model card lists Fixed quota and Provisioned Throughput; pay-as-you-go marked not supported — verify consumption mode in M6 before committing costs.",
            "Region-limited (e.g. us-central1); retirement no earlier than 2027-05-04.",
        ],
        "cost_notes": (
            "Per second with audio: Veo 3.1 $0.40/s (720p/1080p), $0.60/s (4K); "
            "Fast $0.10–0.30/s; Lite $0.05–0.08/s. Video-only rates are lower. "
            "An 8s 1080p clip = $3.20 standard / $0.96 Fast."
        ),
    },
    {
        "provider_type": "google-flow",
        "display_name": "Google Flow (consumer app)",
        "category": "video",
        "integration_status": "unsupported",
        "milestone": None,
        "is_mock": False,
        "auth_method": "google_account",
        "docs_url": "https://support.google.com/flow/answer/16526234",
        "summary": (
            "Flow is a subscription web app with NO official public API (verified "
            "2026-12-04). Credits (50/day free + monthly plan pools) are tied to "
            "the Google account and cannot pay for API usage. Third-party "
            "wrappers exist but drive browser sessions and solve CAPTCHAs — the "
            "blueprint (§2.5) forbids session automation to evade limits, so this "
            "studio will NOT integrate them. Supported alternative: Gemini Omni "
            "Flash or Veo 3.1 GA connectors."
        ),
        "capabilities": {
            "connection_test": _cap(False, "No official API."),
            "video_generation": _cap(False, "No official API; browser wrappers violate the no-evasion principle."),
            "usage_query": _cap(False, "Credits visible only inside the Flow app."),
        },
        "limitations": [
            "No official API, key or SDK exists.",
            "Automating the consumer UI risks account restrictions and violates provider terms.",
            "Flow retires Veo 3.1 Fast/Quality in-app on 2026-12-05; Omni Flash becomes its model.",
        ],
        "cost_notes": "Google AI Plus/Pro/Ultra subscription; not usable from this app.",
    },
]


def get_catalog() -> list[dict[str, Any]]:
    return PROVIDER_CATALOG


def catalog_entry(provider_type: str) -> dict[str, Any] | None:
    for entry in PROVIDER_CATALOG:
        if entry["provider_type"] == provider_type:
            return entry
    return None


def create_connector(provider_type: str, config: dict[str, Any] | None = None) -> ProviderConnector:
    cls = IMPLEMENTED.get(provider_type)
    if cls is not None:
        return cls(config or {})
    entry = catalog_entry(provider_type)
    if entry is None:
        raise UnsupportedOperation(f"Unknown provider type '{provider_type}'.")
    if entry["integration_status"] == "unsupported":
        raise UnsupportedOperation(
            f"{entry['display_name']} has no supported integration path. "
            "See docs/INTEGRATIONS.md for the verified alternatives."
        )
    raise UnsupportedOperation(
        f"{entry['display_name']} integration is planned for {entry['milestone']} "
        "and is not implemented yet. Only mock connectors are available in Milestone 1."
    )


class ConnectorRegistry:
    """Per-connection connector instances.

    Mock connectors keep simulated job state in memory, so one instance must
    survive across requests for a given connection. NOTE (M1 limitation):
    this state is intentionally not persisted yet — the durable generation
    queue arrives in Milestone 8.
    """

    def __init__(self) -> None:
        self._instances: dict[str, ProviderConnector] = {}

    def get_or_create(
        self, connection_id: str, provider_type: str, config: dict[str, Any] | None = None
    ) -> ProviderConnector:
        if connection_id not in self._instances:
            self._instances[connection_id] = create_connector(provider_type, config)
        return self._instances[connection_id]

    def drop(self, connection_id: str) -> None:
        self._instances.pop(connection_id, None)
