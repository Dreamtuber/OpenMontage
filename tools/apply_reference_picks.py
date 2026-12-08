#!/usr/bin/env python3
"""Apply user-edited reference picks from the Node & Reference Picker UI back into checkpoint.json.

Closes the handoff loop between browser review and video generation:
- Validates provider slot quotas (default Seedance 2.5 Flash: <=10 images, <=5 videos, <=5 audios).
- Flags missing/ungenerated assets so submission stays blocked until all wired files exist.
- Detects @Image/@Video/@Audio slot shifts vs existing clip.inputs and sets prompt_rebind_required.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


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


def apply_picks(
    checkpoint: dict[str, Any],
    picks_payload: dict[str, Any],
    *,
    max_images: int = 10,
    max_videos: int = 5,
    max_audios: int = 5,
    allow_over_quota: bool = False,
) -> tuple[dict[str, Any], dict[str, Any]]:
    picks_by_clip = {c["clip_id"]: c for c in picks_payload.get("clips", [])}
    report: dict[str, Any] = {
        "updated_clips": [],
        "quota_errors": [],
        "missing_assets": [],
        "rebind_required_clips": [],
    }

    for clip in checkpoint.get("clips", []):
        clip_id = clip.get("id")
        if clip_id not in picks_by_clip:
            continue

        pick_entry = picks_by_clip[clip_id]
        ordered = assign_slots(pick_entry.get("references", []))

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

        old_slots = {inp["asset_id"]: inp["slot"] for inp in clip.get("inputs", [])}
        new_slots = {r["asset_id"]: r["slot"] for r in ordered}
        slot_changes = []
        for asset_id, old_slot in old_slots.items():
            new_slot = new_slots.get(asset_id)
            if new_slot != old_slot:
                slot_changes.append(
                    {"asset_id": asset_id, "old_slot": old_slot, "new_slot": new_slot or "removed"}
                )

        missing = [
            r["asset_id"]
            for r in ordered
            if r.get("status") == "missing" or not r.get("path")
        ]
        if missing:
            report["missing_assets"].append({"clip_id": clip_id, "asset_ids": missing})

        rebind_required = bool(slot_changes)
        if rebind_required:
            report["rebind_required_clips"].append(
                {"clip_id": clip_id, "slot_changes": slot_changes}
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
        clip["prompt_rebind_required"] = rebind_required
        clip["slot_changes"] = slot_changes
        report["updated_clips"].append(clip_id)

    if report["quota_errors"] and not allow_over_quota:
        return checkpoint, report

    if report["missing_assets"] or report["rebind_required_clips"]:
        checkpoint["submission_allowed"] = False

    checkpoint["reference_picks_handoff"] = {
        "applied_at": datetime.now(timezone.utc).isoformat(),
        "exported_at": picks_payload.get("exported_at"),
        "updated_clips": report["updated_clips"],
        "missing_assets": report["missing_assets"],
        "rebind_required_clips": report["rebind_required_clips"],
    }
    return checkpoint, report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Apply UI reference-picks.json back into checkpoint.json")
    parser.add_argument("checkpoint", type=Path, help="Path to checkpoint.json")
    parser.add_argument("picks", type=Path, help="Path to exported reference-picks.json")
    parser.add_argument("--output", type=Path, default=None, help="Optional output path (defaults to in-place)")
    parser.add_argument("--max-images", type=int, default=10)
    parser.add_argument("--max-videos", type=int, default=5)
    parser.add_argument("--max-audios", type=int, default=5)
    parser.add_argument("--allow-over-quota", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    checkpoint = json.loads(args.checkpoint.read_text(encoding="utf-8"))
    picks = json.loads(args.picks.read_text(encoding="utf-8"))

    updated, report = apply_picks(
        checkpoint,
        picks,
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
