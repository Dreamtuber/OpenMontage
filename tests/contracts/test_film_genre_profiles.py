"""Genre packs and visual playbooks are separate inputs to the film workflow."""

from pathlib import Path

import pytest
import yaml

from lib.checkpoint import CheckpointValidationError, init_project, write_checkpoint
from lib.genre_profiles import load_genre_profile, project_stage_instructions, stage_skill_paths
from lib.pipeline_loader import get_stage_order, load_pipeline
from tests.contracts.test_phase0_contracts import sample_artifact


PIPELINE = "romance-drama"


def test_genres_share_stages_and_select_different_instructions():
    manifest = load_pipeline(PIPELINE)
    legacy = load_genre_profile(manifest)
    fantasy = load_genre_profile(manifest, "fantasy")

    assert get_stage_order(manifest) == [
        "research", "proposal", "script", "scene_plan", "assets", "edit", "compose", "publish",
    ]
    assert legacy["dialogue_seconds_per_minute"] == {
        "general": [36, 40], "confrontation": [43, 50],
    }
    assert "dialogue_seconds_per_minute" not in fantasy
    for stage in ("script", "scene_plan", "assets"):
        drama_paths = stage_skill_paths(manifest, stage, legacy)
        fantasy_paths = stage_skill_paths(manifest, stage, fantasy)
        assert drama_paths[0] == fantasy_paths[0]
        assert drama_paths[-1] != fantasy_paths[-1]
        assert all(path.is_file() for path in drama_paths + fantasy_paths)


@pytest.mark.parametrize("stage", ("script", "scene_plan", "edit"))
def test_film_direction_is_shared_across_genres(stage):
    manifest = load_pipeline(PIPELINE)
    guide = Path(__file__).resolve().parents[2] / "skills/creative/directing/film-language.md"
    for genre in ("romance-drama", "fantasy"):
        profile = load_genre_profile(manifest, genre)
        assert guide in stage_skill_paths(manifest, stage, profile)[1:]


def test_project_reads_approved_genre_snapshot_and_playbook_independently(tmp_path):
    project = init_project("forest-story", title="Forest Story", pipeline_type=PIPELINE,
                           style_playbook="clean-professional", pipeline_dir=tmp_path)
    (project / "skills").mkdir()
    (project / "skills" / "forest-script.md").write_text("# Forest rules")
    (project / "genre_profiles").mkdir()
    definition = project / "genre_profiles" / "forest.yaml"
    definition.write_text(yaml.safe_dump({"stage_skills": {"script": ["skills/forest-script.md"]}}))
    manifest = load_pipeline(PIPELINE)
    profile = load_genre_profile(manifest, "forest", project_dir=project)

    write_checkpoint(tmp_path, project.name, "research", "completed",
                     {"research_brief": sample_artifact("research_brief")})
    proposal = sample_artifact("proposal_packet")
    proposal["production_plan"].update(pipeline=PIPELINE, genre_profile=profile,
                                       playbook="premium-minimalist")
    write_checkpoint(tmp_path, project.name, "proposal", "completed",
                     {"proposal_packet": proposal}, human_approved=True)

    definition.write_text("stage_skills: {}\n")
    instructions = project_stage_instructions(project, "script")
    assert instructions["genre_profile"] == profile
    assert instructions["playbook"] == "premium-minimalist"
    assert Path(instructions["skills"][-1]) == project / "skills" / "forest-script.md"
    assert Path(instructions["skills"][1]).name == "film-language.md"

    proposal["production_plan"]["playbook"] = "clean-professional"
    write_checkpoint(tmp_path, project.name, "proposal", "completed",
                     {"proposal_packet": proposal}, human_approved=True)
    restyled = project_stage_instructions(project, "script")
    assert restyled["skills"] == instructions["skills"]
    assert restyled["playbook"] == "clean-professional"


def test_missing_profile_or_invalid_stage_is_rejected(tmp_path):
    manifest = load_pipeline(PIPELINE)
    folder = tmp_path / "genre_profiles"
    folder.mkdir()
    (folder / "missing-stage.yaml").write_text("stage_skills: {typo: ['skills/a.md']}\n")
    with pytest.raises(FileNotFoundError, match="missing"):
        load_genre_profile(manifest, "missing", project_dir=tmp_path)
    with pytest.raises(ValueError, match="typo"):
        load_genre_profile(manifest, "missing-stage", project_dir=tmp_path)


def test_legacy_proposal_resumes_with_drama_instructions(tmp_path):
    project = init_project("existing-film", title="Existing Film", pipeline_type=PIPELINE,
                           pipeline_dir=tmp_path)
    with pytest.raises(ValueError, match="proposal approval"):
        project_stage_instructions(project, "assets")
    write_checkpoint(tmp_path, project.name, "research", "completed",
                     {"research_brief": sample_artifact("research_brief")})
    proposal = sample_artifact("proposal_packet")
    proposal["production_plan"]["pipeline"] = PIPELINE
    write_checkpoint(tmp_path, project.name, "proposal", "completed",
                     {"proposal_packet": proposal}, human_approved=True)

    instructions = project_stage_instructions(project, "assets")
    assert instructions["genre_profile"]["name"] == "romance-drama"
    assert instructions["skills"][-1].endswith("/skills/genres/romance-drama/assets.md")


def test_approval_from_previous_pipeline_does_not_unlock_film_stages(tmp_path):
    project = init_project("existing-film", title="Existing Film", pipeline_type="cinematic",
                           pipeline_dir=tmp_path)
    write_checkpoint(tmp_path, project.name, "research", "completed",
                     {"research_brief": sample_artifact("research_brief")})
    proposal = sample_artifact("proposal_packet")
    proposal["production_plan"].update(pipeline="cinematic", playbook="premium-minimalist")
    write_checkpoint(tmp_path, project.name, "proposal", "completed",
                     {"proposal_packet": proposal}, human_approved=True)

    init_project(project.name, title="Existing Film", pipeline_type=PIPELINE,
                 pipeline_dir=tmp_path)

    with pytest.raises(ValueError, match="proposal approval"):
        project_stage_instructions(project, "script")

    preview = project_stage_instructions(project, "proposal", preview_profile="fantasy")
    assert preview["genre_profile"]["name"] == "fantasy"
    assert preview["playbook"] is None


def test_preview_profile_supplies_research_and_proposal_reads(tmp_path):
    project = init_project("forest-story", title="Forest Story", pipeline_type=PIPELINE,
                           pipeline_dir=tmp_path)
    (project / "skills").mkdir()
    (project / "skills" / "lore.md").write_text("# Lore references")
    (project / "genre_profiles").mkdir()
    (project / "genre_profiles" / "forest.yaml").write_text(yaml.safe_dump({
        "stage_skills": {"research": ["skills/lore.md"], "proposal": ["skills/lore.md"]},
    }))

    for stage in ("research", "proposal"):
        preview = project_stage_instructions(project, stage, preview_profile="forest")
        assert preview["preview"] is True
        assert Path(preview["skills"][-1]) == project / "skills" / "lore.md"

    with pytest.raises(ValueError, match="approval"):
        project_stage_instructions(project, "assets", preview_profile="forest")


def test_visual_playbook_is_validated_without_an_explicit_genre(tmp_path):
    project = init_project("film", title="Film", pipeline_type=PIPELINE, pipeline_dir=tmp_path)
    write_checkpoint(tmp_path, project.name, "research", "completed",
                     {"research_brief": sample_artifact("research_brief")})
    proposal = sample_artifact("proposal_packet")
    proposal["production_plan"].update(pipeline=PIPELINE, playbook="missing-playbook")
    with pytest.raises(CheckpointValidationError, match="style_playbook"):
        write_checkpoint(tmp_path, project.name, "proposal", "completed",
                         {"proposal_packet": proposal}, human_approved=True)


def test_project_profile_cannot_escape_its_skill_directory(tmp_path):
    project = init_project("forest-story", title="Forest Story", pipeline_type=PIPELINE,
                           pipeline_dir=tmp_path)
    (project / "skills").mkdir()
    (project / "other.md").write_text("# Unlisted")
    manifest = load_pipeline(PIPELINE)
    profile = load_genre_profile(manifest, "fantasy")
    profile.update(source="project", stage_skills={"script": ["skills/../other.md"]})
    write_checkpoint(tmp_path, project.name, "research", "completed",
                     {"research_brief": sample_artifact("research_brief")})
    proposal = sample_artifact("proposal_packet")
    proposal["production_plan"].update(pipeline=PIPELINE, genre_profile=profile)
    with pytest.raises(CheckpointValidationError, match="skill path"):
        write_checkpoint(tmp_path, project.name, "proposal", "completed",
                         {"proposal_packet": proposal}, human_approved=True)
