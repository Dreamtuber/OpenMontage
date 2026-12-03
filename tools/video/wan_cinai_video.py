"""Wan 3.0 generation through CinAI's asynchronous calls API."""

from __future__ import annotations

from jsonschema import ValidationError, validate

from tools.video._cinai import CinaiVideo, USD_PER_CREDIT


MODEL = "wan-3-0"
MODES = {
    "text_to_video": "text",
    "image_to_video": "image",
    "first_last_frame_to_video": "frames",
    "reference_to_video": "reference",
}
CREDITS_PER_SECOND = {"480p": 4, "720p": 8, "1080p": 12}


class WanCinaiVideo(CinaiVideo):
    name = "wan_cinai_video"
    version = "0.1.0"
    model_id = MODEL
    model_label = "Wan"
    default_output = "wan_cinai.mp4"
    agent_skills = ["provider-model-refresh"]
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

    def estimate_cost(self, inputs):
        credits = CREDITS_PER_SECOND[inputs.get("resolution", "720p")] * int(inputs.get("duration", 5))
        return credits * USD_PER_CREDIT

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
