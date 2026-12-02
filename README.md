# 🤖 자율 순찰 로봇 (Patrol Robot)

> ROS2 Nav2로 경유지를 **무한 순찰**하며 장애물을 회피하고, **웹 대시보드**로 상태를 실시간 모니터링하는 TurtleBot3 시뮬레이션

[![CI](https://github.com/join0115/patrol-robot/actions/workflows/ci.yml/badge.svg)](https://github.com/join0115/patrol-robot/actions/workflows/ci.yml)
![ROS2](https://img.shields.io/badge/ROS2-Humble-22314E?logo=ros&logoColor=white)
![Nav2](https://img.shields.io/badge/Nav2-Navigation-0A66C2)
![Gazebo](https://img.shields.io/badge/Gazebo-TurtleBot3-F58113)
![FastAPI](https://img.shields.io/badge/FastAPI-WebSocket-009688?logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10-3776AB?logo=python&logoColor=white)
![Tests](https://img.shields.io/badge/tests-40%20passed%20%2B%20ROS2%20smoke-brightgreen?logo=pytest&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow)

<br>

## 📌 프로젝트 개요

Gazebo 시뮬레이터의 TurtleBot3가 **지정된 경유지를 자율적으로 순찰**하며, 주행 중 나타나는 장애물은
Nav2가 실시간으로 경로를 다시 짜서 회피합니다. 로봇의 위치·속도·순찰 진행 상황·**도착 성공률**은
FastAPI + WebSocket 웹 대시보드에서 실시간으로 확인할 수 있습니다.

![자율 순찰 로봇 대시보드](images/robot.png)

| 항목 | 내용 |
|---|---|
| 🗓 기간 | 2026.07 (2026.12 리팩터링·테스트 추가) |
| 👤 구성 | 개인 프로젝트 (AI 코딩 도구를 활용해 개발, 설계·검증은 직접) |
| 🧭 순찰 | 경유지 4곳(1m 사각형) 무한 반복 — `config/waypoints.yaml`로 변경 가능 |
| ✅ 테스트 | pytest **40개** + **ROS2 Humble 컨테이너에서 빌드·실행 점검** (GitHub Actions) |

<br>

## 🏗 시스템 아키텍처

```mermaid
graph LR
    subgraph SIM["🌍 Gazebo 시뮬레이션"]
        TB3["🤖 TurtleBot3<br/>LiDAR · 바퀴 오도메트리"]
    end
    subgraph NAV["🧭 Nav2"]
        MAP["🗺 SLAM 지도<br/>slam_toolbox"]
        PLAN["경로 계획 + 장애물 회피<br/>Global / Local Planner"]
    end
    subgraph PKG["📦 patrol_robot (이 저장소)"]
        PN["patrol_node<br/>경유지 순환 · 성공률 집계"]
        DS["dashboard_server<br/>ROS 구독 + FastAPI"]
    end
    WEB["🖥 브라우저<br/>localhost:8000"]

    PN -->|"NavigateToPose 액션<br/>(목표 → 결과)"| PLAN
    MAP --> PLAN
    PLAN -->|/cmd_vel| TB3
    TB3 -->|/odom · /scan| PLAN
    TB3 -->|/odom| DS
    PLAN -->|/cmd_vel| DS
    PN -->|/patrol/waypoint| DS
    DS -->|WebSocket 0.1초 주기| WEB
```

<br>

## ⚙ 핵심 기능

### 1. 경유지 무한 순찰 (`patrol_node.py`)
- Nav2의 `NavigateToPose` **액션 클라이언트**로 목표를 보내고, 결과가 오면 다음 경유지로 (마지막 다음은 처음으로)
- 결과 상태를 확인해 **도착 성공 / 실패를 구분**하고 성공률·바퀴 수를 집계
- 실패해도 멈추지 않고 다음 경유지로 넘어가 순찰을 이어감
- 경유지는 ROS 파라미터 `waypoints` (`[x1, y1, yaw1, x2, …]`)로 코드 수정 없이 변경

### 2. 동적 장애물 회피 (Nav2)
- LiDAR로 갱신되는 코스트맵 위에서 Local Planner가 경로를 실시간 재계획

### 3. 실시간 웹 대시보드 (`dashboard_server.py`)
- ROS 노드(별도 스레드)가 `/odom`, `/cmd_vel`, `/patrol/waypoint`를 구독 → FastAPI가 WebSocket으로 0.1초마다 전송

| 카드 | 출처 |
|---|---|
| 위치 X / Y, 방향각 | `/odom` (쿼터니언 → yaw 변환) |
| 선속도 / 각속도, 상태(이동·회전·정지) | `/cmd_vel` |
| 순찰 포인트 `2 / 4` | `/patrol/waypoint` |
| 도착 성공률 `75% 3/4` | `/patrol/waypoint` |

### 4. ROS 노드·토픽

| 이름 | 종류 | 메시지 | 방향 |
|---|---|---|---|
| `navigate_to_pose` | Action | `nav2_msgs/NavigateToPose` | patrol_node → Nav2 |
| `/patrol/waypoint` | Topic | `std_msgs/Int32MultiArray` `[현재, 전체, 성공, 시도]` | patrol_node → dashboard |
| `/odom` | Topic | `nav_msgs/Odometry` | TurtleBot3 → dashboard |
| `/cmd_vel` | Topic | `geometry_msgs/Twist` | Nav2 → TurtleBot3, dashboard |

<br>

## 👤 개발 과정과 기여

AI 코딩 도구를 활용한 개인 프로젝트입니다. ROS2·Nav2 구조 설계, 시뮬레이션 환경 구성, 동작 확인과 디버깅은 직접 했습니다.

- ✅ Ubuntu 22.04 + ROS2 Humble + Gazebo + Nav2 개발 환경 구성 (VirtualBox)
- ✅ slam_toolbox로 지도 생성 → Nav2 자율주행 연결
- ✅ 액션 클라이언트 기반 순찰 노드, ROS ↔ FastAPI 연결 대시보드 구현
- ✅ 리팩터링: 계산 로직을 `patrol_logic.py`로 분리, launch 파일·파라미터화
- ✅ 테스트 40개 + ROS2 컨테이너 실행 점검 CI 구축

### 🐛 리팩터링하며 찾아 고친 버그

| 버그 | 증상 | 수정 |
|---|---|---|
| 순찰 노드가 진행 상황을 알리지 않음 | 대시보드 순찰 포인트가 **항상 0** | `/patrol/waypoint` 토픽 발행·구독 |
| HTML에 `/ 4` 하드코딩 | 경유지 개수를 바꿔도 4로 표시 | 실제 개수 표시 |
| 액션 결과 상태 미확인 | 도착 **실패**도 "🏁 도착"으로 기록 | `STATUS_SUCCEEDED` 확인 + 성공률 집계 |
| 목표 거부 시 그냥 return | 순찰이 **멈춤** | 다음 경유지로 진행 |

<br>

## ✅ 테스트 현황

```
tests/
├── test_patrol_logic.py  # 34개 — 쿼터니언↔yaw 왕복·단위 길이, 경유지 파싱·순환,
│                         #         이동/회전/정지 판정 경계값, 성공률·바퀴 집계
├── test_package.py       #  6개 — 파라미터 YAML, package.xml 의존성, setup.py 설치 항목,
│                         #         entry point 존재, 대시보드 버그 회귀
└── ros_smoke.sh          # ROS2 Humble 컨테이너에서 실행 (아래)
```

**ROS2 실행 점검 (`tests/ros_smoke.sh`)** — Gazebo·Nav2 없이 확인 가능한 범위를 실제로 실행합니다.

1. `colcon build` → 2. 노드 모듈 import → 3. launch 파일 파싱(`--show-args`)
4. 순찰 노드 기동 (Nav2 액션 서버를 기다리며 대기하면 정상)
5. 대시보드 기동 → 웹페이지 응답 확인 → `/patrol/waypoint`에 `[2, 4, 3, 5]` 발행
   → **WebSocket으로 받은 대시보드 상태가 2/4, 3/5인지 확인**

```bash
pip install -r requirements-dev.txt
pytest -v
```

push·PR마다 GitHub Actions가 두 작업(순수 로직 pytest, ROS2 Humble 컨테이너 점검)을 모두 실행합니다.

<br>

## 🗂 디렉토리 구조

```
patrol-robot/
├── src/patrol_robot/               # ROS2 패키지 (ament_python)
│   ├── patrol_robot/
│   │   ├── patrol_node.py          # 순찰 노드 (Nav2 액션 클라이언트)
│   │   ├── dashboard_server.py     # 대시보드 (ROS 구독 + FastAPI WebSocket)
│   │   └── patrol_logic.py         # 순수 로직 (ROS 없이 테스트)
│   ├── launch/patrol.launch.py     # 순찰 노드 + 대시보드 한 번에 실행
│   ├── config/waypoints.yaml       # 경유지 파라미터
│   ├── package.xml
│   └── setup.py
├── tests/                          # pytest 40개 + ROS2 실행 점검 스크립트
├── images/robot.png                # 대시보드 스크린샷
└── .github/workflows/ci.yml
```

<br>

## 🚀 실행 방법

### 사전 요구사항
- Ubuntu 22.04 + ROS2 Humble
- TurtleBot3 시뮬레이션 패키지, Nav2, slam_toolbox
- `pip install fastapi "uvicorn[standard]"` (WebSocket 지원 포함)

### 빌드

```bash
mkdir -p ~/patrol_ws && cd ~/patrol_ws
git clone https://github.com/join0115/patrol-robot.git .
colcon build --packages-select patrol_robot
source install/setup.bash
export TURTLEBOT3_MODEL=burger
```

### 실행 (터미널 3개)

```bash
# 1. Gazebo
ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py

# 2. Nav2 (지도는 slam_toolbox로 미리 생성)
ros2 launch turtlebot3_navigation2 navigation2.launch.py use_sim_time:=true map:=$HOME/map.yaml

# 3. 순찰 노드 + 대시보드
ros2 launch patrol_robot patrol.launch.py
#   경유지 변경: ros2 launch patrol_robot patrol.launch.py waypoints_file:=/path/to/waypoints.yaml
```

브라우저에서 http://localhost:8000 접속

<br>

## 🔧 기술적 의사결정

| 결정 | 선택 | 이유 |
|---|---|---|
| 목표 전달 | Nav2 **액션** (`NavigateToPose`) | 토픽과 달리 "수락됨 → 진행 → 결과"를 받을 수 있어 도착 여부를 알고 다음 경유지로 넘어갈 수 있음 |
| 경유지 | ROS 파라미터 + YAML | 코드 수정·재빌드 없이 순찰 경로 변경 |
| 대시보드 | FastAPI + WebSocket | 새로고침 없이 0.1초 주기로 상태 갱신, 별도 프론트엔드 빌드 불필요 |
| ROS ↔ 웹 | ROS spin을 별도 스레드 | `rclpy.spin`과 `uvicorn` 이벤트 루프가 서로를 막지 않도록 |
| 진행 상황 공유 | `/patrol/waypoint` 토픽 | 대시보드가 순찰 노드 내부를 몰라도 되게 (느슨한 결합) |
| 테스트 | 순수 로직 분리 + ROS 컨테이너 CI | 로봇·시뮬레이터 없이도 매 push마다 빌드와 노드 연동을 검증 |

<br>

## ⚠️ 한계점

- **시뮬레이션 전용**이며 실제 로봇에서는 실행하지 않았습니다.
- CI는 Gazebo·Nav2 없이 확인 가능한 범위(빌드, launch, 노드 기동, 토픽→대시보드)만 검증합니다.
  순찰 주행은 2026.07 원래 버전을 시뮬레이션에서 직접 확인했고, 2026.12 리팩터링 버전은
  CI 점검 범위까지만 확인했습니다 (Gazebo에서 다시 돌려 GIF로 남길 예정).
- 대시보드는 같은 PC/네트워크에서 보는 용도로 인증이 없습니다.

<br>

## 📈 개선 방향

- 순찰 데모 **GIF** 추가 (장애물 회피 장면)
- `rqt_graph` 노드·토픽 연결도 추가
- 경유지 N바퀴 순찰 **성공률·1바퀴 평균 시간** 측정 결과 기록 (성공률 집계는 구현 완료)
- 배터리 잔량 기반 충전 스테이션 복귀 시나리오
- 핵심 노드 C++(rclcpp) 포팅

<br>

## 🛠 Tech Stack

| 분류 | 기술 |
|---|---|
| Robot Middleware | ROS2 Humble (rclpy, Action, Topic, Parameter, Launch) |
| Navigation | Nav2, slam_toolbox |
| Simulation | Gazebo, TurtleBot3 |
| Backend | FastAPI, WebSocket, Uvicorn |
| Language / OS | Python 3.10, Ubuntu 22.04 |
| Test / CI | pytest, GitHub Actions (`ros:humble` 컨테이너) |
