"""EX42_OBS_NOISE_SCALE (lead 2026-11-29 12:3x · candidate T): unset / 1 / 1.0 leave the env config untouched; 0.5 halves every
additive noise width in every observation group; other noise kinds are refused. The real train_start line sits in the E stage
branch next to the other EX42 env registrations. CPU only (Isaac Lab noise classes are stood in by name: they import pxr). The stand-in is named UniformNoiseCfg, the real
class name behind the UniformNoiseCfg alias (the first stand-in used the alias name and passed while Kit refused)."""
from __future__ import annotations

import ast
import copy
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from foothold_s2.curriculum import ex42_obs_noise_scale as ons


@dataclass
class UniformNoiseCfg:
    n_min: float = -1.0
    n_max: float = 1.0
    operation: str = "add"


@dataclass
class GaussianNoiseCfg:
    mean: float = 0.0
    std: float = 1.0
    operation: str = "add"


@dataclass
class ConstantNoiseCfg:
    bias: float = 0.1
    operation: str = "add"


@dataclass
class Term:
    func: object = print
    noise: object = None


@dataclass
class Policy:   # the s1_env_cfg policy widths
    base_ang_vel: Term = field(default_factory=lambda: Term(noise=UniformNoiseCfg(-0.2, 0.2)))
    projected_gravity: Term = field(default_factory=lambda: Term(noise=UniformNoiseCfg(-0.05, 0.05)))
    velocity_commands: Term = field(default_factory=Term)
    joint_pos: Term = field(default_factory=lambda: Term(noise=UniformNoiseCfg(-0.01, 0.01)))
    joint_vel: Term = field(default_factory=lambda: Term(noise=UniformNoiseCfg(-1.5, 1.5)))
    actions: Term = field(default_factory=Term)
    height_scan: object = None
    enable_corruption: bool = True
    concatenate_terms: bool = True


@dataclass
class Critic:
    base_lin_vel: Term = field(default_factory=Term)
    enable_corruption: bool = False


@dataclass
class Obs:
    policy: Policy = field(default_factory=Policy)
    critic: Critic = field(default_factory=Critic)


@dataclass
class EnvCfg:
    observations: Obs = field(default_factory=Obs)


@pytest.mark.parametrize("raw", [None, "", "1", "1.0"])
def test_unset_or_one_changes_nothing_and_prints_nothing(monkeypatch, capsys, raw):
    if raw is None:
        monkeypatch.delenv(ons.ENV_SWITCH, raising=False)
    else:
        monkeypatch.setenv(ons.ENV_SWITCH, raw)
    cfg = EnvCfg()
    before = copy.deepcopy(cfg)
    noise_ids = [id(t.noise) for t in vars(cfg.observations.policy).values() if isinstance(t, Term)]
    assert ons.register(cfg) is None
    assert cfg == before
    assert noise_ids == [id(t.noise) for t in vars(cfg.observations.policy).values() if isinstance(t, Term)]
    assert capsys.readouterr().out == ""


def test_half_scales_every_width_and_prints_the_line(monkeypatch, capsys):
    monkeypatch.setenv(ons.ENV_SWITCH, "0.5")
    cfg = EnvCfg()
    cfg.observations.critic.base_lin_vel.noise = GaussianNoiseCfg(0.0, 0.4)
    out = ons.register(cfg)
    p = cfg.observations.policy
    assert (p.base_ang_vel.noise.n_min, p.base_ang_vel.noise.n_max) == (-0.1, 0.1)
    assert (p.projected_gravity.noise.n_min, p.projected_gravity.noise.n_max) == (-0.025, 0.025)
    assert (p.joint_pos.noise.n_min, p.joint_pos.noise.n_max) == (-0.005, 0.005)
    assert (p.joint_vel.noise.n_min, p.joint_vel.noise.n_max) == (-0.75, 0.75)
    assert p.velocity_commands.noise is None and p.actions.noise is None
    assert cfg.observations.critic.base_lin_vel.noise.std == 0.2
    assert out["corrupted_groups"] == ["policy"] and len(out["terms"]) == 5
    line = capsys.readouterr().out.strip()
    assert line.startswith("EX42_OBS_NOISE_SCALE scale=0.5 terms=policy.base_ang_vel:0.2->0.1,")
    assert "policy.joint_vel:1.5->0.75" in line and line.endswith("corrupted_groups=policy")


def test_shared_noise_object_is_not_scaled_twice(monkeypatch):
    monkeypatch.setenv(ons.ENV_SWITCH, "0.5")
    cfg = EnvCfg()
    shared = UniformNoiseCfg(-0.2, 0.2)
    cfg.observations.policy.base_ang_vel.noise = shared
    cfg.observations.policy.projected_gravity.noise = shared
    ons.register(cfg)
    assert cfg.observations.policy.base_ang_vel.noise.n_max == 0.1
    assert cfg.observations.policy.projected_gravity.noise.n_max == 0.1
    assert shared.n_max == 0.2


@pytest.mark.parametrize("raw", ["0", "-0.5", "1.5", "nan", "half"])
def test_bad_values_are_refused(monkeypatch, raw):
    monkeypatch.setenv(ons.ENV_SWITCH, raw)
    with pytest.raises(ValueError):
        ons.register(EnvCfg())


@pytest.mark.parametrize("noise", [ConstantNoiseCfg(), UniformNoiseCfg(-1, 1, operation="scale")])
def test_unhandled_noise_is_refused(monkeypatch, noise):
    monkeypatch.setenv(ons.ENV_SWITCH, "0.5")
    cfg = EnvCfg()
    cfg.observations.policy.joint_pos.noise = noise
    with pytest.raises(ValueError):
        ons.register(cfg)


def test_train_start_registers_it_in_the_stage_branch_after_front_load():
    src = (Path(__file__).resolve().parents[1] / "scripts" / "train_start.py").read_text(encoding="utf-8")
    lines = src.splitlines()
    front = next(i for i, l in enumerate(lines) if "_ex42_front_load_dr.register(env_cfg)" in l)
    assert "import ex42_obs_noise_scale as _ex42_obs_noise_scale" in lines[front + 1]
    assert lines[front + 2].strip().startswith("_ex42_obs_noise_scale.register(env_cfg)")
    assert lines[front + 2][:8] == lines[front][:8]          # same block (the E stage env branch)
    make = next(i for i, l in enumerate(lines) if "env = gym.make(args_cli.task, cfg=env_cfg)" in l)
    assert front + 2 < make
    ast.parse(src)


def test_stand_in_names_are_the_real_isaac_lab_class_names():
    src = Path("/home/jay/mai/projects/IsaacLab/source/isaaclab/isaaclab/utils/noise")
    if not src.is_dir():
        pytest.skip("Isaac Lab source not on this machine")
    cfg = (src / "noise_cfg.py").read_text(encoding="utf-8")
    init = (src / "__init__.py").read_text(encoding="utf-8")
    assert "class UniformNoiseCfg(NoiseCfg)" in cfg and "class GaussianNoiseCfg(NoiseCfg)" in cfg
    assert "AdditiveUniformNoiseCfg = UniformNoiseCfg" in init and "AdditiveGaussianNoiseCfg = GaussianNoiseCfg" in init
