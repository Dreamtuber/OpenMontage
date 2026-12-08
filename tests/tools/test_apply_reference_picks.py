"""Unit tests for tools/apply_reference_picks.py Prompt Lock Gate."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tools.apply_reference_picks import (
    apply_picks,
    assign_slots,
    compute_refs_hash,
    compute_text_hash,
    main,
    validate_submission_gate,
)


def _sample_refs(tmp: Path) -> list[dict]:
    img = tmp / "street.jpg"
    vid = tmp / "motion.mp4"
    aud = tmp / "voice.flac"
    img.write_bytes(b"img")
    vid.write_bytes(b"vid")
    aud.write_bytes(b"aud")
    return [
        {"asset_id": "street", "kind": "image", "status": "ready", "path": "street.jpg"},
        {"asset_id": "approach", "kind": "video", "status": "ready", "path": "motion.mp4"},
        {"asset_id": "voice-01", "kind": "audio", "status": "ready", "path": "voice.flac"},
    ]


class ApplyReferencePicksTests(unittest.TestCase):
    def test_assign_slots_handles_image_video_audio(self):
        ordered = assign_slots(
            [
                {"asset_id": "a", "kind": "image"},
                {"asset_id": "b", "kind": "video"},
                {"asset_id": "c", "kind": "audio"},
                {"asset_id": "d", "kind": "image"},
            ]
        )
        self.assertEqual([r["slot"] for r in ordered], ["@Image1", "@Video1", "@Audio1", "@Image2"])

    def test_valid_confirmed_clip_passes_gate(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            refs = assign_slots(_sample_refs(root))
            prompt = "Snowy night drama. Reference @Image1, @Video1, and @Audio1."
            clip = {
                "id": "clip-01",
                "prompt": prompt,
                "selected_references": refs,
                "prompt_state": {
                    "status": "approved",
                    "prompt_refs_hash": compute_refs_hash(refs),
                    "prompt_sha256": compute_text_hash(prompt),
                    "approved_by_user": True,
                },
            }
            gate = validate_submission_gate(clip, project_root=root)
            self.assertTrue(gate["allowed"], gate)
            self.assertEqual(gate["blockers"], [])

    def test_blocks_prompt_tampering_and_empty_prompt(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            refs = assign_slots(_sample_refs(root))
            orig = "Clean prompt using @Image1."
            clip = {
                "id": "clip-01",
                "prompt": "Silently modified prompt using @Image1.",
                "selected_references": refs,
                "prompt_state": {
                    "status": "approved",
                    "prompt_refs_hash": compute_refs_hash(refs),
                    "prompt_sha256": compute_text_hash(orig),
                    "approved_by_user": True,
                },
            }
            gate = validate_submission_gate(clip, project_root=root)
            self.assertFalse(gate["allowed"])
            self.assertIn("PROMPT_TAMPERED", [b["code"] for b in gate["blockers"]])

            clip["prompt"] = "   "
            clip["prompt_state"]["prompt_sha256"] = compute_text_hash("   ")
            gate_empty = validate_submission_gate(clip, project_root=root)
            self.assertFalse(gate_empty["allowed"])
            self.assertIn("EMPTY_PROMPT", [b["code"] for b in gate_empty["blockers"]])

    def test_blocks_missing_on_disk_and_unapproved_asset(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            refs = assign_slots(
                [
                    {"asset_id": "missing-file", "kind": "image", "status": "ready", "path": "nope.png"},
                    {"asset_id": "draft-sheet", "kind": "image", "status": "needs_revision", "path": "draft.png"},
                ]
            )
            (root / "draft.png").write_bytes(b"png")
            prompt = "Use @Image1 and @Image2."
            clip = {
                "id": "clip-01",
                "prompt": prompt,
                "selected_references": refs,
                "prompt_state": {
                    "status": "approved",
                    "prompt_refs_hash": compute_refs_hash(refs),
                    "prompt_sha256": compute_text_hash(prompt),
                    "approved_by_user": True,
                },
            }
            gate = validate_submission_gate(clip, project_root=root)
            codes = {b["code"] for b in gate["blockers"]}
            self.assertIn("MISSING_ASSET", codes)
            self.assertIn("UNAPPROVED_ASSET", codes)

    def test_blocks_non_english_internal_code_leak_and_invalid_slot(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            refs = assign_slots(_sample_refs(root)[:1])  # only @Image1
            prompt = "REVIEW DRAFT: Dùng L-S2 theo góc M9 với @Image3."
            clip = {
                "id": "clip-01",
                "prompt": prompt,
                "selected_references": refs,
                "prompt_state": {
                    "status": "approved",
                    "prompt_refs_hash": compute_refs_hash(refs),
                    "prompt_sha256": compute_text_hash(prompt),
                    "approved_by_user": True,
                },
            }
            gate = validate_submission_gate(clip, project_root=root)
            codes = {b["code"] for b in gate["blockers"]}
            self.assertIn("NON_ENGLISH_PROMPT", codes)
            self.assertIn("INTERNAL_CODE_LEAK", codes)
            self.assertIn("INVALID_SLOT_REF", codes)

    def test_apply_picks_clears_rebind_when_regenerated_and_confirmed(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            raw_refs = _sample_refs(root)
            ordered = assign_slots(raw_refs)
            refs_hash = compute_refs_hash(ordered)
            prompt = "Clean English prompt with @Image1, @Video1, and @Audio1."
            checkpoint = {
                "refs": {"street": {"kind": "image", "path": "street.jpg"}},
                "clips": [{"id": "clip-01", "inputs": [{"slot": "@Image1", "asset_id": "street"}], "prompt": "Old"}],
            }
            picks = {
                "exported_at": "2026-12-08T00:00:00Z",
                "clips": [
                    {
                        "clip_id": "clip-01",
                        "prompt": prompt,
                        "prompt_state": {
                            "prompt_refs_hash": refs_hash,
                            "approved_by_user": True,
                            "approved_at": "2026-12-08T00:01:00Z",
                        },
                        "references": ordered,
                    }
                ],
            }
            updated, report = apply_picks(checkpoint, picks, project_root=root)
            self.assertFalse(updated["clips"][0]["prompt_rebind_required"])
            self.assertEqual(report["rebind_required_clips"], [])
            self.assertTrue(report["gate_results"][0]["allowed"])
            # Slot changes should record newly added assets too
            added_ids = {c["asset_id"] for c in updated["clips"][0]["slot_changes"] if c["old_slot"] == "added"}
            self.assertEqual(added_ids, {"approach", "voice-01"})

    def test_apply_picks_rejects_approval_without_incoming_prompt(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            ordered = assign_slots(_sample_refs(root))
            checkpoint = {"clips": [{"id": "clip-01", "inputs": [], "prompt": "Stale prompt"}]}
            picks = {
                "clips": [
                    {
                        "clip_id": "clip-01",
                        "prompt": "",
                        "prompt_state": {
                            "prompt_refs_hash": compute_refs_hash(ordered),
                            "approved_by_user": True,
                        },
                        "references": ordered,
                    }
                ]
            }
            updated, report = apply_picks(checkpoint, picks, project_root=root)
            self.assertEqual(updated["clips"][0]["prompt_state"]["status"], "stale_needs_regen")
            self.assertFalse(updated["clips"][0]["prompt_state"]["approved_by_user"])
            self.assertFalse(report["gate_results"][0]["allowed"])

    def test_cli_check_submission_exit_codes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            refs = assign_slots(_sample_refs(root))
            prompt = "Valid English prompt binding @Image1, @Video1, @Audio1."
            cp_path = root / "checkpoint.json"
            cp = {
                "clips": [
                    {
                        "id": "clip-ok",
                        "prompt": prompt,
                        "selected_references": refs,
                        "prompt_state": {
                            "status": "approved",
                            "prompt_refs_hash": compute_refs_hash(refs),
                            "prompt_sha256": compute_text_hash(prompt),
                            "approved_by_user": True,
                        },
                    },
                    {
                        "id": "clip-blocked",
                        "prompt": prompt,
                        "selected_references": refs,
                        "prompt_state": {
                            "status": "awaiting_user_confirm",
                            "prompt_refs_hash": compute_refs_hash(refs),
                            "prompt_sha256": compute_text_hash(prompt),
                            "approved_by_user": False,
                        },
                    },
                ]
            }
            cp_path.write_text(json.dumps(cp), encoding="utf-8")
            self.assertEqual(main([str(cp_path), "--check-submission", "clip-ok", "--project-root", str(root)]), 0)
            self.assertEqual(main([str(cp_path), "--check-submission", "clip-blocked", "--project-root", str(root)]), 2)


if __name__ == "__main__":
    unittest.main()
