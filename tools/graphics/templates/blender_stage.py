"""Evaluate one saved Blender stage on its native frame clock.

The plan uses object names, in the active scene, as stable IDs. A motion window
includes both ends and authorizes changes *into* each of those frames.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

CHANNELS = ("location", "rotation", "scale")
TOLERANCE = 1e-5


def camera_cuts(markers, first, last):
    """Resolve the camera already active at the start and subsequent cuts."""
    by_frame = {}
    for frame, camera in markers:
        if frame > last:
            continue
        if frame in by_frame:
            raise ValueError(f"Two camera markers at frame {frame}")
        by_frame[frame] = camera
    prior = [f for f in by_frame if f <= first]
    if not prior:
        raise ValueError(f"Bind a camera marker at or before frame {first}")
    starts = [first] + sorted(f for f in by_frame if f > first)
    by_frame[first] = by_frame[max(prior)]
    return [
        {"camera": by_frame[f], "start": f, "end": stop - 1}
        for f, stop in zip(starts, starts[1:] + [last + 1])
    ]


def preview_frames(cuts, extras):
    frames = set(extras)
    for shot in cuts:
        a, b = shot["start"], shot["end"]
        frames.update([a, (a + b) // 2, b])
    if min(frames) < cuts[0]["start"] or max(frames) > cuts[-1]["end"]:
        raise ValueError("Review frame outside the scene timeline")
    return sorted(frames)


def motion_windows(spec, first, last):
    windows = {name: [] for name in spec["anchors"]}
    for event in spec.get("motions", []):
        if not first <= event["start"] <= event["end"] <= last:
            raise ValueError(f"Invalid motion range {event['start']}..{event['end']}")
        for name in event["objects"]:
            if name not in windows:
                raise ValueError(f"Motion for undeclared anchor {name}")
            windows[name].append(event)
    return windows


def check_pose(name, frame, pose, reference, events):
    """Compare to the last authorized pose so sub-threshold drift accumulates."""
    for channel, values in zip(CHANNELS, pose, strict=True):
        if not all(math.isfinite(v) for v in values):
            raise ValueError(f"{name}: nonfinite {channel} at frame {frame}")
        if channel not in reference or any(
            e["start"] <= frame <= e["end"] and channel in e["channels"] for e in events
        ):
            reference[channel] = values
        elif (
            max(abs(a - b) for a, b in zip(reference[channel], values, strict=True))
            > TOLERANCE
        ):
            raise ValueError(f"{name}: unexpected world {channel} at frame {frame}")


def audit(scene, spec, output):
    """Check evaluated world transforms, including constraints and parents."""
    import bpy

    first, last = scene.frame_start, scene.frame_end
    cuts = camera_cuts(
        [(m.frame, m.camera.name) for m in scene.timeline_markers if m.camera],
        first,
        last,
    )
    frames = preview_frames(cuts, spec.get("review_frames", []))
    windows = motion_windows(spec, first, last)
    tracks = spec.get("tracks", [])
    names = set(windows).union(tracks, (s["camera"] for s in cuts))
    missing = names - set(scene.objects.keys())
    if missing:
        raise ValueError(f"Missing stage objects: {sorted(missing)}")
    objects = {name: scene.objects[name] for name in names}
    refs = {name: {} for name in windows}
    with (output / "poses.jsonl").open("w", encoding="utf-8") as stream:
        for shot in cuts:
            cam = objects[shot["camera"]]
            for f in range(shot["start"], shot["end"] + 1):
                scene.frame_set(f)
                if scene.camera != cam:
                    raise ValueError(f"Camera binding mismatch at frame {f}")
                graph = bpy.context.evaluated_depsgraph_get()
                for name, events in windows.items():
                    obj = objects[name].evaluated_get(graph)
                    if obj.hide_render:
                        raise ValueError(f"{name} hidden at frame {f}")
                    matrix = obj.matrix_world
                    loc, _quat, scale = matrix.decompose()
                    if min(abs(s) for s in scale) < 1e-8:
                        raise ValueError(f"{name} collapsed at frame {f}")
                    # Normalized columns preserve shear and avoid quaternion sign ambiguity.
                    basis = matrix.to_3x3().normalized()
                    pose = (
                        tuple(loc),
                        tuple(x for row in basis for x in row),
                        tuple(scale),
                    )
                    check_pose(name, f, pose, refs[name], events)
                if tracks:
                    camera = cam.evaluated_get(graph)
                    view = camera.matrix_world.normalized().inverted()
                    render = scene.render
                    projection = camera.calc_matrix_camera(
                        graph,
                        x=render.resolution_x,
                        y=render.resolution_y,
                        scale_x=render.pixel_aspect_x,
                        scale_y=render.pixel_aspect_y,
                    )

                    def rows(m):
                        return [list(r) for r in m]

                    data = {
                        n: rows(view @ objects[n].evaluated_get(graph).matrix_world)
                        for n in tracks
                    }
                    record = {
                        "frame": f,
                        "camera": cam.name,
                        "projection": rows(projection),
                        "camera_space": data,
                    }
                    stream.write(json.dumps(record, allow_nan=False) + "\n")
    return {
        "cuts": cuts,
        "preview_frames": frames,
        "checked_frames": last - first + 1,
        "fps": scene.render.fps / scene.render.fps_base,
        "anchors": list(windows),
    }


def main():
    import bpy

    job = json.loads(
        Path(sys.argv[sys.argv.index("--") + 1]).read_text(encoding="utf-8")
    )
    output = Path(job["output"])
    scene = bpy.context.scene
    render = scene.render
    editor = scene.sequence_editor
    strips = getattr(editor, "strips", getattr(editor, "sequences", ()))
    if render.use_border or render.use_multiview or len(strips):
        raise ValueError("Use a single full-frame stage without a video sequencer")
    render.use_compositing = False
    render.use_sequencer = False
    render.use_persistent_data = True
    for axis, field in (("x", "width"), ("y", "height")):
        if field in job:
            setattr(render, "resolution_" + axis, job[field])
    render.resolution_percentage = 100
    if "samples" in job:
        if render.engine != "CYCLES":
            raise ValueError("The samples override requires Cycles")
        scene.cycles.samples = job["samples"]
    if "device" in job:
        if render.engine != "CYCLES":
            raise ValueError("The device override requires Cycles")
        scene.cycles.device = "CPU"
        if job["device"] == "metal":
            prefs = bpy.context.preferences.addons["cycles"].preferences
            prefs.compute_device_type = "METAL"
            prefs.refresh_devices()
            for device in prefs.devices:
                device.use = device.type == "METAL"
            if not any(d.use for d in prefs.devices):
                raise ValueError("No Metal device found")
            scene.cycles.device = "GPU"
    report = audit(scene, job["stage_spec"], output)
    report.update(
        width=render.resolution_x, height=render.resolution_y, mode=job["stage_mode"]
    )
    frames = []
    if report["mode"] == "preview":
        frames = report["preview_frames"]
    elif report["mode"] == "render":
        frames = range(scene.frame_start, scene.frame_end + 1)
    if hasattr(render.image_settings, "media_type"):
        render.image_settings.media_type = "IMAGE"
    render.image_settings.file_format = "PNG"
    render.image_settings.color_mode = "RGBA" if render.film_transparent else "RGB"
    render.image_settings.color_depth = "8"
    render.use_file_extension = True
    render.use_overwrite = True
    reused = 0
    for f in frames:
        path = output / f"f{f:04d}.png"
        checksum = path.with_suffix(".sha256")
        if (
            job.get("resume")
            and path.is_file()
            and checksum.is_file()
            and hashlib.sha256(path.read_bytes()).hexdigest()
            == checksum.read_bytes().decode("ascii", errors="replace")
        ):
            reused += 1
            continue
        scene.frame_set(f)
        pending = output / "pending.png"
        pending.unlink(missing_ok=True)
        render.filepath = str(pending)
        result = bpy.ops.render.render(write_still=True)
        if "FINISHED" not in result or not pending.is_file():
            raise RuntimeError(f"Render failed at frame {f}")
        pending.replace(path)
        checksum.write_text(
            hashlib.sha256(path.read_bytes()).hexdigest(), encoding="ascii"
        )
    report.update(rendered=len(frames) - reused, reused=reused)
    (output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
