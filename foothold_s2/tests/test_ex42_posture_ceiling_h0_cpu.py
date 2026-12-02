"""12/03 route A: C8b low ceiling (posture_ceiling) and the in-run H0 measurement (posture_h0_auto). CPU only."""
from __future__ import annotations

import math
from types import SimpleNamespace

import pytest
import torch

from foothold_s2.commands import ex42_posture as ps
from foothold_s2.commands import posture_ceiling as pc
from foothold_s2.commands import posture_h0_auto as ha

KEYS = ("EX42_POSTURE", "EX42_POSTURE_H0", "EX42_POSTURE_H_RANGE", "EX42_POSTURE_ROLL_RANGE", "EX42_POSTURE_H0_WARM_UPDATES",
        "EX42_POSTURE_CEILING", "EX42_POSTURE_CEILING_FRACTION", "EX42_POSTURE_CEILING_MARGIN", "EX42_POSTURE_CEILING_AHEAD",
        "EX42_POSTURE_CEILING_SIZE", "EX42_POSTURE_BASE_POSE")


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    for k in KEYS:
        monkeypatch.delenv(k, raising=False)
    ha._MEASURED.clear()
    yield
    ha._MEASURED.clear()


def test_ceiling_switch_guards(monkeypatch):
    assert pc.enabled() is False
    monkeypatch.setenv("EX42_POSTURE_CEILING_FRACTION", "0.3")
    with pytest.raises(ValueError):
        pc.enabled()
    monkeypatch.setenv("EX42_POSTURE_CEILING", "1")
    with pytest.raises(ValueError, match="EX42_POSTURE=1"):
        pc.enabled()
    monkeypatch.setenv("EX42_POSTURE", "1")
    assert pc.enabled()
    assert pc.settings()["ahead"] == (1.1, 2.0)                           # defaults pass their own spawn check
    monkeypatch.setenv("EX42_POSTURE_CEILING_AHEAD", "0.5,1.0")         # box would cover the robot at spawn
    with pytest.raises(ValueError):
        pc.settings()


def test_ceiling_pose_clearance_and_heading():
    yaw = torch.tensor([0.0, math.pi / 2])
    pose = pc.ceiling_pose(torch.tensor([[1.0, 2.0], [0.0, 0.0]]), yaw, torch.tensor([0.5, 0.0]), torch.tensor([0.20, 0.32]),
                           torch.tensor([0.08, 0.14]), torch.tensor([1.5, 1.0]), 0.10)
    underside = pose[:, 2] - 0.05
    assert torch.allclose(underside - torch.tensor([0.5, 0.0]), torch.tensor([0.28, 0.46]))     # HiPAN room clearances
    assert torch.allclose(pose[:, :2], torch.tensor([[2.5, 2.0], [0.0, 1.0]]), atol=1e-6)
    assert torch.allclose(pose[1, 3:], torch.tensor([math.cos(math.pi / 4), 0, 0, math.sin(math.pi / 4)]), atol=1e-6)


def test_ceiling_plan_never_moves_a_box_onto_a_walking_robot():
    t, f = True, False
    on = torch.tensor([f, f, t, t, t, f])
    active = torch.tensor([t, t, t, t, f, t])
    new_ep = torch.tensor([t, t, f, f, f, f])
    changed = torch.tensor([t, t, t, f, f, t])
    draw = torch.tensor([t, f, t, t, t, t])
    place, park, on_next = pc.plan(on, active, new_ep, changed, draw)
    assert place.tolist() == [t, f, f, f, f, f]               # only at a new episode
    assert park.tolist() == [f, f, t, f, t, f]                # command changed mid-episode, or posture gone
    assert on_next.tolist() == [t, f, f, t, f, f]


def test_h0_decide_gate():
    v = torch.full((600,), 0.3)
    out = ha.decide(v, torch.full((100,), 0.31))
    assert out["h0"] == 0.3 and out["nearest_of"] == "code_default" and out["stand_median"] == pytest.approx(0.31)
    with pytest.raises(RuntimeError, match="samples"):
        ha.decide(torch.full((10,), 0.3))
    with pytest.raises(RuntimeError, match="outside"):
        ha.decide(torch.full((600,), 0.2))


def _env(n=40, base_z=0.345, ground=0.0):
    robot = SimpleNamespace(data=SimpleNamespace(root_pos_w=torch.column_stack([torch.zeros(n), torch.zeros(n), torch.full((n,), base_z)]),
                                                 root_quat_w=torch.tensor([[1.0, 0, 0, 0]]).repeat(n, 1)))
    scanner = SimpleNamespace(data=SimpleNamespace(ray_hits_w=torch.full((n, 5, 3), ground)))
    scene = {"robot": robot, "height_scanner": scanner}
    cmd = torch.zeros((n, 3)); cmd[: n // 2, 0] = 0.5
    env = SimpleNamespace(num_envs=n, device="cpu", episode_length_buf=torch.full((n,), 100),
                          command_manager=SimpleNamespace(get_command=lambda name: cmd))
    env.scene = type("S", (), {"__getitem__": lambda self, k: scene[k], "env_origins": torch.zeros((n, 3))})()
    return env


def test_auto_h0_warmup_then_posture_starts(monkeypatch):
    monkeypatch.setenv("EX42_POSTURE", "1")
    monkeypatch.setenv("EX42_POSTURE_H0", "auto")
    monkeypatch.setenv("EX42_POSTURE_H0_WARM_UPDATES", "2")
    monkeypatch.setenv("EX42_POSTURE_H_RANGE", "0.28,0.34")
    monkeypatch.setenv("EX42_POSTURE_ROLL_RANGE", "0,0")
    env = _env()
    steps = 2 * ha.SAMPLE_EVERY
    for _ in range(steps - 1):
        assert torch.count_nonzero(ps.posture_command_obs(env)) == 0          # warm-up: posture 0 everywhere
        assert torch.count_nonzero(ps.height_tracking(env)) == 0             # no height reward yet
    with pytest.raises(RuntimeError, match="samples"):                        # 40 envs x 2 samples < 500: smoke FAIL, not silent
        ps.height_tracking(env)
    monkeypatch.setattr(ha, "MIN_SAMPLES", 50)
    ps.height_tracking(env)
    assert ha.measured() == pytest.approx(0.345)
    assert ps.settings()["h0"] == pytest.approx(0.345)                        # the runner range check uses it too
    obs = ps.posture_command_obs(env)
    assert torch.count_nonzero(obs[:, 0]) > 0                                 # posture commands now flow
    assert float(obs[:, 0].min()) >= 0.28 - 0.345 - 1e-6 and float(obs[:, 0].max()) <= 0.34 - 0.345 + 1e-6
    ps.check_runner_pose(obs)
