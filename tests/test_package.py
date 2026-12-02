"""ROS 없이 확인할 수 있는 패키지 구성 검사 (실제 빌드·실행은 CI 의 ros2 job 에서)"""
import os
import re
import sys
import xml.etree.ElementTree as ET

import yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PKG = os.path.join(ROOT, "src", "patrol_robot")
sys.path.insert(0, PKG)

from patrol_robot.patrol_logic import DEFAULT_WAYPOINTS, parse_waypoints  # noqa: E402


def read(*parts):
    with open(os.path.join(PKG, *parts), encoding="utf-8") as f:
        return f.read()


def test_waypoints_yaml_matches_default():
    params = yaml.safe_load(read("config", "waypoints.yaml"))
    flat = params["patrol_node"]["ros__parameters"]["waypoints"]
    assert parse_waypoints(flat) == DEFAULT_WAYPOINTS


def test_package_xml_has_no_todo_and_declares_deps():
    text = read("package.xml")
    assert "TODO" not in text
    root = ET.fromstring(text)
    deps = {e.text for e in root.findall("exec_depend")}
    assert {"rclpy", "nav2_msgs", "std_msgs", "launch_ros"} <= deps
    assert root.findtext("license") == "MIT"


def test_setup_installs_launch_and_config():
    text = read("setup.py")
    assert "TODO" not in text
    assert "launch/*.launch.py" in text
    assert "config/*.yaml" in text


def test_entry_points_exist():
    text = read("setup.py")
    for module, func in re.findall(r"=\s*patrol_robot\.(\w+):(\w+)", text):
        source = read("patrol_robot", f"{module}.py")
        assert f"def {func}(" in source, f"{module}.{func} 없음"


def test_dashboard_has_no_hardcoded_waypoint_total():
    """대시보드가 '/ 4' 를 하드코딩해 경유지 개수를 바꿔도 4로 보이던 문제 회귀 방지"""
    html = read("patrol_robot", "dashboard_server.py")
    assert "/ 4<" not in html
    assert "total_waypoints" in html


def test_dashboard_subscribes_waypoint_topic():
    """대시보드 순찰 포인트가 항상 0 이던 문제: 순찰 노드가 발행하는 토픽을 구독해야 함"""
    node = read("patrol_robot", "patrol_node.py")
    dash = read("patrol_robot", "dashboard_server.py")
    assert "create_publisher(Int32MultiArray, WAYPOINT_TOPIC" in node
    assert "Int32MultiArray, WAYPOINT_TOPIC, self.waypoint_callback" in dash
