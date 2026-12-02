"""분류: HiPAN 결과 영상 · Isaac 3D 칸 촬영
작성: Claude 세션 (오흥재 지시, sauger)
근거: local_1202/capture_1202_3d.py (--room-view, m2400 기록과 끝 틱 7/7 일치) · layout-1203 README (갑 틀 3D 칸) · hl_bench.BenchRecorder (틱 t 행 = t+1 번째 env.step 뒤)
요지: 고정 평가 (m2400 저장본 · 시드 0 · 수준 99 · 1,200 env) 를 다시 돌리며 Room 과제 둘의 뒤따름 카메라를 틱마다 한 장씩 찍는다.
      기록 궤적과 틱마다 위치를 대조하고, --pin auto 면 어긋난 틱에 몸 뿌리 자세를 기록값으로 되돌려 2D 칸과 같은 시각 축을 지킨다.
상태: 로컬 Kit 스모크 (--max-ticks) 만 확인. Pod 전체 실행 미확인.

틱 t 의 그림 = t+1 번째 상위 step 뒤 장면 = 기록 traj[t] = 2D 갑 틀이 틱 t 에 그리는 자리.
출력: <out>/room<과제>/f<틱 4자리>.jpg · <out>/room<과제>/poses.json · <out>/capture.json
"""
import argparse
import hashlib
import json
import math
import time
import traceback
from pathlib import Path

from foothold_s2.nav import kit_factories

TASKS_DEFAULT = (163, 190)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", type=Path, required=True, help="m2400 저장본 (model_2400.pt)")
    p.add_argument("--archive", type=Path, required=True, help="m2400 평가 out 폴더 (episodes.jsonl · room_s0_traj.npz · bench.json · MANIFEST.sha256)")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--tasks", type=int, nargs="+", default=list(TASKS_DEFAULT))
    p.add_argument("--size", type=int, nargs=2, default=(1680, 850), help="촬영 크기 (갑 3D 칸 840x425 의 2 배)")
    p.add_argument("--pin", choices=("auto", "off", "always"), default="auto",
                   help="auto: 기록과 위치 > --pin-m 또는 yaw > --pin-deg 면 그 틱에 몸 뿌리를 기록 자세로 · off: 순수 재실행")
    p.add_argument("--pin-m", type=float, default=0.03)
    p.add_argument("--pin-deg", type=float, default=3.0)
    p.add_argument("--max-ticks", type=int, default=0, help="스모크: 이 틱까지만")
    p.add_argument("--jpeg-quality", type=int, default=93)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    cfg = kit_factories.load_config()
    kit_factories.launch_app(cfg, with_camera=True)
    rc = 0
    try:
        capture(args)
    except BaseException:
        rc = 1
        (args.out / "FAILED.txt").write_text(traceback.format_exc())
        print(traceback.format_exc(), flush=True)
    finally:
        kit_factories.finish(rc)
    return rc


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def quat_wxyz(roll, pitch, yaw):
    cr, sr = math.cos(roll / 2), math.sin(roll / 2)
    cp, sp = math.cos(pitch / 2), math.sin(pitch / 2)
    cy, sy = math.cos(yaw / 2), math.sin(yaw / 2)
    return [cr * cp * cy + sr * sp * sy, sr * cp * cy - cr * sp * sy,
            cr * sp * cy + sr * cp * sy, cr * cp * sy - sr * sp * cy]


def wrap(a):
    return math.atan2(math.sin(a), math.cos(a))


class Archive:
    """기록 평가에서 과제의 에피소드 줄과 틱 배열. 해시는 MANIFEST 로 대조."""

    def __init__(self, out, kind="room"):
        import numpy as np
        manifest = {ln.split()[-1]: ln.split()[0] for ln in (out / "MANIFEST.sha256").read_text().splitlines() if ln.strip()}
        for name in ("episodes.jsonl", f"{kind}_s0_traj.npz"):
            if sha256(out / name) != manifest[name]:
                raise ValueError(f"archive hash mismatch: {name}")
        self.bench = json.loads((out / "bench.json").read_text())
        self.episodes = {}
        with (out / "episodes.jsonl").open() as f:
            for row in map(json.loads, f):
                if row["seed"] == 0:
                    self.episodes[row["type"], row["task_id"]] = row
        with np.load(out / f"{kind}_s0_traj.npz") as z:
            self.traj, self.env_ids = z["traj"], z["env_ids"]
            self.fields = {str(n): i for i, n in enumerate(z["fields"])}

    def track(self, kind, task):
        ep = self.episodes[kind, task]
        j = int((self.env_ids == ep["env_id"]).nonzero()[0][0])
        tr = self.traj[: len(ep["path_xy"]), j].astype(float)
        return ep, tr


def capture(args):
    import numpy as np
    import torch
    from PIL import Image
    from pxr import Gf, UsdGeom
    import omni.replicator.core as rep
    import omni.usd

    from foothold_s2.nav import bench_tasks, hl_bench, hl_eval, hl_train, room_generator, teacher_maps, teacher_obs
    from review_scene_3d import ReviewScene

    t0 = time.time()
    arc = Archive(args.archive)
    model_sha = sha256(args.model)
    nav, task = kit_factories.teacher_env()
    if model_sha != arc.bench["model_sha256"] or task.table_sha256 != arc.bench["table_sha256"]:
        raise ValueError("model or task table differs from the archived m2400 run")
    env = hl_train.TeacherVecEnv(nav, task, "cuda:0")
    raw = nav.raw
    actor, _, iteration = hl_eval.load_actor(args.model, device=env.device)

    # capture_1202_3d.py 와 같은 시작 (기록과 끝 틱 7/7 일치한 순서)
    torch.manual_seed(0)
    np.random.seed(0)
    task.rng = np.random.default_rng(0)
    hl_eval.fix_levels(task, [hl_bench.FINAL_LEVEL] * task.n, fresh=False)
    obs = env.reset()
    robot = raw.scene["robot"]
    positions = env._pos_room(env.state, np.arange(task.n))
    locations = {(task.bench_docs[r]["type"], hl_bench.task_of(task.bench_docs, r, positions[i])): i
                 for i, r in enumerate(task.room_id)}

    stage = omni.usd.get_context().get_stage()
    w, h = args.size
    F = arc.fields
    records, rooms = [], {}
    kind = "room"
    for number in args.tasks:
        key = (kind, number)
        ep, tr = arc.track(kind, number)
        index = locations[key]
        if index != ep["env_id"] or np.linalg.norm(positions[index] - ep["start_xy"]) > .12:
            raise ValueError(f"environment assignment changed: {key}")
        if not np.allclose(task.goal[index], ep["goal_xy"], atol=1e-6):
            raise ValueError(f"wrong runtime goal: {key}")
        if kind not in rooms:
            doc = task.bench_docs[task.room_id[index]]
            rooms[kind] = room_generator.build_room(room_generator.load_spec(bench_tasks.NAV / doc["room_spec"]))
        cam = UsdGeom.Camera.Define(stage, f"/World/HiPANIsaac3D_{number}")
        cam.GetClippingRangeAttr().Set(Gf.Vec2f(.08, 60.))
        cam.GetFocalLengthAttr().Set(22.)
        cam.GetHorizontalApertureAttr().Set(28.)
        cam.GetVerticalApertureAttr().Set(28. * h / w)
        xf = UsdGeom.Xformable(cam).AddTransformOp()
        product = rep.create.render_product(str(cam.GetPath()), (w, h))
        ann = rep.AnnotatorRegistry.get_annotator("rgb", device="cpu")
        ann.attach([product.path])
        folder = args.out / f"room{number}"
        folder.mkdir(exist_ok=True)
        records.append({"key": key, "index": index, "ep": ep, "tr": tr, "n": len(tr), "folder": folder,
                        "camera": cam, "xform": xf, "annotator": ann, "product": product,
                        "world_to_room": positions[index] - env.state.pos_w[index, :2],
                        "room_floor_offset": float(env.state.pos_w[index, 2] - env.state.pos_local[index, 2]),
                        "z_off": float(env.state.pos_w[index, 2] - env.state.pos_local[index, 2]),
                        "path": [], "poses": [], "pins": 0, "max_dev_m": 0., "max_dev_deg": 0.,
                        "previous_yaw": None, "end": None})

    class Bench:  # ReviewScene 이 읽는 꼴
        episodes = {r["key"]: r["ep"] for r in records}

    by_kind = {}
    for r in records:
        by_kind.setdefault(r["key"][0], []).append(np.asarray(r["world_to_room"], float))
    for k, offs in by_kind.items():
        if any(np.abs(o - offs[0]).max() > 1e-4 for o in offs):
            raise ValueError(f"tasks of {k} sit in different terrain tiles; ReviewScene draws one room per kind: {offs}")
    review = ReviewScene(stage, raw, records, rooms, Bench)
    # 다른 env 로봇은 숨긴다 (capture_1202_3d --clear-view 와 같음)
    keep = {r["index"] for r in records}
    for i, env_path in enumerate(raw.scene.env_prim_paths):
        if i not in keep:
            UsdGeom.Imageable(stage.GetPrimAtPath(env_path)).MakeInvisible()

    def camera_pose(rec, pos, yaw):
        """capture_1202_3d.py --room-view 의 카메라 (뒤 2 m · 벽을 피해 높이 · 옆 각도를 고름)."""
        prior = rec["previous_yaw"]
        if prior is not None:
            yaw = prior + .55 * wrap(yaw - prior)
        rec["previous_yaw"] = yaw
        fractions = np.linspace(.16, 1., 14)
        room_xy = pos[:2] + rec["world_to_room"]
        room = rooms[kind]
        ground = float(review.floor(room, room_xy)) + review.offsets[kind][2]
        local_target_z = pos[2] + .08 - ground
        top = height_top
        best = None
        for offset in (0., -.30, .30, -.60, .60, -.90, .90, -1.12, 1.12):
            shift = -2. * np.array([math.cos(yaw + offset), math.sin(yaw + offset)])
            samples = room_xy + fractions[:, None] * shift
            cell = np.floor(samples / room_generator.RES).astype(int)
            inside = np.all((cell >= 0) & (cell < room_generator.N), axis=1)
            cell = cell.clip(0, room_generator.N - 1)
            obstacles = np.where(inside, top[cell[:, 0], cell[:, 1]], 2.0)
            for high in (1.55, 1.75, 1.95):
                ray = local_target_z + (high - local_target_z) * fractions
                conflict = float(np.maximum(obstacles + .06 - ray, 0.).sum())
                c = (6. * conflict + .44 * abs(offset) + .06 * abs(high - 1.75), ground + high - pos[2], offset)
                best = c if best is None or c < best else best
        _, height, side = best
        ahead = np.array([math.cos(yaw), math.sin(yaw)])
        target = pos + [*.78 * ahead, .08]
        eye = pos + [-2. * math.cos(yaw + side), -2. * math.sin(yaw + side), height]
        rec["xform"].Set(Gf.Matrix4d().SetLookAt(Gf.Vec3d(*eye), Gf.Vec3d(*target), Gf.Vec3d(0., 0., 1.)).GetInverse())

    voxels = teacher_maps.RoomVoxels.from_room(rooms[kind])
    layers = teacher_maps.Z_MIN + (np.arange(teacher_maps.NZ) + 1) * teacher_maps.RES
    height_top = np.max(np.where(voxels.occ, layers, teacher_maps.Z_MIN), axis=-1)

    def rgb(rec):
        d = rec["annotator"].get_data()
        if d is None or d.ndim != 3 or d.shape[:2] != (h, w):
            return None
        return d[..., :3]

    def shoot(rec):
        raw.sim.render()
        px = rgb(rec)
        tries = 0
        while (px is None or np.asarray(px).mean() < 8.) and tries < 12:
            raw.sim.render()
            px = rgb(rec)
            tries += 1
        if px is None or np.asarray(px).mean() < 8.:
            raise RuntimeError(f"camera has no valid RGB image: {rec['key']}")
        return np.array(px, copy=True)

    if hasattr(raw.sim, "RenderMode"):
        raw.sim.set_render_mode(raw.sim.RenderMode.PARTIAL_RENDERING)
    sel = np.array([r["index"] for r in records])
    for rec, pos, yaw in zip(records, env.state.pos_w[sel], teacher_obs.yaw_from_quat_wxyz(env.state.quat_w[sel])):
        camera_pose(rec, np.asarray(pos, float), float(yaw))
    for _ in range(6):
        raw.sim.render()
    nav.raw.sim.has_rtx_sensors = lambda: False

    horizon = max(r["n"] for r in records)
    if args.max_ticks:
        horizon = min(horizon, args.max_ticks)
    print("ISAAC3D_START " + json.dumps({"tasks": [[*r["key"], r["index"], r["n"]] for r in records], "horizon": horizon,
                                          "pin": args.pin, "size": [w, h], "iteration": iteration}), flush=True)
    dev_t = torch.device(env.device)
    write_pose = getattr(robot, "write_root_link_pose_to_sim", None) or robot.write_root_pose_to_sim
    from foothold_s2 import lab_compat
    pin_mode = args.pin
    pin_error = None
    tick = 0
    with torch.inference_mode():
        while tick < horizon:
            obs, _, _, _, _ = env.step(actor(obs))
            yaw_now = teacher_obs.yaw_from_quat_wxyz(env.state.quat_w[sel])
            xy_now = env._pos_room(env.state, sel)
            for j, rec in enumerate(records):
                if tick >= rec["n"] or rec["end"] is not None:
                    continue
                index = rec["index"]
                if env.state.done[index]:
                    rec["end"] = {"tick": tick, "why": "capture env ended before the archive"}
                    if args.pin == "off":
                        continue
                    raise RuntimeError(f"capture ended early at tick {tick} for {rec['key']} (archive n={rec['n']})")
                row = rec["tr"][tick]
                ax, ay, ayaw = row[F["x"]], row[F["y"]], row[F["yaw"]]
                dev_m = float(np.hypot(xy_now[j, 0] - ax, xy_now[j, 1] - ay))
                dev_deg = abs(math.degrees(wrap(float(yaw_now[j]) - ayaw)))
                rec["max_dev_m"] = max(rec["max_dev_m"], dev_m)
                rec["max_dev_deg"] = max(rec["max_dev_deg"], dev_deg)
                pinned = pin_mode == "always" or (pin_mode == "auto" and (dev_m > args.pin_m or dev_deg > args.pin_deg))
                if pinned:
                    # 다음 step 이 기록 자세에서 시작하게 한다. 이 틱 그림은 고치기 전 자세 (어긋남 dev_m 이 poses.json 에 남는다)
                    wx, wy = ax - rec["world_to_room"][0], ay - rec["world_to_room"][1]
                    wz = row[F["z"]] + rec["z_off"]
                    q = lab_compat.quat_to_sim(torch.tensor(quat_wxyz(row[F["roll"]], row[F["pitch"]], ayaw)))
                    pose = torch.tensor([[wx, wy, wz, *q.tolist()]], dtype=torch.float32, device=dev_t)
                    try:
                        write_pose(pose, env_ids=torch.tensor([index], device=dev_t))
                        rec["pins"] += 1
                    except Exception as e:  # 이 판의 쓰기 API 가 다르면 되돌림 없이 계속 (어긋남은 poses.json 에 남고 compose 가 판정)
                        pin_error, pin_mode, pinned = repr(e), "off", False
                        print("ISAAC3D_PIN_DISABLED " + pin_error, flush=True)
                pos = np.asarray(env.state.pos_w[index], float)
                cam_yaw, room_xy = float(yaw_now[j]), (float(xy_now[j, 0]), float(xy_now[j, 1]))
                rec["path"].append([*room_xy, cam_yaw])
                camera_pose(rec, pos, cam_yaw)
                review.activate({index})
                review.trail(rec)
                px = shoot(rec)
                Image.fromarray(px).save(rec["folder"] / f"f{tick:04d}.jpg", quality=args.jpeg_quality)
                rec["poses"].append({"tick": tick, "x": room_xy[0], "y": room_xy[1], "yaw": cam_yaw,
                                     "dev_m": round(dev_m, 4), "dev_deg": round(dev_deg, 2), "pinned": bool(pinned)})
            tick += 1
            if tick % 50 == 0:
                print("ISAAC3D " + json.dumps({"tick": tick, "sec": round(time.time() - t0),
                                               "pins": [r["pins"] for r in records],
                                               "max_dev_m": [round(r["max_dev_m"], 3) for r in records]}), flush=True)

    summary = {"model_sha256": model_sha, "table_sha256": task.table_sha256, "iteration": iteration,
               "pin": args.pin, "pin_final": pin_mode, "pin_error": pin_error,
               "lab_major": lab_compat.lab_major(), "pin_m": args.pin_m, "pin_deg": args.pin_deg, "size": [w, h],
               "seconds": round(time.time() - t0, 1), "smoke": bool(args.max_ticks), "tasks": []}
    for rec in records:
        (rec["folder"] / "poses.json").write_text(json.dumps(rec["poses"]) + "\n")
        frames = len(list(rec["folder"].glob("f*.jpg")))
        summary["tasks"].append({"type": rec["key"][0], "task": rec["key"][1], "env_id": rec["index"],
                                 "archive_reason": rec["ep"]["reason"], "archive_ticks": rec["n"], "frames": frames,
                                 "pins": rec["pins"], "max_dev_m_before_pin": round(rec["max_dev_m"], 4),
                                 "max_dev_deg_before_pin": round(rec["max_dev_deg"], 2), "early_end": rec["end"]})
        if not args.max_ticks and frames != rec["n"]:
            raise RuntimeError(f"incomplete frames for {rec['key']}: {frames} of {rec['n']}")
    (args.out / "capture.json").write_text(json.dumps(summary, indent=1) + "\n")
    print("ISAAC3D_DONE " + json.dumps(summary), flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
