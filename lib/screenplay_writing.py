"""Validate a screenplay and export an approved episode to production."""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

from schemas.artifacts import validate_artifact


PIPELINE = "screenplay-writing"


def writing_scope(brief, project_dir):
    settings = brief.get("metadata", {}).get("screenwriting")
    if not settings:
        raise ValueError("The brief needs a rough source, genre, and audience under metadata.screenwriting")
    series = settings.get("mode", "single") == "series"
    count = settings.get("episode_count", 1)
    if series and count < 2:
        raise ValueError("Series mode needs at least two episodes")
    if not series and count != 1:
        raise ValueError("Choose series mode explicitly to write multiple episodes")
    if skill := settings.get("audience_skill"):
        root = project_dir.resolve()
        directory = (root / "skills").resolve()
        path = (root / skill).resolve()
        if (Path(skill).parts[:1] != ("skills",) or path.suffix != ".md"
                or not directory.is_relative_to(root) or not path.is_relative_to(directory)
                or not path.is_file()):
            raise ValueError("Audience skill must be a Markdown file inside the project's skills directory")
    return count


def _index(items, label):
    indexed = {item["id"]: item for item in items}
    if len(indexed) != len(items):
        raise ValueError(f"Duplicate {label} ID")
    return indexed


def validate_outline(outline, count):
    _index(outline["characters"], "character")
    episodes = outline["episodes"]
    if [episode["number"] for episode in episodes] != list(range(1, count + 1)):
        raise ValueError("Outline must cover the approved episode count in order")
    for episode in episodes:
        _index(episode["beats"], f"episode {episode['number']} beat")
    for previous, following in zip(episodes, episodes[1:]):
        changed = [key for key, value in previous["exit_state"].items()
                   if following["entry_state"].get(key) != value]
        if changed and not following.get("continuity_transition", "").strip():
            raise ValueError(f"Episode {following['number']} needs a continuity transition for {', '.join(changed)}")


def validate_screenplay(screenplay, outline, *, complete, target_seconds):
    planned = outline["episodes"]
    written = screenplay["episodes"]
    if len(written) > len(planned) or (complete and len(written) != len(planned)):
        raise ValueError("Screenplay must cover the approved episode count before completion")
    if screenplay["title"] != outline["title"]:
        raise ValueError("Screenplay title differs from the approved outline")
    cast = _index(outline["characters"], "character")
    _index([scene for episode in written for scene in episode["scenes"]], "scene")
    _index([block for episode in written for scene in episode["scenes"] for block in scene["blocks"]], "block")
    for episode, approved in zip(written, planned):
        label = f"Episode {episode['number']}"
        if any(episode[key] != approved[key] for key in ("number", "title", "entry_state", "exit_state")):
            raise ValueError(f"{label} title, order or continuity differs from the approved outline")
        beat_ids = {beat["id"] for beat in approved["beats"]}
        covered = {beat for scene in episode["scenes"] for beat in scene["beat_ids"]}
        if covered != beat_ids:
            raise ValueError(f"{label} scene beats must match the approved outline")
        seconds = sum(block["seconds"] for scene in episode["scenes"] for block in scene["blocks"])
        if seconds < 1:
            raise ValueError(f"{label} needs at least one second of estimated screen time")
        if (complete and abs(seconds - target_seconds) > target_seconds * 0.10
                and not episode.get("runtime_deviation_reason", "").strip()):
            raise ValueError(f"{label} estimates {seconds:g}s outside the approved runtime of "
                             f"{target_seconds:g}s plus or minus 10%; record an approved deviation or revise the script")
        for scene in episode["scenes"]:
            if sum(block["seconds"] for block in scene["blocks"]) <= 0:
                raise ValueError(f"Scene {scene['id']} needs a positive duration estimate")
            for block in scene["blocks"]:
                if block["kind"] == "dialogue" and block["speaker_id"] not in cast:
                    raise ValueError(f"Dialogue {block['id']} has an unknown speaker")


def _approved_checkpoint(project, stage, artifact):
    from lib.checkpoint import read_checkpoint

    checkpoint = read_checkpoint(project.parent, project.name, stage)
    if (not checkpoint or checkpoint["pipeline_type"] != PIPELINE
            or checkpoint["project_id"] != project.name or checkpoint["stage"] != stage
            or checkpoint["status"] != "completed" or not checkpoint["human_approved"]):
        raise ValueError(f"An approved {artifact} checkpoint is required for this project")
    return checkpoint


def load_approved_episode(project, number):
    """Read the approved writing artifacts and return one production source."""
    idea = _approved_checkpoint(project, "idea", "brief")
    plan = _approved_checkpoint(project, "outline", "screenplay_outline")
    final = _approved_checkpoint(project, "screenplay", "screenplay")
    approved_at = [datetime.fromisoformat(stage["timestamp"]) for stage in (idea, plan, final)]
    if approved_at != sorted(approved_at):
        raise ValueError("The screenplay needs approval against the latest brief and outline")
    brief = idea["artifacts"]["brief"]
    outline = plan["artifacts"]["screenplay_outline"]
    screenplay = final["artifacts"]["screenplay"]
    validate_outline(outline, writing_scope(brief, project))
    validate_screenplay(screenplay, outline, complete=True, target_seconds=brief["target_duration_seconds"])
    for episode in screenplay["episodes"]:
        if episode["number"] == number:
            return episode, _index(outline["characters"], "character")
    raise ValueError(f"Episode {number} is outside the approved screenplay")


def _scene_text(scene, cast):
    paragraphs = []
    if scene.get("lighting_cue"):
        paragraphs.append(f"LIGHT — {scene['lighting_cue']}")
    for block in scene["blocks"]:
        if block["kind"] == "dialogue":
            lines = [cast[block["speaker_id"]]["name"]]
            if block.get("delivery"):
                lines.append(f"({block['delivery']})")
            lines.append(block["text"])
            paragraphs.append("\n".join(lines))
        elif block["kind"] == "sound":
            paragraphs.append(f"SOUND — {block['text']}")
        else:
            paragraphs.append(block["text"])
    return "\n\n".join(paragraphs)


def render_screenplay(episode, cast):
    scenes = [f"## {scene['id']} · {scene['heading']}\n\n{_scene_text(scene, cast)}"
              for scene in episode["scenes"]]
    return f"# {episode['title']}\n\n" + "\n\n".join(scenes) + "\n"


def to_production_script(episode, cast):
    """Compile the current film pipeline's script artifact without rewriting the text."""
    sections, dialogue = [], []
    seconds = 0
    for scene in episode["scenes"]:
        start = seconds
        for block in scene["blocks"]:
            end = seconds + block["seconds"]
            if block["kind"] == "dialogue":
                dialogue.append({
                    "id": block["id"], "scene_id": scene["id"],
                    "speaker_id": block["speaker_id"],
                    "speaker": cast[block["speaker_id"]]["name"], "text": block["text"],
                    "start_seconds": seconds, "end_seconds": end,
                })
            seconds = end
        sections.append({
            "id": scene["id"], "label": scene["heading"], "text": _scene_text(scene, cast),
            "start_seconds": start, "end_seconds": seconds,
        })
    script = {
        "version": "1.0", "title": episode["title"], "total_duration_seconds": seconds,
        "sections": sections, "metadata": {"romance_drama": {"line_intervals": dialogue}},
    }
    validate_artifact("script", script)
    return script


def _write_export(project, output, text):
    destination = output.resolve()
    directory = (project / "artifacts").resolve()
    if not directory.is_relative_to(project.resolve()) or not destination.is_relative_to(directory):
        raise ValueError("Write exports inside the project's artifacts directory")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=destination.parent, delete=False) as handle:
        temporary = Path(handle.name)
        try:
            handle.write(text)
            handle.close()
            temporary.replace(destination)
        finally:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--episode", type=int, default=1)
    parser.add_argument("--format", choices=["markdown", "script"], default="markdown")
    parser.add_argument("--output", type=Path, help="Write the validated export inside the project artifacts directory")
    args = parser.parse_args()
    try:
        episode, cast = load_approved_episode(args.project, args.episode)
        if args.format == "markdown":
            text = render_screenplay(episode, cast)
        else:
            text = json.dumps(to_production_script(episode, cast), ensure_ascii=False, indent=2) + "\n"
        if args.output:
            _write_export(args.project, args.output, text)
        else:
            print(text, end="")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
