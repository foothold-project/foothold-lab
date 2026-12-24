"""scan_override: 상수 · 오차 넣기가 정답 스캔에서 말한 만큼만 바꾸는지 (Kit 없음)."""
from types import SimpleNamespace as NS

import numpy as np
import pytest
import torch

from foothold_s2.eval import scan_override as so


def cfg():
    term = NS(func=lambda env, **_: torch.full((env.num_envs, so.CELLS), 0.1))
    return NS(observations=NS(policy=NS(height_scan=term)))


def env(step):
    return NS(num_envs=2, device="cpu", episode_length_buf=torch.tensor(step),
              cfg=NS(scene=NS(terrain=NS(terrain_generator=NS(sub_terrains={"a": 0, "b": 0})))),
              scene=NS(terrain=NS(terrain_types=torch.tensor([0, 1]))))


def test_flat_replaces_every_cell():
    c = cfg()
    so.install(c, "flat", value=-0.2)
    assert torch.all(c.observations.policy.height_scan.func(env([0, 0])) == -0.2)
    with pytest.raises(ValueError):
        so.install(cfg(), "flat")


def test_error_uses_own_terrain_step_and_sign(tmp_path):
    err = np.zeros((2, 3, so.CELLS), np.float16)
    err[0] = np.array([1, 2, 3])[:, None] / 4      # 지형 b
    err[1] = -0.5                                 # 지형 a
    np.savez(tmp_path / "b.npz", err=err, length=[2, 3], terrain=["b", "a"])
    c = cfg()
    so.install(c, "error", bank=tmp_path / "b.npz")
    f = c.observations.policy.height_scan.func
    first, later = f(env([0, 0])), f(env([1, 3]))
    assert torch.allclose(first[:, 0], torch.tensor([0.6, 0.1 - 0.25]))
    assert torch.allclose(later[:, 0], torch.tensor([0.6, 0.1 - 0.5]))      # b 는 길이 2 라 3 % 2 = 1 번째 스텝
