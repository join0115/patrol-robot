import math
import os
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PKG = os.path.join(ROOT, "src", "patrol_robot")
sys.path.insert(0, PKG)

from patrol_robot.patrol_logic import (  # noqa: E402
    DEFAULT_WAYPOINTS,
    PatrolStats,
    flatten_waypoints,
    motion_status,
    next_waypoint_index,
    parse_waypoints,
    quaternion_to_yaw,
    yaw_to_quaternion,
)


# ── 자세 변환 ─────────────────────────────────────────

def test_zero_yaw_is_identity_quaternion():
    assert yaw_to_quaternion(0.0) == pytest.approx((0, 0, 0, 1))


def test_quarter_turn():
    _, _, z, w = yaw_to_quaternion(math.pi / 2)
    assert (z, w) == pytest.approx((math.sqrt(0.5), math.sqrt(0.5)))


@pytest.mark.parametrize("yaw", [0.0, 0.3, math.pi / 2, -math.pi / 2, 3.0, -3.0])
def test_yaw_quaternion_round_trip(yaw):
    assert quaternion_to_yaw(*yaw_to_quaternion(yaw)) == pytest.approx(yaw)


@pytest.mark.parametrize("yaw", [0.0, 1.0, 2.5, -2.0])
def test_quaternion_is_unit_length(yaw):
    assert sum(c * c for c in yaw_to_quaternion(yaw)) == pytest.approx(1.0)


def test_half_turn_wraps_to_pi():
    assert abs(quaternion_to_yaw(*yaw_to_quaternion(math.pi))) == pytest.approx(math.pi)


# ── 경유지 ───────────────────────────────────────────

def test_default_patrol_is_four_point_square():
    assert len(DEFAULT_WAYPOINTS) == 4
    assert {(abs(x), abs(y)) for x, y, _ in DEFAULT_WAYPOINTS} == {(0.5, 0.5)}


def test_parse_flatten_round_trip():
    assert parse_waypoints(flatten_waypoints(DEFAULT_WAYPOINTS)) == DEFAULT_WAYPOINTS


def test_parse_accepts_ints():
    assert parse_waypoints([1, 2, 0]) == [(1.0, 2.0, 0.0)]


@pytest.mark.parametrize("bad", [[], [1.0], [1.0, 2.0], [1, 2, 3, 4]])
def test_parse_rejects_incomplete(bad):
    with pytest.raises(ValueError):
        parse_waypoints(bad)


@pytest.mark.parametrize("current, total, expected", [(0, 4, 1), (2, 4, 3), (3, 4, 0), (0, 1, 0)])
def test_next_waypoint_wraps_around(current, total, expected):
    assert next_waypoint_index(current, total) == expected


def test_next_waypoint_requires_waypoints():
    with pytest.raises(ValueError):
        next_waypoint_index(0, 0)


# ── 상태 / 통계 ──────────────────────────────────────

@pytest.mark.parametrize("linear, angular, expected", [
    (0.2, 0.0, "이동 중 🚗"),
    (-0.1, 0.0, "이동 중 🚗"),   # 후진도 이동
    (0.2, 0.5, "이동 중 🚗"),    # 이동이 회전보다 우선
    (0.0, 0.5, "회전 중 🔄"),
    (0.0, -0.5, "회전 중 🔄"),
    (0.0, 0.0, "정지 ⏸"),
    (0.005, 0.005, "정지 ⏸"),   # 오차 범위 안
    (0.01, 0.0, "정지 ⏸"),      # 경계값은 정지
])
def test_motion_status(linear, angular, expected):
    assert motion_status(linear, angular) == expected


def test_stats_success_rate_and_laps():
    stats = PatrolStats()
    assert stats.success_rate == 0.0
    for i, ok in enumerate([True, True, False, True]):
        stats.record(ok, wrapped=(i == 3))
    assert (stats.successes, stats.attempts, stats.laps) == (3, 4, 1)
    assert stats.success_rate == pytest.approx(0.75)
