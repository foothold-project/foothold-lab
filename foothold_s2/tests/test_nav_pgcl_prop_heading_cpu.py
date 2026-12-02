"""개선안 A (PGCL 간격을 과제 길이에 비례) · C (방향 맞추기 보상 r_head) · 단계 기록. 실제 PGCL · NavTask.reset_envs · NavTask.step 경로 (hipan-review 12/03).

모의 (test_long_tasks_reach_final_stage): 모의 정책의 에피소드 성공 확률은 간격 d 가 넓을수록 낮다 (p = 0.9 exp(-d / 8), 목표만 단계는 d = L).
m2200 계보 스위치 그대로 (같은 과제 5 번 연속 실패면 자름 · 새 과제마다 수준 1). 고정 간격은 15 m 이상 과제가 「목표만」 단계에 거의 못 가고
(실측 m2050~m2200 0 건 · m2700 1.27 %), 비례 간격 K = 4 는 간다.
"""
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from foothold_s2.nav import grade_map as gm
from foothold_s2.nav import kit_factories as kf
from foothold_s2.nav import nav_task as nt
from foothold_s2.nav import pgcl
from foothold_s2.nav import rewards_hl as rh
from foothold_s2.nav import room_generator as rg
from foothold_s2.nav import teacher_obs

NAV = Path(__file__).resolve().parents[1] / "nav"
TABLE = gm.load_grade_table(NAV / "grade_table_draft.yaml")


@pytest.fixture(scope="module")
def assets():
    return [nt.make_asset(rg.make_room(s, rg.FIRST_ROUND_CFG, TABLE)[1], TABLE) for s in (3, 4)]


def _line(L):
    return np.array([[0.0, 0.0], [L, 0.0]])


# ---- A: 간격 규칙
def test_default_spacing_unchanged():
    p = pgcl.PGCL()
    assert p.prop_k == 0
    p.start_episode(_line(20.0))
    assert p.d == 1.0 and len(p._sub) == 20
    p.level = 19
    assert p.d == 19.0 and not p.is_final
    p.level = 20
    assert p.is_final and p.stage == 20


@pytest.mark.parametrize("L", [3.0, 7.3, 20.0, 27.9])
def test_prop_spacing_reaches_goal_only_at_level_k(L):
    p = pgcl.PGCL(prop_k=4)
    for k in (1, 2, 3):
        p.level = k
        sub = p.start_episode(_line(L))
        assert p.d == pytest.approx(max(1.0, L * k / 4)) and not p.is_final
        assert sub[-1].kind == "goal" and len(sub) == int(np.ceil(L / p.d - 1e-9))
        assert p.stage == k
    p.level = 4
    sub = p.start_episode(_line(L))
    assert p.is_final and [s.kind for s in sub] == ["goal"] and p.stage == 4
    p.level = 9                                                     # 수준 되돌림이 꺼진 채 짧은 과제로 넘어가도 목표만
    p.start_episode(_line(L))
    assert p.is_final and p.stage == 4


def test_prop_level_up_then_final_successes():
    p = pgcl.PGCL(prop_k=4, final_successes=2)
    outs = []
    for _ in range(5):
        p.start_episode(_line(22.0))
        p._i = len(p._sub)
        outs.append(p.end_episode())
    assert outs == ["level_up"] * 3 + ["final_success", "new_task"]


def test_bad_prop_k_rejected():
    with pytest.raises(ValueError):
        pgcl.PGCL(prop_k=-1)
    with pytest.raises(ValueError):
        kf.pgcl_prop_k({}, {"HIPAN_PGCL_PROP_K": "-2"})


def test_switches_default_off_and_env():
    assert kf.pgcl_prop_k({}, {}) == 0 and kf.heading_w({}, {}) == 0.0
    assert kf.pgcl_prop_k({}, {"HIPAN_PGCL_PROP_K": "4"}) == 4
    assert kf.heading_w({}, {"HIPAN_HEADING_W": "0.05"}) == 0.05
    assert kf.pgcl_prop_k({"pgcl_prop_k": 3}, {"HIPAN_PGCL_PROP_K": "4"}) == 3          # factory 설정이 이긴다 (다른 스위치와 같은 순서)
    with pytest.raises(ValueError):
        kf.heading_w({}, {"HIPAN_HEADING_W": "0.5"})                                       # r3 최대 0.25 를 넘는 값은 거절


# ---- A: 실제 NavTask 로 긴 과제가 마지막 단계에 가는지 (모의 정책)
def _p_success(p):
    return 0.9 * np.exp(-p.d / 8.0)


def _simulate(assets, prop_k, episodes=2400, n=8, seed=0):
    """(15 m 이상 과제 수, 그중 「목표만」 단계에 한 번이라도 간 과제 수, take_stats). 과제는 새 과제가 뽑힐 때 센다."""
    t = nt.NavTask(assets, n, np.random.default_rng(seed))
    t.new_task_after_fails, t.level_reset_on_new_task = 5, True          # m2200 계보 스위치 (run.log TASK_CUT_AFTER_FAILS n=5 · TASK_LEVEL_RESET_ON_NEW_TASK on)
    t.set_pgcl_prop_k(prop_k)
    t.reset_envs(np.arange(n))
    rng = np.random.default_rng(seed + 1)
    cur_len = [pg._length for pg in t.pgcl]
    reached = [False] * n
    long_tasks = long_final = 0
    for e in range(episodes):
        i = e % n
        p = t.pgcl[i]
        reached[i] |= bool(p.is_final)
        if rng.random() < _p_success(p):
            p._i = len(p._sub)                                            # 이 에피소드 성공 (부목표 다 닿음)
        new0 = t.task_new
        t.reset_envs([i])
        if t.task_new != new0:
            if cur_len[i] >= 15.0:
                long_tasks += 1; long_final += int(reached[i])
            reached[i], cur_len[i] = False, t.pgcl[i]._length
    return long_tasks, long_final, t.take_stats()


def test_long_tasks_reach_final_stage(assets):
    (n0, f0, st0), (n4, f4, st4) = _simulate(assets, 0), _simulate(assets, 4)
    print(f"\nMOCK long(>=15 m) tasks reaching goal-only stage: fixed {f0}/{n0} · prop K=4 {f4}/{n4}")
    print("MOCK stats fixed:", {k: v for k, v in st0.items() if k.startswith(("nv_final", "nv_eps_L"))})
    print("MOCK stats prop :", {k: v for k, v in st4.items() if k.startswith(("nv_final", "nv_eps_L", "nv_stage"))})
    assert n0 >= 10 and n4 >= 10
    assert f0 / n0 < 0.05                                                  # 고정 간격: 실측처럼 거의 못 감
    assert f4 / n4 > 0.25 and f4 / n4 > 5 * max(f0 / n0, 0.01)             # 비례 간격: 크게 는다
    assert st4["nv_final_eps_Lge20"] + st4["nv_final_eps_L10_20"] > st0["nv_final_eps_Lge20"] + st0["nv_final_eps_L10_20"]


def test_stage_stats_logged(assets):
    t = nt.NavTask(assets, 4, np.random.default_rng(0))
    t.set_pgcl_prop_k(4)
    t.reset_envs(np.arange(4))
    t.pgcl[0].level = 4
    t.reset_envs([0])                                                     # 실패 한 번 -> 같은 과제 · 수준 4 = 목표만
    st = _state(np.zeros((4, 3)))
    t.step(st)
    out = t.take_stats()
    assert out["nv_stage_frac_4"] == pytest.approx(0.25) and out["nv_stage_frac_1"] == pytest.approx(0.75)
    assert out["nv_final_frac"] == pytest.approx(0.25)
    assert sum(out[f"nv_eps_{k}"] for k in nt.LEN_KEYS) == 1             # 끝난 에피소드 하나 (env 0)
    row = t.task_rows()[0]
    assert row["stage"] == 4 and row["is_final"] is True


# ---- C: 방향 맞추기 보상
def test_heading_align_sign():
    pos = np.zeros((4, 2)); tgt = np.tile([2.0, 0.0], (4, 1))
    yaw = np.array([0.0, np.pi / 2, np.pi, -np.pi / 4])
    c = rh.heading_align(yaw, pos, tgt)
    assert c[0] == pytest.approx(1.0) and c[1] == pytest.approx(0.0, abs=1e-12) and c[2] == pytest.approx(-1.0)
    assert c[3] == pytest.approx(np.cos(np.pi / 4))
    yaws = np.linspace(np.pi, 0.0, 9)                                    # 등진 데서 목표 쪽으로 돌수록 커진다
    v = rh.heading_align(yaws, np.zeros((9, 2)), np.tile([1.0, 1e-9], (9, 1)))
    assert np.all(np.diff(v) > 0)
    assert rh.heading_align([1.0], [[0.0, 0.0]], [[0.05, 0.0]])[0] == 0.0     # 부목표 0.1 m 안: 0


def _state(pos_local, yaw=None):
    n = len(pos_local)
    yaw = np.zeros(n) if yaw is None else np.asarray(yaw, float)
    quat = np.stack([np.cos(yaw / 2), np.zeros(n), np.zeros(n), np.sin(yaw / 2)], axis=1)
    return SimpleNamespace(pos_local=np.asarray(pos_local, float), quat_w=quat, vel_b=np.tile([0.5, 0.0, 0.0], (n, 1)), yaw_rate=np.zeros(n),
                           ang_vel_b=np.zeros((n, 3)), applied=np.zeros((n, 5)), modified=np.zeros(n, bool), collision=np.zeros(n, bool),
                           q=np.zeros((n, 12)), q0=np.zeros(12), proprio=np.zeros((n, 45)))


def test_r_head_in_navtask_step(assets):
    t = nt.NavTask(assets, 2, np.random.default_rng(0))
    t.reset_envs(np.arange(2))
    room_xy = t.start.copy()                                              # 방 틀 시작 자리 (step 이 pos_local + ROOM_ORIGIN_XY 로 방 틀을 만든다)
    pos = np.concatenate([room_xy - teacher_obs.ROOM_ORIGIN_XY, np.full((2, 1), 0.3)], axis=1)
    off = t.step(_state(pos))
    assert "r_head" not in off["terms"]                                  # 기본 끔: 옛 보상 그대로
    t.heading_w = rh.HEADING_W_DEFAULT
    d = t.subgoal - room_xy
    face = np.arctan2(d[:, 1], d[:, 0])
    on_face = t.step(_state(pos, face))["terms"]["r_head"]
    on_back = t.step(_state(pos, face + np.pi))["terms"]["r_head"]
    assert np.allclose(on_face, 0.05) and np.allclose(on_back, -0.05)
    assert rh.HEADING_W_DEFAULT == pytest.approx(rh.WEIGHTS["r3"] / 5)  # 크기 근거: r3 최대 +0.25 의 1/5
