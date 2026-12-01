# UR10e + Robotiq 2F-140 픽앤플레이스 (Lula IK)
# 작업대 위 머그컵 3개를 집어서 옆 바닥의 KLT 상자에 넣는다.
#
# 실행:  ~/nvidia_dli/isaacsim/python.sh pick_place.py            (GUI)
#        ~/nvidia_dli/isaacsim/python.sh pick_place.py --headless --test   (자동 검증 후 종료)
# 씬:   ../pick_place_cell.usd  (build_scene.py 로 생성)
import argparse
import os

parser = argparse.ArgumentParser()
parser.add_argument("--headless", action="store_true")
parser.add_argument("--test", action="store_true", help="한 사이클 끝나면 결과 출력 후 종료")
args, _ = parser.parse_known_args()

from isaacsim import SimulationApp

simulation_app = SimulationApp({"headless": args.headless})

import numpy as np
from controller.ik_solver import KinematicsSolver
from isaacsim.core.api import World
from isaacsim.core.prims import SingleXFormPrim
import omni.usd
from isaacsim.core.utils.rotations import quat_to_rot_matrix, rot_matrix_to_quat
from pxr import Gf, UsdPhysics
from isaacsim.core.utils.stage import is_stage_loading, open_stage
from isaacsim.core.utils.types import ArticulationAction
from isaacsim.robot.manipulators.grippers import ParallelGripper
from isaacsim.robot.manipulators.manipulators import SingleManipulator

HERE = os.path.dirname(os.path.abspath(__file__))
SCENE = os.path.normpath(os.path.join(HERE, "..", "pick_place_cell.usd"))
EE_PATH = "/World/robot/robotiq_2f_140/robotiq_arg2f_base_link"

TABLE_Z = 0.658
MUG_H = 0.091
FINGER_TIP = 0.208  # 그리퍼 base_link -> 손가락 끝 (열린 상태, base_link z축 방향 측정값)
TIP_CLEARANCE = 0.012  # 잡을 때 손끝과 상판 사이 간격 (2F-140은 닫힐 때 손끝이 위로 들림)
INNER_DEPTH = 0.095  # base_link -> 머그 바로 위에 오는 그리퍼 부품(안쪽 너클)의 가장 낮은 점 (콜리전 메시 측정)
# 손끝은 상판 위 TIP_CLEARANCE, 그리퍼 몸체는 머그 윗면에 닿지 않게 -> 둘 중 높은 쪽
GRASP_Z = max(TABLE_Z + TIP_CLEARANCE + FINGER_TIP, TABLE_Z + MUG_H + 0.005 + INNER_DEPTH)
APPROACH_DZ = 0.20
SAFE_Z = 1.25  # 이동 중 EE 높이 (손끝 z≈1.04 > 공구상자 손잡이 0.94)
KLT_TOP = 0.147
DROP_Z = KLT_TOP + 0.05 + TIP_CLEARANCE + FINGER_TIP  # 머그 바닥이 상자 테두리보다 5cm 위일 때 놓기
DROP_OFFSETS = [(0.0, -0.08), (0.0, 0.0), (0.0, 0.08)]  # 상자 안 놓는 위치 (y 방향으로 분산)

SPEED = 0.35  # EE 이동 속도 [m/s]
GRIP_EFFORT = 40.0  # finger_joint 최대 토크 [N·m] (기본 1000이면 패드가 머그를 파고들어 튕겨냄)
GRASP_JOINT_PATH = "/World/GraspJoint"
PHYSICS_DT = 1.0 / 120.0

# EE 자세: z축(접근 방향)은 아래(-Z), 손가락이 닫히는 y축은 월드 Y
# (머그 손잡이는 build_scene.py 에서 ±X 바깥쪽으로 돌려 둠, 열린 너클이 공구상자(X쪽)에 닿지 않음)
R_DOWN = np.array([[-1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, -1.0]])
# 시작 준비 자세 (UR 표준 '손목 아래' 자세 근처, 머그 쪽(-Y)을 향함). 직선 이동이 몸통을 지나지 않도록 관절공간으로 먼저 이동
HOME_SEED = np.array([-np.pi / 2, -np.pi / 2, np.pi / 2, -np.pi / 2, -np.pi / 2, 0.0])
HOME_POS = np.array([-3.98, -5.10, SAFE_Z])
HOME_TIME = 3.0  # 준비 자세까지 걸리는 시간 [s]
Q_DOWN = rot_matrix_to_quat(R_DOWN)

open_stage(SCENE)
while is_stage_loading():
    simulation_app.update()

world = World(stage_units_in_meters=1.0, physics_dt=PHYSICS_DT, rendering_dt=1.0 / 60.0)

gripper = ParallelGripper(
    end_effector_prim_path=EE_PATH,
    joint_prim_names=["finger_joint"],
    joint_opened_positions=np.array([0.0]),
    joint_closed_positions=np.array([0.628]),  # finger_joint 상한(36.4°) 근처
    action_deltas=None,
    use_mimic_joints=True,
)
robot = world.scene.add(
    SingleManipulator(prim_path="/World/robot", name="ur10e", end_effector_prim_path=EE_PATH, gripper=gripper)
)
mugs = [world.scene.add(SingleXFormPrim(f"/World/Mugs/mug_{i}", name=f"mug_{i}")) for i in range(3)]
klt = world.scene.add(SingleXFormPrim("/World/KLT_Bin", name="klt"))

world.reset()

# 손가락 드라이브 힘 제한: 기본값(1000 N·m)이면 패드가 머그 콜리전을 파고들어 들어올릴 때 미끄러짐
FINGER_IDX = robot.get_dof_index("finger_joint")
robot._articulation_view.set_max_efforts(values=np.array([[GRIP_EFFORT]]), joint_indices=np.array([FINGER_IDX]))

ik = KinematicsSolver(robot)
base_pos, base_quat = robot.get_world_pose()
ik.get_kinematics_solver().set_robot_base_pose(base_pos, base_quat)
arm = robot.get_articulation_controller()
ARM_IDX = np.arange(6)

# 준비 자세의 관절값: 표준 자세를 초기값(warm start)으로 IK를 풀어 구한다
q_home, ok = ik.get_kinematics_solver().compute_inverse_kinematics(
    ik.get_end_effector_frame(), HOME_POS, Q_DOWN, warm_start=HOME_SEED
)
if not ok:
    print("경고: 준비 자세 IK 실패, 표준 자세를 그대로 사용", flush=True)
    q_home = HOME_SEED


def attach(mug):
    """손가락 사이에 머그가 있으면 그리퍼와 머그를 임시 FixedJoint로 고정한다.
    (이 2F-140 모델은 mimic 조인트 근사라 마찰만으로는 원통형 머그를 안정적으로 들지 못함)"""
    ee_p, ee_q = robot.end_effector.get_world_pose()
    m_p, m_q = mug.get_world_pose()
    R_ee = quat_to_rot_matrix(ee_q)
    local = R_ee.T @ (m_p - ee_p)  # 그리퍼 좌표계에서 본 머그 원점(바닥 중심)
    if not (abs(local[0]) < 0.03 and abs(local[1]) < 0.03 and 0.15 < local[2] < 0.30):
        print(f"  경고: 손가락 사이에 머그가 없음 (그리퍼 기준 위치 {np.round(local, 3)}), 고정 안 함", flush=True)
        return False
    q = rot_matrix_to_quat(R_ee.T @ quat_to_rot_matrix(m_q))
    stage = omni.usd.get_context().get_stage()
    j = UsdPhysics.FixedJoint.Define(stage, GRASP_JOINT_PATH)
    j.CreateBody0Rel().SetTargets([EE_PATH])
    j.CreateBody1Rel().SetTargets([mug.prim_path])
    j.CreateLocalPos0Attr(Gf.Vec3f(*[float(v) for v in local]))
    j.CreateLocalRot0Attr(Gf.Quatf(float(q[0]), Gf.Vec3f(float(q[1]), float(q[2]), float(q[3]))))
    j.CreateLocalPos1Attr(Gf.Vec3f(0, 0, 0))
    j.CreateLocalRot1Attr(Gf.Quatf(1, 0, 0, 0))
    return True


def detach():
    stage = omni.usd.get_context().get_stage()
    if stage.GetPrimAtPath(GRASP_JOINT_PATH).IsValid():
        stage.RemovePrim(GRASP_JOINT_PATH)


def build_plan():
    """머그컵마다 (이름, 목표위치, 그리퍼명령, 대기시간, 이벤트) 웨이포인트 목록을 만든다.
    이벤트: ("attach", i) = 단계가 끝날 때 머그 i 고정, "detach" = 단계 시작할 때 고정 해제"""
    klt_pos, _ = klt.get_world_pose()
    plan = []
    for i, mug in enumerate(mugs):
        m, _ = mug.get_world_pose()
        bx, by = klt_pos[0] + DROP_OFFSETS[i][0], klt_pos[1] + DROP_OFFSETS[i][1]
        plan += [
            (f"mug{i}: 접근", np.array([m[0], m[1], SAFE_Z]), "open", 0.0, None),
            (f"mug{i}: 하강", np.array([m[0], m[1], GRASP_Z + APPROACH_DZ]), "open", 0.0, None),
            (f"mug{i}: 파지 위치", np.array([m[0], m[1], GRASP_Z]), "open", 0.3, None),
            (f"mug{i}: 잡기", np.array([m[0], m[1], GRASP_Z]), "close", 0.8, ("attach", i)),
            (f"mug{i}: 들기", np.array([m[0], m[1], SAFE_Z]), "close", 0.0, None),
            (f"mug{i}: 상자 위로", np.array([bx, by, SAFE_Z]), "close", 0.0, None),
            (f"mug{i}: 내려놓기", np.array([bx, by, DROP_Z]), "close", 0.3, None),
            (f"mug{i}: 놓기", np.array([bx, by, DROP_Z]), "open", 0.6, "detach"),
            (f"mug{i}: 복귀", np.array([bx, by, SAFE_Z]), "open", 0.0, None),
        ]
    return plan


plan = build_plan()
q_start = None  # 준비 자세 이동 시작 관절값
step_idx = 0
seg_start = None
seg_t = 0.0
hold_t = 0.0
ik_fail = 0
done = False

while simulation_app.is_running():
    world.step(render=not args.headless)
    if not world.is_playing():
        continue
    if world.current_time_step_index == 1:
        # Stop -> Play 로 리셋된 경우 처음부터 다시
        detach()
        plan, step_idx, seg_start, done, q_start = build_plan(), 0, None, False, None
    if done:
        continue

    # 0단계: 관절공간에서 준비 자세로 (팔을 뻗은 초기 자세에서 직선 이동하면 몸통을 지나감)
    if q_start is None:
        q_start = robot.get_joint_positions()[:6].copy()
        home_t = 0.0
        print(f"[{world.current_time:6.2f}s] 준비 자세로 이동", flush=True)
    if home_t <= HOME_TIME + 0.5:
        home_t += PHYSICS_DT
        s_ = min(1.0, home_t / HOME_TIME)
        s_ = 3 * s_**2 - 2 * s_**3  # 부드러운 가감속
        arm.apply_action(ArticulationAction(joint_positions=q_start + s_ * (q_home - q_start), joint_indices=ARM_IDX))
        robot.gripper.open()
        continue

    name, goal, grip_cmd, wait, event = plan[step_idx]
    ee_pos, _ = robot.end_effector.get_world_pose()
    if seg_start is None:
        seg_start, seg_t, hold_t = ee_pos.copy(), 0.0, 0.0
        print(f"[{world.current_time:6.2f}s] {name}", flush=True)
        if event == "detach":
            detach()

    # 직선 보간된 중간 목표를 IK로 풀어 관절 목표로 보낸다
    dist = np.linalg.norm(goal - seg_start)
    seg_t += PHYSICS_DT
    alpha = 1.0 if dist < 1e-6 else min(1.0, seg_t * SPEED / dist)
    target = seg_start + alpha * (goal - seg_start)
    action, ok = ik.compute_inverse_kinematics(target_position=target, target_orientation=Q_DOWN)
    if ok:
        arm.apply_action(action)
    else:
        ik_fail += 1

    if grip_cmd == "close":
        robot.gripper.close()
    else:
        robot.gripper.open()

    reached = np.linalg.norm(ee_pos - goal) < 0.01
    timed_out = seg_t > dist / SPEED + 3.0
    if alpha >= 1.0 and (reached or timed_out):
        if timed_out and not reached and hold_t == 0.0:
            print(f"  경고: '{name}' 목표에 {np.linalg.norm(ee_pos - goal) * 1000:.0f}mm 못 미침, 다음 단계로", flush=True)
        hold_t += PHYSICS_DT
        if hold_t >= wait:
            if isinstance(event, tuple) and event[0] == "attach":
                attach(mugs[event[1]])
            step_idx += 1
            seg_start = None
            if step_idx >= len(plan):
                done = True
                in_bin = 0
                klt_pos, _ = klt.get_world_pose()
                for i, mug in enumerate(mugs):
                    p, _ = mug.get_world_pose()
                    inside = abs(p[0] - klt_pos[0]) < 0.10 and abs(p[1] - klt_pos[1]) < 0.15 and p[2] < KLT_TOP + 0.05
                    in_bin += inside
                    print(f"  mug_{i} 위치 {np.round(p, 3)}  상자 안: {inside}", flush=True)
                print(f"RESULT 완료: {in_bin}/{len(mugs)} 개 상자 안, IK 실패 스텝 {ik_fail}, 시뮬레이션 {world.current_time:.1f}s", flush=True)
                if args.test:
                    break

simulation_app.close()
