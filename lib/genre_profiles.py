"""Resolve genre supplements for the instruction-driven film workflow."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path, PurePosixPath

import jsonschema
import yaml

from lib.pipeline_loader import check_extension_permitted, get_stage_order, load_pipeline
from schemas.artifacts import load_schema


ROOT = Path(__file__).resolve().parents[1]
PROFILE_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def _skill_path(root: Path, value: str) -> Path:
    relative = PurePosixPath(value)
    skills = (root / "skills").resolve()
    path = (root / relative).resolve()
    if (
        not relative.parts or relative.parts[0] != "skills"
        or ".." in relative.parts or "\\" in value or relative.suffix != ".md"
        or not skills.is_relative_to(root.resolve())
        or not path.is_relative_to(skills)
    ):
        raise ValueError(f"Invalid genre skill path {value!r}; use a Markdown file under skills/")
    if not path.is_file():
        raise FileNotFoundError(f"Genre skill path does not exist: {path}")
    return path


def validate_genre_profile(manifest: dict, profile: dict, *, project_dir: Path | None = None) -> None:
    """Check a proposed or approved profile against the workflow and filesystem."""
    if not manifest.get("genre_profile_default"):
        raise ValueError(f"Pipeline {manifest['name']!r} does not use genre profiles")
    jsonschema.validate(profile, load_schema("proposal_packet")["$defs"]["genre_profile"])
    root = ROOT
    if profile["source"] == "project":
        check_extension_permitted(manifest, "custom_skills")
        if project_dir is None:
            raise ValueError("A project directory is required for project genre skills")
        root = project_dir

    unknown = profile["stage_skills"].keys() - set(get_stage_order(manifest))
    if unknown:
        raise ValueError(f"Unknown stages in genre profile: {', '.join(sorted(unknown))}")
    for paths in profile["stage_skills"].values():
        for path in paths:
            _skill_path(root, path)
    for label, (lower, upper) in profile.get("dialogue_seconds_per_minute", {}).items():
        if lower > upper:
            raise ValueError(f"Dialogue band {label!r} must run from lower to upper")


def load_genre_profile(manifest: dict, name: str | None = None, *, project_dir: Path | None = None) -> dict:
    """Load a reusable or project-local profile for inclusion in the proposal."""
    name = manifest.get("genre_profile_default") if name is None else name
    if not isinstance(name, str) or not PROFILE_NAME.fullmatch(name):
        raise ValueError(f"Invalid or missing genre profile name: {name!r}")
    filename = f"{name}.yaml"
    path = ROOT / "genre_profiles" / filename
    source = "builtin"
    if not path.is_file() and project_dir is not None:
        path = (project_dir / "genre_profiles" / filename).resolve()
        if not path.is_relative_to(project_dir.resolve()):
            raise ValueError(f"Genre profile {name!r} escapes the project directory")
        source = "project"
    if not path.is_file():
        raise FileNotFoundError(f"Unknown genre profile {name!r}")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or {"name", "source"} & data.keys():
        raise ValueError(f"{path} must be a mapping with genre settings; name and source are derived")
    profile = {"name": name, "source": source, **data}
    validate_genre_profile(manifest, profile, project_dir=project_dir)
    return profile


def stage_skill_paths(
    manifest: dict, stage_name: str, profile: dict, *, project_dir: Path | None = None
) -> list[Path]:
    """Read the director first, then shared and genre-specific instructions."""
    stage = next((item for item in manifest["stages"] if item["name"] == stage_name), None)
    if stage is None:
        raise ValueError(f"Unknown stage {stage_name!r} for {manifest['name']!r}")
    validate_genre_profile(manifest, profile, project_dir=project_dir)
    paths = [
        _skill_path(ROOT, f"skills/{skill}.md")
        for skill in [stage["skill"], *stage.get("supporting_skills", [])]
    ]
    root = ROOT if profile["source"] == "builtin" else project_dir
    paths.extend(_skill_path(root, path) for path in profile["stage_skills"].get(stage_name, []))
    return list(dict.fromkeys(paths))


def project_stage_instructions(
    project_dir: Path, stage_name: str, *, preview_profile: str | None = None
) -> dict:
    """Read the current approved proposal and resolve the stage instructions."""
    from lib.checkpoint import PROJECT_MARKER_FILENAME, read_checkpoint

    marker = json.loads((project_dir / PROJECT_MARKER_FILENAME).read_text(encoding="utf-8"))
    manifest = load_pipeline(marker["pipeline_type"])
    if preview_profile is not None and stage_name not in {"research", "proposal"}:
        raise ValueError("Complete proposal approval before using a profile in a downstream stage")

    proposal = read_checkpoint(project_dir.parent, project_dir.name, "proposal")
    plan = {}
    if (
        proposal
        and proposal.get("project_id") == marker.get("project_id")
        and proposal.get("pipeline_type") == marker["pipeline_type"]
        and proposal.get("stage") == "proposal"
        and proposal["status"] == "completed"
        and proposal["human_approved"]
    ):
        plan = proposal["artifacts"]["proposal_packet"]["production_plan"]
    elif stage_name not in {"research", "proposal"}:
        raise ValueError("Complete the proposal approval before resolving downstream film skills")
    profile = plan.get("genre_profile") if preview_profile is None else None
    if profile is None:
        profile = load_genre_profile(manifest, preview_profile, project_dir=project_dir)
    from lib.film_lighting import film_direction

    playbook = plan.get("playbook") or marker.get("style_playbook")
    skills = stage_skill_paths(manifest, stage_name, profile, project_dir=project_dir)
    for skill in film_direction(playbook).get("stage_skills", {}).get(stage_name, []):
        skills.append(_skill_path(ROOT, f"skills/{skill}.md"))
    instructions = {
        "genre_profile": profile,
        "playbook": playbook,
        "skills": list(dict.fromkeys(str(path) for path in skills)),
    }
    if preview_profile is not None:
        instructions["preview"] = True
    return instructions


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_dir", type=Path)
    parser.add_argument("--profile", help="Preview a genre profile for research or proposal")
    parser.add_argument("--stage", help="List the Markdown files to read for a stage")
    args = parser.parse_args()
    if not args.stage and not args.profile:
        parser.error("specify --stage or --profile")
    if args.stage:
        result = project_stage_instructions(args.project_dir, args.stage, preview_profile=args.profile)
    else:
        from lib.checkpoint import PROJECT_MARKER_FILENAME

        marker = json.loads((args.project_dir / PROJECT_MARKER_FILENAME).read_text(encoding="utf-8"))
        manifest = load_pipeline(marker["pipeline_type"])
        result = load_genre_profile(manifest, args.profile, project_dir=args.project_dir)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
