"""Exercise the cut checker against a short sequence with a one-frame flash."""

import sys

import pytest

from examples.sunbird.check_cuts import inspect_video, main


def test_flash_and_planned_cut(tmp_path, monkeypatch):
    cv2 = pytest.importorskip("cv2")
    np = pytest.importorskip("numpy")
    for i, value in enumerate([0, 0, 255, 0, 0, 255, 255]):
        assert cv2.imwrite(
            str(tmp_path / f"{i:03}.png"), np.full((48, 64, 3), value, np.uint8)
        )
    src = tmp_path / "%03d.png"
    report = inspect_video(src, 7, {5}, 36)
    assert report["decoded"] == 7
    assert [change["frame"] for change in report["unexpected_changes"]] == [2, 3]
    for count, cuts, result in [(7, [5], 1), (7, [2, 3, 5], 0), (8, [2, 3, 5], 1)]:
        monkeypatch.setattr(
            sys,
            "argv",
            ["check", str(src), "--frames", str(count), "--cuts", *map(str, cuts)],
        )
        assert main() == result
    with pytest.raises(ValueError):
        inspect_video(src, 7, {7}, 36)
