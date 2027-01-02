"""Deterministic Blender assembly and rendering for production 3D worlds."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from tools.base_tool import (
    BaseTool,
    Determinism,
    ExecutionMode,
    ResourceProfile,
    ToolResult,
    ToolRuntime,
    ToolStability,
    ToolStatus,
    ToolTier,
)
from tools.graphics._stage import STAGE_MODE, STAGE_RULE, STAGE_SPEC, render_stage

_REPO_ROOT = Path(__file__).resolve().parents[2]
_PORTABLE_BLENDER = (
    _REPO_ROOT / ".runtime" / "blender" / "blender-4.5.10-windows-x64" / "blender.exe"
)
_SUNBIRD = _REPO_ROOT / "examples" / "sunbird"
_RUNTIME_SCRIPT = Path(__file__).resolve().parent / "templates" / "blender-world-runtime.py"
_PREVIS_SCRIPT = _RUNTIME_SCRIPT.with_name("blender-previs-library.py")


def find_blender() -> Path | None:
    configured = os.environ.get("BLENDER_PATH")
    if configured and Path(configured).is_file():
        return Path(configured).resolve()
    if _PORTABLE_BLENDER.is_file():
        return _PORTABLE_BLENDER.resolve()
    discovered = shutil.which("blender")
    return Path(discovered).resolve() if discovered else None


def first_missing_frame(output_prefix: str | Path, start_frame: int, end_frame: int) -> int | None:
    """Return the first missing PNG in a contiguous Blender image sequence."""
    prefix = Path(output_prefix).expanduser().resolve()
    for frame in range(start_frame, end_frame + 1):
        candidate = prefix.parent / f"{prefix.name}{frame:04d}.png"
        if not candidate.is_file():
            return frame
    return None


class BlenderWorld(BaseTool):
    name = "blender_world"
    version = "0.7.0"
    tier = ToolTier.GENERATE
    capability = "3d_world_rendering"
    provider = "blender"
    stability = ToolStability.BETA
    execution_mode = ExecutionMode.SYNC
    determinism = Determinism.SEEDED
    runtime = ToolRuntime.LOCAL_GPU
    dependencies: list[str] = []
    install_instructions = (
        "Install Blender 4.5 LTS, set BLENDER_PATH, or place the portable runtime at "
        ".runtime/blender/blender-4.5.10-windows-x64/blender.exe. "
        "For render_sunbird, use Blender 5.3 and install examples/sunbird/requirements.txt."
    )
    agent_skills = [
        "3d-asset-generation", "threejs-world-generation", "threejs-loaders", "threejs-materials",
        "threejs-textures", "threejs-lighting", "threejs-postprocessing",
    ]
    capabilities = [
        "gltf_glb_scene_assembly", "procedural_terrain", "linked_asset_scatter",
        "pbr_materials", "eevee_next_render", "camera_flythrough", "blend_project_export",
        "asset_unit_normalization", "bounding_box_ground_contact", "semantic_scatter_exclusions",
        "terrain_following_ribbons", "visibility_windows", "title_safe_final_hold",
        "saved_camera_view_rendering", "previs_asset_library", "sunbird_2_5d", "shared_stage_continuity",
    ]
    supports = {
        "glb": True,
        "gltf": True,
        "pbr": True,
        "linked_instances": True,
        "still": True,
        "animation": True,
        "transparent_background": True,
    }
    best_for = [
        "Production-quality world assembly from many generated and licensed assets",
        "Dense terrain, lighting, material, camera, and contact-shadow work",
        "Rendering a final image sequence for governed video composition",
        "Auditing and rendering multiple camera cuts on one saved Blender stage",
        "Reproducing the fixed Sunbird 2.5D scene with render_sunbird",
    ]
    not_good_for = ["Interactive browser delivery", "Text-to-mesh generation"]
    input_schema = {
        "type": "object",
        "required": ["operation"],
        "properties": {
            "operation": {"type": "string", "enum": [
                "doctor", "build", "render_still", "render_animation", "render_camera_view",
                "build_previs_library", "render_sunbird", "render_stage",
            ]},
            "stage_spec": STAGE_SPEC,
            "stage_mode": STAGE_MODE,
            "world_spec": {"type": "object"},
            "output_path": {"type": "string"},
            "blend_path": {"type": "string"},
            "camera_name": {"type": "string", "minLength": 1},
            "width": {"type": "integer", "minimum": 320, "maximum": 7680, "default": 1920},
            "height": {"type": "integer", "minimum": 240, "maximum": 4320, "default": 1080},
            "samples": {"type": "integer", "minimum": 1, "maximum": 256, "default": 32},
            "fps": {"type": "integer", "minimum": 1, "maximum": 120, "default": 30},
            "duration_seconds": {"type": "number", "minimum": 1, "maximum": 600, "default": 60},
            "start_frame": {"type": "integer", "minimum": 1},
            "end_frame": {"type": "integer", "minimum": 1},
            "frame": {"type": "integer", "minimum": 1},
            "device": {"type": "string", "enum": ["cpu", "metal"]},
            "resume": {"type": "boolean", "default": False},
        },
        "allOf": [
            STAGE_RULE,
            {
                "if": {"properties": {"operation": {"const": "render_camera_view"}}},
                "then": {"required": ["blend_path", "camera_name", "output_path"]},
            },
            {
                "if": {"properties": {"operation": {"const": "build_previs_library"}}},
                "then": {"required": ["output_path"]},
            },
            {
                "if": {"properties": {"operation": {"const": "render_sunbird"}}},
                "then": {
                    "required": ["output_path"],
                    "properties": {
                        "output_path": {"minLength": 1},
                        "frame": {"maximum": 480},
                    },
                },
            },
        ],
    }
    output_schema = {"type": "object"}
    artifact_schema = {"artifact": "3d_world"}
    resource_profile = ResourceProfile(cpu_cores=8, ram_mb=8192, vram_mb=6000, disk_mb=20000)
    idempotency_key_fields = [
        "operation", "stage_spec", "stage_mode", "resume", "world_spec", "width", "height", "samples", "fps",
        "duration_seconds", "blend_path", "camera_name", "frame", "output_path", "device",
    ]
    side_effects = ["writes a .blend project", "may render an image, PNG sequence or MP4"]
    user_visible_verification = [
        "Review global, regional, and walk-height stills before an animation render",
        "Check imported mesh scale, ground contact, texture color space, shadowing, and camera clearance",
    ]
    quality_score = 0.94

    def get_status(self) -> ToolStatus:
        return ToolStatus.AVAILABLE if find_blender() and _RUNTIME_SCRIPT.is_file() else ToolStatus.UNAVAILABLE

    def estimate_runtime(self, inputs: dict[str, Any]) -> float:
        if inputs.get("operation") == "render_sunbird":
            return 30.0 if "frame" in inputs else 600.0
        if inputs.get("operation") == "render_animation":
            return float(inputs.get("duration_seconds", 60)) * float(inputs.get("fps", 30)) * 2.0
        return 30.0

    def execute(self, inputs: dict[str, Any]) -> ToolResult:
        blender = find_blender()
        if not blender:
            return ToolResult(success=False, error="Blender not found. " + self.install_instructions)
        operation = str(inputs.get("operation") or "")
        if operation == "doctor":
            process = subprocess.run(
                [str(blender), "--background", "--python-expr", "import bpy; print('OPENMONTAGE_BLENDER=' + bpy.app.version_string)"],
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
            )
            ok = process.returncode == 0 and "OPENMONTAGE_BLENDER=" in process.stdout
            return ToolResult(
                success=ok,
                data={"blender_path": str(blender), "version_line": next((line for line in process.stdout.splitlines() if line.startswith("OPENMONTAGE_BLENDER=")), "")},
                error=None if ok else (process.stderr or process.stdout)[-1000:],
                model="blender-4.5-lts",
            )

        if operation == "render_stage":
            return render_stage(blender, inputs, self.input_schema)
        if operation == "render_sunbird":
            return self._render_sunbird(blender, inputs)
        if operation == "render_camera_view":
            return self._render_camera_view(blender, inputs)
        if operation == "build_previs_library":
            return self._build_previs_library(blender, inputs)

        if operation not in {"build", "render_still", "render_animation"}:
            return ToolResult(success=False, error=f"Unknown operation: {operation}")
        if not isinstance(inputs.get("world_spec"), dict):
            return ToolResult(success=False, error="world_spec is required")
        output_raw = inputs.get("output_path")
        if operation != "build" and not output_raw:
            return ToolResult(success=False, error="output_path is required for rendering")
        blend_raw = inputs.get("blend_path") or (
            str(Path(str(output_raw)).with_suffix(".blend")) if output_raw else "blender-world.blend"
        )
        blend_path = Path(str(blend_raw)).expanduser().resolve()
        blend_path.parent.mkdir(parents=True, exist_ok=True)
        spec_path = blend_path.with_suffix(".world.json")
        spec_path.write_text(json.dumps(inputs["world_spec"], indent=2), encoding="utf-8")

        command = [
            str(blender), "--background", "--python", str(_RUNTIME_SCRIPT), "--",
            "--operation", operation,
            "--spec", str(spec_path),
            "--blend", str(blend_path),
            "--width", str(int(inputs.get("width", 1920))),
            "--height", str(int(inputs.get("height", 1080))),
            "--samples", str(int(inputs.get("samples", 32))),
            "--fps", str(int(inputs.get("fps", 30))),
            "--duration", str(float(inputs.get("duration_seconds", 60))),
        ]
        requested_start = int(inputs.get("start_frame", 1))
        requested_end = int(inputs.get("end_frame") or round(
            float(inputs.get("duration_seconds", 60)) * int(inputs.get("fps", 30))
        ))
        effective_start = requested_start
        if operation == "render_animation" and inputs.get("resume"):
            if not output_raw:
                return ToolResult(success=False, error="output_path is required to resume a render")
            missing = first_missing_frame(output_raw, requested_start, requested_end)
            if missing is None:
                return ToolResult(
                    success=True,
                    data={
                        "blender_path": str(blender),
                        "blend_path": str(blend_path),
                        "output": str(output_raw),
                        "already_complete": True,
                        "start_frame": requested_start,
                        "end_frame": requested_end,
                    },
                    model="blender-4.5-lts-eevee-next",
                )
            effective_start = missing
        if inputs.get("start_frame") is not None or operation == "render_animation":
            command.extend(["--start-frame", str(effective_start)])
        if inputs.get("end_frame") is not None or operation == "render_animation":
            command.extend(["--end-frame", str(requested_end)])
        if inputs.get("frame") is not None:
            command.extend(["--frame", str(int(inputs["frame"]))])
        if output_raw:
            command.extend(["--output", str(Path(str(output_raw)).expanduser().resolve())])

        started = time.time()
        try:
            process = subprocess.run(
                command, capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=max(120, int(self.estimate_runtime(inputs) * 2.5)),
            )
        except Exception as exc:
            return ToolResult(success=False, error=f"Blender invocation failed: {exc}")
        if process.returncode != 0:
            return ToolResult(success=False, error="Blender world build failed: " + (process.stderr or process.stdout)[-3000:])

        artifacts = [str(spec_path), str(blend_path)]
        if output_raw:
            output = Path(str(output_raw)).expanduser().resolve()
            if output.exists():
                artifacts.append(str(output))
        report_path = blend_path.with_suffix(".report.json")
        if report_path.exists():
            artifacts.append(str(report_path))
        return ToolResult(
            success=True,
            data={
                "blender_path": str(blender),
                "blend_path": str(blend_path),
                "output": str(output_raw or ""),
                "report": str(report_path),
                "start_frame": effective_start if operation == "render_animation" else None,
                "end_frame": requested_end if operation == "render_animation" else None,
                "resumed": bool(operation == "render_animation" and inputs.get("resume") and effective_start > requested_start),
            },
            artifacts=artifacts,
            duration_seconds=round(time.time() - started, 2),
            seed=inputs["world_spec"].get("seed"),
            model="blender-4.5-lts-eevee-next",
        )

    def _render_sunbird(self, blender: Path, inputs: dict[str, Any]) -> ToolResult:
        """Run the fixed Sunbird scene in a fresh directory, keeping the editable blend."""
        extra = inputs.keys() - {"operation", "output_path", "frame", "device"}
        if extra:
            return ToolResult(success=False, error=f"Unsupported Sunbird inputs: {sorted(extra)}")
        path = inputs.get("output_path")
        if not isinstance(path, str) or not path.strip():
            return ToolResult(success=False, error="output_path must be a new directory")
        frame = inputs.get("frame")
        if "frame" in inputs and (type(frame) is not int or not 1 <= frame <= 480):
            return ToolResult(success=False, error="frame must be an integer from 1 to 480")
        device = inputs.get("device", "cpu")
        if device not in ("cpu", "metal"):
            return ToolResult(success=False, error="device must be cpu or metal")
        if frame is None and not (shutil.which("ffmpeg") and shutil.which("bash")):
            return ToolResult(success=False, error="Sunbird video requires FFmpeg and Bash")

        directory = Path(path).expanduser().resolve()
        blend = directory / "Sunbird-60.blend"
        base = [str(blender), "-b", "--factory-startup", "--python-exit-code", "1"]
        render = [*base, blend.name, "-P", str(_SUNBIRD / "render60.py")]
        if device == "metal":
            render.extend(["-P", str(_SUNBIRD / "metal.py")])
        render.extend(["-f", str(frame)] if frame is not None else ["-a"])
        commands = [
            [*base, "-P", str(_SUNBIRD / "build.py")],
            [*base, "Sunbird.blend", "-P", str(_SUNBIRD / "double.py")],
            render,
            [sys.executable, str(_SUNBIRD / "finish60.py"), str(frame or 1), str(frame or 480)],
        ]
        if frame is None:
            commands.append(["bash", str(_SUNBIRD / "encode60.sh")])
            output = directory / "renders" / "Sunbird-60.mp4"
        else:
            output = directory / "finished60" / f"f{frame:04d}.png"

        started = time.monotonic()
        try:
            subprocess.run(
                [sys.executable, "-c", "import cv2, numpy, OpenEXR"],
                check=True, capture_output=True, timeout=30,
            )
            directory.mkdir(parents=True, exist_ok=False)
            for command in commands:
                subprocess.run(
                    command, cwd=directory, check=True, capture_output=True,
                    timeout=3600,
                )
        except FileExistsError:
            return ToolResult(success=False, error=f"Directory already exists: {directory}")
        except subprocess.CalledProcessError as exc:
            if exc.cmd[0] == sys.executable and exc.cmd[1] == "-c":
                return ToolResult(success=False, error="Install examples/sunbird/requirements.txt")
            detail = (exc.stderr or exc.stdout).decode(errors="replace")[-1500:]
            return ToolResult(success=False, error=f"Sunbird failed: {detail}")
        except (OSError, subprocess.TimeoutExpired) as exc:
            return ToolResult(success=False, error=f"Sunbird failed: {exc}")
        if not output.is_file() or not blend.is_file():
            return ToolResult(success=False, error="Sunbird output or editable scene is missing")
        return ToolResult(
            success=True,
            data={"output": str(output), "blend_path": str(blend), "frame": frame, "device": device},
            artifacts=[str(output), str(blend)],
            duration_seconds=time.monotonic() - started,
            model="blender-5.3-cycles",
            seed=84,
        )

    def _build_previs_library(self, blender: Path, inputs: dict[str, Any]) -> ToolResult:
        output_path = Path(inputs.get("output_path") or "").expanduser().resolve()
        if output_path.suffix.lower() != ".blend":
            return ToolResult(success=False, error="output_path must point to a new .blend file")
        if output_path.exists():
            return ToolResult(success=False, error="Previs library already exists. Reuse it or choose a new path.")

        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=output_path.parent) as temp_dir:
                generated = Path(temp_dir) / "library.blend"
                process = subprocess.run(
                    [str(blender), "--background", "--factory-startup", "--disable-autoexec",
                     "--python-exit-code", "1", "--python", str(_PREVIS_SCRIPT), "--", str(generated)],
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
                )
                if process.returncode != 0 or not generated.is_file():
                    error = (process.stderr or process.stdout)[-2000:]
                    return ToolResult(success=False, error=f"Blender did not save the previs library: {error}")
                os.link(generated, output_path)
        except FileExistsError:
            return ToolResult(success=False, error="Previs library already exists. Reuse it or choose a new path.")
        except (OSError, subprocess.TimeoutExpired) as exc:
            return ToolResult(success=False, error=f"Blender previs library failed: {exc}")

        return ToolResult(success=True, data={"output": str(output_path)}, artifacts=[str(output_path)])

    def _render_camera_view(self, blender: Path, inputs: dict[str, Any]) -> ToolResult:
        """Render a named camera from a saved scene, preserving the source file."""
        blend_path = Path(inputs.get("blend_path") or "").expanduser().resolve()
        if blend_path.suffix.lower() != ".blend" or not blend_path.is_file():
            return ToolResult(success=False, error="blend_path must point to an existing .blend file")
        output_path = Path(inputs.get("output_path") or "").expanduser().resolve()
        if output_path.suffix.lower() != ".png":
            return ToolResult(success=False, error="output_path must point to a .png file")
        camera_name = inputs.get("camera_name")
        if not camera_name:
            return ToolResult(success=False, error="camera_name is required for render_camera_view")

        started = time.monotonic()
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=output_path.parent) as temp_dir:
                temp_output = Path(temp_dir) / "view.png"
                command = [
                    str(blender), "--background", "--disable-autoexec", str(blend_path),
                    "--python-exit-code", "1", "--python", str(_RUNTIME_SCRIPT), "--",
                    "--operation", "render_camera_view", f"--camera={camera_name}",
                    "--output", str(temp_output),
                ]
                for setting in ("frame", "width", "height"):
                    if inputs.get(setting) is not None:
                        command.extend([f"--{setting}", str(inputs[setting])])

                process = subprocess.run(
                    command, capture_output=True, text=True, encoding="utf-8",
                    errors="replace", timeout=120,
                )
                if process.returncode != 0:
                    error = process.stderr or process.stdout
                    return ToolResult(success=False, error=f"Blender camera view failed: {error[-2000:]}")
                if not temp_output.is_file():
                    return ToolResult(success=False, error="Blender did not produce the camera PNG")
                temp_output.replace(output_path)
        except (OSError, subprocess.TimeoutExpired) as exc:
            return ToolResult(success=False, error=f"Blender camera view failed: {exc}")

        return ToolResult(
            success=True,
            data={"output": str(output_path), "blend_path": str(blend_path), "camera_name": camera_name},
            artifacts=[str(output_path)],
            duration_seconds=round(time.monotonic() - started, 2),
        )
