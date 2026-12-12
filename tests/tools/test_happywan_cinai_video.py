import pytest

from tools.tool_registry import ToolRegistry
from tools.video import happywan_cinai_video
from tools.video.seedance_cinai_video import SeedanceCinaiVideo
from tools.video.video_selector import VideoSelector


MODEL = "dm-happywan"
IMAGE = "https://example.com/portrait.png"
LAST_FRAME = "https://example.com/doorway.png"
VIDEO = "https://example.com/blocking.mp4"
AUDIO = "https://example.com/voice.wav"


def test_routes_a_45_second_multimodal_take_only_when_selected():
    registry = ToolRegistry()
    registry.discover("tools.video.happywan_cinai_video")
    happywan = registry.get("happywan_cinai_video")
    candidates = [SeedanceCinaiVideo(), happywan]
    selector = VideoSelector()
    inputs = {
        "operation": "reference_to_video",
        "prompt": "Hold on the listener through the final answer.",
        "duration": "45",
        "resolution": "1080p",
        "reference_image_urls": [IMAGE],
        "reference_video_urls": [VIDEO],
        "reference_audio_urls": [AUDIO],
    }

    assert not selector._filter_candidates(inputs, candidates)
    assert selector._filter_candidates({**inputs, "model": MODEL}, candidates) == [happywan]
    assert selector._filter_candidates({**inputs, "preferred_tool": happywan.name}, candidates) == [happywan]
    assert happywan.build_request(inputs) == {
        "model": MODEL,
        "input": {
            "mode": "m2v", "prompt": inputs["prompt"], "duration": 45, "n": "1",
            "resolution": "1080p", "aspect_ratio": "16:9", "image_urls": [IMAGE],
            "video_urls": [VIDEO], "audio_urls": [AUDIO],
        },
    }
    assert happywan.estimate_cost(inputs) == pytest.approx(7.65)


@pytest.mark.parametrize(("operation", "media", "mode", "expected_media"), [
    ("text_to_video", {}, "t2v", {"aspect_ratio": "9:16"}),
    ("image_to_video", {"reference_image_url": IMAGE}, "first_last_frame", {"image_urls": [IMAGE]}),
    ("first_last_frame_to_video", {"image_url": IMAGE, "last_image_url": LAST_FRAME},
     "first_last_frame", {"image_urls": [IMAGE], "image_end": LAST_FRAME}),
    ("reference_to_video", {"reference_image_urls": [IMAGE]}, "m2v",
     {"image_urls": [IMAGE], "aspect_ratio": "9:16"}),
])
def test_uses_the_provider_mode_and_correct_media_fields(operation, media, mode, expected_media):
    tool = happywan_cinai_video.HappyWanCinaiVideo()
    request = tool.build_request({
        "operation": operation, "prompt": "She arrives.", "aspect_ratio": "9:16",
        "duration": 4, **media,
    })
    assert request["input"] == {
        "prompt": "She arrives.", "duration": 4, "n": "1", "resolution": "720p",
        "mode": mode, **expected_media,
    }


@pytest.mark.parametrize(("changes", "error"), [
    ({"duration": 3}, "duration"),
    ({"duration": 46}, "duration"),
    ({"duration": 30.5}, "duration"),
    ({"reference_audio_urls": [AUDIO]}, "needs an image or video reference"),
    ({"reference_image_urls": [IMAGE] * 51}, "reference_image_urls"),
    ({"reference_image_urls": [IMAGE], "last_image_url": LAST_FRAME}, "multi-reference"),
])
def test_rejects_invalid_happywan_requests_before_submission(changes, error):
    tool = happywan_cinai_video.HappyWanCinaiVideo()
    with pytest.raises(ValueError, match=error):
        tool.build_request({"operation": "reference_to_video", "prompt": "She arrives.", **changes})
