"""Offline contracts for Wan 3.0 on CinAI."""

import json

import pytest
from jsonschema import Draft202012Validator

from tools.base_tool import Determinism
from tools.video import wan_cinai_video
from tools.video.video_selector import VideoSelector


def test_cinai_wan_maps_a_long_reference_clip():
    tool = wan_cinai_video.WanCinaiVideo()
    assert tool.determinism == Determinism.STOCHASTIC
    Draft202012Validator.check_schema(tool.input_schema)
    inputs = {
        "model": "wan-3-0", "operation": "reference_to_video",
        "prompt": "Image 1 is the lead. Image 2 anchors the room.",
        "duration": 24,
        "reference_image_urls": ["https://media.example/lead.png", "https://media.example/room.png"],
        "reference_audio_urls": ["https://media.example/voice.mp3"],
    }
    assert tool.build_request(inputs) == {
        "model": "wan-3-0",
        "input": {
            "prompt": inputs["prompt"], "mode": "reference", "duration": 24,
            "resolution": "720p", "aspect_ratio": "16:9", "n": "1",
            "image_urls": inputs["reference_image_urls"], "audio_urls": inputs["reference_audio_urls"],
        },
    }
    with pytest.raises(ValueError, match="reference video"):
        tool.build_request({**inputs, "reference_video_urls": ["https://media.example/camera.mp4"]})
    with pytest.raises(ValueError, match="duration"):
        tool.build_request({**inputs, "duration": 31})


def test_selector_skips_cinai_for_video_references():
    selector = VideoSelector()
    tool = wan_cinai_video.WanCinaiVideo()
    inputs = {
        "operation": "reference_to_video",
        "prompt": "Follow the camera move in the reference",
        "reference_video_urls": ["https://media.example/camera.mp4"],
    }
    assert selector._filter_candidates(inputs, [tool]) == []
    assert selector._filter_candidates(inputs, [tool], preview=True) == []


@pytest.mark.parametrize(("field", "value"), [
    ("video_list", [{"video_url": "https://media.example/camera.mp4"}]),
    ("image_list", [{"image_url": "https://media.example/other.png"}]),
    ("element_list", [{"element_id": 123}]),
    ("multi_shot", True),
    ("watermark", False),
])
def test_cinai_rejects_unsupported_selector_inputs_alongside_valid_references(field, value):
    selector = VideoSelector()
    tool = wan_cinai_video.WanCinaiVideo()
    inputs = {
        "operation": "reference_to_video",
        "prompt": "Hold on the lead",
        "reference_image_urls": ["https://media.example/lead.png"],
        field: value,
    }

    with pytest.raises(ValueError, match=field):
        tool.build_request(inputs)
    assert selector._filter_candidates(inputs, [tool]) == []
    assert selector._filter_candidates(inputs, [tool], preview=True) == []


def test_selector_can_use_cinai_with_its_image_url_alias():
    selector = VideoSelector()
    tool = wan_cinai_video.WanCinaiVideo()
    first_frame = "https://media.example/start.png"
    inputs = selector._with_operation({"prompt": "Hold on the lead", "image_url": first_frame})

    assert selector._filter_candidates(inputs, [tool]) == [tool]
    assert tool.build_request(inputs)["input"]["image_urls"] == [first_frame]


@pytest.mark.parametrize("operation", ["image_to_video", "reference_to_video"])
def test_selector_can_rank_cinai_before_its_references_are_staged(monkeypatch, operation):
    monkeypatch.setenv("CINAI_API_KEY", "test")
    selector = VideoSelector()
    tool = wan_cinai_video.WanCinaiVideo()
    monkeypatch.setattr(selector, "_providers", lambda: [tool])

    result = selector.execute({"operation": "rank", "target_operation": operation})

    assert result.success
    assert [route["tool_name"] for route in result.data["rankings"]] == [tool.name]
    assert selector._filter_candidates({"operation": operation, "prompt": "Animate"}, [tool]) == []


def test_cinai_wan_resumes_a_recorded_call_without_a_second_submit(monkeypatch, tmp_path):
    monkeypatch.setenv("CINAI_API_KEY", "test")
    requests = []

    def request(method, url, **kwargs):
        requests.append((method, url))
        return {"data": {"call": {"id": "shot42", "status": "queued"}}}

    def poll_timeout(fetch, **kwargs):
        raise TimeoutError("still pending")

    monkeypatch.setattr(wan_cinai_video, "request_json", request)
    monkeypatch.setattr(wan_cinai_video, "poll", poll_timeout)
    job_path = tmp_path / "job.json"
    output = tmp_path / "shot.mp4"
    tool = wan_cinai_video.WanCinaiVideo()
    result = tool.execute({
        "prompt": "A profile take", "duration": 24,
        "job_path": str(job_path), "output_path": str(output),
    })
    assert not result.success
    job = json.loads(job_path.read_text())
    assert job["id"] == "shot42"
    assert result.data["resume_job"] == job

    def get_completed(method, url, **kwargs):
        requests.append((method, url))
        return {"data": {"call": {
            "id": "shot42", "status": "succeeded", "price_credits": 192, "credits_charged": 160,
            "output": {"resultUrls": ["data:video/mp4;base64,dm9pY2U="]},
        }}}

    monkeypatch.setattr(wan_cinai_video, "request_json", get_completed)
    monkeypatch.setattr(wan_cinai_video, "poll", lambda fetch, **kwargs: fetch())
    resumed = tool.execute({"resume_job": job, "output_path": str(output)})
    assert resumed.success, resumed.error
    assert output.read_bytes() == b"voice"
    assert resumed.cost_usd == pytest.approx(0.80)
    assert [method for method, _ in requests] == ["POST", "GET"]


@pytest.mark.parametrize("job", [
    {},
    None,
    "shot42",
    {"id": ["shot42"], "tool": "wan_cinai_video", "model": "wan-3-0", "operation": "text_to_video"},
])
def test_cinai_rejects_malformed_resume_metadata_before_submission(monkeypatch, job):
    monkeypatch.setenv("CINAI_API_KEY", "test")
    requests = []

    def request(method, url, **kwargs):
        requests.append(method)
        raise RuntimeError("Unexpected HTTP request")

    monkeypatch.setattr(wan_cinai_video, "request_json", request)
    result = wan_cinai_video.WanCinaiVideo().execute({
        "prompt": "A profile take", "resume_job": job,
    })

    assert not result.success
    assert requests == []
    assert "Resume job does not match the CinAI Wan route" in result.error


def test_cinai_preserves_selector_inputs_and_rejects_unstaged_media():
    tool = wan_cinai_video.WanCinaiVideo()
    start = "https://media.example/start.png"
    end = "https://media.example/end.png"
    request = tool.build_request({
        "operation": "first_last_frame_to_video", "prompt": "Match both frames",
        "reference_image_url": start, "last_image_url": end, "duration": "24",
    })
    assert request["input"]["image_urls"] == [start, end]
    assert request["input"]["duration"] == 24

    base = {"operation": "reference_to_video", "prompt": "Keep the voice",
            "reference_image_urls": [start]}
    for field in ("reference_image_paths", "reference_audio_paths"):
        with pytest.raises(ValueError, match=field):
            tool.build_request({**base, field: ["assets/ref.dat"]})
    for field in ("reference_video_path", "reference_video_paths"):
        with pytest.raises(ValueError, match="reference video"):
            tool.build_request({**base, field: "assets/ref.mp4"})
