"""
순찰 노드 — Nav2 NavigateToPose 액션으로 경유지를 무한 순찰한다.

변경 (2026-12 정리)
  - 경유지를 ROS 파라미터 `waypoints` (x, y, yaw 평평한 배열)로 받도록 변경
  - 현재 경유지를 /patrol/waypoint 토픽으로 발행 → 대시보드가 항상 0 으로 보이던 문제 해결
  - 도착 실패(ABORTED 등)도 '도착'으로 로그하던 문제 → 결과 상태 확인 + 성공률 집계
  - 계산(쿼터니언, 다음 경유지)은 patrol_logic.py 로 분리해 테스트
"""

import rclpy
from action_msgs.msg import GoalStatus
from geometry_msgs.msg import PoseStamped
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient
from rclpy.node import Node
from std_msgs.msg import Int32MultiArray

from patrol_robot.patrol_logic import (
    DEFAULT_WAYPOINTS,
    PatrolStats,
    flatten_waypoints,
    next_waypoint_index,
    parse_waypoints,
    yaw_to_quaternion,
)

WAYPOINT_TOPIC = '/patrol/waypoint'   # data = [현재 경유지 번호(1부터), 전체 개수, 성공, 시도]


class PatrolNode(Node):
    def __init__(self):
        super().__init__('patrol_node')
        self.declare_parameter('waypoints', flatten_waypoints(DEFAULT_WAYPOINTS))
        self.waypoints = parse_waypoints(
            self.get_parameter('waypoints').get_parameter_value().double_array_value)

        self._action_client = ActionClient(self, NavigateToPose, 'navigate_to_pose')
        self._wp_pub = self.create_publisher(Int32MultiArray, WAYPOINT_TOPIC, 10)
        self.waypoint_index = 0
        self.stats = PatrolStats()
        self.get_logger().info(f'🤖 순찰 로봇 시작! 경유지 {len(self.waypoints)}개')

    def publish_progress(self):
        msg = Int32MultiArray()
        msg.data = [self.waypoint_index + 1, len(self.waypoints),
                    self.stats.successes, self.stats.attempts]
        self._wp_pub.publish(msg)

    def send_goal(self, x, y, yaw=0.0):
        goal_msg = NavigateToPose.Goal()
        pose = PoseStamped()
        pose.header.frame_id = 'map'
        pose.header.stamp = self.get_clock().now().to_msg()
        pose.pose.position.x = x
        pose.pose.position.y = y
        qx, qy, qz, qw = yaw_to_quaternion(yaw)
        pose.pose.orientation.x = qx
        pose.pose.orientation.y = qy
        pose.pose.orientation.z = qz
        pose.pose.orientation.w = qw
        goal_msg.pose = pose

        self.get_logger().info(
            f'📍 목적지 {self.waypoint_index + 1}/{len(self.waypoints)}: ({x}, {y})')
        self.publish_progress()
        self._action_client.wait_for_server()
        send_goal_future = self._action_client.send_goal_async(goal_msg)
        send_goal_future.add_done_callback(self.goal_response_callback)

    def goal_response_callback(self, future):
        goal_handle = future.result()
        if not goal_handle.accepted:
            self.get_logger().warn('❌ 목표 거부됨 — 다음 경유지로')
            self.advance(succeeded=False)
            return
        self.get_logger().info('✅ 목표 수락됨 — 이동 중...')
        result_future = goal_handle.get_result_async()
        result_future.add_done_callback(self.result_callback)

    def result_callback(self, future):
        status = future.result().status
        x, y, _ = self.waypoints[self.waypoint_index]
        succeeded = status == GoalStatus.STATUS_SUCCEEDED
        if succeeded:
            self.get_logger().info(f'🏁 도착: ({x}, {y})')
        else:
            self.get_logger().warn(f'⚠️ 도착 실패 (status={status}): ({x}, {y}) — 다음 경유지로')
        self.advance(succeeded)

    def advance(self, succeeded):
        nxt = next_waypoint_index(self.waypoint_index, len(self.waypoints))
        self.stats.record(succeeded, wrapped=(nxt == 0))
        self.get_logger().info(
            f'📊 성공 {self.stats.successes}/{self.stats.attempts} '
            f'({self.stats.success_rate:.0%}), {self.stats.laps}바퀴 완료')
        self.waypoint_index = nxt
        self.send_goal(*self.waypoints[self.waypoint_index])


def main(args=None):
    rclpy.init(args=args)
    node = PatrolNode()
    node.send_goal(*node.waypoints[0])   # 첫 번째 경유지로 출발
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
