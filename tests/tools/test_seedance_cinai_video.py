import pytest

from tools.video import _cinai
from tools.video.seedance_cinai_video import SeedanceCinaiVideo
from tools.video.video_selector import VideoSelector


def test_seedance_flash_builds_reference_request_without_wan_fields():
    tool = SeedanceCinaiVideo()
    reference_image = "https://example.com/face.png"
    reference_video = "https://example.com/previous-tail.mp4"
    reference_audio = "https://example.com/voice.wav"
    inputs = {
        "model": "dm-seedance-2-5-flash", "operation": "reference_to_video",
        "prompt": "A speaks; cut to B listening.", "duration": "30",
        "reference_image_urls": [reference_image],
        "reference_video_urls": [reference_video],
        "reference_audio_urls": [reference_audio],
    }
    assert tool.build_request(inputs) == {
        "model": "dm-seedance-2-5-flash",
        "input": {"prompt": inputs["prompt"], "duration": 30, "resolution": "720p",
                  "aspect_ratio": "16:9", "n": "1", "image_urls": [reference_image],
                  "video_urls": [reference_video], "audio_urls": [reference_audio]},
    }
    assert VideoSelector()._filter_candidates(inputs, [tool]) == [tool]
    with pytest.raises(ValueError, match="duration"):
        tool.build_request({**inputs, "duration": 31})


def test_seedance_flash_does_not_turn_one_image_into_multireference():
    tool = SeedanceCinaiVideo()
    with pytest.raises(ValueError, match="multi-reference"):
        tool.build_request({
            "operation": "reference_to_video", "prompt": "A speaks.",
            "reference_image_urls": ["https://example.com/face.png"],
        })
    assert tool.accepts_video_request({"operation": "reference_to_video"}, preview=True)


def test_seedance_resumes_only_its_own_saved_job(monkeypatch, tmp_path):
    monkeypatch.setenv("CINAI_API_KEY", "test")
    requests = []

    def request(method, url, **kwargs):
        requests.append((method, url))
        return {"data": {"call": {"id": "same-take", "status": "succeeded",
                                 "result_urls": ["https://example.com/take.mp4"],
                                 "credits_charged": 120}}}

    monkeypatch.setattr(_cinai, "request_json", request)
    monkeypatch.setattr(_cinai, "poll", lambda fetch, **kwargs: fetch())
    monkeypatch.setattr(_cinai, "download", lambda url, destination: str(destination))
    tool = SeedanceCinaiVideo()
    job = {"tool": tool.name, "model": tool.model_id, "operation": "reference_to_video", "id": "same-take"}
    output = tmp_path / "take.mp4"

    assert not tool.execute({"resume_job": {**job, "model": "wan-3-0"}, "output_path": str(output)}).success
    assert not requests
    result = tool.execute({"resume_job": job, "output_path": str(output)})
    assert result.success
    assert result.cost_usd == pytest.approx(0.60)
    assert requests == [("GET", f"{_cinai.API}/calls/same-take")]
