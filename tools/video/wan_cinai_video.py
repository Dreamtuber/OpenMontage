"""Wan 3.0 generation through CinAI's asynchronous calls API."""

from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import quote, urljoin

from jsonschema import ValidationError, validate

from tools.base_tool import (
    BaseTool,
    Determinism,
    ResourceProfile,
    ResumeSupport,
    ToolResult,
    ToolRuntime,
    ToolStability,
    ToolStatus,
    ToolTier,
)
from tools.provider_jobs import download, poll, request_json, save_job


API = "https://cinai.app/api/v1"
MODEL = "wan-3-0"
MODES = {
    "text_to_video": "text",
    "image_to_video": "image",
    "first_last_frame_to_video": "frames",
    "reference_to_video": "reference",
}
CREDITS_PER_SECOND = {"480p": 4, "720p": 8, "1080p": 12}
USD_PER_CREDIT = 0.005


def _call(response: dict) -> dict:
    data = response["data"]
    return {**data, **data["call"]} if "call" in data else data


class WanCinaiVideo(BaseTool):
    name = "wan_cinai_video"
    version = "0.1.0"
    tier = ToolTier.GENERATE
    determinism = Determinism.STOCHASTIC
    capability = "video_generation"
    provider = "cinai"
    runtime = ToolRuntime.API
    stability = ToolStability.BETA
    dependencies = ["env:CINAI_API_KEY"]
    install_instructions = "Configure CINAI_API_KEY for CinAI video calls."
    agent_skills = ["provider-model-refresh"]
    resource_profile = ResourceProfile(network_required=True)
    resume_support = ResumeSupport.FROM_CHECKPOINT
    capabilities = list(MODES)
    supports = dict.fromkeys(
        [*MODES, "native_audio", "reference_audio", "multiple_reference_images"], True
    )
    best_for = ["Wan 3.0 shots up to 30 seconds using CinAI image and audio references"]
    side_effects = ["submits a paid CinAI call", "writes video and optional job checkpoint"]
    input_schema = {
        "type": "object",
        "properties": {
            "model": {"const": MODEL},
            "operation": {"enum": list(MODES)},
            "prompt": {"type": "string", "minLength": 1},
            "duration": {"type": "integer", "minimum": 2, "maximum": 30},
            "resolution": {"enum": list(CREDITS_PER_SECOND)},
            "aspect_ratio": {"enum": ["16:9", "9:16", "1:1", "4:3", "3:4", "21:9", "adaptive"]},
            "reference_image_url": {"type": "string", "minLength": 1},
            "image_url": {"type": "string", "minLength": 1},
            "last_image_url": {"type": "string", "minLength": 1},
            "reference_image_urls": {
                "type": "array", "items": {"type": "string", "minLength": 1}, "maxItems": 10
            },
            "reference_audio_urls": {
                "type": "array", "items": {"type": "string", "minLength": 1}, "maxItems": 5
            },
            "output_path": {"type": "string"},
            "job_path": {"type": "string"},
            "resume_job": {"type": "object"},
            "poll_timeout": {"type": "number", "exclusiveMinimum": 0},
            "poll_interval": {"type": "number", "exclusiveMinimum": 0},
        },
    }
    idempotency_key_fields = [
        "model", "operation", "prompt", "duration", "resolution", "aspect_ratio",
        "reference_image_url", "image_url", "last_image_url", "reference_image_urls", "reference_audio_urls",
    ]

    def get_status(self):
        return ToolStatus.AVAILABLE if os.environ.get("CINAI_API_KEY") else ToolStatus.UNAVAILABLE

    def get_info(self):
        info = super().get_info()
        info["hosting_provider"] = self.provider
        info["model_catalog"] = {MODEL: {"routes": dict.fromkeys(MODES, MODEL)}}
        return info

    def estimate_cost(self, inputs):
        credits = CREDITS_PER_SECOND[inputs.get("resolution", "720p")] * int(inputs.get("duration", 5))
        return credits * USD_PER_CREDIT

    def accepts_video_request(self, inputs, *, preview=False):
        """Check selector compatibility without submitting or staging a job."""
        try:
            self.build_request(inputs, preview=preview)
        except ValueError:
            return False
        return True

    def build_request(self, inputs, *, preview=False):
        duration = inputs.get("duration", 5)
        if isinstance(duration, str) and duration.isdecimal():
            duration = int(duration)
        inputs = {**inputs, "duration": duration}
        try:
            validate(inputs, self.input_schema)
        except ValidationError as exc:
            field = ".".join(map(str, exc.absolute_path)) or "input"
            raise ValueError(f"Invalid CinAI Wan {field}") from None
        if not preview and not inputs.get("prompt"):
            raise ValueError("CinAI Wan requires a prompt")
        if any(inputs.get(field) for field in (
            "reference_video_url", "reference_video_urls", "reference_video_path",
            "reference_video_paths", "video_url", "video_path", "video_clips",
        )):
            raise ValueError("CinAI Wan has image and audio references. A reference video requires another route.")
        for field in ("video_list", "image_list", "element_list", "multi_prompt"):
            if inputs.get(field):
                raise ValueError(f"CinAI Wan does not support {field}")
        for field in (
            "api_family", "model_variant", "mode", "multi_shot", "shot_type",
            "sound", "watermark", "callback_url", "external_task_id",
        ):
            if inputs.get(field) is not None:
                raise ValueError(f"CinAI Wan does not support {field}")
        for field in (
            "reference_image_path", "reference_image_paths", "last_image_path",
            "reference_audio_paths", "image_path", "image_paths",
        ):
            if inputs.get(field):
                raise ValueError(f"Stage {field} as CinAI-accessible URLs before submitting")
        if inputs.get("refers") or inputs.get("provider_params"):
            raise ValueError("Use the declared CinAI Wan inputs for reference media and settings")

        first, last = inputs.get("reference_image_url"), inputs.get("last_image_url")
        if inputs.get("end_image_url"):
            raise ValueError("Use last_image_url for the CinAI final frame")
        image_url = inputs.get("image_url")
        if first and image_url and first != image_url:
            raise ValueError("Provide one first-frame URL for CinAI")
        first = first or image_url
        images = inputs.get("reference_image_urls") or []
        audio = inputs.get("reference_audio_urls") or []
        mode = MODES[inputs.get("operation", "text_to_video")]
        missing_media_ok = preview and not (first or last or images or audio)
        if mode == "reference":
            if first or last or (not missing_media_ok and not (images or audio)):
                raise ValueError("CinAI multi-reference mode needs reference image or audio URLs")
        else:
            frames = [url for url in (first, last) if url]
            frame_count = {"text": 0, "image": 1, "frames": 2}[mode]
            if images or audio or (not missing_media_ok and len(frames) != frame_count) or (last and not first):
                raise ValueError(f"Invalid input media for CinAI {mode} mode")
            images = frames

        payload = {
            "prompt": inputs.get("prompt", ""), "mode": mode, "n": "1",
            "resolution": inputs.get("resolution", "720p"),
            "aspect_ratio": inputs.get("aspect_ratio", "16:9"),
            "duration": inputs.get("duration", 5),
        }
        if images:
            payload["image_urls"] = images
        if audio:
            payload["audio_urls"] = audio
        return {"model": MODEL, "input": payload}

    def execute(self, inputs):
        job = inputs.get("resume_job")
        if "resume_job" in inputs and (
            not isinstance(job, dict)
            or job.get("tool") != self.name
            or job.get("model") != MODEL
            or not isinstance(job.get("operation"), str)
            or job["operation"] not in MODES
            or type(job.get("id")) not in (str, int)
            or not job.get("id")
        ):
            return ToolResult(success=False, error="Resume job does not match the CinAI Wan route")

        try:
            key = os.environ.get("CINAI_API_KEY")
            if not key:
                raise ValueError(self.install_instructions)
            headers = {"Authorization": f"Bearer {key}"}
            if job is None:
                request = self.build_request(inputs)
                submitted = _call(request_json("POST", f"{API}/calls", headers=headers, json=request))
                identifier = submitted.get("id") or submitted.get("call_id")
                if not identifier:
                    raise ValueError("CinAI did not return a call ID. Check active calls before retrying.")
                job = {
                    "id": identifier,
                    "tool": self.name,
                    "model": MODEL,
                    "operation": inputs.get("operation", "text_to_video"),
                }
                save_job(inputs.get("job_path"), job)
            call_url = f"{API}/calls/{quote(str(job['id']), safe='')}"

            def fetch():
                call = _call(request_json("GET", call_url, headers=headers))
                if call.get("status") == "moderated":
                    return {**call, "status": "failed", "error": "moderated"}
                return call

            result = poll(
                fetch,
                timeout=inputs.get("poll_timeout", 900),
                interval=inputs.get("poll_interval", 5),
            )
            output = result.get("output") or {}
            urls = result.get("result_urls") or result.get("resultUrls")
            if not urls and isinstance(output, dict):
                urls = output.get("result_urls") or output.get("resultUrls")
            if not urls:
                raise ValueError("CinAI call completed without a video URL")
            asset_url = urls[0] if isinstance(urls[0], str) else urls[0].get("url")
            if not asset_url:
                raise ValueError("CinAI returned an empty video URL")
            path = download(urljoin(f"{API}/", asset_url), Path(inputs.get("output_path") or "wan_cinai.mp4"))
            credits = result.get("credits_charged")
            return ToolResult(
                success=True,
                data={
                    "model": MODEL,
                    "provider": self.provider,
                    "operation": job["operation"],
                    "output": path,
                    "resume_job": job,
                },
                artifacts=[path],
                cost_usd=credits * USD_PER_CREDIT if isinstance(credits, (int, float)) else None,
                model=MODEL,
            )
        except (KeyError, ValueError, OSError, RuntimeError) as exc:
            return ToolResult(success=False, error=str(exc), data={"resume_job": job} if job else {})
