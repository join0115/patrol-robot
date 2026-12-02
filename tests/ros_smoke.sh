#!/usr/bin/env bash
# ROS2 Humble 환경에서 실제 빌드·실행 점검 (CI 의 ros2 job 이 실행)
# Gazebo/Nav2 없이 확인할 수 있는 범위: 빌드, launch 파싱, 노드 기동, 토픽 → 대시보드 연동
set -eo pipefail
source /opt/ros/humble/setup.bash

echo "== 1. colcon build"
colcon build --packages-select patrol_robot
source install/setup.bash

echo "== 2. 모듈 import"
python3 -c "import patrol_robot.patrol_node, patrol_robot.dashboard_server; print('import OK')"

echo "== 3. launch 파일 파싱"
ros2 launch patrol_robot patrol.launch.py --show-args | tee /tmp/launch_args.txt
grep -q "waypoints_file" /tmp/launch_args.txt

echo "== 4. 순찰 노드 기동 (Nav2 가 없으니 액션 서버를 기다리며 대기해야 정상)"
set +e
timeout -s INT 8 ros2 run patrol_robot patrol_node > /tmp/patrol.log 2>&1
code=$?
set -e
cat /tmp/patrol.log
[ "$code" -eq 124 ] || { echo "순찰 노드가 대기 대신 종료됨 (exit $code)"; exit 1; }
grep -q "경유지 4개" /tmp/patrol.log

echo "== 5. 대시보드 + 토픽 연동"
ros2 run patrol_robot dashboard_server > /tmp/dash.log 2>&1 &
DASH_PID=$!
trap 'kill $DASH_PID 2>/dev/null || true' EXIT
for i in $(seq 1 30); do curl -sf http://localhost:8000/ > /tmp/page.html && break; sleep 1; done
grep -q "순찰 로봇 대시보드" /tmp/page.html
echo "page OK"

ros2 topic pub --times 5 --rate 2 /patrol/waypoint std_msgs/msg/Int32MultiArray "{data: [2, 4, 3, 5]}"

python3 - <<'PY'
import asyncio, json, websockets

async def main():
    async with websockets.connect("ws://localhost:8000/ws") as ws:
        state = json.loads(await ws.recv())
    print("dashboard state:", state)
    assert state["waypoint"] == 2 and state["total_waypoints"] == 4, state
    assert (state["successes"], state["attempts"]) == (3, 5), state

asyncio.run(main())
print("topic -> dashboard OK")
PY
echo "== ALL ROS SMOKE CHECKS PASSED"
