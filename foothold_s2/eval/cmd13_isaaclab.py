"""START 명령 13 종 시험 (eval_map_modes --command-suite extended) 을 NVIDIA · v2 정책으로 재는 진입점.

START 쪽과 같게 두는 것: 합친 메시 · 칸 배정 (64 대) · 출발 위치와 방향 범위 · 관절 초기화 · 마찰 0.8/0.6 · 종료 조건 · 300 스텝 · 요약 함수.
정책 자기 것: 관측 235 칸 (몸 선속도 · 정답 높이 스캔 187 포함), 모터 모델, 행동 크기.
    python -m foothold_s2.eval.cmd13_isaaclab --policy v2 --checkpoint <pt> --mesh-dir <폴더> --plan <ex42-prep.yaml> --out <폴더> --headless --device cuda:0
"""
import importlib

for _m in ("h5py", "torch", "tensordict", "rsl_rl.runners"):
    importlib.import_module(_m)

import argparse
import copy
import json
import os
import sys

from isaaclab.app import AppLauncher

parser = argparse.ArgumentParser()
parser.add_argument("--policy", choices=["nvidia", "v2"], required=True)
parser.add_argument("--checkpoint", required=True)
parser.add_argument("--mesh-dir", required=True)
parser.add_argument("--plan", required=True)
parser.add_argument("--out", required=True)
parser.add_argument("--eval-seed", type=int, default=42)
parser.add_argument("--steps", type=int, default=300)
parser.add_argument("--scan", choices=["true", "flat"], default="true")
parser.add_argument("--scan_value", type=float, default=None)
parser.add_argument("--film-dir", default=None, help="주면 명령마다 정한 한 대를 따라 찍는다 (cmd13_film)")
AppLauncher.add_app_launcher_args(parser)
args = parser.parse_args()
if args.film_dir:
    args.enable_cameras = True
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "sim", "eval"))
os.makedirs(args.out, exist_ok=True)
app = AppLauncher(args).app

import numpy as np  # noqa: E402
import torch  # noqa: E402

from foothold_s2.eval import adapters, cmd13_film, ex42_friction, fixed_terrain, manifest, map_mode_cells, terrain_sets  # noqa: E402
from foothold_s2.eval.ex42_mesh_eval import attach  # noqa: E402

ENVS = 64
FRICTION = ex42_friction.load_policy(args.plan)
base = terrain_sets.isaaclab_adapter(args.policy, "unseen10")


class Cmd13Adapter(adapters.IsaacLabAdapter):
    def _configure_command(self, env_cfg, base_cmd):
        super()._configure_command(env_cfg, base_cmd)
        from foothold_s2.tasks.s2_sb_cfg import FootholdS2SBEnvCfg

        start = FootholdS2SBEnvCfg()
        env_cfg.events.reset_base = copy.deepcopy(start.events.reset_base)
        env_cfg.events.reset_robot_joints = copy.deepcopy(start.events.reset_robot_joints)
        env_cfg.events.physics_material = None
        env_cfg.terminations = copy.deepcopy(start.terminations)
        self.mesh = attach(env_cfg, args.mesh_dir)
        ex42_friction.configure(env_cfg, FRICTION)
        if args.film_dir:
            cmd13_film.prepare(env_cfg)


ad = Cmd13Adapter(name=args.policy, env_cfg_class=base.env_cfg_class, apply_gap_aware=base.apply_gap_aware, std_form=base.std_form)
ad.scan = None if args.scan == "true" else dict(mode=args.scan, value=args.scan_value)
generator, _ = terrain_sets.v2_generator("unseen10")          # 자리만 채운다. _configure_command 가 합친 메시로 바꾼다
built = ad.make_env(generator=generator, num_envs=ENVS, duration_s=20.0, seed=args.eval_seed, difficulty=None,
                    base_cmd=[(0.0, 0.0, 0.0)] * ENVS, device=args.device)
raw = built["raw"]
friction = ex42_friction.install_and_verify(raw, FRICTION)
env, policy, _nn, _obs = ad.load_policy(built, args.checkpoint)
robot, term, dt, dev = raw.scene["robot"], raw.command_manager.get_term("base_velocity"), raw.step_dt, raw.device
contact = raw.scene.sensors["contact_forces"]
base_id = contact.body_names.index("base")
film = cmd13_film.Film(raw, args.film_dir, args.policy) if args.film_dir else None
res = {"policy": args.policy, "checkpoint": args.checkpoint, "checkpoint_sha256": manifest.file_sha256(args.checkpoint), "envs": ENVS,
       "steps": args.steps, "policy_dt_s": dt, "eval_seed": args.eval_seed, "scan": args.scan, "scan_value": args.scan_value,
       "command_suite": "extended", "mesh_sha256": ad.mesh["mesh_sha256"], "evaluation_friction": friction, "adapter_changes": ad.changes,
       "adapter_checks": ad.checks, "termination_terms": list(raw.termination_manager.active_terms),
       "event_terms": {k: list(v) for k, v in raw.event_manager.active_terms.items()}, "source_sha256": manifest.file_sha256(__file__), "modes": {args.scan: {}}}

for index, (cname, cmd) in enumerate(map_mode_cells.commands("extended").items()):
    torch.manual_seed(args.eval_seed)
    env.reset()
    res["fixed_terrain"] = fixed_terrain.apply(raw, None, cols=ad.mesh["eval_cols"])
    env.reset()
    lv, ty = (t.cpu().numpy() for t in (raw.scene.terrain.terrain_levels, raw.scene.terrain.terrain_types))
    if fixed_terrain.assignment_sha256(lv, ty) != res["fixed_terrain"]["assignment_sha256"]:
        raise RuntimeError("고정 지형 칸이 reset 뒤에 바뀌었다")
    tiles = map_mode_cells.terrain_rows(lv, ty, ad.mesh["eval_columns"])
    want = torch.tensor(cmd, device=dev)
    term.vel_command_b[:, :3] = want
    obs = env.get_observations()
    alive = torch.ones(ENVS, dtype=torch.bool, device=dev)
    touched = torch.zeros(ENVS, dtype=torch.bool, device=dev)          # 참고: 몸통이 1 N 넘게 닿은 적이 있는가 (9월 종료 조건)
    xy0 = robot.data.root_pos_w[:, :2].clone()
    origin = raw.scene.env_origins[:, :2]
    start_xy, start_quat = (xy0 - origin).cpu().numpy(), robot.data.root_quat_w.cpu().numpy()
    reasons = {n: 0 for n in raw.termination_manager.active_terms}
    log = {k: [] for k in ("vx", "vy", "wz", "al", "xy")}
    if film:
        film.begin(cname, cmd, index, tiles)
    for _k in range(args.steps):
        term.vel_command_b[:, :3] = want
        with torch.inference_mode():
            action = policy(obs)
        obs, _r, dones, _x = env.step(action.clone())
        if not torch.equal(term.vel_command_b[:, :3], want.expand(ENVS, 3)) and not dones.any():
            raise RuntimeError("고정 명령이 스텝 뒤에 바뀌었다")
        for name in reasons:
            reasons[name] += int((raw.termination_manager.get_term(name) & alive).sum())
        alive = alive & ~dones.bool()
        touched |= alive & (contact.data.net_forces_w_history[:, :, base_id].norm(dim=-1).amax(1) > 1.0)
        for key, value in (("vx", robot.data.root_lin_vel_b[:, 0]), ("vy", robot.data.root_lin_vel_b[:, 1]),
                           ("wz", robot.data.root_ang_vel_b[:, 2]), ("al", alive), ("xy", robot.data.root_pos_w[:, :2])):
            log[key].append(value.clone())
        if film:
            film.frame(dones)
    if film:
        film.end()
    vx, vy, wz, al, xy = (torch.stack(log[k]).cpu().numpy() for k in ("vx", "vy", "wz", "al", "xy"))
    row = map_mode_cells.summarize(cmd, tiles, vx, vy, wz, al, alive.cpu().numpy(), dt, xy0.cpu().numpy(), xy[-1], xy)
    row["alive_envs_at_end"] = int(alive.sum())
    row["first_termination_reasons"] = reasons
    row["base_contact_envs_record_only"] = int(touched.sum())
    res["modes"][args.scan][cname] = row
    np.savez(os.path.join(args.out, "env_arrays_%s_%s.npz" % (args.scan, cname)), vx=vx, vy=vy, wz=wz, alive=al, alive_end=al[-1], dt=dt,
             start_xy=start_xy, start_quat=start_quat, base_contact=touched.cpu().numpy(), kind=np.array([t["kind"] for t in tiles]), terrain_level=lv, terrain_col=ty)
    print("CMD13", args.policy, cname, row["alive_envs_at_end"], row["base_contact_envs_record_only"], flush=True)

manifest.write_json(os.path.join(args.out, "map_modes.json"), res)
print("CMD13_DONE", flush=True)
sys.stdout.flush()
os._exit(0)
