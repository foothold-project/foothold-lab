"""Low ceiling for the posture stage C8b (mai 2026-12-03 04:06, route A): one kinematic box per env that only the body
touches. Off by default; EX42_POSTURE_CEILING=1 (needs EX42_POSTURE=1).

Why a separate prim and not family-D crawl tiles in the training mesh: the map scan, the foot scans and the depth camera
cast against /World/ground only (sensors/start_obs.py gt_map_scan · foot_scan_* from +20 m down, depth_cam_cfg
MESH_PRIM_PATHS). A ceiling inside that mesh would be hit from above and the map would read a 0.3~0.5 m tall block
(Q12). A separate prim is invisible to those rays; the robot body collides with it (base contact > 1 N ends the episode
as before, thigh and calf contacts count in the collision term).

When: at a new episode an env that holds a posture command (ex42_posture active) draws a ceiling with probability
EX42_POSTURE_CEILING_FRACTION. The box goes ahead of the robot along its heading (EX42_POSTURE_CEILING_AHEAD m, centre)
with its underside at ground + commanded height + margin (EX42_POSTURE_CEILING_MARGIN m): 0.08~0.14 m margin gives
clearances 0.28~0.46 m for commanded heights 0.20~0.32 m (the HiPAN evaluation rooms' low boxes). Body top is
0.057 m above the base origin (URDF base box 0.114 m), so the margin leaves 0.02~0.08 m. If the posture command of an
env changes mid-episode the box is parked (moved away, never moved onto the robot). Envs without a ceiling keep the
box parked 10 m below their env origin. Ground = base z - measured body height at the episode start.
Pure torch functions are CPU tested; register() and update() need Kit.
"""
from __future__ import annotations

import math
import os

import torch

SWITCH = "EX42_POSTURE_CEILING"
NAME = "posture_ceiling"
PRIM = "{ENV_REGEX_NS}/PostureCeiling"
PARK_DZ = -10.0
DEFAULTS = {"FRACTION": 0.5, "MARGIN": (0.08, 0.14), "AHEAD": (1.1, 2.0), "SIZE": (1.2, 3.0, 0.10)}
_FIRST = []


def enabled() -> bool:
    v = os.environ.get(SWITCH, "")
    if v not in ("", "0", "1"):
        raise ValueError(f"{SWITCH} must be 0 or 1 (got {v!r})")
    extra = [k for k in ("FRACTION", "MARGIN", "AHEAD", "SIZE") if os.environ.get(f"{SWITCH}_{k}", "")]
    if v != "1" and extra:
        raise ValueError(f"{SWITCH}_{extra[0]} set but {SWITCH} is not 1")
    if v == "1" and os.environ.get("EX42_POSTURE", "") != "1":
        raise ValueError(f"{SWITCH}=1 needs EX42_POSTURE=1")
    return v == "1"


def _floats(key, n):
    raw = os.environ.get(f"{SWITCH}_{key}", "")
    if not raw:
        d = DEFAULTS[key]
        return tuple(d) if isinstance(d, tuple) else (d,)
    try:
        vals = tuple(float(x) for x in raw.split(","))
    except ValueError:
        raise ValueError(f"{SWITCH}_{key} must be {n} comma-separated numbers (got {raw!r})") from None
    if len(vals) != n or not all(math.isfinite(x) for x in vals):
        raise ValueError(f"{SWITCH}_{key} must be {n} finite numbers (got {raw!r})")
    return vals


def settings() -> dict:
    (frac,) = _floats("FRACTION", 1)
    margin, ahead, size = _floats("MARGIN", 2), _floats("AHEAD", 2), _floats("SIZE", 3)
    if not 0.0 <= frac <= 1.0:
        raise ValueError(f"{SWITCH}_FRACTION must be in [0, 1]")
    if not (0.02 <= margin[0] <= margin[1] <= 0.5):
        raise ValueError(f"{SWITCH}_MARGIN must be 0.02 <= lo <= hi <= 0.5 (the body top sits 0.057 m above the base origin)")
    if not (0.6 <= ahead[0] <= ahead[1] <= 5.0):
        raise ValueError(f"{SWITCH}_AHEAD must be 0.6 <= lo <= hi <= 5 (the box must not spawn on the robot)")
    if min(size) <= 0:
        raise ValueError(f"{SWITCH}_SIZE must be three positive lengths")
    if ahead[0] - 0.5 * size[0] < 0.45:
        raise ValueError("ceiling near edge would sit over the robot at spawn (ahead lo - size_x / 2 < 0.45 m)")
    return {"fraction": frac, "margin": margin, "ahead": ahead, "size": size}


def ceiling_pose(base_xy, yaw, ground_z, h_cmd, margin, ahead, size_z):
    """(N, 7) root pose [x y z qw qx qy qz]: centre ahead along the heading, underside at ground + h_cmd + margin."""
    c, s = torch.cos(yaw), torch.sin(yaw)
    xy = base_xy + ahead[:, None] * torch.stack([c, s], dim=1)
    z = ground_z + h_cmd + margin + 0.5 * size_z
    zero = torch.zeros_like(yaw)
    quat = torch.stack([torch.cos(0.5 * yaw), zero, zero, torch.sin(0.5 * yaw)], dim=1)
    return torch.cat([xy, z[:, None], quat], dim=1)


def plan(on, active, new_episode, changed, draw):
    """-> (place, park, on_next) bool (N,). Place on a new episode for an active env that drew a ceiling; park every env
    that had one when its command changed mid-episode, lost its posture command, or started a new episode without one."""
    place = new_episode & active & draw
    park = (on & ~place) & (changed | ~active | new_episode)
    on_next = (on & ~park) | place
    return place, park, on_next


def _yaw(q_wxyz):
    w, x, y, z = q_wxyz.unbind(-1)
    return torch.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))


def register(env_cfg) -> bool:
    """Before gym.make: add the kinematic box to the scene (parked)."""
    if not enabled():
        return False
    import isaaclab.sim as sim_utils
    from isaaclab.assets import RigidObjectCfg

    if getattr(env_cfg.scene, NAME, None) is not None:
        raise ValueError("posture ceiling registered twice")
    cfg = settings()
    sx, sy, sz = cfg["size"]
    setattr(env_cfg.scene, NAME, RigidObjectCfg(
        prim_path=PRIM,
        spawn=sim_utils.CuboidCfg(
            size=(sx, sy, sz),
            rigid_props=sim_utils.RigidBodyPropertiesCfg(kinematic_enabled=True, disable_gravity=True),
            collision_props=sim_utils.CollisionPropertiesCfg(),
            visual_material=sim_utils.PreviewSurfaceCfg(diffuse_color=(0.8, 0.2, 0.2))),
        init_state=RigidObjectCfg.InitialStateCfg(pos=(0.0, 0.0, PARK_DZ))))
    print(f"{SWITCH} where=start fraction={cfg['fraction']:g} margin={cfg['margin']} ahead={cfg['ahead']} size={cfg['size']} "
          f"prim={PRIM} (not in /World/ground: map, foot scans and depth do not see it)", flush=True)
    return True


def update(env, st, changed, new_episode, body_height) -> None:
    """Called from ex42_posture.posture_command_obs after the command update. st.target[:, 0] is the absolute height."""
    raw = getattr(env, "unwrapped", env)
    cfg = getattr(raw, "_ex42_ceiling_cfg", None)
    if cfg is None:
        cfg = settings()
        raw._ex42_ceiling_cfg = cfg
        raw._ex42_ceiling_on = torch.zeros(env.num_envs, dtype=torch.bool, device=env.device)
    on = raw._ex42_ceiling_on
    draw = torch.rand(env.num_envs, device=env.device) < cfg["fraction"]
    place, park, on_next = plan(on, st.active.to(env.device), new_episode.to(env.device), changed.to(env.device), draw)
    ids = torch.nonzero(place | park).flatten()
    if ids.numel() == 0:
        raw._ex42_ceiling_on = on_next
        return
    robot = env.scene["robot"]
    root = robot.data.root_pos_w[ids]
    n = ids.numel()
    u = torch.rand((n, 2), device=env.device)
    (m0, m1), (a0, a1) = cfg["margin"], cfg["ahead"]
    ground = root[:, 2] - body_height[ids]
    pose = ceiling_pose(root[:, :2], _yaw(robot.data.root_quat_w[ids]), ground, st.target[ids, 0].to(root.dtype),
                        m0 + (m1 - m0) * u[:, 0], a0 + (a1 - a0) * u[:, 1], cfg["size"][2])
    parked = torch.cat([env.scene.env_origins[ids, :2], (env.scene.env_origins[ids, 2] + PARK_DZ)[:, None],
                        torch.tensor([1.0, 0.0, 0.0, 0.0], device=env.device).expand(n, 4)], dim=1)
    pose = torch.where(place[ids][:, None], pose, parked)
    env.scene[NAME].write_root_pose_to_sim(pose, env_ids=ids)
    raw._ex42_ceiling_on = on_next
    if not _FIRST and bool(place.any()):
        _FIRST.append(1)
        print(f"{SWITCH} first_place envs={int(place.sum())} clearance_mean_m="
              f"{float((pose[place[ids], 2] - 0.5 * cfg['size'][2] - ground[place[ids]]).mean()):.3f}", flush=True)
