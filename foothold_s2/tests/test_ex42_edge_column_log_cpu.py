"""EX42_EDGE_COLUMN_LOG (lead 2026-11-29 23:56 · 처방 EDGE): 실제 foot_edge_term (합친 메시 경로) 과 실제 메시 마스크로 시험한다 (Kit 없음).

꺼짐: 값 bit 같음 · 아무것도 안 찍음. 켬 (56,62): 시작 줄에 붙은 마스크 열 (A 25 열 + 56 · 62) · 반복마다 열별 줄 (처음 10 번) ·
가장자리 위 발이면 그 열 nz > 0 · effect = 가중치 x 원값 평균 · 보상 값은 꺼짐과 같다."""
from types import SimpleNamespace

import numpy as np
import pytest
import torch

from foothold_s2.rewards import ex42_edge_column_log as ecl
from foothold_s2.rewards.penalty_log import record
from foothold_s2.terrains import ex42_edge_masks as em
from foothold_s2.tests.test_ex42_gap_switches_cpu import MESH, needs_mesh, _tables
import ast
import json
from pathlib import Path


def _actual_foot_edge_term():
    """start_rewards.py 의 실제 foot_edge_term 본문을 Kit 없이 실행 (test_ex42_gap_switches_cpu 와 같은 방법)."""
    source = (Path(__file__).resolve().parents[1] / "rewards" / "start_rewards.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == "foot_edge_term")
    ns = {"torch": torch, "record": record}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), "start_rewards.py", "exec"), ns)
    return ns["foot_edge_term"]


FOOT_EDGE_TERM = _actual_foot_edge_term()


@pytest.fixture(scope="module")
def tables():
    d = np.load(MESH / "terrain_mesh.npz", allow_pickle=False)
    arrays = {k: d[k] for k in d.files}
    terrain = json.loads((MESH / "terrain_manifest.json").read_text(encoding="utf-8-sig"))
    specs = em.extra_specs(terrain, ("B/gap", "C/gap"), 10, covered={int(c) for c in arrays["edge_columns"]})
    assert [(s["kind"], s["col"]) for s in specs] == [("B/gap", 56), ("C/gap", 62)]
    built = em.build_extra_masks(arrays["vertices"], arrays["faces"], arrays["origins"], specs)
    return _tables(arrays, built), built


def _env(tbl, built, n=8):
    """env 0..3 은 56 열 (0 · 1 은 가장자리 위 발), 4..7 은 62 열 (4 는 가장자리 위). 수준 9."""
    lv = torch.full((n,), 9)
    ty = torch.tensor([56] * 4 + [62] * 4)
    pos = torch.zeros(n, 4, 3)
    for e, b in ((0, built[0]), (1, built[0]), (4, built[1])):
        cell = np.argwhere(b["inner"][9])[0]
        pos[e, :, 0] = b["x_start"] + b["size_x"] * 9 + (cell[0] + 0.5) * em.RES
        pos[e, :, 1] = b["y0"] + (cell[1] + 0.5) * em.RES
    for e, b in ((2, built[0]), (3, built[0]), (5, built[1]), (6, built[1]), (7, built[1])):
        cell = np.argwhere(~b["inner"][9] & ~b["outer"][9])[0]
        pos[e, :, 0] = b["x_start"] + b["size_x"] * 9 + (cell[0] + 0.5) * em.RES
        pos[e, :, 1] = b["y0"] + (cell[1] + 0.5) * em.RES
    force = torch.zeros(n, 4, 3); force[..., 2] = 50.0
    rm = SimpleNamespace(get_term_cfg=lambda name: SimpleNamespace(weight=-1.0))
    scene = {"robot": SimpleNamespace(data=SimpleNamespace(body_pos_w=pos))}
    sensors = {"contact": SimpleNamespace(data=SimpleNamespace(net_forces_w=force))}
    env = SimpleNamespace(num_envs=n, device="cpu", ex42_edge_tables=tbl, reward_manager=rm, common_step_counter=0,
                          scene=SimpleNamespace(__getitem__=None, terrain=SimpleNamespace(terrain_levels=lv, terrain_types=ty), sensors=sensors))
    env.scene = _Scene(scene, sensors, lv, ty)
    return env


class _Scene(dict):
    def __init__(self, items, sensors, lv, ty):
        super().__init__(items)
        self.sensors = sensors
        self.terrain = SimpleNamespace(terrain_levels=lv, terrain_types=ty)


CFG = (SimpleNamespace(name="contact", body_ids=slice(None)), SimpleNamespace(name="robot", body_ids=slice(None)))


def _run(env, steps):
    out = []
    for s in range(steps):
        env.common_step_counter = s
        out.append(FOOT_EDGE_TERM(env, *CFG).clone())
    return out


@needs_mesh
def test_off_prints_nothing_and_values_are_the_term_values(tables, monkeypatch, capsys):
    tbl, built = tables
    monkeypatch.delenv(ecl.ENV_SWITCH, raising=False)
    env = _env(tbl, built)
    vals = _run(env, 50)
    assert capsys.readouterr().out == ""
    assert not hasattr(env, "_ex42_edge_column_log")
    v = vals[0]
    assert float(v[0]) > 0 and float(v[1]) > 0 and float(v[4]) > 0 and float(v[2:4].abs().sum()) == 0 and float(v[5:].abs().sum()) == 0


@needs_mesh
def test_on_prints_the_columns_and_nonzero_edge_values_without_changing_the_term(tables, monkeypatch, capsys):
    tbl, built = tables
    monkeypatch.delenv(ecl.ENV_SWITCH, raising=False)
    ref = _run(_env(tbl, built), 24 * 12 + 1)
    capsys.readouterr()
    monkeypatch.setenv(ecl.ENV_SWITCH, "56,62")
    got = _run(_env(tbl, built), 24 * 12 + 1)
    assert all(torch.equal(a, b) for a, b in zip(ref, got))                       # 읽기만: 보상 값 bit 같음
    lines = capsys.readouterr().out.splitlines()
    start = [l for l in lines if " start " in l]
    assert start == [f"{ecl.ENV_SWITCH} start edge_columns={','.join(map(str, list(range(23, 48)) + [56, 62]))} extra_columns=56,62 watch=56,62"]
    its = [l for l in lines if " it=" in l]
    assert len(its) == ecl.MAX_ITERS                                            # 처음 10 번만
    assert its[0].startswith(f"{ecl.ENV_SWITCH} it=0 weight=-1 ")
    v56, v62 = float(ref[0][:2].mean() * 2 / 4), float(ref[0][4] / 4)             # 열별 원값 평균 (56: env 4 중 2 · 62: env 4 중 1)
    assert f"col=56:envs=4.0,nz=0.5000,mean={v56:.5f},effect={-v56:.5f}" in its[0]
    assert f"col=62:envs=4.0,nz=0.2500,mean={v62:.5f},effect={-v62:.5f}" in its[0]


@pytest.mark.parametrize("raw", ["x", "56,56", "-1", "56,a"])
def test_bad_values_are_refused(monkeypatch, raw):
    monkeypatch.setenv(ecl.ENV_SWITCH, raw)
    with pytest.raises(ValueError):
        ecl.watch_columns()
