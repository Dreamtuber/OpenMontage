#!/usr/bin/env python3
"""Apply user-edited reference picks back into checkpoint.json and enforce the Prompt Lock Gate.

Hard submission gate enforced by this tool:
1. QUOTA_EXCEEDED: images <= 10, videos <= 5, audios <= 5 (Seedance 2.5 Flash defaults).
2. MISSING_ASSET: every wired reference must have a path and exist on disk (when project_root is known).
3. UNAPPROVED_ASSET: wired assets must not be in needs_revision or awaiting_approval state.
4. STALE_PROMPT: active_refs_hash MUST match prompt_state.prompt_refs_hash.
5. USER_CONFIRM_REQUIRED: prompt_state.approved_by_user MUST be True and status == "approved".
6. EMPTY_PROMPT: prompt text must be non-empty.
7. PROMPT_TAMPERED: prompt_state.prompt_sha256 MUST match compute_text_hash(prompt_text).
8. NON_ENGLISH_PROMPT: model prompt must be strictly English (no Vietnamese diacritics).
9. INTERNAL_CODE_LEAK: prompt must not leak internal workflow headers or asset/camera codes.
10. INVALID_SLOT_REF: prompt must not reference @ImageN/@VideoN/@AudioN beyond wired counts.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

VN_DIACRITIC_RE = re.compile(
    r"[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]",
    re.IGNORECASE,
)

INTERNAL_CODE_RE = re.compile(
    r"(?:\b(?:REVIEW DRAFT|Hold submission|temporary order for review)\b"
    r"|\b(?:L-S\d+|L-T\d+|T-S\d+|P-C\d+|E-S\d+)\b"
    r"|\bM\d+[A-Z]?\b)"
)

SLOT_REF_RE = re.compile(r"@(Image|Video|Audio)(\d+)\b")

UNAPPROVED_STATUSES = {"needs_revision", "awaiting_approval"}


def assign_slots(refs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    img_i = vid_i = aud_i = 0
    ordered: list[dict[str, Any]] = []
    for ref in refs:
        kind = ref.get("kind", "image")
        if kind == "video":
            vid_i += 1
            slot = f"@Video{vid_i}"
        elif kind == "audio":
            aud_i += 1
            slot = f"@Audio{aud_i}"
        else:
            img_i += 1
            slot = f"@Image{img_i}"
        ordered.append({**ref, "slot": slot})
    return ordered


def compute_refs_hash(ordered_refs: list[dict[str, Any]]) -> str:
    """Canonical SHA-256 fingerprint (first 16 hex chars) of ordered wired references."""
    canonical = "\n".join(
        f"{r.get('slot', '')}|{r.get('asset_id', '')}|{r.get('path') or ''}"
        for r in ordered_refs
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def compute_text_hash(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()[:16]


def _resolve_fallback_refs(
    clip: dict[str, Any],
    checkpoint_refs: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    refs_catalog = checkpoint_refs or {}
    resolved: list[dict[str, Any]] = []
    for inp in clip.get("inputs", []):
        slot = str(inp.get("slot", ""))
        asset_id = inp.get("asset_id", "")
        meta = refs_catalog.get(asset_id) or {}
        if slot.startswith("@Video") or meta.get("kind") == "video":
            kind = "video"
        elif slot.startswith("@Audio") or meta.get("kind") == "audio":
            kind = "audio"
        else:
            kind = "image"
        resolved.append(
            {
                "slot": slot,
                "asset_id": asset_id,
                "kind": kind,
                "status": meta.get("status", "ready"),
                "path": inp.get("path") or meta.get("path") or "",
            }
        )
    return resolved


def validate_submission_gate(
    clip: dict[str, Any],
    *,
    checkpoint_refs: dict[str, Any] | None = None,
    project_root: Path | None = None,
    max_images: int = 10,
    max_videos: int = 5,
    max_audios: int = 5,
) -> dict[str, Any]:
    """Validate every hard gate before allowing a paid model submission."""
    raw_refs = clip.get("selected_references")
    if raw_refs is None:
        raw_refs = _resolve_fallback_refs(clip, checkpoint_refs)

    ordered = assign_slots(raw_refs)
    active_hash = compute_refs_hash(ordered)
    prompt_state = clip.get("prompt_state") or {}
    prompt_text = clip.get("prompt") or ""
    actual_prompt_hash = compute_text_hash(prompt_text)

    blockers: list[dict[str, str]] = []

    # 1. Quota check
    imgs = sum(1 for r in ordered if r.get("kind", "image") not in ("video", "audio"))
    vids = sum(1 for r in ordered if r.get("kind") == "video")
    auds = sum(1 for r in ordered if r.get("kind") == "audio")
    if imgs > max_images or vids > max_videos or auds > max_audios:
        blockers.append(
            {
                "code": "QUOTA_EXCEEDED",
                "message": (
                    f"Reference count ({imgs}I/{vids}V/{auds}A) exceeds limit "
                    f"({max_images}I/{max_videos}V/{max_audios}A)."
                ),
            }
        )

    # 2. Missing assets & on-disk verification
    missing: list[str] = []
    unapproved: list[str] = []
    for r in ordered:
        status = r.get("status")
        rel_path = r.get("path")
        if status == "missing" or not rel_path:
            missing.append(r["asset_id"])
            continue
        if status in UNAPPROVED_STATUSES:
            unapproved.append(f"{r['asset_id']} ({status})")
        if project_root is not None:
            p = Path(rel_path)
            full_path = p if p.is_absolute() else (project_root / p)
            if not full_path.is_file():
                missing.append(f"{r['asset_id']} (file not found: {rel_path})")

    if missing:
        blockers.append(
            {
                "code": "MISSING_ASSET",
                "message": f"Ungenerated or missing reference files: {', '.join(missing)}.",
            }
        )
    if unapproved:
        blockers.append(
            {
                "code": "UNAPPROVED_ASSET",
                "message": f"Unapproved references cannot be submitted: {', '.join(unapproved)}.",
            }
        )

    # 3. Empty prompt check
    if not prompt_text.strip():
        blockers.append(
            {
                "code": "EMPTY_PROMPT",
                "message": "Model prompt is empty; generate and confirm a valid English prompt first.",
            }
        )

    # 4. Stale prompt check (refs_hash binding)
    prompt_refs_hash = prompt_state.get("prompt_refs_hash")
    if not prompt_refs_hash or prompt_refs_hash != active_hash:
        blockers.append(
            {
                "code": "STALE_PROMPT",
                "message": (
                    f"Wired nodes changed (active_refs_hash={active_hash} != "
                    f"prompt_refs_hash={prompt_refs_hash or 'unset'}). "
                    "Regenerate the prompt before submission."
                ),
            }
        )

    # 5. Prompt tamper check (prompt_sha256 binding)
    recorded_prompt_hash = prompt_state.get("prompt_sha256")
    if not recorded_prompt_hash or recorded_prompt_hash != actual_prompt_hash:
        blockers.append(
            {
                "code": "PROMPT_TAMPERED",
                "message": (
                    f"Prompt text hash mismatch (actual={actual_prompt_hash} != "
                    f"recorded={recorded_prompt_hash or 'unset'}). Re-confirm the prompt."
                ),
            }
        )

    # 6. Explicit user confirmation check
    if not prompt_state.get("approved_by_user") or prompt_state.get("status") != "approved":
        blockers.append(
            {
                "code": "USER_CONFIRM_REQUIRED",
                "message": (
                    "Explicit user confirmation is required after prompt generation/regeneration "
                    f"(current status={prompt_state.get('status', 'unconfirmed')})."
                ),
            }
        )

    # 7. English-only prompt check
    if prompt_text and VN_DIACRITIC_RE.search(prompt_text):
        blockers.append(
            {
                "code": "NON_ENGLISH_PROMPT",
                "message": "Model prompt contains non-English Vietnamese diacritics; rewrite strictly in English.",
            }
        )

    # 8. Internal workflow/camera/asset code leak check
    leaked = sorted(set(INTERNAL_CODE_RE.findall(prompt_text)))
    if leaked:
        blockers.append(
            {
                "code": "INTERNAL_CODE_LEAK",
                "message": f"Model prompt leaks internal codes/headers: {', '.join(leaked)}.",
            }
        )

    # 9. Out-of-bounds slot reference check
    wired_counts = {"Image": imgs, "Video": vids, "Audio": auds}
    invalid_slots = sorted(
        {
            f"@{kind}{idx}"
            for kind, idx in SLOT_REF_RE.findall(prompt_text)
            if int(idx) < 1 or int(idx) > wired_counts[kind]
        }
    )
    if invalid_slots:
        blockers.append(
            {
                "code": "INVALID_SLOT_REF",
                "message": (
                    f"Prompt references unbound/out-of-range slots: {', '.join(invalid_slots)} "
                    f"(wired: {imgs}I/{vids}V/{auds}A)."
                ),
            }
        )

    return {
        "clip_id": clip.get("id"),
        "allowed": len(blockers) == 0,
        "active_refs_hash": active_hash,
        "prompt_refs_hash": prompt_refs_hash,
        "prompt_sha256": actual_prompt_hash,
        "blockers": blockers,
    }


def apply_picks(
    checkpoint: dict[str, Any],
    picks_payload: dict[str, Any],
    *,
    project_root: Path | None = None,
    max_images: int = 10,
    max_videos: int = 5,
    max_audios: int = 5,
    allow_over_quota: bool = False,
) -> tuple[dict[str, Any], dict[str, Any]]:
    picks_by_clip = {c["clip_id"]: c for c in picks_payload.get("clips", [])}
    checkpoint_refs = checkpoint.get("refs") or {}
    report: dict[str, Any] = {
        "updated_clips": [],
        "quota_errors": [],
        "missing_assets": [],
        "rebind_required_clips": [],
        "gate_results": [],
    }

    for clip in checkpoint.get("clips", []):
        clip_id = clip.get("id")
        if clip_id not in picks_by_clip:
            continue

        pick_entry = picks_by_clip[clip_id]
        ordered = assign_slots(pick_entry.get("references", []))
        active_hash = compute_refs_hash(ordered)

        imgs = sum(1 for r in ordered if r.get("kind", "image") not in ("video", "audio"))
        vids = sum(1 for r in ordered if r.get("kind") == "video")
        auds = sum(1 for r in ordered if r.get("kind") == "audio")

        if imgs > max_images or vids > max_videos or auds > max_audios:
            report["quota_errors"].append(
                {
                    "clip_id": clip_id,
                    "images": imgs,
                    "videos": vids,
                    "audios": auds,
                    "limits": {"images": max_images, "videos": max_videos, "audios": max_audios},
                }
            )

        prev_refs = clip.get("selected_references") or _resolve_fallback_refs(clip, checkpoint_refs)
        old_slots = {r["asset_id"]: r["slot"] for r in assign_slots(prev_refs)}
        new_slots = {r["asset_id"]: r["slot"] for r in ordered}
        slot_changes = []
        for asset_id in dict.fromkeys([*old_slots.keys(), *new_slots.keys()]):
            old_s = old_slots.get(asset_id)
            new_s = new_slots.get(asset_id)
            if old_s != new_s:
                slot_changes.append(
                    {
                        "asset_id": asset_id,
                        "old_slot": old_s or "added",
                        "new_slot": new_s or "removed",
                    }
                )

        missing = [
            r["asset_id"]
            for r in ordered
            if r.get("status") == "missing" or not r.get("path")
        ]
        if missing:
            report["missing_assets"].append({"clip_id": clip_id, "asset_ids": missing})

        incoming_prompt = (pick_entry.get("prompt") or "").strip()
        incoming_state = pick_entry.get("prompt_state") or {}
        if incoming_prompt:
            clip["prompt"] = incoming_prompt

        prompt_refs_hash = incoming_state.get("prompt_refs_hash")
        hashes_match = bool(prompt_refs_hash and prompt_refs_hash == active_hash and incoming_prompt)
        approved_by_user = bool(incoming_state.get("approved_by_user")) and hashes_match
        status = (
            "approved"
            if approved_by_user
            else ("awaiting_user_confirm" if hashes_match else "stale_needs_regen")
        )

        clip["selected_references"] = [
            {
                "slot": r["slot"],
                "asset_id": r["asset_id"],
                "label": r.get("label", ""),
                "kind": r.get("kind", "image"),
                "category": r.get("category", ""),
                "status": r.get("status", "unknown"),
                "path": r.get("path"),
                "picked_by": r.get("picked_by", "agent_default"),
            }
            for r in ordered
        ]
        clip["reference_selection_source"] = pick_entry.get("selection_source", "user_edited")
        clip["prompt_state"] = {
            "status": status,
            "active_refs_hash": active_hash,
            "prompt_refs_hash": prompt_refs_hash if incoming_prompt else None,
            "prompt_sha256": compute_text_hash(clip.get("prompt", "")),
            "approved_by_user": approved_by_user,
            "approved_at": incoming_state.get("approved_at") if approved_by_user else None,
        }
        clip["prompt_rebind_required"] = not (hashes_match and approved_by_user)
        clip["slot_changes"] = slot_changes

        gate = validate_submission_gate(
            clip,
            checkpoint_refs=checkpoint_refs,
            project_root=project_root,
            max_images=max_images,
            max_videos=max_videos,
            max_audios=max_audios,
        )
        report["gate_results"].append(gate)
        if clip["prompt_rebind_required"]:
            report["rebind_required_clips"].append(
                {"clip_id": clip_id, "slot_changes": slot_changes, "prompt_status": status}
            )
        report["updated_clips"].append(clip_id)

    if report["quota_errors"] and not allow_over_quota:
        return checkpoint, report

    if any(not g["allowed"] for g in report["gate_results"]):
        checkpoint["submission_allowed"] = False

    checkpoint["reference_picks_handoff"] = {
        "applied_at": datetime.now(timezone.utc).isoformat(),
        "exported_at": picks_payload.get("exported_at"),
        "updated_clips": report["updated_clips"],
        "missing_assets": report["missing_assets"],
        "rebind_required_clips": report["rebind_required_clips"],
        "gate_results": report["gate_results"],
    }
    return checkpoint, report


def _infer_project_root(checkpoint_path: Path) -> Path | None:
    for parent in checkpoint_path.resolve().parents:
        if (parent / "project.json").is_file() or (parent / "assets").is_dir():
            return parent
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Apply UI reference-picks.json into checkpoint.json and enforce Prompt Lock Gate"
    )
    parser.add_argument("checkpoint", type=Path, help="Path to checkpoint.json")
    parser.add_argument("picks", type=Path, nargs="?", help="Path to exported reference-picks.json")
    parser.add_argument(
        "--check-submission",
        metavar="CLIP_ID",
        help="Validate hard submission gate for one clip (or 'all')",
    )
    parser.add_argument("--project-root", type=Path, default=None, help="Project root for on-disk file verification")
    parser.add_argument("--skip-disk-check", action="store_true", help="Skip checking asset file existence on disk")
    parser.add_argument("--output", type=Path, default=None, help="Optional output path (defaults to in-place)")
    parser.add_argument("--max-images", type=int, default=10)
    parser.add_argument("--max-videos", type=int, default=5)
    parser.add_argument("--max-audios", type=int, default=5)
    parser.add_argument("--allow-over-quota", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    checkpoint = json.loads(args.checkpoint.read_text(encoding="utf-8"))
    project_root = None if args.skip_disk_check else (args.project_root or _infer_project_root(args.checkpoint))

    if args.check_submission:
        targets = (
            checkpoint.get("clips", [])
            if args.check_submission == "all"
            else [c for c in checkpoint.get("clips", []) if c.get("id") == args.check_submission]
        )
        if not targets:
            print(f"ERROR: clip '{args.check_submission}' not found.", file=sys.stderr)
            return 2
        results = [
            validate_submission_gate(
                c,
                checkpoint_refs=checkpoint.get("refs"),
                project_root=project_root,
                max_images=args.max_images,
                max_videos=args.max_videos,
                max_audios=args.max_audios,
            )
            for c in targets
        ]
        print(json.dumps({"results": results}, ensure_ascii=False, indent=2))
        return 0 if all(r["allowed"] for r in results) else 2

    if not args.picks:
        parser.error("picks JSON path is required unless --check-submission is specified.")

    picks = json.loads(args.picks.read_text(encoding="utf-8"))
    updated, report = apply_picks(
        checkpoint,
        picks,
        project_root=project_root,
        max_images=args.max_images,
        max_videos=args.max_videos,
        max_audios=args.max_audios,
        allow_over_quota=args.allow_over_quota,
    )

    print(json.dumps(report, ensure_ascii=False, indent=2))

    if report["quota_errors"] and not args.allow_over_quota:
        print("ERROR: Quota exceeded. Fix reference counts or pass --allow-over-quota.", file=sys.stderr)
        return 2

    if not args.dry_run:
        target = args.output or args.checkpoint
        target.write_text(json.dumps(updated, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
