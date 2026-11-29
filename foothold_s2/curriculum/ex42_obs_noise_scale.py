"""Observation-noise width scale (lead 2026-11-29 12:3x · planner 12:29 candidate T): EX42_OBS_NOISE_SCALE.

Off by default. Unset or exactly "1.0" / "1" registers nothing, so the env config is the same object state as before
(no line is printed either). Any other value in (0, 1.0] multiplies the width of every observation term noise in every
observation group, before gym.make:

    UniformNoiseCfg (= AdditiveUniformNoiseCfg, operation "add"): n_min, n_max  -> x scale
    GaussianNoiseCfg (= AdditiveGaussianNoiseCfg, operation "add"): mean, std  -> x scale

Other noise types or operations are refused (ValueError), so no term is left at the old width silently. The plan's
EX-40 observation_noise record stays {"mode": "fixed", "multiplier": 1.0}; this knob does not touch the plan.
Line (once, at start): EX42_OBS_NOISE_SCALE scale=<s> terms=<group.term:old->new,...> corrupted_groups=<...>
No Kit import at module level (the noise classes are read by name: Isaac Lab's Additive* names are aliases, so the
object's class name is UniformNoiseCfg / GaussianNoiseCfg; the first Kit probe 11/29 12:38 refused UniformNoiseCfg).
"""
from __future__ import annotations

import copy
import math
import os

ENV_SWITCH = "EX42_OBS_NOISE_SCALE"


def scale() -> float | None:
    raw = os.environ.get(ENV_SWITCH, "")
    if raw in ("", "1", "1.0"):
        return None
    try:
        value = float(raw)
    except ValueError:
        raise ValueError(f"{ENV_SWITCH} invalid number {raw!r}") from None
    if not math.isfinite(value) or not 0 < value <= 1.0:
        raise ValueError(f"{ENV_SWITCH} needs 0 < scale <= 1 (got {raw!r})")
    return None if value == 1.0 else value


def _groups(env_cfg):
    obs = env_cfg.observations
    for name, group in vars(obs).items():
        if group is not None and hasattr(group, "enable_corruption"):
            yield name, group


def _terms(group):
    for name, term in vars(group).items():
        if term is not None and hasattr(term, "func") and hasattr(term, "noise"):
            yield name, term


def _scaled(noise, s: float, where: str):
    kind = type(noise).__name__
    op = getattr(noise, "operation", "add")
    if op != "add":
        raise ValueError(f"{ENV_SWITCH}: {where} noise {kind} operation {op!r} is not 'add'; refusing")
    new = copy.deepcopy(noise)
    if kind in ("UniformNoiseCfg", "AdditiveUniformNoiseCfg"):
        new.n_min, new.n_max = noise.n_min * s, noise.n_max * s
        return new, f"{noise.n_max:g}->{new.n_max:g}"
    if kind in ("GaussianNoiseCfg", "AdditiveGaussianNoiseCfg"):
        new.mean, new.std = noise.mean * s, noise.std * s
        return new, f"std{noise.std:g}->{new.std:g}"
    raise ValueError(f"{ENV_SWITCH}: {where} noise type {kind} is not handled; refusing")


def register(env_cfg) -> dict | None:
    s = scale()
    if s is None:
        return None
    cells, corrupted = [], []
    for gname, group in _groups(env_cfg):
        if group.enable_corruption:
            corrupted.append(gname)
        for tname, term in _terms(group):
            if term.noise is None:
                continue
            term.noise, text = _scaled(term.noise, s, f"{gname}.{tname}")
            cells.append(f"{gname}.{tname}:{text}")
    if not cells:
        raise ValueError(f"{ENV_SWITCH}={s} but no observation term has noise; refusing")
    print(f"{ENV_SWITCH} scale={s:g} terms={','.join(cells)} corrupted_groups={','.join(corrupted) or 'none'}", flush=True)
    return {"scale": s, "terms": cells, "corrupted_groups": corrupted}
