"""Host-side job boundary for saved multi-camera stages."""

from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
import time
from pathlib import Path

from jsonschema import ValidationError, validate

from tools.base_tool import ToolResult

WORKER = Path(__file__).with_name("templates") / "blender_stage.py"
NAMES = {
    "type": "array",
    "items": {"type": "string", "minLength": 1},
    "uniqueItems": True,
}
STAGE_SPEC = {
    "type": "object",
    "required": ["anchors"],
    "additionalProperties": False,
    "properties": {
        "anchors": {**NAMES, "minItems": 1},
        "tracks": NAMES,
        "review_frames": {
            "type": "array",
            "items": {"type": "integer", "minimum": 1},
            "uniqueItems": True,
        },
        "motions": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["objects", "start", "end", "channels"],
                "additionalProperties": False,
                "properties": {
                    "objects": {**NAMES, "minItems": 1},
                    "start": {"type": "integer", "minimum": 1},
                    "end": {"type": "integer", "minimum": 1},
                    "channels": {
                        "type": "array",
                        "items": {"enum": ["location", "rotation", "scale"]},
                        "uniqueItems": True,
                        "minItems": 1,
                    },
                },
            },
        },
    },
}
STAGE_MODE = {"enum": ["audit", "preview", "render"], "default": "preview"}
STAGE_FIELDS = {
    "operation",
    "stage_spec",
    "stage_mode",
    "output_path",
    "blend_path",
    "width",
    "height",
    "samples",
    "resume",
    "device",
}
STAGE_RULE = {
    "if": {"properties": {"operation": {"const": "render_stage"}}},
    "then": {
        "required": ["stage_spec", "blend_path", "output_path"],
        "properties": {"output_path": {"minLength": 1}, "blend_path": {"minLength": 1}},
        "propertyNames": {"enum": sorted(STAGE_FIELDS)},
    },
    "else": {
        "not": {"anyOf": [{"required": ["stage_spec"]}, {"required": ["stage_mode"]}]}
    },
}


def identity(source, job, blender):
    """The review selection does not change pixels, so full renders can reuse previews."""
    config = {
        k: v for k, v in job.items() if k in ("width", "height", "samples", "device")
    }
    config.update(
        source=str(source), executable=str(blender), mtime=blender.stat().st_mtime_ns
    )
    digest = hashlib.sha256(json.dumps(config, sort_keys=True).encode())
    digest.update(WORKER.read_bytes())
    with source.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def render_stage(blender, inputs, schema):
    start = time.monotonic()
    try:
        validate(inputs, schema)
        source = Path(inputs["blend_path"]).expanduser().resolve()
        if source.suffix.lower() != ".blend" or not source.is_file():
            raise ValueError("blend_path must be a saved .blend file")
        output = Path(inputs["output_path"]).expanduser().resolve()
        output.mkdir(parents=True, exist_ok=True)
        stamp = output / "stage.sha256"
        key = identity(source, inputs, blender)
        if any(output.iterdir()):
            if (
                not inputs.get("resume")
                or not stamp.is_file()
                or stamp.read_text().strip() != key
            ):
                raise ValueError(
                    "Use a fresh output directory or resume the same stage and render settings"
                )
            if any(p.is_symlink() for p in output.iterdir()):
                raise ValueError("Stage output directory contains symlinks")
        else:
            stamp.write_text(key, encoding="ascii")
        job = dict(
            inputs, output=str(output), stage_mode=inputs.get("stage_mode", "preview")
        )
        report = output / "report.json"
        report.unlink(missing_ok=True)
        with tempfile.TemporaryDirectory() as d:
            config = Path(d) / "job.json"
            config.write_text(json.dumps(job), encoding="utf-8")
            log = output / "blender.log"
            command = [
                str(blender),
                "--background",
                "--factory-startup",
                "--disable-autoexec",
                str(source),
                "--python-exit-code",
                "1",
                "--python",
                str(WORKER),
                "--",
                str(config),
            ]
            with log.open("wb") as stream:
                process = subprocess.run(
                    command,
                    check=False,
                    stdout=stream,
                    stderr=subprocess.STDOUT,
                    timeout=14400,
                )
            if process.returncode != 0 or not report.is_file():
                with log.open("rb") as stream:
                    stream.seek(max(0, log.stat().st_size - 1800))
                    raise ValueError(
                        stream.read().decode("utf-8", errors="replace")
                        or "Missing stage report"
                    )
        data = json.loads(report.read_text(encoding="utf-8"))
        artifacts = [str(report)]
        if job["stage_spec"].get("tracks"):
            artifacts.append(str(output / "poses.jsonl"))
        if job["stage_mode"] == "preview":
            artifacts.extend(
                str(output / f"f{i:04d}.png") for i in data["preview_frames"]
            )
        elif job["stage_mode"] == "render":
            artifacts.append(str(output))
        return ToolResult(
            success=True,
            data=dict(data, output=str(output), blend_path=str(source)),
            artifacts=artifacts,
            duration_seconds=time.monotonic() - start,
        )
    except (ValidationError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
        return ToolResult(success=False, error=f"Stage failed: {exc}")
