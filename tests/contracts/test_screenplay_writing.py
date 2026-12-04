"""A rough draft can become an approved screenplay without media tools."""

from copy import deepcopy
from pathlib import Path
import subprocess
import sys

import pytest

from lib.checkpoint import CheckpointValidationError, get_next_stage, get_pipeline_stages, init_project, write_checkpoint
from lib.screenplay_writing import load_approved_episode, render_screenplay, to_production_script
from schemas.artifacts import validate_artifact
from tests.contracts.test_phase0_contracts import sample_artifact


PIPELINE = "screenplay-writing"


def artifacts(count=1, target=11):
    brief = sample_artifact("brief")
    brief.update(title="The blue key", target_duration_seconds=target)
    brief["metadata"] = {"screenwriting": {
        "source": "Rough draft: Linh intends to return a key, but it opens a room she thought was gone.",
        "genre": "fantasy",
        "audience": {"profile": "family-fantasy", "market": "US", "language": "en-US",
                     "viewer_motivation": "An adventure about belonging",
                     "viewing_context": "Family co-viewing"},
    }}
    if count > 1:
        brief["metadata"]["screenwriting"].update(mode="series", episode_count=count)
    outline = {"version": "1.0", "title": brief["title"], "characters": [
        {"id": "linh", "name": "Linh", "voice": "Direct, with few words under pressure."},
    ], "episodes": []}
    screenplay = {"version": "1.0", "title": brief["title"], "episodes": []}
    for number in range(1, count + 1):
        entry = {"key": "in Linh's hand" if number == 1 else "in the door"}
        exit_state = {"key": "in the door"}
        outline["episodes"].append({
            "number": number, "title": f"Episode {number}", "dramatic_question": "Will Linh open the door?",
            "payoff": "Linh chooses to open it.", "entry_state": entry, "exit_state": exit_state,
            "beats": [{"id": f"beat-{number}", "change": "The key turns and reveals the hidden room."}],
        })
        screenplay["episodes"].append({
            "number": number, "title": f"Episode {number}", "entry_state": entry, "exit_state": exit_state,
            "scenes": [{"id": f"E{number}-S1", "heading": "INT. WORKSHOP - NIGHT",
                        "lighting_cue": "The hall light comes on when the key turns.",
                        "beat_ids": [f"beat-{number}"], "blocks": [
                            {"id": f"E{number}-A1", "kind": "action", "text": "Linh turns the key.",
                             "seconds": 7.5},
                            {"id": f"E{number}-L1", "kind": "dialogue", "speaker_id": "linh",
                             "text": "I thought you’d locked this forever.", "seconds": 3.5},
                        ]}],
        })
    return brief, outline, screenplay


def approve(folder, project, stage, artifact, value):
    return write_checkpoint(folder, project, stage, "completed", {artifact: value}, human_approved=True)


def test_single_episode_default_and_production_handoff(tmp_path):
    project = init_project("blue-key", title="Blue key", pipeline_type=PIPELINE, pipeline_dir=tmp_path)
    assert get_pipeline_stages(PIPELINE) == ["idea", "outline", "screenplay"]
    brief, outline, screenplay = artifacts()
    approve(tmp_path, project.name, "idea", "brief", brief)
    approve(tmp_path, project.name, "outline", "screenplay_outline", outline)
    write_checkpoint(tmp_path, project.name, "screenplay", "awaiting_human", {"screenplay": screenplay})
    with pytest.raises(ValueError, match="approved screenplay"):
        load_approved_episode(project, 1)
    approve(tmp_path, project.name, "screenplay", "screenplay", screenplay)

    selected, cast = load_approved_episode(project, 1)
    rendered = render_screenplay(selected, cast)
    assert "Linh\nI thought you’d locked this forever." in rendered
    assert "LIGHT — The hall light comes on when the key turns." in rendered
    production = to_production_script(selected, cast)
    validate_artifact("script", production)
    assert production["sections"][0]["id"] == "E1-S1"
    assert "The hall light comes on when the key turns." in production["sections"][0]["text"]
    assert production["total_duration_seconds"] == 11
    lines = production["metadata"]["romance_drama"]["line_intervals"]
    assert lines[0]["id"] == "E1-L1" and lines[0]["speaker"] == "Linh"
    assert lines[0]["speaker_id"] == "linh"
    assert lines[0]["text"] == screenplay["episodes"][0]["scenes"][0]["blocks"][1]["text"]
    film = init_project("blue-key-film", title="Blue key film", pipeline_type="romance-drama", pipeline_dir=tmp_path)
    proposal = sample_artifact("proposal_packet")
    proposal["production_plan"]["pipeline"] = "romance-drama"
    approve(tmp_path, film.name, "research", "research_brief", sample_artifact("research_brief"))
    approve(tmp_path, film.name, "proposal", "proposal_packet", proposal)
    approve(tmp_path, film.name, "script", "script", production)
    assert get_next_stage(tmp_path, film.name, "romance-drama") == "scene_plan"
    approve(tmp_path, project.name, "outline", "screenplay_outline", outline)
    assert get_next_stage(tmp_path, project.name, PIPELINE) == "screenplay"
    with pytest.raises(ValueError, match="latest brief and outline"):
        load_approved_episode(project, 1)


def test_series_continuity_and_selected_episode(tmp_path):
    project = init_project("blue-key", title="Blue key", pipeline_type=PIPELINE, pipeline_dir=tmp_path)
    brief, outline, screenplay = artifacts(2)
    approve(tmp_path, project.name, "idea", "brief", brief)
    bad = deepcopy(outline)
    bad["episodes"][1]["entry_state"]["key"] = "missing"
    with pytest.raises(CheckpointValidationError, match="continuity"):
        approve(tmp_path, project.name, "outline", "screenplay_outline", bad)
    approve(tmp_path, project.name, "outline", "screenplay_outline", outline)
    missing_second = deepcopy(screenplay)
    missing_second["episodes"].pop()
    with pytest.raises(CheckpointValidationError, match="episode"):
        approve(tmp_path, project.name, "screenplay", "screenplay", missing_second)
    approve(tmp_path, project.name, "screenplay", "screenplay", screenplay)
    episode, _ = load_approved_episode(project, 2)
    assert episode["scenes"][0]["id"] == "E2-S1"


def test_materialized_workflow_reading_paths():
    root = Path(__file__).resolve().parents[2]
    from lib.pipeline_loader import load_pipeline

    manifest = load_pipeline(PIPELINE)
    for path in manifest["required_skills"]:
        assert (root / "skills" / f"{path}.md").is_file()


def test_series_requires_explicit_selection(tmp_path):
    project = init_project("blue-key", title="Blue key", pipeline_type=PIPELINE, pipeline_dir=tmp_path)
    brief, _, _ = artifacts()
    brief["metadata"]["screenwriting"]["episode_count"] = 2
    with pytest.raises(CheckpointValidationError, match="series mode explicitly"):
        approve(tmp_path, project.name, "idea", "brief", brief)


def test_audience_guide_can_be_customized_per_project(tmp_path):
    project = init_project("blue-key", title="Blue key", pipeline_type=PIPELINE, pipeline_dir=tmp_path)
    brief, _, _ = artifacts()
    settings = brief["metadata"]["screenwriting"]
    settings["audience"]["profile"] = "custom"
    settings["audience_skill"] = "skills/audience.md"
    (project / "skills").mkdir()
    (project / "skills" / "audience.md").write_text("# Adult fantasy for viewers who like political intrigue")
    approve(tmp_path, project.name, "idea", "brief", brief)
    settings["audience_skill"] = "skills/../outside.md"
    (project / "outside.md").write_text("# Outside the skills directory")
    with pytest.raises(CheckpointValidationError, match="project's skills directory"):
        approve(tmp_path, project.name, "idea", "brief", brief)


def test_long_form_approval_checks_estimated_runtime(tmp_path):
    project = init_project("blue-key", title="Blue key", pipeline_type=PIPELINE, pipeline_dir=tmp_path)
    brief, outline, screenplay = artifacts(target=1500)
    approve(tmp_path, project.name, "idea", "brief", brief)
    approve(tmp_path, project.name, "outline", "screenplay_outline", outline)
    write_checkpoint(tmp_path, project.name, "screenplay", "awaiting_human", {"screenplay": screenplay})
    with pytest.raises(CheckpointValidationError, match="outside the approved runtime"):
        approve(tmp_path, project.name, "screenplay", "screenplay", screenplay)
    screenplay["episodes"][0]["runtime_deviation_reason"] = "The user approved a short proof of concept."
    write_checkpoint(tmp_path, project.name, "screenplay", "awaiting_human", {"screenplay": screenplay})
    approve(tmp_path, project.name, "screenplay", "screenplay", screenplay)


def test_stale_pending_draft_requires_a_new_review(tmp_path):
    project = init_project("blue-key", title="Blue key", pipeline_type=PIPELINE, pipeline_dir=tmp_path)
    brief, outline, screenplay = artifacts()
    approve(tmp_path, project.name, "idea", "brief", brief)
    approve(tmp_path, project.name, "outline", "screenplay_outline", outline)
    write_checkpoint(tmp_path, project.name, "screenplay", "awaiting_human", {"screenplay": screenplay})
    outline["episodes"][0]["beats"][0]["change"] = "Linh keeps the hidden room closed."
    approve(tmp_path, project.name, "outline", "screenplay_outline", outline)
    with pytest.raises(CheckpointValidationError, match="present a fresh draft"):
        approve(tmp_path, project.name, "screenplay", "screenplay", screenplay)
    screenplay["episodes"][0]["scenes"][0]["blocks"][0]["text"] = "Linh puts down the key."
    write_checkpoint(tmp_path, project.name, "screenplay", "awaiting_human", {"screenplay": screenplay})
    approve(tmp_path, project.name, "screenplay", "screenplay", screenplay)

    output = project / "artifacts" / "screenplay.md"
    command = [sys.executable, "-m", "lib.screenplay_writing", str(project), "--output", str(output)]
    result = subprocess.run(command, capture_output=True, text=True, check=True)
    original = output.read_bytes()
    assert not result.stdout and b"Linh puts down the key." in original
    approve(tmp_path, project.name, "outline", "screenplay_outline", outline)
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode == 2 and "latest brief and outline" in result.stderr
    assert output.read_bytes() == original
