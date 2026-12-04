"""Validate per-scene film lighting and its reference handoff."""

from styles.playbook_loader import load_playbook


def film_direction(playbook):
    """Return optional film-specific guidance for the selected visual playbook."""
    return load_playbook(playbook).get("film_direction", {}) if playbook else {}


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
        for block in blocks.values():
            for scene_id in block["scene_ids"]:
                if scene_id not in assignments:
                    raise ValueError(f"Scene {scene_id!r} needs a default lighting state")

    expected = {}
    for clip in clips:
        block = blocks.get(clip["block_id"])
        if not block:
            raise ValueError(f"Unknown location block in lighting plan for clip {clip['id']}")
        location = block["location_state_id"]
        for index, shot in enumerate(clip["shots"], start=1):
            label = f"Clip {clip['id']} shot {index}"
            state_id = shot.get("lighting_state_id") or assignments.get(shot["scene_id"])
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
    return expected


def validate_lighting_reviews(manifest, plan, *, playbook=None, required=False, complete):
    """Check the look and comparable camera images exist before completing assets."""
    expected = lighting_requirements(plan, playbook=playbook, required=required)
    reviews = manifest.get("metadata", {}).get("lighting_reviews", {})
    if complete and expected.keys() - reviews.keys():
        missing = ", ".join(sorted(expected.keys() - reviews.keys()))
        raise ValueError(f"Missing lighting review for {missing}")
    states = plan.get("metadata", {}).get("romance_drama", {}).get("lighting_states", {})
    images = {asset["id"] for asset in manifest["assets"] if asset["type"] == "image"}
    for state_id, review in reviews.items():
        if state_id not in expected:
            raise ValueError(f"Lighting review references unused or unknown state {state_id!r}")
        cameras = review["camera_refs"]
        if cameras.keys() - expected[state_id] or (complete and expected[state_id] - cameras.keys()):
            raise ValueError(f"Lighting review {state_id!r} needs references for its planned camera views")
        if states[state_id]["look_reference_asset_id"] not in images or set(cameras.values()) - images:
            raise ValueError(f"Lighting review {state_id!r} needs registered look and camera image assets")
