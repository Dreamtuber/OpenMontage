from copy import deepcopy

import pytest
from PIL import Image

from lib.checkpoint import CheckpointValidationError, get_next_stage, init_project, read_checkpoint, write_checkpoint
from lib.genre_profiles import project_stage_instructions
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


def test_playbook_loads_its_stage_skills_and_requires_scene_lighting(production):
    folder, project, plan = production
    proposal = read_checkpoint(folder, project, "proposal")["artifacts"]["proposal_packet"]
    proposal["production_plan"]["playbook"] = "us-contemporary-drama"
    write_checkpoint(folder, project, "proposal", "completed", {"proposal_packet": proposal}, human_approved=True)
    instructions = project_stage_instructions(folder / project, "scene_plan")
    assert instructions["playbook"] == "us-contemporary-drama"
    assert instructions["skills"][-1].endswith("/film-looks/us-contemporary-drama/scene-plan.md")
    assert project_stage_instructions(folder / project, "assets")["skills"][-1].endswith(
        "/film-looks/us-contemporary-drama/assets.md"
    )
    plan["style_playbook"] = "us-contemporary-drama"

    with pytest.raises(CheckpointValidationError, match="lighting state"):
        write_checkpoint(folder, project, "scene_plan", "awaiting_human", {"scene_plan": plan})
    note = plan["metadata"]["romance_drama"]
    lighting = {
        "location_state_id": "room", "mood": "Trust gives way to distance",
        "sources": [{"id": "L1", "source": "Window by the door", "direction": "From room west",
                     "quality": "Soft", "color": "Neutral daylight"}],
        "exposure_anchor": "Keep both faces legible in the reverse angles",
        "look_reference_asset_id": "day-look",
    }
    note["lighting_states"] = {"day": lighting, "night": {
        **lighting, "mood": "The room recedes", "look_reference_asset_id": "night-look",
    }}
    note["lighting_by_scene"] = {"S1": "day"}
    unlit = deepcopy(plan)
    unlit["scenes"].append({**plan["scenes"][0], "id": "S2"})
    with pytest.raises(CheckpointValidationError, match="lighting state: S2"):
        write_checkpoint(folder, project, "scene_plan", "awaiting_human", {"scene_plan": unlit})
    unlit["metadata"]["romance_drama"]["lighting_by_scene"]["S2"] = "day"
    with pytest.raises(CheckpointValidationError, match="camera shots: S2"):
        write_checkpoint(folder, project, "scene_plan", "awaiting_human", {"scene_plan": unlit})
    write_checkpoint(folder, project, "scene_plan", "awaiting_human", {"scene_plan": plan})
    shot = note["clips"][0]["shots"][1]
    shot["lighting_change"] = {"state_id": "night", "at_seconds": 11, "cue": "Door closes"}
    with pytest.raises(CheckpointValidationError, match="lighting change"):
        write_checkpoint(folder, project, "scene_plan", "awaiting_human", {"scene_plan": plan})
    shot["lighting_change"]["at_seconds"] = 18
    shot["end_seconds"] = 20
    note["clips"][0]["shots"].append({
        "scene_id": "S1", "type": "reaction", "start_seconds": 20, "end_seconds": 24,
        "camera_view_id": "two-shot", "references": [], "cut_reason": "Both react to the door closing",
    })
    write_checkpoint(folder, project, "scene_plan", "completed", {"scene_plan": plan}, human_approved=True)

    def image(asset_id):
        image_path = folder / project / "assets" / f"{asset_id}.png"
        image_path.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (8, 8), "#777777").save(image_path)
        return {"id": asset_id, "type": "image", "path": f"assets/{asset_id}.png",
                "source_tool": "blender_world", "scene_id": "S1"}

    manifest = {
        "version": "1.0",
        "assets": [image(name) for name in ("day-look", "day-wide", "day-reverse", "night-look",
                                           "night-reverse", "night-wide", "night-reverse-alt")] + [
            {"id": "take", "type": "video", "path": "assets/take.mp4", "source_tool": "seedance_cinai_video",
             "scene_id": "S1", "duration_seconds": 24}
        ],
        "metadata": {"romance_drama": {"selected_takes": {"clip-1": {
            "asset_id": "take", "reference_asset_ids": ["day-look"],
            "shot_ranges": {"1": [{"in_seconds": 0, "out_seconds": 12}],
                            "2": [{"in_seconds": 12, "out_seconds": 20}],
                            "3": [{"in_seconds": 20, "out_seconds": 24}]},
        }}}},
    }
    with pytest.raises(CheckpointValidationError, match="lighting review"):
        write_checkpoint(folder, project, "assets", "awaiting_human", {"asset_manifest": manifest})
    manifest["metadata"]["lighting_reviews"] = {"day": {
        "camera_refs": {"two-shot": "day-wide", "reverse": "day-reverse"},
        "notes": "Matched window direction and shadow detail.",
    }}
    with pytest.raises(CheckpointValidationError, match="lighting review for night"):
        write_checkpoint(folder, project, "assets", "completed", {"asset_manifest": manifest}, human_approved=True)
    manifest["metadata"]["lighting_reviews"]["night"] = {
        "camera_refs": {"reverse": "night-reverse", "two-shot": "night-wide"},
        "notes": "The key dims at the door cue, with both faces still readable.",
    }
    fake = deepcopy(manifest)
    fake["assets"][0]["path"] = "assets/missing-look.png"
    with pytest.raises(CheckpointValidationError, match="image file"):
        write_checkpoint(folder, project, "assets", "awaiting_human", {"asset_manifest": fake})
    reused = deepcopy(manifest)
    reused["metadata"]["lighting_reviews"]["night"]["camera_refs"]["reverse"] = "day-reverse"
    with pytest.raises(CheckpointValidationError, match="distinct camera image"):
        write_checkpoint(folder, project, "assets", "awaiting_human", {"asset_manifest": reused})
    write_checkpoint(folder, project, "assets", "awaiting_human", {"asset_manifest": manifest})
    changed = deepcopy(manifest)
    changed["metadata"]["lighting_reviews"]["night"]["camera_refs"]["reverse"] = "night-reverse-alt"
    with pytest.raises(CheckpointValidationError, match="present the revised lighting review"):
        write_checkpoint(folder, project, "assets", "completed", {"asset_manifest": changed}, human_approved=True)
    same_id = deepcopy(manifest)
    next(asset for asset in same_id["assets"] if asset["id"] == "night-reverse")["path"] = "assets/night-reverse-alt.png"
    with pytest.raises(CheckpointValidationError, match="present the revised lighting review"):
        write_checkpoint(folder, project, "assets", "completed", {"asset_manifest": same_id}, human_approved=True)
    plan["metadata"]["romance_drama"]["lighting_states"]["day"]["mood"] = "A new approved interpretation"
    write_checkpoint(folder, project, "scene_plan", "completed", {"scene_plan": plan}, human_approved=True)
    with pytest.raises(CheckpointValidationError, match="present the revised lighting review"):
        write_checkpoint(folder, project, "assets", "completed", {"asset_manifest": manifest}, human_approved=True)
    write_checkpoint(folder, project, "assets", "awaiting_human", {"asset_manifest": manifest})
    Image.new("RGB", (8, 8), "#333333").save(folder / project / "assets/night-reverse.png")
    with pytest.raises(CheckpointValidationError, match="present the revised lighting review"):
        write_checkpoint(folder, project, "assets", "completed", {"asset_manifest": manifest}, human_approved=True)
    write_checkpoint(folder, project, "assets", "awaiting_human", {"asset_manifest": manifest})
    write_checkpoint(folder, project, "assets", "completed", {"asset_manifest": manifest}, human_approved=True)
    proposal["production_plan"]["playbook"] = "fantasy-adventure"
    write_checkpoint(folder, project, "proposal", "completed", {"proposal_packet": proposal}, human_approved=True)
    assert project_stage_instructions(folder / project, "scene_plan")["skills"][-1].endswith(
        "/film-looks/fantasy-adventure/scene-plan.md"
    )
    assert get_next_stage(folder, project, "romance-drama") == "scene_plan"
    with pytest.raises(CheckpointValidationError, match="Reapprove scene_plan"):
        write_checkpoint(folder, project, "edit", "completed", {"edit_decisions": sample_artifact("edit_decisions")})
    with pytest.raises(CheckpointValidationError, match="Reapprove scene_plan"):
        write_checkpoint(folder, project, "assets", "completed", {"asset_manifest": manifest}, human_approved=True)
    plan["style_playbook"] = "fantasy-adventure"
    write_checkpoint(folder, project, "scene_plan", "completed", {"scene_plan": plan}, human_approved=True)
    assert get_next_stage(folder, project, "romance-drama") == "assets"
    with pytest.raises(CheckpointValidationError, match="Reapprove assets"):
        write_checkpoint(folder, project, "edit", "completed", {"edit_decisions": sample_artifact("edit_decisions")})


def test_happywan_route_allows_45_seconds_and_enforces_adapter_limit(production):
    folder, project, plan = production
    proposal = read_checkpoint(folder, project, "proposal")["artifacts"]["proposal_packet"]
    proposal["metadata"]["romance_drama"]["video_routes"]["happywan"] = {
        "tool_name": "happywan_cinai_video", "model": "dm-happywan",
        "operation": "reference_to_video", "duration_range_seconds": [4, 45],
    }
    write_checkpoint(folder, project, "proposal", "completed", {"proposal_packet": proposal}, human_approved=True)
    clip = plan["metadata"]["romance_drama"]["clips"][0]
    clip.update(video_route_id="happywan", duration_seconds=45)
    clip["shots"][-1]["end_seconds"] = 45
    plan["scenes"][0]["end_seconds"] = 45
    write_checkpoint(folder, project, "scene_plan", "awaiting_human", {"scene_plan": plan})

    clip["duration_seconds"] = 46
    with pytest.raises(CheckpointValidationError, match="outside the happywan adapter limits"):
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
