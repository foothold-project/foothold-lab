"""EX42_POSTURE_H0=auto (mai 2026-12-03 04:06): measure the nominal body height H0 inside the training run, then start the
posture stage in the same run. The Pod's first minutes are the Kit smoke and this measurement; C8a follows without a
restart.

Warm-up: for the first EX42_POSTURE_H0_WARM_UPDATES updates (default 10, 24 env steps each) every env gets posture 0
(observation [0, 0], base pose offset 0, no height reward). Every 24 steps the body height (ex42_posture.body_height,
the same quantity the height reward uses) of posture-eligible envs (flat and continuous A columns, not flag envs) that
are at least 50 steps (1 s) into their episode is sampled. At the end: H0 = median (mean over ranks), rounded to 1 mm.
Gate: H0 must lie in [0.25, 0.40] m and at least 500 samples must exist, else the run stops with an error (smoke FAIL).
Line: EX42_POSTURE_H0_MEASURED h0=... n=... stand_median=... nearest_of=[0.31 code, 0.329 kinematic, 0.3461 canon3 11/21].
Later segments of the same stage should pass the measured number (EX42_POSTURE_H0=<value>) instead of auto.
No Kit import.
"""
from __future__ import annotations

import os

import torch

SETTLE_STEPS = 50
SAMPLE_EVERY = 24
MIN_SAMPLES = 500
RANGE = (0.25, 0.40)
CANDIDATES = {"code_default": 0.31, "kinematic": 0.329, "canon3_1121": 0.3461}
_MEASURED: list = []


def warm_updates() -> int:
    raw = os.environ.get("EX42_POSTURE_H0_WARM_UPDATES", "")
    try:
        v = int(raw) if raw else 10
    except ValueError:
        raise ValueError(f"EX42_POSTURE_H0_WARM_UPDATES must be a whole number (got {raw!r})") from None
    if not 2 <= v <= 200:
        raise ValueError("EX42_POSTURE_H0_WARM_UPDATES must be in [2, 200]")
    return v


def measured():
    return _MEASURED[0] if _MEASURED else None


def ready(st) -> bool:
    return bool(_MEASURED)


def decide(values: torch.Tensor, stand_values: torch.Tensor | None = None) -> dict:
    """Median of the samples with the gate; raises when the gate fails."""
    v = values[torch.isfinite(values)]
    if v.numel() < MIN_SAMPLES:
        raise RuntimeError(f"EX42_POSTURE_H0 auto: only {v.numel()} height samples (< {MIN_SAMPLES}); smoke FAIL")
    h0 = round(float(v.median()), 3)
    if not RANGE[0] <= h0 <= RANGE[1]:
        raise RuntimeError(f"EX42_POSTURE_H0 auto: median body height {h0} outside {RANGE}; smoke FAIL")
    out = {"h0": h0, "n": int(v.numel()), "p10": round(float(v.quantile(0.1)), 4), "p90": round(float(v.quantile(0.9)), 4),
           "nearest_of": min(CANDIDATES, key=lambda k: abs(CANDIDATES[k] - h0)),
           "diff_to": {k: round(h0 - c, 4) for k, c in CANDIDATES.items()}}
    if stand_values is not None:
        s = stand_values[torch.isfinite(stand_values)]
        out["stand_median"] = round(float(s.median()), 4) if s.numel() else None
        out["stand_n"] = int(s.numel())
    return out


def collect(env, st, h) -> None:
    from foothold_s2.commands import ex42_posture as P

    n = getattr(st, "_h0_steps", 0) + 1
    st._h0_steps = n
    if not hasattr(st, "_h0_samples"):
        st._h0_samples, st._h0_stand = [], []
    if n % SAMPLE_EVERY == 0:
        ok = P.active_envs(env, st) & (env.episode_length_buf > SETTLE_STEPS)
        if bool(ok.any()):
            st._h0_samples.append(h[ok].detach().float().cpu())
            cmd = env.command_manager.get_command("base_velocity")[:, :3]
            stand = ok & (cmd.abs().sum(-1) == 0)
            if bool(stand.any()):
                st._h0_stand.append(h[stand].detach().float().cpu())
    if n < warm_updates() * SAMPLE_EVERY:
        return
    vals = torch.cat(st._h0_samples) if st._h0_samples else torch.zeros(0)
    stand = torch.cat(st._h0_stand) if st._h0_stand else None
    line = decide(vals, stand)
    judged = P._ranks_mean([line["h0"]], st.target.device)[0]
    h0 = round(float(judged), 3)
    _MEASURED.append(h0)
    st.cfg["h0"] = h0
    print("EX42_POSTURE_H0_MEASURED " + __import__("json").dumps({**line, "h0_rank_local": line["h0"], "h0": h0,
          "warm_updates": warm_updates(), "steps": n}), flush=True)
