"""Posture base pose outside the network (lead 2026-12-03 03:34, route A).

Why: the 11/22 posture runs (rx2pf2 · rx2ps · rx2ps2, ledger 32b689657) fixed the reward width but the pose input
columns, zero in every EX-41 checkpoint, never woke up (action change 0.007, slope 0.001). Here the pose command moves
the joint default the action is added to (target = default + offset(dh, roll) + 0.25 * action), so the body goes to the
commanded height and roll even while the network still ignores columns 96:98. The network then only has to keep
walking on a shifted default; the tracking reward and the column wake-up switches stay as on 11/22.

Geometry (Go2 URDF, inbox/.../go2_robot_sdk/urdf/go2.urdf:218-345): hip axis x, thigh and calf axis y, thigh 0.213 m,
calf 0.213 m, foot sphere 0.022 m, hip origin y +-0.0465 and thigh origin y +-0.0955 (foot line y +-0.142 m).
Foot of a leg in its hip frame: x = -L1 sin t - L2 sin(t + c), z = -L1 cos t - L2 cos(t + c).

Per leg: keep the default foot x, change its depth by dh + s * W * sin(roll) (s = +1 left, -1 right: a positive roll
lifts the left hips), solve the two-link leg for (t, c) with c inside the URDF calf limits, and set hip = -roll so the
legs stay vertical. Small-angle sagittal solution, good enough for a prior (the network corrects the rest).
Joint order = ex41_critic_mirror.EXPECTED_JOINT_NAMES (hip x4, thigh x4, calf x4; legs FL FR RL RR).
Pure torch, no Kit import.
"""
from __future__ import annotations

import os

import torch

SWITCH = "EX42_POSTURE_BASE_POSE"
L1 = 0.213
L2 = 0.213
FOOT_Y = 0.0465 + 0.0955
CALF_LIMITS = (-2.7227, -0.83776)
HIP_LIMITS = (-1.0472, 1.0472)
LEFT = torch.tensor([1.0, -1.0, 1.0, -1.0])        # FL FR RL RR


def enabled() -> bool:
    value = os.environ.get(SWITCH, "")
    if value not in ("", "0", "1"):
        raise ValueError(f"{SWITCH} must be 0 or 1 (got {value!r})")
    if value == "1" and os.environ.get("EX42_POSTURE", "") != "1":
        raise ValueError(f"{SWITCH}=1 needs EX42_POSTURE=1")
    return value == "1"


def leg_fk(t: torch.Tensor, c: torch.Tensor):
    return -L1 * torch.sin(t) - L2 * torch.sin(t + c), -L1 * torch.cos(t) - L2 * torch.cos(t + c)


def leg_ik(x: torch.Tensor, z: torch.Tensor):
    """Foot (x, z) in the hip frame -> (thigh t, calf c) with c < 0 (knee backward), c clipped to the URDF limits."""
    d2 = (x.square() + z.square())
    cos_c = ((d2 - L1 * L1 - L2 * L2) / (2 * L1 * L2)).clamp(-1.0, 1.0)
    c = (-torch.acos(cos_c)).clamp(*CALF_LIMITS)
    psi = torch.atan2(-x, -z)
    t = psi - torch.atan2(L2 * torch.sin(c), L1 + L2 * torch.cos(c))
    return t, c


def base_pose_offset(default_q: torch.Tensor, dh: torch.Tensor, roll: torch.Tensor) -> torch.Tensor:
    """default_q (N, 12) in the hip x4 · thigh x4 · calf x4 order, dh (N,) metres, roll (N,) rad -> joint offset (N, 12).
    dh = roll = 0 gives exactly zero."""
    if default_q.ndim != 2 or default_q.shape[1] != 12:
        raise ValueError("base pose needs (N, 12) default joint positions")
    t0, c0 = default_q[:, 4:8], default_q[:, 8:12]
    x0, z0 = leg_fk(t0, c0)
    side = LEFT.to(default_q)
    dz = dh[:, None] + side[None, :] * FOOT_Y * torch.sin(roll)[:, None]
    t, c = leg_ik(x0, z0 - dz)                       # deeper foot = higher body
    t0r, c0r = leg_ik(x0, z0)                        # same solver at dh = 0, so zero command maps to zero offset
    hip = (-roll)[:, None].expand(-1, 4).clamp(*HIP_LIMITS)
    return torch.cat([hip, t - t0r, c - c0r], dim=1)


def body_height_of(default_q: torch.Tensor, offset: torch.Tensor, foot_radius: float = 0.022) -> torch.Tensor:
    """Kinematic body height (N,) with all four feet on flat ground: mean foot depth + foot radius (no roll)."""
    q = default_q + offset
    _, z = leg_fk(q[:, 4:8], q[:, 8:12])
    return (-z).mean(dim=1) + foot_radius


def apply(env, pose_delta: torch.Tensor, action_name: str = "joint_pos") -> None:
    """Move the action term's offset to default + base_pose_offset. Called every step from the pose observation (the
    command the policy sees is the one its next action is added to). The default is read once and kept."""
    from foothold_s2.runners.ex41_critic_mirror import assert_joint_order

    term = env.action_manager.get_term(action_name)
    base = getattr(term, "_ex42_base_offset", None)
    if base is None:
        assert_joint_order(term._joint_names)
        if not torch.is_tensor(term._offset) or tuple(term._offset.shape) != (env.num_envs, 12):
            raise ValueError("posture base pose needs the per-env default-offset joint action (use_default_offset)")
        base = term._offset.clone()
        term._ex42_base_offset = base
        print(f"{SWITCH} where=start envs={env.num_envs} legs=L1 {L1} L2 {L2} calf_limits={CALF_LIMITS} "
              f"default_height_m={float(body_height_of(base, torch.zeros_like(base)).mean()):.4f}", flush=True)
    term._offset = base + base_pose_offset(base, pose_delta[:, 0], pose_delta[:, 1])
