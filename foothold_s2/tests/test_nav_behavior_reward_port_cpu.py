"""m2400 행동 보상 셋 (왕복 · 체류 · 막힌 방향 회전) 을 Pod 코드 NavTask 에 옮긴 것 (12/05 · 기본 끔). 실제 NavTask.reset_envs · step 경로.

왕복: 0.3 m/s 앞 1 초 · 뒤 1 초를 되풀이하면 셋째 반전부터 비용 (local_1202 behavior.py 와 같은 기준) 이 나와야 하고, 곧게 가면 0 이어야 한다.
"""
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from foothold_s2.nav import behavior_reward as br
from foothold_s2.nav import grade_map as gm
from foothold_s2.nav import nav_task as nt
from foothold_s2.nav import room_generator as rg
from foothold_s2.nav import teacher_obs

NAV = Path(__file__).resolve().parents[1] / "nav"
TABLE = gm.load_grade_table(NAV / "grade_table_draft.yaml")


@pytest.fixture(scope="module")
def assets():
    return [nt.make_asset(rg.make_room(s, rg.FIRST_ROUND_CFG, TABLE)[1], TABLE) for s in (3,)]


def _state(pos_local, vx):
    n = len(pos_local)
    applied = np.zeros((n, 5)); applied[:, 0] = vx
    return SimpleNamespace(pos_local=np.asarray(pos_local, float), quat_w=np.tile([1.0, 0, 0, 0], (n, 1)),
                           vel_b=np.tile([abs(vx), 0.0, 0.0], (n, 1)), yaw_rate=np.zeros(n), ang_vel_b=np.zeros((n, 3)),
                           applied=applied, modified=np.zeros(n, bool), collision=np.zeros(n, bool),
                           q=np.zeros((n, 12)), q0=np.zeros(12), proprio=np.zeros((n, 45)))


def _run(assets, pattern):
    t = nt.NavTask(assets, 1, np.random.default_rng(0))
    t.reset_envs(np.arange(1))
    assert t.behavior_reward is None                                      # 기본 끔
    off = t.step(_state(np.c_[t.start - teacher_obs.ROOM_ORIGIN_XY, [[0.3]]], 0.3))
    assert not any(k in off["terms"] for k in ("local_reverse", "local_dwell", "blocked_scan"))
    t.behavior_reward = br.BehaviorReward(1, 0.1)
    t.behavior_reward.reset(np.arange(1))
    xy = (t.start - teacher_obs.ROOM_ORIGIN_XY).astype(float)
    total = {}
    for vx in pattern:
        xy = xy + [[vx * 0.1, 0.0]]
        terms = t.step(_state(np.c_[xy, [[0.3]]], vx))["terms"]
        for k, v in terms.items():
            if k not in ("r1", "r2", "r3", "r4", "r5", "r6", "r7", "r8", "r9", "r10", "r_shape"):
                total[k] = total.get(k, 0.0) + float(np.sum(v))
    return total


def test_oscillation_costs_and_straight_free(assets):
    osc = _run(assets, np.tile(np.r_[np.full(10, 0.3), np.full(10, -0.3)], 4))
    straight = _run(assets, np.full(80, 0.3))
    neg = {k: v for k, v in osc.items() if v < 0}
    assert neg, f"oscillation gave no cost terms: {osc}"
    assert all(v == 0 for v in straight.values()), straight
