"""Route A posture base pose (lead 2026-12-03 03:34): kinematic checks of the joint offset outside the network."""
import math

import pytest
import torch

from foothold_s2.commands import posture_base_pose as bp

DEFAULT = torch.tensor([[0.1, -0.1, 0.1, -0.1, 0.8, 0.8, 1.0, 1.0, -1.5, -1.5, -1.5, -1.5]], dtype=torch.float64)


def _height(dh, roll=0.0):
    q = DEFAULT.expand(len(dh), -1)
    off = bp.base_pose_offset(q, torch.as_tensor(dh, dtype=torch.float64), torch.full((len(dh),), roll, dtype=torch.float64))
    return bp.body_height_of(q, off), off


def test_zero_command_is_zero_offset():
    h, off = _height([0.0])
    assert torch.count_nonzero(off.abs() > 1e-12) == 0


def test_ik_roundtrip():
    t = torch.linspace(0.3, 1.4, 12, dtype=torch.float64)
    c = torch.linspace(-2.6, -0.9, 12, dtype=torch.float64)
    x, z = bp.leg_fk(t, c)
    t2, c2 = bp.leg_ik(x, z)
    assert torch.allclose(t, t2, atol=1e-9) and torch.allclose(c, c2, atol=1e-9)


def test_height_follows_command_inside_reach():
    h0, _ = _height([0.0])
    dh = torch.tensor([-0.12, -0.09, -0.06, -0.03, 0.0, 0.03, 0.05], dtype=torch.float64)
    h, _ = _height(dh)
    assert torch.allclose(h - h0, dh, atol=1e-6)


def test_calf_limit_bounds_the_lowest_body():
    h0, _ = _height([0.0])
    h, off = _height(torch.tensor([-0.25], dtype=torch.float64))
    calf = DEFAULT[0, 8:] + off[0, 8:]
    assert float(calf.min()) >= bp.CALF_LIMITS[0] - 1e-9
    assert float(h) > float(h0) - 0.25          # cannot reach: the limit stops it


def test_roll_lifts_left_legs_and_counter_rotates_hips():
    _, off = _height(torch.tensor([0.0], dtype=torch.float64), roll=0.2)
    q = DEFAULT + off
    _, z = bp.leg_fk(q[:, 4:8], q[:, 8:12])
    depth = -z[0]
    assert depth[0] > depth[1] and depth[2] > depth[3]       # left (FL, RL) longer
    assert torch.allclose(off[0, :4], torch.full((4,), -0.2, dtype=torch.float64))


def test_switch_needs_posture(monkeypatch):
    monkeypatch.setenv(bp.SWITCH, "1")
    monkeypatch.delenv("EX42_POSTURE", raising=False)
    with pytest.raises(ValueError):
        bp.enabled()
    monkeypatch.setenv("EX42_POSTURE", "1")
    assert bp.enabled()


def test_external_command_feeds_the_observation(monkeypatch):
    from foothold_s2.commands import ex42_posture

    monkeypatch.setenv("EX42_POSTURE", "1")
    env = type("E", (), {"num_envs": 2, "device": "cpu"})()
    ex42_posture.set_external(env, [[-0.1, 0.0], [0.0, 0.2]])
    out = ex42_posture.posture_command_obs(env)
    assert torch.allclose(out, torch.tensor([[-0.1, 0.0], [0.0, 0.2]]))
    with pytest.raises(ValueError):
        ex42_posture.set_external(env, [[-0.3, 0.0], [0.0, 0.0]])      # 0.31 - 0.3 = 0.01 m is below the paper 0.1 m
