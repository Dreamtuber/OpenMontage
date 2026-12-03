"""BytePlus Seedance 2.5 Flash through CinAI."""

from jsonschema import ValidationError, validate

from tools.video._cinai import CinaiVideo, USD_PER_CREDIT


MODEL = "dm-seedance-2-5-flash"
CREDITS_PER_SECOND = {"480p": 5, "720p": 10}
OPERATIONS = ["text_to_video", "image_to_video", "first_last_frame_to_video", "reference_to_video"]
MEDIA_FIELDS = {
    "reference_image_urls": ("image_urls", 10),
    "reference_video_urls": ("video_urls", 5),
    "reference_audio_urls": ("audio_urls", 5),
}
URL = {"type": "string", "minLength": 1}


class SeedanceCinaiVideo(CinaiVideo):
    name = "seedance_cinai_video"
    model_id = MODEL
    model_label = "Seedance"
    default_output = "seedance_cinai.mp4"
    agent_skills = ["seedance-2-5", "provider-model-refresh"]
    capabilities = OPERATIONS
    supports = dict.fromkeys(
        [*OPERATIONS, "native_audio", "reference_audio", "reference_video", "multiple_reference_images"],
        True,
    )
    best_for = ["4–30 second Seedance 2.5 Flash clips with image, video, and audio references"]
    side_effects = ["submits a paid CinAI call", "writes video and optional job checkpoint"]
    input_schema = {
        "type": "object",
        "properties": {
            "model": {"const": MODEL},
            "operation": {"enum": OPERATIONS},
            "prompt": {"type": "string", "minLength": 1},
            "duration": {"type": "integer", "minimum": 4, "maximum": 30},
            "resolution": {"enum": list(CREDITS_PER_SECOND)},
            "aspect_ratio": {"enum": ["21:9", "16:9", "4:3", "1:1", "3:4", "9:16"]},
            "image_url": URL,
            "reference_image_url": URL,
            "last_image_url": URL,
            **{key: {"type": "array", "items": URL, "maxItems": limit}
               for key, (_, limit) in MEDIA_FIELDS.items()},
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
        # Reference video can add a surcharge based on the input media duration.
        return int(inputs.get("duration", 5)) * CREDITS_PER_SECOND[inputs.get("resolution", "720p")] * USD_PER_CREDIT

    def build_request(self, inputs, *, preview=False):
        duration = inputs.get("duration", 5)
        if isinstance(duration, str) and duration.isdecimal():
            duration = int(duration)
        inputs = {**inputs, "duration": duration}
        try:
            validate(inputs, self.input_schema)
        except ValidationError as exc:
            field = ".".join(map(str, exc.absolute_path)) or "input"
            raise ValueError(f"Invalid CinAI Seedance {field}") from None
        if not preview and not inputs.get("prompt"):
            raise ValueError("CinAI Seedance requires a prompt")
        for field in (
            "reference_image_path", "reference_image_paths", "last_image_path",
            "reference_video_path", "reference_video_paths", "reference_audio_paths",
            "image_path", "image_paths", "reference_video_url", "video_url", "video_path",
            "end_image_url", "video_clips", "video_list", "image_list", "element_list",
            "refers", "provider_params", "multi_prompt",
        ):
            if inputs.get(field):
                raise ValueError(f"CinAI Seedance requires its declared URL inputs instead of {field}")
        for field in (
            "api_family", "mode", "model_version", "model_variant", "multi_shot", "shot_type",
            "sound", "watermark", "callback_url", "external_task_id", "task", "generate_audio", "n",
        ):
            if inputs.get(field) is not None:
                raise ValueError(f"CinAI Seedance does not support {field}")

        first, alias, last = (inputs.get(key) for key in ("reference_image_url", "image_url", "last_image_url"))
        if first and alias and first != alias:
            raise ValueError("Provide one first-frame URL for CinAI Seedance")
        first = first or alias
        media = {field: inputs[key] for key, (field, _) in MEDIA_FIELDS.items() if inputs.get(key)}
        operation = inputs.get("operation", "text_to_video")
        missing_media_ok = preview and not (first or last or media)
        if operation == "reference_to_video":
            multi = len(media.get("image_urls", [])) >= 2 or media.get("video_urls") or media.get("audio_urls")
            if first or last or (not missing_media_ok and not multi):
                raise ValueError("CinAI Seedance multi-reference needs at least two images, a video or an audio URL")
        else:
            expected = {"text_to_video": (False, False), "image_to_video": (True, False),
                        "first_last_frame_to_video": (True, True)}[operation]
            if media or (not missing_media_ok and (bool(first), bool(last)) != expected):
                raise ValueError(f"Invalid CinAI Seedance frame inputs for {operation}")
            if first:
                media["image_urls"] = [first]
            if last:
                media["image_end"] = last

        return {"model": MODEL, "input": {
            "prompt": inputs.get("prompt", ""), "duration": duration, "n": "1",
            "resolution": inputs.get("resolution", "720p"), "aspect_ratio": inputs.get("aspect_ratio", "16:9"),
            **media,
        }}
