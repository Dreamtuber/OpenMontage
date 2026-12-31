from unittest.mock import Mock

import pytest

from tools import provider_jobs
from tools.audio.ai33_tts import AI33TTS, _voice_id
from tools.base_tool import ToolStatus
from tools.tool_registry import ToolRegistry


@pytest.mark.parametrize(
    ("alias", "name", "identifier"),
    [
        ("narrator", "George", "JBFqnCBsd6RMkjVDRZzb"),
        ("lead_female", "Sarah", "EXAVITQu4vr4xnSDxMaL"),
        ("lead_male", "Liam", "TX3LPaxmHKxFdv7VOQHJ"),
        ("support_female", "Jessica", "cgSgspJ2msm6clMCkdW9"),
        ("support_male", "Daniel", "onwK4e9ZLuTAKqWW03F9"),
        ("student_gentle", "Teddy Twinkle", "XjGYkUkzth8BPs29fmcV"),
        ("student_playful", "Valf", "loY1uopAz31XyhAEhNSa"),
        ("student_expressive", "Piku", "EeQEodFZVtBkjtgK3HBc"),
    ],
)
def test_cast_aliases(alias, name, identifier):
    expected = f"elevenlabs_{identifier}"
    for value in (alias, name, identifier, expected):
        assert _voice_id(value) == expected


@pytest.mark.parametrize("line", ["Xin chào", "[shouts] Your jet is READY, sir!"])
def test_selector_submits_once_and_downloads_without_key(tmp_path, monkeypatch, line):
    monkeypatch.setenv("AI33_API_KEY", "test-key")
    registry = ToolRegistry()
    registry.discover()
    assert registry.get("ai33_tts").get_status() == ToolStatus.AVAILABLE
    api = Mock(
        side_effect=[
            {"success": True, "task_id": "job-1"},
            {"status": "doing"},
            {
                "status": "done",
                "credit_cost": 12,
                "metadata": {"audio_url": "https://example.org/voice.mp3"},
            },
        ]
    )
    monkeypatch.setattr(provider_jobs, "request_json", api)
    monkeypatch.setattr(provider_jobs.time, "sleep", lambda _: None)
    download = Mock(return_value=Mock(content=b"audio"))
    monkeypatch.setattr(provider_jobs.requests, "get", download)
    path = tmp_path / "scene.mp3"
    result = registry.get("tts_selector").execute(
        {
            "preferred_tool": "ai33_tts",
            "text": line,
            "output_path": str(path),
        }
    )
    assert result.success, result.error
    assert result.data["selected_tool"] == "ai33_tts"
    assert result.data["credit_cost"] == 12
    assert result.cost_usd is None
    assert path.read_bytes() == b"audio"
    assert [call.args[0] for call in api.call_args_list] == ["POST", "GET", "GET"]
    assert api.call_args_list[0].kwargs["files"] == {
        "text": (None, line),
        "voice_id": (None, "elevenlabs_JBFqnCBsd6RMkjVDRZzb"),
        "speed": (None, "1.0"),
    }
    download.assert_called_once_with("https://example.org/voice.mp3", timeout=120)


def test_failure_retains_task_for_resume(tmp_path, monkeypatch):
    monkeypatch.setenv("AI33_API_KEY", "test-key")
    api = Mock(
        side_effect=[
            {"success": True, "task_id": "job-2"},
            {"status": "error", "error_message": "test-key"},
            {"status": "done", "output_uri": "data:audio/mpeg;base64,YXVkaW8="},
        ]
    )
    monkeypatch.setattr(provider_jobs, "request_json", api)
    path = tmp_path / "resume.mp3"
    tool = AI33TTS()
    result = tool.execute({"text": "Hello", "voice": "Sarah", "output_path": str(path)})
    assert not result.success
    assert "test-key" not in result.error
    assert not path.exists()
    resumed = tool.execute(
        {"task_id": result.data["task_id"], "output_path": str(path)}
    )
    assert resumed.success
    assert api.call_args.args == ("GET", "https://api.ai33.pro/v1/task/job-2")
    assert path.read_bytes() == b"audio"


def test_invalid_inputs_do_not_submit(tmp_path, monkeypatch):
    monkeypatch.setenv("AI33_API_KEY", "test-key")
    api = Mock()
    monkeypatch.setattr(provider_jobs, "request_json", api)
    args = {"text": "Hello", "output_path": str(tmp_path / "voice.mp3")}
    for invalid in (
        {"speed": 2},
        {"voice": "unknown"},
        {"text": " "},
        {"timestamps": True},
    ):
        assert not AI33TTS().execute({**args, **invalid}).success
    monkeypatch.delenv("AI33_API_KEY")
    assert AI33TTS().get_status() == ToolStatus.UNAVAILABLE
    assert not AI33TTS().execute(args).success
    api.assert_not_called()
