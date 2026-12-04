"""Provider-independent connector interface (blueprint layer 4).

Every external AI service is reached through a connector implementing this
contract. The production engine never talks to a provider SDK directly, so
replacing a video provider does not touch the engine.

Design choice (ADR-005): connector methods are synchronous. FastAPI runs sync
routes in its threadpool and the Milestone-8 queue worker will use threads;
this keeps the whole engine free of async-colour complexity. Long operations
(generation) are always submit → poll → download, never one blocking call.

Unsupported operations must raise ``UnsupportedOperation`` with a clear
message — never silently pretend to succeed (blueprint §5).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

# Error taxonomy shared by every connector and the retry manager (blueprint §9).
ErrorClass = Literal[
    "auth", "quota_exhausted", "rate_limited", "network", "invalid_request",
    "generation", "download", "verification", "unsupported", "internal",
]


class ProviderError(Exception):
    def __init__(
        self,
        message: str,
        *,
        error_class: ErrorClass = "internal",
        retryable: bool = False,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.error_class = error_class
        self.retryable = retryable
        self.details = details or {}


class UnsupportedOperation(ProviderError):
    def __init__(self, message: str) -> None:
        super().__init__(message, error_class="unsupported", retryable=False)


@dataclass
class Capability:
    supported: bool
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {"supported": self.supported, "note": self.note}


@dataclass
class ReasoningRequest:
    prompt: str
    system: str | None = None
    max_tokens: int = 2048
    temperature: float = 0.7
    response_schema: dict[str, Any] | None = None


@dataclass
class ReasoningResult:
    text: str
    model: str
    input_tokens: int
    output_tokens: int
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class ClipSpec:
    """One video-generation request. Maps 1:1 to a clip job (Milestone 6+)."""

    prompt: str
    duration_s: float = 8.0
    aspect_ratio: str = "16:9"
    resolution: str = "720p"
    reference_images: list[str] = field(default_factory=list)
    first_frame: str | None = None
    last_frame: str | None = None
    seed: int | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class SubmitResult:
    provider_task_id: str
    estimated_cost: float | None = None
    cost_currency: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)


GenerationState = Literal["queued", "generating", "succeeded", "failed", "cancelled"]


@dataclass
class GenerationStatus:
    state: GenerationState
    progress: float | None = None
    error_class: ErrorClass | None = None
    message: str | None = None


@dataclass
class DownloadResult:
    path: str
    sha256: str
    size_bytes: int
    is_real_video: bool
    container: str | None = None


@dataclass
class UsageInfo:
    confidence: Literal["confirmed", "estimated", "unknown"]
    unit: str | None = None
    limit: float | None = None
    consumed: float | None = None
    remaining: float | None = None
    reset_at: str | None = None
    source: str = ""
    notes: str = ""


class ProviderConnector:
    """Base connector. Capabilities are declared, not assumed."""

    provider_type: str = "base"
    display_name: str = "Base provider"
    is_mock: bool = False
    auth_method: str = "none"

    def capabilities(self) -> dict[str, Capability]:
        return {"connection_test": Capability(True)}

    def test_connection(self, config: dict[str, Any], secret: str | None) -> dict[str, Any]:
        return {"ok": True, "message": "Connection OK.", "account_info": {}}

    def get_usage(self) -> UsageInfo:
        raise UnsupportedOperation(
            f"{self.display_name} does not expose usage information. "
            "Usage for this provider must be tracked as estimated or unknown."
        )


class ReasoningConnector(ProviderConnector):
    def complete(self, request: ReasoningRequest) -> ReasoningResult:
        raise UnsupportedOperation(f"{self.display_name} does not support reasoning.")

    def list_models(self) -> list[dict[str, Any]]:
        raise UnsupportedOperation(f"{self.display_name} does not support model discovery.")


class VideoConnector(ProviderConnector):
    def submit_generation(self, spec: ClipSpec) -> SubmitResult:
        raise UnsupportedOperation(f"{self.display_name} does not support video generation.")

    def poll_generation(self, provider_task_id: str) -> GenerationStatus:
        raise UnsupportedOperation(f"{self.display_name} does not support generation polling.")

    def download_result(self, provider_task_id: str, dest_path: str) -> DownloadResult:
        raise UnsupportedOperation(f"{self.display_name} does not support result download.")
