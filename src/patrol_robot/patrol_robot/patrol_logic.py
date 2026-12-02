"""
순찰 로봇 순수 로직 (ROS 없이 import / 테스트 가능)

patrol_node.py 와 dashboard_server.py 안에 흩어져 있던 계산을 모았다.
- yaw ↔ 쿼터니언 변환
- 경유지 목록 파싱 / 다음 경유지 계산
- 속도 → 상태 문자열
- 순찰 통계 (도착 성공률)
"""

import math
from dataclasses import dataclass
from typing import List, Sequence, Tuple

Waypoint = Tuple[float, float, float]   # (x [m], y [m], yaw [rad])

# 기본 순찰 경로: TurtleBot3 world 기준 1m 사각형
DEFAULT_WAYPOINTS: List[Waypoint] = [
    (0.5, 0.5, 0.0),
    (0.5, -0.5, 0.0),
    (-0.5, -0.5, 0.0),
    (-0.5, 0.5, 0.0),
]

MOVE_EPS = 0.01   # 이 값보다 작은 속도는 정지로 본다 (m/s, rad/s)


# ── 자세 변환 ─────────────────────────────────────────

def yaw_to_quaternion(yaw: float) -> Tuple[float, float, float, float]:
    """평면 회전각(yaw, rad) → 쿼터니언 (x, y, z, w). 지면 로봇이라 roll/pitch = 0"""
    return (0.0, 0.0, math.sin(yaw / 2.0), math.cos(yaw / 2.0))


def quaternion_to_yaw(x: float, y: float, z: float, w: float) -> float:
    """쿼터니언 → yaw (rad, -pi ~ pi)"""
    return math.atan2(2.0 * (w * z + x * y), 1.0 - 2.0 * (y * y + z * z))


# ── 경유지 ───────────────────────────────────────────

def parse_waypoints(flat: Sequence[float]) -> List[Waypoint]:
    """ROS 파라미터용 평평한 배열 [x1, y1, yaw1, x2, ...] → [(x, y, yaw), ...]"""
    if len(flat) == 0 or len(flat) % 3 != 0:
        raise ValueError(f"waypoints 는 (x, y, yaw) 3개씩 묶여야 합니다: 길이 {len(flat)}")
    values = [float(v) for v in flat]
    return [tuple(values[i:i + 3]) for i in range(0, len(values), 3)]


def flatten_waypoints(waypoints: Sequence[Waypoint]) -> List[float]:
    return [float(v) for wp in waypoints for v in wp]


def next_waypoint_index(current: int, total: int) -> int:
    """마지막 경유지 다음은 처음으로 돌아간다 (무한 순찰)"""
    if total <= 0:
        raise ValueError("경유지가 없습니다")
    return (current + 1) % total


# ── 대시보드 상태 ────────────────────────────────────

def motion_status(linear: float, angular: float, eps: float = MOVE_EPS) -> str:
    """cmd_vel → 사람이 읽는 상태. 전진/후진이 회전보다 우선"""
    if abs(linear) > eps:
        return "이동 중 🚗"
    if abs(angular) > eps:
        return "회전 중 🔄"
    return "정지 ⏸"


@dataclass
class PatrolStats:
    """경유지 도착 시도/성공 집계 — 순찰 성공률 측정용"""
    attempts: int = 0
    successes: int = 0
    laps: int = 0

    def record(self, succeeded: bool, wrapped: bool = False) -> None:
        """경유지 1개 시도 결과 기록. wrapped=True 면 마지막 경유지까지 돌아 한 바퀴 완료"""
        self.attempts += 1
        if succeeded:
            self.successes += 1
        if wrapped:
            self.laps += 1

    @property
    def success_rate(self) -> float:
        return self.successes / self.attempts if self.attempts else 0.0
