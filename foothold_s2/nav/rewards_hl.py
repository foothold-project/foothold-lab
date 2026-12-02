"""상위 보상 열 항 + 방문 수 격자 (PLAN-HIPAN-V2 §6.2 · M8 · 21 §2 Table II). numpy 만, Kit 없음.

항 · 가중치는 논문 Table II 그대로 (21 §2). 계획 v2 가 바꾸는 곳만 다르다:
  r3 v_des ~ U[0.3, 1.0] (논문 1.2 · 하위 상한 1.0 · 가정) · r6 자세 스위치가 꺼지면 세 칸 [vx vy wz], 켜지면 다섯 칸 [vx vy wz h roll]
  r9 「명령 공간 층이 값을 고쳤다」 지시자 (command_space.Applied.modified) · r10 충돌 지시자 (몸체 = base · 허벅지 · 머리 · 가정)
논문이 적지 않은 것은 가정으로 고정: η 격자 0.5 m · 에피소드마다 비움 · 걸음마다 +1 한 뒤의 η (처음 들른 칸은 η = 1) · v_des 는 에피소드 시작에 한 번.
r8 은 관절 자세 q 와 기본 자세 q0 의 제곱 거리. 모든 입력은 (N, ...) 배열 (N = env 수).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

WEIGHTS = {"r1": 5.0, "r2": 0.5, "r3": 0.25, "r4": -0.1, "r5": -0.1, "r6": -0.2, "r7": -0.1, "r8": -0.04,
           "r9": -2.5, "r10": -2.5}
ARRIVE_M = 0.1
V_TOL = 0.3
V_DES_RANGE = (0.3, 1.0)
VISIT_RES_M = 0.5
ROOM_M = 20.0


# 논문 밖 덧붙임 r_head (개선안 C, hipan-review 12/03 1 절 · 팀장 12/03 승인): w x cos(몸 yaw - 지금 부목표 방향).
# 까닭: r3 는 평면 속력 크기만 봐서 옆걸음 0.5 m/s 와 정면 0.5 m/s 가 같은 점수이고 정면 정렬 항이 없다. m2400 전진 중 옆걸음 각 > 20° 가 38 %.
# 크기: r3 최대 +0.25 (가중치 0.25 x exp(0)) 의 1/5 = 0.05. cos 라 범위는 -0.05 ~ +0.05: 등지면 깎이고, 돌아서는 동안 r3 를 잃는 손해 (최대 0.25) 보다 작아
# 「먼저 돌기」 를 밀되 도달 · 속력 항을 덮지 않는다. 부목표 0.1 m 안 (방향이 정해지지 않음) 은 0.
HEADING_W_DEFAULT = 0.05


def heading_align(yaw, pos_xy, target_xy, min_dist_m: float = 0.1) -> np.ndarray:
    """(N,) cos(yaw - atan2(target - pos)). yaw (N,) 은 몸 정면 방위 (월드), pos · target (N, 2) 는 같은 평행 이동 틀 (방 틀). 거리 min_dist_m 미만은 0."""
    d = np.asarray(target_xy, float) - np.asarray(pos_xy, float)
    nd = np.linalg.norm(d, axis=1)
    y = np.asarray(yaw, float)
    c = (np.cos(y) * d[:, 0] + np.sin(y) * d[:, 1]) / np.maximum(nd, 1e-12)
    return np.where(nd >= min_dist_m, c, 0.0)


class VisitGrid:
    """env 마다 0.5 m 격자 방문 수 (r2). 에피소드가 끝난 env 는 reset 으로 비운다."""

    def __init__(self, num_envs: int, room_m: float = ROOM_M, res_m: float = VISIT_RES_M, num_groups: int | None = None):
        """num_groups None (기본) = env 마다 따로 (지금과 같음). 정수 = 방 (그룹) 마다 격자 하나를 그 방의 모든 env 가 함께 쌓고 reset 은 아무것도 안 비운다
        (선택 `visit_reset=shared`: 논문 r2 의 [38] State Count 의 통상의 뜻 · 학습 내내 누적 · 논문 본문 미확인)."""
        self.n = int(round(room_m / res_m))
        self.res, self.room = res_m, room_m
        self.shared = num_groups is not None
        self.counts = np.zeros(((num_groups if self.shared else num_envs), self.n, self.n), np.int32)

    def reset(self, env_ids) -> None:
        if self.shared:
            return                                                    # 함께 쌓는 격자는 비우지 않는다
        self.counts[slice(None) if env_ids is None else env_ids if isinstance(env_ids, slice) else np.asarray(env_ids, dtype=int)] = 0

    def visit(self, pos_xy, active=None, group=None) -> np.ndarray:
        """한 걸음 방문을 세고 (N,) η (이번 걸음 포함, >= 1) 를 돌려준다. 방 밖은 가장자리 칸으로 센다.
        active (N,) bool 이 False 인 env 는 세지 않고 η = 1 (이미 끝나 되돌려진 env: 새 에피소드의 첫 위치를 옛 격자에 세지 않는다)."""
        p = np.asarray(pos_xy, float)
        cell = np.clip(np.floor(p / self.res).astype(int), 0, self.n - 1)
        on = np.ones(len(p), bool) if active is None else np.asarray(active, bool)
        if self.shared:                                               # group (N,) = 방 번호. 같은 틱에 같은 칸을 센 env 들은 모두 센 뒤의 값을 본다
            if group is None:
                raise ValueError("shared VisitGrid needs the room (group) of every env")
            idx = np.asarray(group, dtype=int)
            np.add.at(self.counts, (idx[on], cell[on, 0], cell[on, 1]), 1)
            return np.where(on, self.counts[idx, cell[:, 0], cell[:, 1]], 1).astype(np.float64)
        idx = np.arange(len(p))
        self.counts[idx[on], cell[on, 0], cell[on, 1]] += 1
        return np.where(on, self.counts[idx, cell[:, 0], cell[:, 1]], 1).astype(np.float64)


def sample_v_des(rng: np.random.Generator, n: int, low_high=V_DES_RANGE) -> np.ndarray:
    """에피소드 시작에 한 번 뽑는 원하는 속력 (N,)."""
    return rng.uniform(low_high[0], low_high[1], n)


@dataclass
class HLState:
    pos_xy: np.ndarray        # (N, 2) 몸 위치 (방 틀)
    subgoal_xy: np.ndarray    # (N, 2) 지금 부목표 (PGCL)
    v_xy: np.ndarray          # (N, 2) 몸 틀 선속도 xy
    v_z: np.ndarray           # (N,)
    omega_xy: np.ndarray      # (N, 2) 몸 틀 각속도 roll · pitch 성분
    q: np.ndarray             # (N, J) 관절 위치
    q0: np.ndarray            # (J,) 기본 자세
    cmd: np.ndarray           # (N, C) 지금 명령 (C = 3 또는 5, 자세 칸이 가려졌으면 0)
    cmd_prev: np.ndarray      # (N, C)
    cmd_prev2: np.ndarray     # (N, C)
    actual: np.ndarray        # (N, 3 또는 5) 실제 [vx vy wz (h roll)]
    v_des: np.ndarray         # (N,)
    eta: np.ndarray           # (N,) VisitGrid.visit 의 값
    limited: np.ndarray       # (N,) bool 명령 공간 층이 값을 고쳤다
    collision: np.ndarray     # (N,) bool


def reward_terms(s: HLState, pose_active: bool = False, arrive_m: float = ARRIVE_M) -> dict:
    """항마다 (N,) 값 (가중치 곱하기 전) 을 돌려준다."""
    arrive = (np.linalg.norm(s.pos_xy - s.subgoal_xy, axis=1) < arrive_m).astype(np.float64)
    speed = np.linalg.norm(s.v_xy, axis=1)
    cols = 5 if pose_active else 3
    if s.actual.shape[1] < cols or s.cmd.shape[1] < cols:
        raise ValueError(f"pose_active={pose_active} needs {cols} command and state columns")
    return {
        "r1": arrive,
        "r2": 1.0 / np.sqrt(np.maximum(s.eta, 1.0)),
        "r3": np.exp(-np.abs(s.v_des - speed) / V_TOL),
        "r4": np.sum((s.cmd - s.cmd_prev) ** 2, axis=1),
        "r5": np.sum((s.cmd - 2.0 * s.cmd_prev + s.cmd_prev2) ** 2, axis=1),
        "r6": np.linalg.norm(s.cmd[:, :cols] - s.actual[:, :cols], axis=1),             # 논문 ‖c - 실제‖2 (제곱 아님)
        "r7": s.v_z ** 2 + np.sum(s.omega_xy ** 2, axis=1),
        "r8": np.sum((s.q - s.q0[None]) ** 2, axis=1),
        "r9": s.limited.astype(np.float64),
        "r10": s.collision.astype(np.float64),
    }


def reward_total(s: HLState, pose_active: bool = False, weights: dict | None = None, arrive_m: float = ARRIVE_M) -> tuple[np.ndarray, dict]:
    """(합 (N,), 가중치를 곱한 항 dict)."""
    w = WEIGHTS if weights is None else weights
    if set(w) != set(WEIGHTS):
        raise ValueError("weights must name r1..r10")
    terms = {k: w[k] * v for k, v in reward_terms(s, pose_active, arrive_m).items()}
    return sum(terms.values()), terms
