"""Contract coverage for the screenplay-driven romance drama workflow."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from jsonschema import ValidationError

from lib.checkpoint import (
    CheckpointValidationError,
    get_next_stage,
    get_pipeline_stages,
    init_project,
    write_checkpoint,
)
from lib.delivery_promise import PromiseType, classify_from_brief
from lib.pipeline_loader import (
    get_stage_human_approval_default,
    get_stage_tools,
    load_pipeline,
)
from schemas.artifacts import validate_artifact
from tests.contracts.test_phase0_contracts import sample_artifact
from tools.video.video_compose import VideoCompose


ROOT = Path(__file__).resolve().parents[2]
PIPELINE = "romance-drama"


def test_romance_drama_is_discoverable_and_motion_led():
    manifest = load_pipeline(PIPELINE)
    assert get_pipeline_stages(PIPELINE) == [
        "research", "proposal", "script", "scene_plan", "assets", "edit", "compose", "publish"
    ]
    for skill in manifest["required_skills"]:
        assert (ROOT / "skills" / (skill + ".md")).is_file()
    assert {stage["skill"] for stage in manifest["stages"]} <= set(manifest["required_skills"])
    for stage in ("proposal", "script", "scene_plan", "assets", "publish"):
        assert get_stage_human_approval_default(manifest, stage) is True
    assert manifest["genre_profile_default"] == "romance-drama"
    assert manifest["metadata"]["preferred_video_route"] == {
        "tool_name": "seedance_cinai_video", "model": "dm-seedance-2-5-flash",
        "operation": "reference_to_video", "duration_range_seconds": [4, 30],
    }
    assert {
        "minimax_video", "wan_fal_video", "wan_atlas_video", "wan_cinai_video",
        "wan_replicate_video", "seedance_cinai_video", "happywan_cinai_video",
    } <= get_stage_tools(manifest, "assets")
    promise = classify_from_brief(PIPELINE, {})
    assert promise.promise_type == PromiseType.MOTION_LED
    assert promise.motion_required


def test_long_clip_can_plan_multiple_shots_against_one_location():
    shots = [
        {
            "scene_id": "SC01", "type": "dialogue", "start_seconds": 0, "end_seconds": 9,
            "camera_view_id": "wide",
            "references": [{"asset_id": "phone-intact-v1", "role": "prop_state"}],
        },
        {
            "scene_id": "SC02", "type": "broll", "start_seconds": 9, "end_seconds": 15,
            "camera_view_id": "reverse",
            "references": [{"asset_id": "phone-cracked-v1", "role": "prop_state"}],
        },
    ]
    plan = {
        "version": "1.0",
        "scenes": [
            {"id": "SC01", "type": "generated", "start_seconds": 0, "end_seconds": 9,
             "description": "The argument ends with the phone dropping from the island."},
            {"id": "SC02", "type": "broll", "start_seconds": 9, "end_seconds": 15,
             "description": "Reverse onto the screen after the phone drops."},
        ],
        "metadata": {"romance_drama": {
            "location_states": {
                "kitchen-night": {
                    "location_id": "kitchen",
                    "anchors": "Island near east door, warm practical over the counter.",
                    "blender_asset_id": "kitchen-blend-v1",
                    "camera_views": {
                        "wide": {"reference_asset_id": "kitchen-wide-v1"},
                        "reverse": {"reference_asset_id": "kitchen-reverse-v1"},
                    },
                },
            },
            "blocks": [{"id": "kitchen-run", "location_state_id": "kitchen-night",
                        "scene_ids": ["SC01", "SC02"]}],
            "clips": [{"id": "clip-01", "block_id": "kitchen-run", "duration_seconds": 15,
                       "shots": shots}],
        }},
    }
    validate_artifact("scene_plan", plan)
    clip = plan["metadata"]["romance_drama"]["clips"][0]
    clip.update(video_route_id="wan-long", duration_seconds=24)
    shots[1]["end_seconds"] = 24
    plan["scenes"][1]["end_seconds"] = 24
    validate_artifact("scene_plan", plan)
    clip["video_route_id"] = ""
    with pytest.raises(ValidationError):
        validate_artifact("scene_plan", plan)
    clip["video_route_id"] = "wan-long"
    del shots[1]["camera_view_id"]
    with pytest.raises(ValidationError, match="camera_view_id"):
        validate_artifact("scene_plan", plan)


def test_asset_manifest_preserves_original_and_derived_states():
    def asset(asset_id, subtype, state, **details):
        return {
            "id": asset_id, "type": "image", "path": f"assets/images/{asset_id}.png",
            "source_tool": "provided", "scene_id": "SC01",
            "continuity": {
                "entity_id": asset_id.split("-")[0], "entity_type": subtype,
                "state": state, "revision": 1, **details,
            },
        }

    manifest = {"version": "1.0", "assets": [
        asset("lead-clean-v1", "character", "clean"),
        asset("lead-torn-v1", "character", "torn", parent_asset_id="lead-clean-v1",
              change="Torn cuff", preserve="Same face and shirt"),
        asset("phone-intact-v1", "prop", "intact"),
        asset("phone-cracked-v1", "prop", "cracked", parent_asset_id="phone-intact-v1",
              change="Cracked glass", preserve="Same case"),
    ]}
    manifest["assets"].append({
        "id": "clip-01-take-02", "type": "video", "path": "assets/video/clip-01-take-02.mp4",
        "source_tool": "minimax_video", "scene_id": "SC01",
    })
    manifest["metadata"] = {"romance_drama": {"selected_takes": {"clip-01": {
        "asset_id": "clip-01-take-02",
        "reference_asset_ids": ["lead-clean-v1", "phone-intact-v1", "phone-cracked-v1"],
    }}}}
    validate_artifact("asset_manifest", manifest)
    del manifest["assets"][3]["continuity"]["preserve"]
    with pytest.raises(ValidationError, match="preserve"):
        validate_artifact("asset_manifest", manifest)


def test_asset_manifest_records_selected_text_only_take_without_references():
    manifest = {
        "version": "1.0",
        "assets": [{
            "id": "clip-01-take-01", "type": "video", "path": "assets/video/take.mp4",
            "source_tool": "wan_cinai_video", "scene_id": "SC01",
        }],
        "metadata": {"romance_drama": {"selected_takes": {"clip-01": {
            "asset_id": "clip-01-take-01",
            "reference_asset_ids": [],
        }}}},
    }

    validate_artifact("asset_manifest", manifest)


def test_shot_handoff_records_observed_and_retained_ranges():
    prompt = "[00:05–00:08] Close-up of her hand pushing the key. Keep her voice off screen."
    manifest = {
        "version": "1.0",
        "assets": [{
            "id": "take-v2", "type": "video", "path": "assets/video/take-v2.mp4",
            "source_tool": "wan_cinai_video", "scene_id": "SC01", "prompt": prompt,
        }, {
            "id": "key-v1", "type": "image", "path": "assets/images/key-v1.png",
            "source_tool": "provided", "scene_id": "SC01",
        }],
        "metadata": {"romance_drama": {"selected_takes": {"clip-01": {
            "asset_id": "take-v2",
            "reference_asset_ids": ["key-v1"],
            "shot_ranges": {"2": [{"in_seconds": 6, "out_seconds": 9}], "3": []},
        }}}},
    }
    edit = {
        "version": "1.0",
        "render_runtime": "ffmpeg",
        "cuts": [{"id": "cafe-contiguous", "source": "take-v2",
                  "in_seconds": 6.5, "out_seconds": 14}],
        "metadata": {"romance_drama": {"shot_map": {"clip-01": {
            "2": {"retained_ranges": [{
                "cut_id": "cafe-contiguous", "source_in_seconds": 6.5, "source_out_seconds": 9,
                "timeline_in_seconds": 0, "timeline_out_seconds": 2.5,
            }]},
            "3": {"retained_ranges": [], "note": "The planned reverse is absent from this take."},
        }}}},
    }

    validate_artifact("asset_manifest", manifest)
    validate_artifact("edit_decisions", edit)

    del edit["metadata"]["romance_drama"]["shot_map"]["clip-01"]["3"]["note"]
    with pytest.raises(ValidationError, match="'note' is a required property"):
        validate_artifact("edit_decisions", edit)


def test_legacy_artifacts_still_validate():
    validate_artifact("asset_manifest", {"version": "1.0", "assets": []})
    validate_artifact("edit_decisions", {
        "version": "1.0", "cuts": [], "render_runtime": "ffmpeg",
        "metadata": {"romance_drama": None},
    })
    validate_artifact("scene_plan", {
        "version": "1.0",
        "scenes": [{"id": "S1", "type": "generated", "description": "A cinematic beat.",
                    "start_seconds": 0, "end_seconds": 3}],
        "metadata": {"legacy_setting": True},
    })


def test_script_approval_unlocks_scene_planning(tmp_path):
    project_id = "kitchen-drama"
    init_project(project_id, title="Kitchen Drama", pipeline_type=PIPELINE, pipeline_dir=tmp_path)
    write_checkpoint(
        tmp_path, project_id, "research", "completed",
        {"research_brief": sample_artifact("research_brief")},
    )
    proposal = sample_artifact("proposal_packet")
    proposal["production_plan"]["pipeline"] = PIPELINE
    write_checkpoint(
        tmp_path, project_id, "proposal", "completed",
        {"proposal_packet": proposal}, human_approved=True,
    )
    script = {"script": sample_artifact("script")}
    write_checkpoint(tmp_path, project_id, "script", "awaiting_human", script)
    assert get_next_stage(tmp_path, project_id, PIPELINE) == "script"

    with pytest.raises(CheckpointValidationError, match="GATE VIOLATION"):
        write_checkpoint(tmp_path, project_id, "script", "completed", script)

    write_checkpoint(tmp_path, project_id, "script", "completed", script, human_approved=True)
    assert get_next_stage(tmp_path, project_id, PIPELINE) == "scene_plan"


@pytest.mark.skipif(
    not shutil.which("ffmpeg") or not shutil.which("ffprobe"),
    reason="FFmpeg and ffprobe are required for the composition smoke test",
)
def test_ffmpeg_render_reuses_take_ranges_and_keeps_native_audio(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    source = Path("assets/video/take.mp4")
    source.parent.mkdir(parents=True)
    output = Path("renders/episode.mp4")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=320x240:rate=24",
         "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
         "-t", "4", "-c:v", "libx264", "-c:a", "aac", str(source)],
        check=True, timeout=20,
    )
    manifest = {"version": "1.0", "assets": [{
        "id": "take-v2", "type": "video", "path": source.as_posix(),
        "source_tool": "minimax_video", "scene_id": "SC01",
    }]}
    edit = {
        "version": "1.0",
        "render_runtime": "ffmpeg",
        "renderer_family": "cinematic-trailer",
        "composition_mode": "templated",
        "metadata": {"delivery_promise": classify_from_brief(PIPELINE, {}).to_dict()},
        "cuts": [
            {"id": "angle", "source": "take-v2", "in_seconds": 0, "out_seconds": 1.5},
            {"id": "insert", "source": "take-v2", "in_seconds": 2, "out_seconds": 3.5},
        ],
    }
    validate_artifact("asset_manifest", manifest)
    validate_artifact("edit_decisions", edit)
    result = VideoCompose().execute({
        "operation": "render", "asset_manifest": manifest, "edit_decisions": edit,
        "output_path": str(output), "target_width": 320, "target_height": 240,
    })
    assert result.success, result.error
    promise_review = result.data["final_review"]["checks"]["promise_preservation"]
    assert promise_review["motion_ratio_actual"] == 1.0
    assert promise_review["delivery_promise_honored"] is True
    assert promise_review["silent_downgrade_detected"] is False
    assert [cut["source"] for cut in edit["cuts"]] == ["take-v2", "take-v2"]
    probe = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type:format=duration",
         "-of", "json", str(output)], timeout=20,
    ))
    assert {stream["codec_type"] for stream in probe["streams"]} == {"video", "audio"}
    assert float(probe["format"]["duration"]) == pytest.approx(3, abs=0.05)
    samples = subprocess.check_output(
        ["ffmpeg", "-v", "error", "-i", str(output), "-vn", "-ac", "1",
         "-acodec", "pcm_s16le", "-f", "s16le", "-"], timeout=20,
    )
    assert max(memoryview(samples).cast("h")) > 500
