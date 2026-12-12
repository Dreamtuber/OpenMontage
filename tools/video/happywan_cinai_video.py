"""HappyWan through CinAI's asynchronous calls API."""

from math import ceil

from jsonschema import ValidationError, validate

from tools.video._cinai import CinaiVideo, USD_PER_CREDIT


MODEL = "dm-happywan"
MODES = {
    "text_to_video": "t2v",
    "image_to_video": "first_last_frame",
    "first_last_frame_to_video": "first_last_frame",
    "reference_to_video": "m2v",
}
CREDITS_PER_SECOND = {"480p": 6.6, "720p": 14.5, "1080p": 34}
MEDIA_FIELDS = {
    "reference_image_urls": ("image_urls", 50),
    "reference_video_urls": ("video_urls", 10),
    "reference_audio_urls": ("audio_urls", 10),
}
URL = {"type": "string", "minLength": 1}


class HappyWanCinaiVideo(CinaiVideo):
    name = "happywan_cinai_video"
    model_id = MODEL
    model_label = "HappyWan"
    default_output = "happywan_cinai.mp4"
    agent_skills = ["provider-model-refresh"]
    capabilities = list(MODES)
    supports = dict.fromkeys(
        [*MODES, "native_audio", "reference_audio", "reference_video", "multiple_reference_images"],
        True,
    )
    best_for = ["4–45 second HappyWan clips with native audio and multimodal references"]
    side_effects = ["submits a paid CinAI call", "writes video and optional job checkpoint"]
    input_schema = {
        "type": "object",
        "properties": {
            "model": {"const": MODEL},
            "operation": {"enum": list(MODES)},
            "prompt": {"type": "string", "minLength": 1, "maxLength": 20000},
            "duration": {"type": "integer", "minimum": 4, "maximum": 45},
            "resolution": {"enum": list(CREDITS_PER_SECOND)},
            "aspect_ratio": {"enum": ["21:9", "16:9", "4:3", "1:1", "3:4", "9:16"]},
            "image_url": URL,
            "reference_image_url": URL,
            "last_image_url": URL,
            **{
                name: {"type": "array", "items": URL, "maxItems": limit}
                for name, (_, limit) in MEDIA_FIELDS.items()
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
        "image_url", "reference_image_url", "last_image_url", *MEDIA_FIELDS,
    ]

    def estimate_cost(self, inputs):
        # Output-only estimate. CinAI also bills reference video seconds.
        credits = int(inputs.get("duration", 5)) * CREDITS_PER_SECOND[inputs.get("resolution", "720p")]
        return ceil(credits) * USD_PER_CREDIT

    def accepts_video_request(self, inputs, *, preview=False):
        if inputs.get("model") != MODEL and inputs.get("preferred_tool") != self.name:
            return False
        return super().accepts_video_request(inputs, preview=preview)

    def build_request(self, inputs, *, preview=False):
        duration = inputs.get("duration", 5)
        if isinstance(duration, str) and duration.isdecimal():
            duration = int(duration)
        try:
            validate({**inputs, "duration": duration}, self.input_schema)
        except ValidationError as exc:
            field = ".".join(map(str, exc.absolute_path)) or "input"
            raise ValueError(f"Invalid CinAI HappyWan {field}") from None
        if not preview and not str(inputs.get("prompt", "")).strip():
            raise ValueError("CinAI HappyWan requires a prompt")

        for field in (
            "reference_image_path", "reference_image_paths", "last_image_path",
            "reference_video_path", "reference_video_paths", "reference_audio_paths",
            "image_path", "image_paths", "reference_video_url", "video_url", "video_path",
            "end_image_url", "image_end", "image_urls", "video_urls", "audio_urls",
            "video_clips", "video_list", "image_list", "element_list", "refers",
            "provider_params", "mode", "multi_prompt", "multi_shot", "shot_type",
            "sound", "generate_audio", "n",
        ):
            if inputs.get(field) is not None:
                raise ValueError(f"Use the declared CinAI HappyWan inputs instead of {field}")

        first = inputs.get("reference_image_url")
        alias = inputs.get("image_url")
        last = inputs.get("last_image_url")
        if first and alias and first != alias:
            raise ValueError("Provide one first-frame URL for CinAI HappyWan")
        first = first or alias
        media = {target: inputs[key] for key, (target, _) in MEDIA_FIELDS.items() if inputs.get(key)}
        operation = inputs.get("operation", "text_to_video")
        mode = MODES[operation]
        missing_media_ok = preview and not (first or last or media)
        if mode == "m2v":
            has_visual_reference = "image_urls" in media or "video_urls" in media
            if first or last or (not missing_media_ok and not has_visual_reference):
                raise ValueError("CinAI HappyWan multi-reference needs an image or video reference")
        else:
            expected_frames = {
                "text_to_video": (False, False),
                "image_to_video": (True, False),
                "first_last_frame_to_video": (True, True),
            }[operation]
            if media or (not missing_media_ok and (bool(first), bool(last)) != expected_frames):
                raise ValueError(f"Invalid CinAI HappyWan frame inputs for {operation}")
            if first:
                media["image_urls"] = [first]
            if last:
                media["image_end"] = last

        payload = {
            "prompt": inputs.get("prompt", ""), "mode": mode, "duration": duration,
            "n": "1", "resolution": inputs.get("resolution", "720p"), **media,
        }
        if mode != "first_last_frame":
            payload["aspect_ratio"] = inputs.get("aspect_ratio", "16:9")
        return {"model": MODEL, "input": payload}
