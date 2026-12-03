from copy import deepcopy

import pytest

from lib.checkpoint import CheckpointValidationError, init_project, write_checkpoint
from tests.contracts.test_phase0_contracts import sample_artifact


@pytest.fixture()
def production(tmp_path):
    project = "long-dialogue"
    init_project(project, title="Long dialogue", pipeline_type="romance-drama", pipeline_dir=tmp_path)
    proposal = sample_artifact("proposal_packet")
    proposal["production_plan"]["pipeline"] = "romance-drama"
    proposal["metadata"] = {"romance_drama": {
        "default_video_route_id": "flash",
        "video_routes": {
            "flash": {"tool_name": "seedance_cinai_video", "model": "dm-seedance-2-5-flash",
                      "operation": "reference_to_video", "duration_range_seconds": [4, 30]}
        },
    }}
    for stage, artifact, data in (
        ("research", "research_brief", sample_artifact("research_brief")),
        ("proposal", "proposal_packet", proposal),
        ("script", "script", sample_artifact("script")),
    ):
        write_checkpoint(tmp_path, project, stage, "completed", {artifact: data}, human_approved=True)
    shots = [
        {"scene_id": "S1", "type": "dialogue", "start_seconds": 0, "end_seconds": 12,
         "camera_view_id": "two-shot", "references": []},
        {"scene_id": "S1", "type": "reaction", "start_seconds": 12, "end_seconds": 24,
         "camera_view_id": "reverse", "references": [], "cut_reason": "B realizes the truth"},
    ]
    plan = {
        "version": "1.0",
        "scenes": [{"id": "S1", "type": "generated", "description": "A and B talk",
                    "start_seconds": 0, "end_seconds": 24}],
        "metadata": {"romance_drama": {
            "location_states": {"room": {"location_id": "room", "anchors": "A and B at one table",
                "camera_views": {name: {"reference_asset_id": f"ref-{name}"}
                                 for name in ("two-shot", "reverse")}}},
            "blocks": [{"id": "scene-room", "location_state_id": "room", "scene_ids": ["S1"]}],
            "clips": [{"id": "clip-1", "block_id": "scene-room", "duration_seconds": 24,
                       "coverage_mode": "multishot", "shots": shots}],
        }},
    }
    return tmp_path, project, plan


@pytest.mark.parametrize(("change", "message"), [
    (("shot", "end_seconds", 31), "outside"),
    (("shot", "start_seconds", 25), "positive"),
    (("shot", "start_seconds", 11), "overlap"),
    (("shot", "camera_view_id", "missing"), "camera"),
    (("shot", "scene_id", "missing"), "scene"),
    (("clip", "video_route_id", "missing"), "route"),
    (("clip", "duration_seconds", 31), "duration"),
    (("clip", "coverage_mode", "single_take"), "exactly one"),
    (("clip", "coverage_mode", None), "coverage mode"),
])
def test_checkpoint_rejects_invalid_shot_plans(production, change, message):
    folder, project, plan = production
    clip = plan["metadata"]["romance_drama"]["clips"][0]
    target, field, value = change
    item = clip if target == "clip" else clip["shots"][1]
    if value is None:
        del item[field]
    else:
        item[field] = value
    with pytest.raises(CheckpointValidationError, match=message):
        write_checkpoint(folder, project, "scene_plan", "awaiting_human", {"scene_plan": plan})


def test_handoff_checks_observed_and_retained_ranges(production):
    folder, project, plan = production
    write_checkpoint(folder, project, "scene_plan", "completed", {"scene_plan": plan}, human_approved=True)
    manifest = {"version": "1.0", "assets": [
        {"id": "take", "type": "video", "path": "assets/take.mp4",
         "source_tool": "seedance_cinai_video", "scene_id": "S1", "duration_seconds": 24},
    ], "metadata": {"romance_drama": {"selected_takes": {
        "clip-1": {"asset_id": "take", "reference_asset_ids": [],
                   "shot_ranges": {"1": [{"in_seconds": 0, "out_seconds": 12}],
                                   "2": [{"in_seconds": 12, "out_seconds": 24}]}},
    }}}}
    broken = deepcopy(manifest)
    broken["metadata"]["romance_drama"]["selected_takes"]["clip-1"]["shot_ranges"]["2"][0]["in_seconds"] = 25
    with pytest.raises(CheckpointValidationError, match="positive"):
        write_checkpoint(folder, project, "assets", "awaiting_human", {"asset_manifest": broken})
    collapsed = deepcopy(manifest)
    collapsed["metadata"]["romance_drama"]["selected_takes"]["clip-1"]["shot_ranges"]["2"] = []
    with pytest.raises(CheckpointValidationError, match="missing required shot"):
        write_checkpoint(folder, project, "assets", "completed", {"asset_manifest": collapsed},
                         human_approved=True)
    collapsed["metadata"]["romance_drama"]["selected_takes"]["clip-1"]["shot_ranges"] = {
        "1": [], "2": [{"in_seconds": 12, "out_seconds": 24}],
    }
    with pytest.raises(CheckpointValidationError, match="missing required shot 1"):
        write_checkpoint(folder, project, "assets", "completed", {"asset_manifest": collapsed},
                         human_approved=True)
    different_tool = deepcopy(manifest)
    different_tool["assets"][0]["source_tool"] = "wan_cinai_video"
    with pytest.raises(CheckpointValidationError, match="approved adapter"):
        write_checkpoint(folder, project, "assets", "completed", {"asset_manifest": different_tool},
                         human_approved=True)
    write_checkpoint(folder, project, "assets", "completed", {"asset_manifest": manifest}, human_approved=True)
    edit = {"version": "1.0", "render_runtime": "ffmpeg",
            "cuts": [{"id": "cut", "source": "take", "in_seconds": 0, "out_seconds": 24}],
            "metadata": {"romance_drama": {"shot_map": {"clip-1": {"1": {"retained_ranges": [
                {"cut_id": "missing", "source_in_seconds": 0, "source_out_seconds": 12,
                 "timeline_in_seconds": 0, "timeline_out_seconds": 12},
            ]}, "2": {"retained_ranges": [], "note": "Cutaway selected instead."}}}}}}
    with pytest.raises(CheckpointValidationError, match="Unknown cut"):
        write_checkpoint(folder, project, "edit", "completed", {"edit_decisions": edit})
    retained = edit["metadata"]["romance_drama"]["shot_map"]["clip-1"]["1"]["retained_ranges"][0]
    retained["cut_id"] = "cut"
    with pytest.raises(CheckpointValidationError, match="does not match the edit cuts"):
        write_checkpoint(folder, project, "edit", "completed", {"edit_decisions": edit})
    edit["cuts"][0]["out_seconds"] = 12
    retained.update(timeline_in_seconds=1000, timeline_out_seconds=1012)
    with pytest.raises(CheckpointValidationError, match="timeline"):
        write_checkpoint(folder, project, "edit", "completed", {"edit_decisions": edit})
    retained.update(timeline_in_seconds=0, timeline_out_seconds=12)
    write_checkpoint(folder, project, "edit", "completed", {"edit_decisions": edit})
