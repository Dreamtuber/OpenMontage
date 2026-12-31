"""Render individual features to catch broken lid masks and shared transforms."""

from dataclasses import replace

import pytest

sk = pytest.importorskip("skia")
np = pytest.importorskip("numpy")
from examples.sunbird import ink_face as face


def pixels(pose, *, eye_only=False, elder=False):
    s = sk.Surface(300, 300)
    c = s.getCanvas()
    c.clear(sk.ColorTRANSPARENT)
    c.translate(150, 150)
    initial = c.getSaveCount()
    b = face.Brush(c)
    if eye_only:
        c.scale(4, 4)
        face.eye(b, pose, False, elder, "934164", face.INK, 1)
    else:
        face.features(b, pose, elder=elder)
    assert c.getSaveCount() == initial
    return s.makeImageSnapshot().toarray(colorType=sk.kRGBA_8888_ColorType)


@pytest.mark.parametrize("elder", [False, True])
def test_closed_lids_hide_pupil_and_highlights(elder):
    closed = face.Pose(blink=1)
    img = pixels(closed, eye_only=True, elder=elder)
    assert np.array_equal(
        img, pixels(replace(closed, glance=-1, look_down=1), eye_only=True, elder=elder)
    )
    assert img[:, :, 3].max() == 255
    assert not (img[:, :, :3] > 180).any()


def test_partial_blink_preserves_iris_detail():
    # The unobscured lower half must not rescale during lid travel.
    opened, partial = [pixels(face.Pose(blink=t), eye_only=True) for t in (0, 0.4)]
    assert np.array_equal(opened[150:174, 114:186], partial[150:174, 114:186])
    assert np.count_nonzero(opened[:120, :, 3]) > np.count_nonzero(partial[:120, :, 3])


@pytest.mark.parametrize("elder", [False, True])
def test_distinct_poses(elder):
    images = [pixels(pose, elder=elder) for pose in face.EXPRESSIONS.values()]
    assert len({img.tobytes() for img in images}) == len(images) >= 12
