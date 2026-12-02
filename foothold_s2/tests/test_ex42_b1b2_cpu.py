"""START 검토 B1 · B2 (start-review.md 6 절) 코드의 CPU 시험. Kit 없이 돈다.

계열 M 받기 · FAMILIES 의 M · B1 절반 정면 reset · B2 swing 아래쪽만 · B2 feet_air_time 울타리 · W86 기록 · 설정 도구.
실제 자료 (정본 계획 · 측정된 지형 목록 · 합친 메시 열 표) 를 쓰는 시험은 그 파일이 없으면 건너뛴다.
"""
from __future__ import annotations

import copy
import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest
import torch
import yaml

from foothold_s2 import ex42_b1b2_switches as b1b2
from foothold_s2.terrains import ex42_column_reset as cr

CANON_DIR = Path("/home/jay/data/foothold/sonnet_beam_mesh_1119/rx2qcmdbGamp3s2_m250")
MESH = Path("/home/jay/data/foothold/sonnet_beam_mesh_1119/b2m_rpy_lv")
FRONT = "A/pyramid_stairs,A/pyramid_stairs_inv,A/boxes,A/random_rough,A/hf_pyramid_slope,A/hf_pyramid_slope_inv,A/stage_stairs"


def _table_83():
    import numpy as np
    from foothold_s2.terrains import mvp_preset
    if not (MESH / "terrain_mesh.npz").is_file():
        pytest.skip("canon mesh not on this machine")
    families = list(np.load(MESH / "terrain_mesh.npz", allow_pickle=True)["column_family"]) + ["M"] * len(mvp_preset.KINDS)
    return cr.build_column_table(families)


# ---- 1. 계열 M 을 받는다 ------------------------------------------------------------------------------------------------------------

def test_mesh_family_m_is_accepted_and_f_still_only_for_jump():
    from foothold_s2.scripts import ex42_training_entry as entry
    entry.check_mesh_families("E2", list("ABCDE"))
    entry.check_mesh_families("E2", list("ABCDEM"))
    entry.check_mesh_families("J1", list("ABCDEFM"))
    with pytest.raises(ValueError, match="only the jump stages"):
        entry.check_mesh_families("E2", list("ABCDEF"))
    with pytest.raises(ValueError, match="lacks families.*D"):
        entry.check_mesh_families("E2", list("ABCEM"))
    assert entry.required_mesh_families("E2") == tuple("ABCDE")      # M stays opt-in, never required


# ---- 2. FAMILIES 의 M ---------------------------------------------------------------------------------------------------------------

def _canon_plan(tmp_path, mutate=None):
    from foothold_s2.curriculum.ex42_prep import EX42Plan
    if not (CANON_DIR / "ex42-prep.yaml").is_file():
        pytest.skip("canon plan not on this machine")
    folder = tmp_path / f"plan{len(list(tmp_path.iterdir()))}"
    shutil.copytree(CANON_DIR, folder)                       # the plan reads its sibling files (ex41 tables, approvals)
    if mutate:
        doc = yaml.safe_load((folder / "ex42-prep.yaml").read_text(encoding="utf-8"))
        mutate(doc)
        (folder / "ex42-prep.yaml").write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return EX42Plan.load(folder / "ex42-prep.yaml")


def test_training_presets_may_end_with_m_and_nothing_else(tmp_path):
    _canon_plan(tmp_path)
    _canon_plan(tmp_path, lambda d: d["environment"]["training_presets"].update(M="mvp_v2_seven"))
    with pytest.raises(ValueError, match="families/order"):
        _canon_plan(tmp_path, lambda d: d["environment"]["training_presets"].update(Z="x"))


def test_terrain_manifest_m_rows_need_the_contract_to_count_them(tmp_path):
    plan = _canon_plan(tmp_path)
    manifest = json.loads((MESH / "terrain_manifest.json").read_text(encoding="utf-8"))
    plan.validate_terrain_manifest(manifest)                              # the measured A~E manifest still passes
    with_m = copy.deepcopy(manifest)
    row = copy.deepcopy(with_m["kinds"][0])
    row.update(family="M", kind="wave")
    with_m["kinds"].append(row)
    with pytest.raises(ValueError, match="inventory counts differ"):
        plan.validate_terrain_manifest(with_m)                            # an M row the contract does not count is refused


# ---- 3. B1 절반 정면 reset ----------------------------------------------------------------------------------------------------------

def test_front_reset_switch_is_off_by_default_and_reads_the_23_continuous_columns():
    table = _table_83()
    off = b1b2.read_switches(table, {})
    assert off["front_kinds"] == () and not off["swing_low"] and not off["w86_log"] and b1b2.receipt(off) == {}
    on = b1b2.read_switches(table, {b1b2.ENV_FRONT: FRONT})
    assert len(on["front_columns"]) == 23 and on["front_yaw"] == 0.3          # start-review B1 「연속 지형 23 열 · ±0.3 rad」
    assert {table[c]["ranges"]["yaw"] for c in on["front_columns"]} == {(-3.14, 3.14)}
    for bad in ({b1b2.ENV_FRONT: FRONT, b1b2.ENV_FRONT_YAW: "0"}, {b1b2.ENV_FRONT: FRONT, b1b2.ENV_FRONT_YAW: "4"},
                {b1b2.ENV_FRONT_YAW: "0.3"}, {b1b2.ENV_FRONT: "A/no_such_kind"}, {b1b2.ENV_SWING_LOW: "yes"}):
        with pytest.raises(ValueError):
            b1b2.read_switches(table, bad)


def test_front_ranges_narrow_yaw_on_even_envs_of_front_columns_only():
    table = [{"family": "A", "kind": "pyramid_stairs", "ranges": dict(cr.DEFAULT_RANGES)},
             {"family": "A", "kind": "balance_beams", "ranges": dict(cr.DEFAULT_RANGES)},
             {"family": "M", "kind": "wave", "ranges": {**cr.DEFAULT_RANGES, "yaw": (-0.05, 0.05)}}]
    lo, hi = cr.table_tensors(table)
    lut = torch.tensor([True, False, False])
    env_ids = torch.arange(12)
    columns = torch.tensor([0, 0, 1, 1, 2, 2, 0, 0, 1, 1, 2, 2])
    low, high = cr.front_ranges(columns, env_ids, lo, hi, lut, 0.3)
    yaw = cr.AXES.index("yaw")
    for i in range(12):
        c = int(columns[i])
        if c == 0 and i % 2 == 0:
            assert (float(low[i, yaw]), float(high[i, yaw])) == pytest.approx((-0.3, 0.3))
        else:
            assert torch.equal(low[i], lo[c]) and torch.equal(high[i], hi[c])
        x = cr.AXES.index("x")
        assert (float(low[i, x]), float(high[i, x])) == (-0.5, 0.5)           # only yaw changes
    assert torch.equal(lo, cr.table_tensors(table)[0])                         # the table itself is not written


class _FakeAsset:
    def __init__(self, n):
        self.device = "cpu"
        self.data = SimpleNamespace(default_root_state=torch.zeros(n, 13))
        self.data.default_root_state[:, 3] = 1.0
        self.pose = self.vel = None

    def write_root_pose_to_sim(self, pose, env_ids):
        self.pose = pose

    def write_root_velocity_to_sim(self, vel, env_ids):
        self.vel = vel


def test_front_reset_event_samples_front_yaw_for_half_of_the_front_envs():
    n = 4000
    table = [{"family": "A", "kind": "pyramid_stairs", "ranges": dict(cr.DEFAULT_RANGES)}]
    lo, hi = cr.table_tensors(table)
    asset = _FakeAsset(n)

    class Scene(dict):
        pass
    env = SimpleNamespace(scene=Scene(robot=asset))
    env.scene.terrain = SimpleNamespace(terrain_types=torch.zeros(n, dtype=torch.long))
    env.scene.env_origins = torch.zeros(n, 3)
    torch.manual_seed(0)
    cr.reset_root_state_by_column_front(env, torch.arange(n), lo, hi, torch.tensor([True]), 0.3, {})
    q = asset.pose[:, 3:7]
    yaw = torch.atan2(2 * (q[:, 0] * q[:, 3] + q[:, 1] * q[:, 2]), 1 - 2 * (q[:, 2] ** 2 + q[:, 3] ** 2))
    assert float(yaw[0::2].abs().max()) <= 0.3 + 1e-5                        # even envs: front ±0.3
    assert float(yaw[1::2].abs().max()) > 2.5                                 # odd envs: the old ±3.14 (turning kept)


# ---- 4. B2 swing 아래쪽만 · 가중치 · 울타리 ----------------------------------------------------------------------------------------------

def test_swing_lower_only_pays_only_below_the_target():
    from foothold_s2.rewards import w86
    target = torch.full((2, 4), 0.10)
    feet = torch.tensor([[0.15, 0.15, 0.15, 0.15], [0.05, 0.05, 0.05, 0.05]])     # row 0 above, row 1 below
    vel = torch.ones(2, 4, 2)
    ones = torch.ones(2, 4, dtype=torch.bool)
    moving = torch.ones(2, dtype=torch.bool)
    both = w86.swing_clearance_cost(feet, target, vel, ones, ones, moving)
    low = w86.swing_clearance_cost(feet, target, vel, ones, ones, moving, lower_only=True)
    assert float(both[0]) > 0 and float(low[0]) == 0.0
    assert float(low[1]) == pytest.approx(float(both[1]))


def _cfg(swing=-10.0, air=0.0):
    rewards = SimpleNamespace(ex41_swing=SimpleNamespace(weight=swing), ex41_feet_air_time=SimpleNamespace(weight=air))
    return SimpleNamespace(rewards=rewards)


def test_swing_low_sets_minus_40_and_refuses_a_second_prescription():
    sw = {"front_kinds": (), "front_columns": (), "front_yaw": None, "swing_low": True, "w86_log": False}
    cfg = _cfg()
    b1b2.apply_cfg(cfg, sw, [])
    assert cfg.rewards.ex41_swing.weight == -40.0
    with pytest.raises(ValueError, match="one prescription"):
        b1b2.apply_cfg(_cfg(air=0.1), sw, [])
    with pytest.raises(ValueError, match="plan swing weight"):
        b1b2.apply_cfg(_cfg(swing=-20.0), sw, [])


def test_b2_air_time_values_inside_the_fence_only():
    from foothold_s2.tools.ex42_b1b2_configs import B2_AIR, check_air_fence
    assert check_air_fence(dict(B2_AIR)) == {"feet_air_time": [0.0, 0.5], "feet_air_time_threshold": [0.04, 0.5]}
    for bad in ({"feet_air_time": 0.6}, {"feet_air_time": -0.1}, {"feet_air_time_threshold": 0.6},
                {"feet_air_time": float("nan")}):
        with pytest.raises(ValueError, match="fence"):
            check_air_fence(bad)


# ---- 5. W86 기록 ----------------------------------------------------------------------------------------------------------------------

def test_w86_log_is_off_by_default_and_names_a_file_per_rank(monkeypatch):
    from foothold_s2.scripts.ex42_training_entry import EX42StageZeroRuntime
    calls = []
    runtime = EX42StageZeroRuntime.__new__(EX42StageZeroRuntime)
    runtime.env = SimpleNamespace(_ex41_w86=SimpleNamespace(flush=lambda it, file_name: calls.append((it, file_name))))
    monkeypatch.delenv(b1b2.ENV_W86_LOG, raising=False)
    runtime._flush_w86(7)
    assert calls == []
    monkeypatch.setenv(b1b2.ENV_W86_LOG, "1")
    monkeypatch.setenv("RANK", "1")
    runtime._flush_w86(8)
    monkeypatch.setenv("RANK", "0")
    runtime._flush_w86(9)
    assert calls == [(8, "ex41_w86_rank1.jsonl"), (9, "ex41_w86.jsonl")]
    runtime.env = SimpleNamespace()
    with pytest.raises(ValueError, match="not attached"):
        runtime._flush_w86(10)


# ---- 6. 설정 도구 (정본 계획 · 실행 폴더가 있을 때) ------------------------------------------------------------------------------------

def _need_canon():
    from foothold_s2.tools.ex42_b1b2_configs import CANON_ENV, CANON_RUN
    if not all(p.exists() for p in (CANON_DIR / "ex42-prep.yaml", CANON_RUN / "model_250.pt", CANON_ENV)):
        pytest.skip("canon plan / run / env not on this machine")


def test_b2_configs_keep_the_canon_env_and_change_one_prescription(tmp_path):
    _need_canon()
    from foothold_s2.tools.ex42_b1b2_configs import VERDICT, build, read_env
    swing = build("B2", tmp_path / "s")
    air = build("B2", tmp_path / "a", b2="air_time")
    env_s = dict(read_env(tmp_path / "s" / "b1b2-run.env"))
    env_a = dict(read_env(tmp_path / "a" / "b1b2-run.env"))
    assert env_s["EX42_B2_SWING_LOW"] == "1" and "EX42_B2_SWING_LOW" not in env_a
    assert env_s["EX42_AUTO_SEGMENT_END"] == "500" and env_s["EX42_W86_LOG"] == "1" and "EX42_F_ONE_GPU" not in env_s
    assert env_s["EX42_AMP_PARAMS"] == env_a["EX42_AMP_PARAMS"]                   # AMP and the other canon switches come along
    adjust = json.loads((tmp_path / "a" / "e2-update-adjust.json").read_text(encoding="utf-8"))
    assert adjust["changes"]["1"]["rewards"]["feet_air_time"] == 0.1 and adjust["plan_sha256"] == air["new_plan_sha256"]
    assert "feet_air_time" not in json.loads((tmp_path / "s" / "e2-update-adjust.json").read_text(encoding="utf-8"))["changes"]["1"]["rewards"]
    head = (tmp_path / "s" / "b1b2-run.env").read_text(encoding="utf-8")
    assert VERDICT["B2"] in head and "\u2014" not in head
    review = Path("/home/jay/data/foothold/owner-0124/start-review.md")
    if review.is_file():
        line = review.read_text(encoding="utf-8").splitlines()[127]
        assert VERDICT["B1"] in line and VERDICT["B2"] in line                    # 128 행 그대로


def test_reentry_kind_task_add_refuses_a_registered_family():
    from foothold_s2.tools.ex42_e2_reentry_draft import add_kind_task_family
    plan = {"stages": [{"id": "E0", "terrain": {"kind_task": {"A": {"x": {"push": True}}}}}]}
    assert add_kind_task_family(plan, {"M": {"wave": {"push": False}}}) == {"M": ["wave"]}
    with pytest.raises(ValueError, match="already"):
        add_kind_task_family(plan, {"A": {"y": {"push": False}}})
    with pytest.raises(ValueError, match="push"):
        add_kind_task_family(plan, {"Q": {"y": {}}})
