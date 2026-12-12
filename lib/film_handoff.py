"""Validate film checkpoints across stage artifacts."""

from math import isclose

from tools.video.happywan_cinai_video import HappyWanCinaiVideo
from tools.video.seedance_cinai_video import SeedanceCinaiVideo
from tools.video.wan_cinai_video import WanCinaiVideo


CINAI_TOOLS = {
    tool.name: tool for tool in (SeedanceCinaiVideo, WanCinaiVideo, HappyWanCinaiVideo)
}


def _notes(artifact):
    data = artifact.get("metadata", {}).get("romance_drama")
    return data if isinstance(data, dict) else {}


def _index(items, name):
    indexed = {item["id"]: item for item in items}
    if len(indexed) != len(items):
        raise ValueError(f"Duplicate {name} ID")
    return indexed


def _positive(start, end, label):
    if start >= end:
        raise ValueError(f"{label} needs a positive time range")


def _approved_route(clip, proposal):
    route_id = clip.get("video_route_id", proposal.get("default_video_route_id"))
    routes = proposal.get("video_routes")
    # Older projects may have a single approved route outside this map.
    if routes is None and route_id is None:
        return
    if not isinstance(routes, dict) or not isinstance(route_id, str) or route_id not in routes:
        raise ValueError(f"Clip {clip['id']} has an unknown approved video route {route_id!r}")
    route = routes[route_id]
    if not isinstance(route, dict):
        raise ValueError(f"Video route {route_id!r} must be an object")
    if not isinstance(route.get("tool_name"), str) or not route["tool_name"]:
        raise ValueError(f"Video route {route_id!r} needs a tool name")
    return route_id, route


def _validate_route(clip, proposal):
    approved_route = _approved_route(clip, proposal)
    if approved_route is None:
        return
    route_id, route = approved_route
    duration = clip["duration_seconds"]
    tool = CINAI_TOOLS.get(route["tool_name"])
    if tool is not None:
        bounds = tool.input_schema["properties"]["duration"]
        if not bounds["minimum"] <= duration <= bounds["maximum"] or int(duration) != duration:
            raise ValueError(f"Clip {clip['id']} duration is outside the {route_id} adapter limits")
        if route.get("model") != tool.model_id or route.get("operation") not in tool.capabilities:
            raise ValueError(f"Video route {route_id!r} does not match the selected adapter")
    approved = route.get("duration_range_seconds")
    if approved is not None:
        if (not isinstance(approved, list) or len(approved) != 2
                or any(type(value) not in (int, float) for value in approved)
                or not 0 < approved[0] <= approved[1]):
            raise ValueError(f"Invalid duration range for video route {route_id!r}")
        if not approved[0] <= duration <= approved[1]:
            raise ValueError(f"Clip {clip['id']} duration is outside the approved {route_id} limits")
    requires_coverage_mode = approved is not None or tool in (SeedanceCinaiVideo, HappyWanCinaiVideo)
    if requires_coverage_mode and not clip.get("coverage_mode"):
        raise ValueError(f"Clip {clip['id']} needs an explicit coverage mode")


def validate_scene_plan(plan, proposal):
    data = _notes(plan)
    proposal = _notes(proposal)
    if not data:
        if proposal.get("video_routes"):
            raise ValueError("Scene plan needs a film location and clip plan for the approved video routes")
        return

    scenes = _index(plan["scenes"], "scene")
    blocks = _index(data["blocks"], "location block")
    locations = data["location_states"]
    for block in blocks.values():
        if block["location_state_id"] not in locations:
            raise ValueError(f"Unknown location state for block {block['id']}")
        if any(scene_id not in scenes for scene_id in block["scene_ids"]):
            raise ValueError(f"Unknown scene in block {block['id']}")

    for clip in _index(data["clips"], "generation clip").values():
        _validate_route(clip, proposal)
        block = blocks.get(clip["block_id"])
        if not block:
            raise ValueError(f"Unknown location block for clip {clip['id']}")
        views = locations[block["location_state_id"]]["camera_views"]
        shots = clip["shots"]
        mode = clip.get("coverage_mode")
        if mode == "single_take" and len(shots) != 1:
            raise ValueError(f"Single take {clip['id']} needs exactly one shot")
        if mode == "multishot" and len(shots) < 2:
            raise ValueError(f"Multishot clip {clip['id']} needs at least two shots")
        last_end = 0
        for number, shot in enumerate(shots, start=1):
            label = f"Clip {clip['id']} shot {number}"
            start, end = shot["start_seconds"], shot["end_seconds"]
            _positive(start, end, label)
            if end > clip["duration_seconds"]:
                raise ValueError(f"{label} ends outside the generation clip")
            if start < last_end:
                raise ValueError(f"{label} is out of order or overlaps the preceding shot")
            if shot["scene_id"] not in block["scene_ids"]:
                raise ValueError(f"{label} references a scene outside its location block")
            if shot["camera_view_id"] not in views:
                raise ValueError(f"{label} references an unknown camera view")
            if mode == "multishot" and number > 1 and not shot.get("cut_reason", "").strip():
                raise ValueError(f"{label} needs a cut reason")
            last_end = end


def validate_asset_handoff(manifest, plan, proposal, *, complete):
    clips = _index(_notes(plan).get("clips", []), "generation clip")
    if not clips:
        return
    assets = _index(manifest["assets"], "asset")
    takes = _notes(manifest).get("selected_takes", {})
    if complete and clips.keys() != takes.keys():
        raise ValueError("Completed film assets need one selected take per planned clip")
    for clip_id, take in takes.items():
        if clip_id not in clips:
            raise ValueError(f"Selected take references unknown clip {clip_id}")
        asset = assets.get(take["asset_id"])
        if not asset or asset["type"] != "video":
            raise ValueError(f"Selected take for {clip_id} needs a known video asset")
        route = _approved_route(clips[clip_id], _notes(proposal))
        if route:
            _, settings = route
            expected_tool = settings["tool_name"]
            if expected_tool != "video_selector" and asset["source_tool"] != expected_tool:
                raise ValueError(f"Selected take for {clip_id} did not use the approved adapter")
            if asset.get("model") and settings.get("model") and asset["model"] != settings["model"]:
                raise ValueError(f"Selected take for {clip_id} did not use the approved model")
        if any(ref not in assets for ref in take["reference_asset_ids"]):
            raise ValueError(f"Selected take for {clip_id} references an unknown asset")
        shots = clips[clip_id]["shots"]
        ranges = take.get("shot_ranges")
        mode = clips[clip_id].get("coverage_mode")
        if complete and mode and (not ranges or ranges.keys() != _shot_numbers(clips[clip_id])):
            raise ValueError(f"Selected take for {clip_id} needs an observed range for each planned shot")
        last_end = 0
        for number, spans in sorted((ranges or {}).items(), key=lambda item: int(item[0])):
            if int(number) > len(shots):
                raise ValueError(f"Selected take for {clip_id} references unknown shot {number}")
            if complete and (mode or shots[int(number) - 1].get("cut_reason")) and not spans:
                raise ValueError(f"Selected take for {clip_id} is missing required shot {number}")
            for span in spans:
                start, end = span["in_seconds"], span["out_seconds"]
                _positive(start, end, f"Observed shot {clip_id}/{number}")
                duration = asset.get("duration_seconds")
                if duration is not None and end > duration:
                    raise ValueError(f"Observed shot {clip_id}/{number} ends outside its take")
                if mode == "multishot" and start < last_end:
                    raise ValueError(f"Observed shot {clip_id}/{number} is out of order or overlaps another shot")
                last_end = end


def validate_edit_handoff(edit, manifest, plan):
    shot_map = _notes(edit).get("shot_map", {})
    planned_clips = _index(_notes(plan).get("clips", []), "generation clip")
    timed_clips = {clip_id for clip_id, clip in planned_clips.items() if clip.get("coverage_mode")}
    for clip_id in timed_clips:
        if _shot_numbers(planned_clips[clip_id]) != shot_map.get(clip_id, {}).keys():
            raise ValueError(f"Edit needs a retained or omitted entry for each shot in {clip_id}")
    if not shot_map:
        return
    takes = _notes(manifest).get("selected_takes", {})
    assets = _index(manifest.get("assets", []), "asset")
    cuts = _index(edit["cuts"], "edit cut")
    cut_starts = _concat_cut_starts(cuts) if timed_clips and edit["render_runtime"] == "ffmpeg" else {}
    for clip_id, shots in shot_map.items():
        if clip_id not in takes:
            raise ValueError(f"Edit shot map references unknown selected clip {clip_id}")
        take = takes[clip_id]
        asset = assets.get(take["asset_id"])
        for number, shot in shots.items():
            observed = take.get("shot_ranges", {}).get(number)
            if take.get("shot_ranges") and observed is None:
                raise ValueError(f"Edit shot map references unknown shot {clip_id}/{number}")
            for span in shot["retained_ranges"]:
                cut = cuts.get(span["cut_id"])
                if not cut:
                    raise ValueError(f"Unknown cut {span['cut_id']} in edit shot map")
                if not asset or cut["source"] not in {take["asset_id"], asset["path"]}:
                    raise ValueError(f"Cut {span['cut_id']} does not use the selected take for {clip_id}")
                start, end = span["source_in_seconds"], span["source_out_seconds"]
                _positive(start, end, f"Retained source shot {clip_id}/{number}")
                _positive(span["timeline_in_seconds"], span["timeline_out_seconds"],
                          f"Retained timeline shot {clip_id}/{number}")
                if start < cut["in_seconds"] or end > cut["out_seconds"]:
                    raise ValueError(f"Retained shot {clip_id}/{number} falls outside its cut")
                if observed is not None and not any(
                    item["in_seconds"] <= start and end <= item["out_seconds"] for item in observed
                ):
                    raise ValueError(f"Retained shot {clip_id}/{number} falls outside the observed shot")
                if clip_id in timed_clips and cut_starts:
                    for key, source_time in (("timeline_in_seconds", start), ("timeline_out_seconds", end)):
                        expected = cut_starts[cut["id"]] + (source_time - cut["in_seconds"]) / cut.get("speed", 1)
                        # Allow cumulative frame rounding across the concat segments.
                        if not isclose(span[key], expected, rel_tol=0, abs_tol=(len(cuts) + 1) / 24):
                            raise ValueError(f"Retained shot {clip_id}/{number} does not match the FFmpeg timeline")
            if clip_id in timed_clips and asset and observed is not None:
                _validate_retained_coverage(clip_id, number, shot, observed, asset, cuts)


def _shot_numbers(clip):
    return {str(number) for number in range(1, len(clip["shots"]) + 1)}


def _concat_cut_starts(cuts):
    starts = {}
    offset = 0
    for cut_id, cut in cuts.items():
        _positive(cut["in_seconds"], cut["out_seconds"], f"Cut {cut_id}")
        starts[cut_id] = offset
        offset += (cut["out_seconds"] - cut["in_seconds"]) / cut.get("speed", 1)
    return starts


def _validate_retained_coverage(clip_id, number, shot, observed, asset, cuts):
    expected = []
    for cut in cuts.values():
        if cut["source"] in {asset["id"], asset["path"]}:
            for item in observed:
                start = max(cut["in_seconds"], item["in_seconds"])
                end = min(cut["out_seconds"], item["out_seconds"])
                if start < end:
                    expected.append((cut["id"], start, end))
    actual = [(span["cut_id"], span["source_in_seconds"], span["source_out_seconds"])
              for span in shot["retained_ranges"]]
    if len(expected) != len(actual) or any(
        cut_a != cut_b or not isclose(start_a, start_b, abs_tol=1e-6)
        or not isclose(end_a, end_b, abs_tol=1e-6)
        for (cut_a, start_a, end_a), (cut_b, start_b, end_b) in zip(sorted(expected), sorted(actual))
    ):
        raise ValueError(f"Retained coverage for {clip_id}/{number} does not match the edit cuts")
