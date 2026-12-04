"""Validate per-scene film lighting and its reference handoff."""

from datetime import datetime
from hashlib import sha256

from styles.playbook_loader import load_playbook


def film_direction(playbook):
    """Return optional film-specific guidance for the selected visual playbook."""
    return load_playbook(playbook).get("film_direction", {}) if playbook else {}


def stale_lighting_stage(checkpoints):
    """Find a film stage that needs reapproval after its visual input changes."""
    proposal, scene = checkpoints.get("proposal"), checkpoints.get("scene_plan")
    if not proposal or not scene:
        return None
    playbook = proposal["artifacts"]["proposal_packet"]["production_plan"].get("playbook")
    playbook = playbook or proposal.get("style_playbook")
    plan = scene["artifacts"]["scene_plan"]
    states = plan.get("metadata", {}).get("romance_drama", {}).get("lighting_states")
    assets = checkpoints.get("assets", {}).get("artifacts", {}).get("asset_manifest", {})
    previous_reviews = assets.get("metadata", {}).get("lighting_reviews")
    required = film_direction(playbook).get("require_scene_lighting", False)
    if not (states or required or previous_reviews):
        return None
    if (states or required) and plan.get("style_playbook") != playbook:
        return "scene_plan"
    prior = datetime.fromisoformat(scene["timestamp"])
    for stage in ("assets", "edit", "compose", "publish"):
        checkpoint = checkpoints.get(stage)
        if not checkpoint:
            return stage
        timestamp = datetime.fromisoformat(checkpoint["timestamp"])
        if timestamp < prior:
            return stage
        prior = timestamp
    return None


def lighting_requirements(plan, *, playbook=None, required=False):
    """Validate the plan and return camera views needed for each lighting state."""
    data = plan.get("metadata", {}).get("romance_drama", {})
    states = data.get("lighting_states", {})
    assignments = data.get("lighting_by_scene", {})
    clips = data.get("clips", [])
    if not required and not states and not assignments and not any(
        shot.get("lighting_state_id") or shot.get("lighting_change")
        for clip in clips for shot in clip["shots"]
    ):
        return {}
    if required and not data:
        raise ValueError("The selected playbook needs a lighting state for each planned film scene")
    planned_style = plan.get("style_playbook")
    if (required or planned_style) and planned_style != playbook:
        raise ValueError("The lighting plan must name the current approved style playbook")
    scene_ids = {scene["id"] for scene in plan["scenes"]}
    for scene_id, state_id in assignments.items():
        if scene_id not in scene_ids or state_id not in states:
            raise ValueError(f"Unknown scene or lighting state in lighting assignment {scene_id!r}")
    for state_id, state in states.items():
        if state["location_state_id"] not in data["location_states"]:
            raise ValueError(f"Lighting state {state_id!r} references an unknown location state")
        sources = state["sources"]
        if len({source["id"] for source in sources}) != len(sources):
            raise ValueError(f"Lighting state {state_id!r} has duplicate light source IDs")

    blocks = {block["id"]: block for block in data.get("blocks", [])}
    if required:
        filmed = {scene["id"] for scene in plan["scenes"] if scene["type"] in {"generated", "broll"}}
        for block in blocks.values():
            filmed.update(block["scene_ids"])
        if missing := sorted(filmed - assignments.keys()):
            raise ValueError(f"Scenes need a default lighting state: {', '.join(missing)}")
        generated = {scene["id"] for scene in plan["scenes"] if scene["type"] == "generated"}
        covered = {shot["scene_id"] for clip in clips for shot in clip["shots"]}
        if missing := sorted(generated - covered):
            raise ValueError(f"Generated scenes need planned camera shots: {', '.join(missing)}")

    expected = {}
    active_states = {}
    for clip in clips:
        block = blocks.get(clip["block_id"])
        if not block:
            raise ValueError(f"Unknown location block in lighting plan for clip {clip['id']}")
        location = block["location_state_id"]
        for index, shot in enumerate(clip["shots"], start=1):
            label = f"Clip {clip['id']} shot {index}"
            scene_id = shot["scene_id"]
            default = assignments.get(scene_id)
            if default and states[default]["location_state_id"] != location:
                raise ValueError(f"Default lighting state for scene {scene_id!r} belongs to another location")
            key = (block["id"], scene_id)
            state_id = shot.get("lighting_state_id") or active_states.get(key, default)
            change = shot.get("lighting_change")
            if change and (
                state_id is None or change["state_id"] == state_id
                or not shot["start_seconds"] < change["at_seconds"] < shot["end_seconds"]
            ):
                raise ValueError(f"{label} lighting change needs a new state and a cue inside the shot")
            used = (state_id, change["state_id"]) if change else (state_id,)
            for each in used:
                if each is None:
                    continue
                state = states.get(each)
                if not state or state["location_state_id"] != location:
                    raise ValueError(f"{label} uses an unknown lighting state or one from another location")
                expected.setdefault(each, set()).add(shot["camera_view_id"])
            active_states[key] = used[-1]
    return expected


def validate_lighting_reviews(manifest, plan, *, project_dir, playbook=None, required=False):
    """Validate and fingerprint the exact images and notes for asset approval."""
    expected = lighting_requirements(plan, playbook=playbook, required=required)
    reviews = manifest.get("metadata", {}).get("lighting_reviews", {})
    if expected.keys() - reviews.keys():
        missing = ", ".join(sorted(expected.keys() - reviews.keys()))
        raise ValueError(f"Missing lighting review for {missing}")
    states = plan.get("metadata", {}).get("romance_drama", {}).get("lighting_states", {})
    images = {asset["id"]: asset["path"] for asset in manifest["assets"] if asset["type"] == "image"}
    root = project_dir.resolve()
    used_camera_paths = set()
    reviewed_paths = {}
    for state_id, review in reviews.items():
        if state_id not in expected:
            raise ValueError(f"Lighting review references unused or unknown state {state_id!r}")
        cameras = review["camera_refs"]
        if cameras.keys() != expected[state_id]:
            raise ValueError(f"Lighting review {state_id!r} needs references for its planned camera views")
        refs = {states[state_id]["look_reference_asset_id"], *cameras.values()}
        if refs - images.keys():
            raise ValueError(f"Lighting review {state_id!r} needs registered look and camera image assets")
        paths = {ref: (root / images[ref]).resolve() for ref in refs}
        if any(not path.is_relative_to(root) or not path.is_file() for path in paths.values()):
            raise ValueError(f"Lighting review {state_id!r} needs each image file inside the project")
        reviewed_paths.update(paths)
        for asset_id in cameras.values():
            path = paths[asset_id]
            if path in used_camera_paths:
                raise ValueError(f"Lighting review {state_id!r} needs a distinct camera image for each state and view")
            used_camera_paths.add(path)
    if reviews:
        return {
            "reviews": reviews,
            "images": {asset_id: {"path": path.relative_to(root).as_posix(), "sha256": _digest(path)}
                       for asset_id, path in reviewed_paths.items()},
        }
    return None


def _digest(path):
    fingerprint = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            fingerprint.update(chunk)
    return fingerprint.hexdigest()
