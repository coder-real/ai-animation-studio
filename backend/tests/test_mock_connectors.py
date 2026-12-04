"""Mock connector behaviour — the contract real connectors must honour.

Covers blueprint §15 rule 4: simulated generation, delays, failures, credits
and downloads, including the crucial rule that a failed download must be
retried as a download, never as a new generation.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from app.connectors.base import ClipSpec, ProviderError, ReasoningRequest
from app.connectors.mock_ai import MockAIConnector
from app.connectors.mock_video import MockVideoConnector


def wait_until_done(connector: MockVideoConnector, task_id: str, timeout: float = 3.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        status = connector.poll_generation(task_id)
        if status.state in ("succeeded", "failed"):
            return status
        time.sleep(0.01)
    raise AssertionError("generation did not finish in time")


# -- Mock reasoning -----------------------------------------------------------


def test_mock_ai_complete_is_labelled_and_deterministic():
    connector = MockAIConnector({"latency_s": 0})
    result = connector.complete(ReasoningRequest(prompt="Plan episode 1"))
    assert "MOCK" in result.text
    assert result.model == "mock-reasoner-1"
    assert result.input_tokens > 0
    usage = connector.get_usage()
    assert usage.confidence == "estimated"
    assert usage.consumed == 1.0


def test_mock_ai_failure_injection():
    connector = MockAIConnector({"latency_s": 0, "fail_next": 1})
    with pytest.raises(ProviderError) as excinfo:
        connector.complete(ReasoningRequest(prompt="x"))
    assert excinfo.value.error_class == "generation"
    assert excinfo.value.retryable is True
    # Next call succeeds — bounded failure, not permanent.
    assert connector.complete(ReasoningRequest(prompt="x")).text


# -- Mock video lifecycle ------------------------------------------------------


def test_full_generation_lifecycle(tmp_path: Path):
    connector = MockVideoConnector({"generation_s": 0.05, "latency_s": 0, "quota": 5})
    submit = connector.submit_generation(ClipSpec(prompt="A village at dawn", duration_s=4))
    assert submit.provider_task_id.startswith("mock-task-")
    assert submit.cost_currency == "SIMULATED-USD"

    status = wait_until_done(connector, submit.provider_task_id)
    assert status.state == "succeeded"

    dest = tmp_path / "EP001_SC001_CL001_V001.mp4"
    result = connector.download_result(submit.provider_task_id, str(dest))
    assert dest.is_file()
    assert result.sha256 == hashlib.sha256(dest.read_bytes()).hexdigest()
    assert result.size_bytes == dest.stat().st_size

    manifest = json.loads(Path(str(dest) + ".json").read_text())
    assert manifest["mock"] is True
    assert manifest["task_id"] == submit.provider_task_id
    assert manifest["generation_attempts"] == 1

    has_ffmpeg = shutil.which("ffmpeg") is not None
    assert result.is_real_video == has_ffmpeg


def test_quota_exhaustion_pauses_not_retries():
    connector = MockVideoConnector({"generation_s": 0.01, "latency_s": 0, "quota": 1})
    connector.submit_generation(ClipSpec(prompt="clip one"))
    with pytest.raises(ProviderError) as excinfo:
        connector.submit_generation(ClipSpec(prompt="clip two"))
    assert excinfo.value.error_class == "quota_exhausted"
    assert excinfo.value.retryable is False
    usage = connector.get_usage()
    assert usage.remaining == 0.0
    assert usage.confidence == "estimated"


def test_generation_failure_is_classified():
    connector = MockVideoConnector({"generation_s": 0.01, "latency_s": 0})
    submit = connector.submit_generation(ClipSpec(prompt="FORCE_FAIL this clip"))
    status = wait_until_done(connector, submit.provider_task_id)
    assert status.state == "failed"
    assert status.error_class == "generation"
    with pytest.raises(ProviderError) as excinfo:
        connector.download_result(submit.provider_task_id, "unused.mp4")
    assert excinfo.value.error_class == "invalid_request"


def test_download_retry_does_not_regenerate(tmp_path: Path):
    connector = MockVideoConnector(
        {"generation_s": 0.01, "latency_s": 0, "fail_download_once": True}
    )
    submit = connector.submit_generation(ClipSpec(prompt="clip"))
    wait_until_done(connector, submit.provider_task_id)

    dest = tmp_path / "clip.mp4"
    with pytest.raises(ProviderError) as excinfo:
        connector.download_result(submit.provider_task_id, str(dest))
    assert excinfo.value.error_class == "download"
    assert excinfo.value.retryable is True

    # Generation must still be succeeded — no new generation was submitted.
    assert connector.poll_generation(submit.provider_task_id).state == "succeeded"
    result = connector.download_result(submit.provider_task_id, str(dest))
    assert result.size_bytes > 0
    manifest = json.loads(Path(str(dest) + ".json").read_text())
    assert manifest["generation_attempts"] == 1
    assert manifest["download_attempts"] == 2
    assert connector.get_usage().consumed == 1.0


def test_unknown_task_invalid_request():
    connector = MockVideoConnector()
    with pytest.raises(ProviderError) as excinfo:
        connector.poll_generation("mock-task-doesnotexist")
    assert excinfo.value.error_class == "invalid_request"


def test_concurrent_submits_respect_quota():
    connector = MockVideoConnector({"generation_s": 0.01, "latency_s": 0, "quota": 3})

    def attempt(index: int) -> str:
        try:
            connector.submit_generation(ClipSpec(prompt=f"clip {index}"))
            return "ok"
        except ProviderError as exc:
            return exc.error_class

    with ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(attempt, range(5)))
    assert results.count("ok") == 3
    assert results.count("quota_exhausted") == 2
