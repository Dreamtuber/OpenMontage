"""Contact and turn continuity for the frame-driven cel example."""

from math import dist

import pytest

from examples.sunbird.cel_motion import follow, joint, project, step


@pytest.mark.parametrize("sign", [-1, 1])
def test_reach_limits_and_fold(sign):
    for point in ((0, 0), (9, 8), (100, 0), (4, -5)):
        elbow, tip = joint((0, 0), point, 6, 4, sign)
        assert dist((0, 0), elbow) == pytest.approx(6)
        assert dist(elbow, tip) == pytest.approx(4)
        assert dist((0, 0), tip) == pytest.approx(min(10, max(2, dist((0, 0), point))))
    assert joint((1, 1), (1, 1), 4, 4, sign)[1] == (1, 1)


def test_grounded_foot_does_not_slide():
    for d, base in ((-1, 0), (1, 0.5)):
        for p in (0, 0.01, 0.16, 0.23, 0.45, 0.50):
            x, y = step(base + p, 140, 20, d)
            assert y == 0
            assert x + (base + p) * 140 == pytest.approx(35 + base * 140)
        assert step(base + 0.75, 140, 20, d)[1] == pytest.approx(20)
        assert step(base + 1, 140, 20, d) == step(base, 140, 20, d)


def test_follow_delay():
    assert follow(1.2, 1, 0.1) == 1
    assert follow(1.2, 1, 0.4, 0.2) == 0
    assert follow(1.4, 1, 0.4, 0.2) == pytest.approx(0.5)
    with pytest.raises(ValueError):
        follow(1, 0, 0)


def test_projection_uses_parent_transform_depth_and_frame_coordinates():
    record = {
        "camera_space": {
            "wrist": [[1, 0, 0, 1], [0, 1, 0, 0], [0, 0, 1, -2], [0, 0, 0, 1]]
        },
        "projection": [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, -1, -1], [0, 0, -1, 0]],
    }
    assert project(record, "wrist", (0, 1, 0), 1280, 720) == (960, 180, 2)
    assert project(record, "wrist", (2, 0, 0), 1280, 720) == (1600, 360, 2)
    for z in (1.8, 2, 3):
        assert project(record, "wrist", (0, 0, z), 1280, 720) is None


def test_joint_does_not_flip_during_reach():
    for i in range(1, 99):
        target = (-i, 40 - i)
        (x, y), tip = joint((0, 0), target, 64, 64, -1)
        assert tip == pytest.approx(target)
        assert target[0] * y - target[1] * x < 0


def test_projection_tracks_a_moving_camera_with_stable_local_tip():
    record = {
        "camera_space": {
            "door": [[0, -1, 0, 1], [1, 0, 0, -1], [0, 0, 1, -3], [0, 0, 0, 1]]
        },
        "projection": [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, -1, -1], [0, 0, -1, 0]],
    }
    target = project(record, "door", (1, 1, 0), 1280, 720)
    assert target == (640, 360, 3)
    for dx in (0, 0.02, 0.05, 0.2):
        record["camera_space"]["door"][0][3] = 1 + dx
        x, y, _ = project(record, "door", (1, 1, 0), 1280, 720)
        _, tip = joint((600, 410), (x, y), 60, 60, -1)
        assert tip == pytest.approx((x, y))


def test_bad_limb_and_stride_fail_early():
    with pytest.raises(ValueError):
        joint((0, 0), (0, 1), 0, 3, 1)
    with pytest.raises(ValueError):
        step(0, 0, 9, -1)
