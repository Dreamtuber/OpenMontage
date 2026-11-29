"""Offline contracts for Wan 3.0 on CinAI."""

import json

import pytest

from tools.video import wan_cinai_video


def test_cinai_wan_maps_a_long_reference_clip():
    tool = wan_cinai_video.WanCinaiVideo()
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
            "id": "shot42", "status": "succeeded", "price_credits": 192,
            "result_urls": [{"url": "data:video/mp4;base64,dm9pY2U="}],
        }}}

    monkeypatch.setattr(wan_cinai_video, "request_json", get_completed)
    monkeypatch.setattr(wan_cinai_video, "poll", lambda fetch, **kwargs: fetch())
    resumed = tool.execute({"resume_job": job, "output_path": str(output)})
    assert resumed.success, resumed.error
    assert output.read_bytes() == b"voice"
    assert resumed.cost_usd == pytest.approx(0.96)
    assert [method for method, _ in requests] == ["POST", "GET"]
