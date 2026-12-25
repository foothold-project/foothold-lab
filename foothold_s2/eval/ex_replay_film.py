"""평가 도구를 «그대로» 돌리며 몸 상태를 적어 두고, 끝난 자리에서 고른 네 대를 한 대씩 다시 그려 한 화면 (2x2) 으로 묶는다.

분류: 촬영 도구
작성: Claude 세션 (오흥재 지시, opaleye) · 2026-12-25
근거: SPEC-R4c (EX-42 · EX-41 만의 시험 영상). 그 시험들은 많은 로봇이 같은 자리에서 겹쳐 출발하므로 (밀기 1,536 대, 빔 64 대) 그냥 찍으면 겹쳐 보인다
요지: 측정에는 손대지 않는다. env.step 뒤의 몸 위치 · 관절 각을 적고, 평가가 끝나 프로세스를 닫기 직전에 그 상태를 되돌려 놓으며 그린다. 새로 굴리는 물리는 없다
상태: 사용 중

    python ex_replay_film.py <계획.json> <평가 모듈 또는 자식 .py> <그 도구의 인자...>
계획: {"out": 폴더, "every": 2, "camera": [뒤, 왼쪽, 위], "heading": "world" | "start", "follow": 0.06 | 0.25,
       "shots": [{"name": 이름, "segment": 몇 번째 굴림, "envs": [번호 넷] | "stairs"}]}
로봇 번호와 카메라는 이 계획에 적힌 것이고, 결과를 보기 전에 쓴다.
"""
import importlib.util
import json
import math
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def stairs_four(tiles):
    """계단 종류 둘 (밖으로 걸으면 내려가는 것 · 올라가는 것) 에서 번호가 가장 작은 두 대씩."""
    return [i for kind in ("pyramid_stairs", "pyramid_stairs_inv") for i in [n for n, t in enumerate(tiles) if t["kind"] == kind][:2]]


class Tap:
    def __init__(self, plan):
        self.plan, self.raw, self.fresh, self.seg, self.log, self.tiles, self.done = plan, None, True, -1, {}, {}, False
        self.last_tiles = None

    def install(self):
        import torch
        from isaaclab.envs import ManagerBasedRLEnv

        spec = importlib.util.spec_from_file_location("cmd13_film", os.path.join(HERE, "cmd13_film.py"))
        look = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(look)
        tap, init, step, reset = self, ManagerBasedRLEnv.__init__, ManagerBasedRLEnv.step, ManagerBasedRLEnv.reset

        def new_init(env, cfg, *args, **kwargs):
            look.prepare(cfg, 960, 540)
            init(env, cfg, *args, **kwargs)
            tap.raw = env

        def new_reset(env, *args, **kwargs):
            tap.fresh = True
            return reset(env, *args, **kwargs)

        def new_step(env, action):
            if tap.fresh:
                tap.seg, tap.fresh = tap.seg + 1, False
                tap.log[tap.seg], tap.tiles[tap.seg] = [], tap.last_tiles
            out = step(env, action)
            if any(s["segment"] == tap.seg for s in tap.plan["shots"]):
                d = env.scene["robot"].data
                cmd = env.command_manager.get_term("base_velocity").vel_command_b[:, :3]
                tap.log[tap.seg].append(torch.cat([d.root_pos_w, d.root_quat_w, d.root_lin_vel_b[:, :2], d.root_ang_vel_b[:, 2:3], cmd,
                                                   env.reset_buf[:, None].float(), d.joint_pos], 1).cpu())
            return out

        ManagerBasedRLEnv.__init__, ManagerBasedRLEnv.reset, ManagerBasedRLEnv.step = new_init, new_reset, new_step
        from foothold_s2.eval import map_mode_cells

        rows = map_mode_cells.terrain_rows

        def new_rows(*args, **kwargs):
            tap.last_tiles = rows(*args, **kwargs)
            return tap.last_tiles

        map_mode_cells.terrain_rows = new_rows

    def replay(self):
        if self.done or self.raw is None:
            return
        self.done = True
        import imageio.v2 as imageio
        import numpy as np
        import omni.usd
        import torch
        from pxr import UsdGeom

        sys.path.append(os.path.join(HERE, "..", "..", "sim", "eval"))
        from render_capture import capture_lit_frame

        raw, plan = self.raw, self.plan
        raw.render_mode = "rgb_array"
        os.makedirs(plan["out"], exist_ok=True)
        stage, robot = omni.usd.get_context().get_stage(), raw.scene["robot"]
        body = [UsdGeom.Imageable(stage.GetPrimAtPath("/World/envs/env_%d/Robot" % i)) for i in range(raw.num_envs)]
        for b in body:
            b.MakeInvisible()
        # 숨김만으로는 첫 번째 대를 그리는 동안 나머지가 그대로 보였다. 아예 화면 밖 (100 m 아래) 으로도 보낸다
        away = robot.data.root_state_w[:, :7].clone()
        away[:, 2] -= 100.0
        back, left, up = plan["camera"]
        for shot in plan["shots"]:
            log = torch.stack(self.log[shot["segment"]])                       # 걸음, 대, 칸
            envs = stairs_four(self.tiles[shot["segment"]]) if shot["envs"] == "stairs" else shot["envs"]
            tiles = self.tiles[shot["segment"]]
            quads = []
            with torch.inference_mode():
                for e in envs:
                    robot.write_root_pose_to_sim(away)
                    body[e].MakeVisible()
                    ids = torch.tensor([e], device=raw.device)
                    w, x, y, z = log[0, e, 3:7].tolist()
                    yaw = 0.0 if plan["heading"] == "world" else math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))
                    fx, fy, at, frames = math.cos(yaw), math.sin(yaw), None, []
                    for k in range(0, len(log), plan["every"]):
                        s = log[k, e].to(raw.device)
                        robot.write_root_pose_to_sim(s[None, :7], env_ids=ids)
                        robot.write_joint_state_to_sim(s[None, 14:], torch.zeros_like(s[None, 14:]), env_ids=ids)
                        p = s[:3].tolist()
                        jump = at is None or math.dist(p, at) > 1.5
                        at = p if jump else [a + plan["follow"] * (b - a) for a, b in zip(at, p)]
                        cx, cy, cz = at
                        raw.sim.set_camera_view(eye=(cx - back * fx - left * fy, cy - back * fy + left * fx, cz + up),
                                                target=(cx + 0.5 * fx, cy + 0.5 * fy, cz - 0.1))
                        raw.sim.forward()
                        for _ in range(8 if jump else 1):
                            raw.render()
                        frames.append(capture_lit_frame(raw)[0])
                    body[e].MakeInvisible()
                    quads.append(frames)
            path = os.path.join(plan["out"], shot["name"])
            with imageio.get_writer(path + ".raw.mp4", fps=round(1 / (raw.step_dt * plan["every"])), codec="libx264", quality=None, macro_block_size=8,
                                    pixelformat="yuv420p", output_params=["-crf", "14", "-preset", "fast"]) as writer:
                for a, b, c, d in zip(*quads):
                    writer.append_data(np.vstack([np.hstack([a, b]), np.hstack([c, d])]))
            json.dump({"name": shot["name"], "envs": envs, "every": plan["every"], "dt": float(raw.step_dt),
                       "kinds": [tiles[e] for e in envs] if tiles else None,
                       "columns": ["x", "y", "z", "vx", "vy", "wz", "cmd_vx", "cmd_vy", "cmd_wz", "done"],
                       "rows": [log[:, e, [0, 1, 2, 7, 8, 9, 10, 11, 12, 13]].tolist() for e in envs]},
                      open(path + ".json", "w"), default=lambda v: v.item())
            print("REPLAY_FILM", shot["name"], "envs", envs, "frames", len(quads[0]), flush=True)


def main():
    plan, target = json.load(open(sys.argv[1])), sys.argv[2]
    tap = Tap(plan)
    from isaaclab.app import AppLauncher

    start, leave = AppLauncher.__init__, os._exit

    def new_start(self, *args, **kwargs):
        start(self, *args, **kwargs)
        tap.install()
        close = self.app.close

        def new_close(*a, **k):
            tap.replay()
            return close(*a, **k)

        self.app.close = new_close

    def new_leave(code):
        if code == 0:
            try:
                tap.replay()
            except BaseException:
                import traceback

                traceback.print_exc()
                sys.stderr.flush()
                leave(7)
        leave(code)

    AppLauncher.__init__, os._exit = new_start, new_leave
    sys.argv = [target] + sys.argv[3:] + ["--enable_cameras"]
    runpy.run_path(target, run_name="__main__") if target.endswith(".py") else runpy.run_module(target, run_name="__main__", alter_sys=True)
    tap.replay()


if __name__ == "__main__":
    main()
