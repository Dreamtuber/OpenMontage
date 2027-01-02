"""ElevenLabs speech through the AI33 (OpenSpeaker) v3 API."""

from __future__ import annotations

import os
import re
import time
from pathlib import Path
from typing import Any, ClassVar

from jsonschema import ValidationError, validate
from requests import RequestException

from tools import provider_jobs
from tools.base_tool import (
    BaseTool,
    Determinism,
    ExecutionMode,
    ToolResult,
    ToolRuntime,
    ToolStability,
    ToolStatus,
    ToolTier,
)
from tools.provider_pricing import PriceQuoteRequired

_API = "https://api.ai33.pro"
# Keep the cast stable across scenes. Use the library ID directly for overrides.
_CAST = {
    "narrator": ("George", "JBFqnCBsd6RMkjVDRZzb"),
    "lead_female": ("Sarah", "EXAVITQu4vr4xnSDxMaL"),
    "lead_male": ("Liam", "TX3LPaxmHKxFdv7VOQHJ"),
    "support_female": ("Jessica", "cgSgspJ2msm6clMCkdW9"),
    "support_male": ("Daniel", "onwK4e9ZLuTAKqWW03F9"),
    "student_gentle": ("Teddy Twinkle", "XjGYkUkzth8BPs29fmcV"),
    "student_playful": ("Valf", "loY1uopAz31XyhAEhNSa"),
    "student_expressive": ("Piku", "EeQEodFZVtBkjtgK3HBc"),
}
_VOICES = {role: identifier for role, (_, identifier) in _CAST.items()}
_VOICES.update({name.lower(): identifier for name, identifier in _CAST.values()})


def _voice_id(voice: str) -> str:
    identifier = _VOICES.get(voice.lower(), voice.removeprefix("elevenlabs_"))
    if not re.fullmatch(r"[A-Za-z0-9]{20}", identifier):
        raise ValueError("Use an AI33 cast role, voice name or ElevenLabs voice ID")
    return f"elevenlabs_{identifier}"


class AI33TTS(BaseTool):
    name = "ai33_tts"
    version = "0.1.0"
    tier = ToolTier.VOICE
    capability = "tts"
    provider = "ai33"
    hosting_provider = "ai33"
    stability = ToolStability.EXPERIMENTAL
    execution_mode = ExecutionMode.SYNC
    runtime = ToolRuntime.API
    determinism = Determinism.STOCHASTIC
    dependencies: ClassVar[list[str]] = ["env:AI33_API_KEY"]
    install_instructions = (
        "Configure AI33_API_KEY from https://ai33.pro/app/api-document"
    )
    agent_skills: ClassVar[list[str]] = ["elevenlabs", "text-to-speech"]
    capabilities: ClassVar[list[str]] = ["text_to_speech", "voice_selection"]
    supports: ClassVar[dict[str, Any]] = {"native_audio": True, "multilingual": True}
    best_for: ClassVar[list[str]] = [
        "Story narration and consistent character voices via AI33 ElevenLabs"
    ]
    input_schema: ClassVar[dict[str, Any]] = {
        "type": "object",
        "required": ["output_path"],
        "properties": {
            "text": {"type": "string", "minLength": 1, "maxLength": 1000000},
            "voice": {
                "type": "string",
                "minLength": 1,
                "description": "Cast role or name",
            },
            "voice_id": {"type": "string", "minLength": 1},
            "speed": {"type": "number", "minimum": 0.5, "maximum": 1.5},
            "speaking_rate": {"type": "number", "minimum": 0.5, "maximum": 1.5},
            "output_path": {"type": "string", "minLength": 1},
            "task_id": {"type": "string", "pattern": "^[A-Za-z0-9_-]+$"},
        },
        "anyOf": [{"required": ["text"]}, {"required": ["task_id"]}],
    }
    output_schema: ClassVar[dict[str, Any]] = {"type": "object"}

    def get_status(self) -> ToolStatus:
        return (
            ToolStatus.AVAILABLE
            if os.getenv("AI33_API_KEY", "").strip()
            else ToolStatus.UNAVAILABLE
        )

    def estimate_cost(self, inputs: dict[str, Any]) -> float:
        if inputs.get("task_id"):
            return 0.0
        raise PriceQuoteRequired(
            "Check AI33 credits for the selected voice and account plan"
        )

    def execute(self, inputs: dict[str, Any]) -> ToolResult:
        key = os.getenv("AI33_API_KEY", "").strip()
        if not key:
            return ToolResult(success=False, error=self.install_instructions)
        started = time.monotonic()
        job = {"provider": self.provider, "cost_status": "unquoted"}
        headers = {"xi-api-key": key}
        try:
            validate(inputs, self.input_schema)
            if inputs.get("timestamps") or inputs.get("input_type") == "ssml":
                raise ValueError("AI33 supports plain speech without word timestamps")
            if inputs.get("output_format", "mp3") != "mp3":
                raise ValueError("AI33 output format must be mp3")
            output = Path(inputs["output_path"])
            if output.suffix.lower() != ".mp3" or output.exists():
                raise ValueError("output_path must be a new .mp3 file")
            output.parent.mkdir(parents=True, exist_ok=True)
            if inputs.get("task_id"):
                job["task_id"] = inputs["task_id"]
            else:
                text = inputs["text"]
                if not text.strip():
                    raise ValueError("Text must contain speech")
                voice = _voice_id(
                    inputs.get("voice_id") or inputs.get("voice", "narrator")
                )
                speed = inputs.get("speed", inputs.get("speaking_rate", 1.0))
                job.update(voice_id=voice, speed=speed, text_length=len(text))
                fields = {"voice_id": voice, "text": text, "speed": str(speed)}
                submitted = provider_jobs.request_json(
                    "POST",
                    f"{_API}/v3/text-to-speech",
                    headers=headers,
                    files={name: (None, value) for name, value in fields.items()},
                )
                if not submitted.get("success") or not re.fullmatch(
                    r"[A-Za-z0-9_-]+", str(submitted.get("task_id", ""))
                ):
                    raise ValueError("AI33 did not return a speech task ID")
                job["task_id"] = submitted["task_id"]

            def fetch():
                task = provider_jobs.request_json(
                    "GET", f"{_API}/v1/task/{job['task_id']}", headers=headers
                )
                if task.get("status") == "done":
                    task["status"] = "completed"
                elif task.get("status") == "error":
                    task["error"] = (
                        task.get("error_message") or "Speech generation failed"
                    )
                return task

            task = provider_jobs.poll(fetch, timeout=300, interval=2)
            metadata = task.get("metadata") or {}
            url = metadata.get("audio_url") or task.get("output_uri")
            if not url:
                raise ValueError("AI33 completed without an audio URL")
            job["credit_cost"] = task.get("credit_cost")
            job["format"] = "mp3"
            job["output"] = provider_jobs.download(url, output)
        except ValidationError as exc:
            return ToolResult(
                success=False,
                data=job,
                error=f"Invalid AI33 input: {exc.validator}",
                cost_usd=None,
            )
        except (
            RequestException,
            OSError,
            RuntimeError,
            ValueError,
            TypeError,
            AttributeError,
        ) as exc:
            return ToolResult(
                success=False,
                data=job,
                error=str(exc).replace(key, "[redacted]"),
                cost_usd=None,
            )
        return ToolResult(
            success=True,
            data=job,
            artifacts=[job["output"]],
            cost_usd=None,
            duration_seconds=round(time.monotonic() - started, 2),
        )
