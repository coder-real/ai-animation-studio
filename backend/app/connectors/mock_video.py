"""Mock video-generation connector (blueprint §15 rule 4).

SIMULATION ONLY. Simulates the full submit → poll → download lifecycle plus
quota exhaustion, generation failure and download failure, so the production
queue and retry policies can be tested without spending real credits.

Key behaviours the real engine must handle (and this mock exercises):
* Quota is consumed at submission time; exhaustion raises ``quota_exhausted``
  and must pause scheduling, not retry.
* A failed download raises ``download`` while the generation stays
  ``succeeded`` — retrying the download must NOT resubmit generation.
* ``FORCE_FAIL`` in a prompt deterministically fails the generation.
* ``fail_download_once`` makes the first download attempt fail exactly once.

Output files: if ffmpeg is installed the mock renders a real 1-second test
clip; otherwise it writes clearly-labelled placeholder bytes plus a JSON
sidecar manifest (``mock: true``). Placeholder files are never treated as
verified video (``is_real_video=False``).
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from .base import (
    Capability,
    ClipSpec,
    DownloadResult,
    GenerationStatus,
    ProviderError,
    SubmitResult,
    UsageInfo,
    VideoConnector,
)


class MockVideoConnector(VideoConnector):
    provider_type = "mock-video"
    display_name = "Mock Video Provider"
    is_mock = True
    auth_method = "optional_api_key"

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        config = config or {}
        self.latency_s = float(config.get("latency_s", 0.02))
        self.generation_s = float(config.get("generation_s", 0.2))
        self.quota = int(config.get("quota", 5))
        self.fail_download_once = bool(config.get("fail_download_once", False))
        self._jobs: dict[str, dict[str, Any]] = {}
        self._lock = threading.Lock()
        self._consumed = 0

    def capabilities(self) -> dict[str, Capability]:
        return {
            "connection_test": Capability(True, "Simulated."),
            "video_generation": Capability(True, "MOCK — simulated clips, no real video model."),
            "reference_images": Capability(True, "Accepted and recorded, not visually honoured (mock)."),
            "first_last_frame": Capability(True, "Accepted and recorded, not visually honoured (mock)."),
            "usage_query": Capability(True, "Estimated from the simulated quota counter."),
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
            "message": "Mock video provider reachable (simulation).",
            "account_info": {
                "account": "mock-account",
                "mode": "simulation",
                "simulated_quota": self.quota,
            },
        }

    # -- Generation lifecycle -------------------------------------------------

    def submit_generation(self, spec: ClipSpec) -> SubmitResult:
        time.sleep(self.latency_s)
        with self._lock:
            if self._consumed >= self.quota:
                raise ProviderError(
                    f"Simulated quota exhausted ({self._consumed}/{self.quota}). "
                    "Scheduler must pause until capacity returns.",
                    error_class="quota_exhausted",
                    retryable=False,
                )
            self._consumed += 1
            task_id = f"mock-task-{uuid.uuid4().hex[:10]}"
            now = time.monotonic()
            self._jobs[task_id] = {
                "spec": spec,
                "started": now,
                "finish": now + self.generation_s,
                "will_fail": "FORCE_FAIL" in spec.prompt,
                "generation_attempts": 1,
                "download_attempts": 0,
            }
        return SubmitResult(
            provider_task_id=task_id,
            estimated_cost=round(spec.duration_s * 0.10, 4),
            cost_currency="SIMULATED-USD",
            raw={"mock": True},
        )

    def poll_generation(self, provider_task_id: str) -> GenerationStatus:
        with self._lock:
            job = self._jobs.get(provider_task_id)
        if job is None:
            raise ProviderError(
                f"Unknown task {provider_task_id}", error_class="invalid_request"
            )
        now = time.monotonic()
        if now < job["finish"]:
            elapsed = now - job["started"]
            progress = min(0.99, elapsed / max(job["finish"] - job["started"], 1e-6))
            return GenerationStatus(state="generating", progress=round(progress, 2))
        if job["will_fail"]:
            return GenerationStatus(
                state="failed",
                error_class="generation",
                message="Simulated generation failure (FORCE_FAIL marker).",
            )
        return GenerationStatus(state="succeeded", progress=1.0)

    def download_result(self, provider_task_id: str, dest_path: str) -> DownloadResult:
        with self._lock:
            job = self._jobs.get(provider_task_id)
            if job is None:
                raise ProviderError(
                    f"Unknown task {provider_task_id}", error_class="invalid_request"
                )
            job["download_attempts"] += 1
            attempt = job["download_attempts"]
        status = self.poll_generation(provider_task_id)
        if status.state != "succeeded":
            raise ProviderError(
                f"Cannot download: generation state is {status.state}.",
                error_class="invalid_request",
            )
        if self.fail_download_once and attempt == 1:
            raise ProviderError(
                "Simulated network interruption during download. The generation "
                "itself succeeded — retry the download, do not regenerate.",
                error_class="download",
                retryable=True,
            )

        dest = Path(dest_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        is_real = self._render_file(dest, job["spec"])
        payload = dest.read_bytes()
        digest = hashlib.sha256(payload).hexdigest()

        manifest = {
            "mock": True,
            "provider": self.provider_type,
            "task_id": provider_task_id,
            "is_real_video": is_real,
            "spec": {
                "prompt": job["spec"].prompt,
                "duration_s": job["spec"].duration_s,
                "aspect_ratio": job["spec"].aspect_ratio,
                "resolution": job["spec"].resolution,
                "reference_images": job["spec"].reference_images,
                "first_frame": job["spec"].first_frame,
                "last_frame": job["spec"].last_frame,
            },
            "sha256": digest,
            "generation_attempts": job["generation_attempts"],
            "download_attempts": attempt,
        }
        dest.with_suffix(dest.suffix + ".json").write_text(
            json.dumps(manifest, indent=2), encoding="utf-8"
        )
        return DownloadResult(
            path=str(dest),
            sha256=digest,
            size_bytes=len(payload),
            is_real_video=is_real,
            container="mp4" if is_real else None,
        )

    def _render_file(self, dest: Path, spec: ClipSpec) -> bool:
        """Real test clip when ffmpeg exists; labelled placeholder otherwise."""
        ffmpeg = shutil.which("ffmpeg")
        if ffmpeg:
            try:
                subprocess.run(
                    [
                        ffmpeg, "-y", "-f", "lavfi",
                        "-i", "testsrc=duration=1:size=320x180:rate=24",
                        "-pix_fmt", "yuv420p", str(dest),
                    ],
                    check=True, capture_output=True, timeout=30,
                )
                return True
            except (subprocess.SubprocessError, OSError):
                pass
        marker = {
            "MOCK_VIDEO_PLACEHOLDER": True,
            "note": "Not a playable video. Install ffmpeg for real mock clips.",
            "prompt": spec.prompt[:200],
        }
        dest.write_bytes(b"MOCK-VIDEO-v1\n" + json.dumps(marker).encode() + b"\n")
        return False

    # -- Usage ----------------------------------------------------------------

    def get_usage(self) -> UsageInfo:
        with self._lock:
            consumed = self._consumed
        return UsageInfo(
            confidence="estimated",
            unit="generations",
            limit=float(self.quota),
            consumed=float(consumed),
            remaining=float(max(0, self.quota - consumed)),
            reset_at=None,
            source="mock simulated quota",
            notes="Simulated capacity for architecture testing — not a real balance.",
        )

    def reset(self) -> None:
        with self._lock:
            self._jobs.clear()
            self._consumed = 0
