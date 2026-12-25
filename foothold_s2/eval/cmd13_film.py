"""명령 13 종 시험을 «재는 그 실행 안에서» 한 대를 따라 찍는다. START · NVIDIA · v2 가 같은 카메라 · 조명 · 로봇 번호를 쓴다.

분류: 촬영 도구
작성: Claude 세션 (오흥재 지시, opaleye) · 2026-12-25
근거: 팀장 12/25 15:51 「gallery v2 처럼 명령에 잘 따르는지 영상 또한」 · sim/eval/eval_command_response.py 의 follow_camera
요지: 결과를 보기 전에 정한 규칙으로 로봇을 고르고, 스텝마다 한 장과 그 로봇의 속도를 남긴다
상태: 사용 중

로봇 규칙 (2026-12-25 16:07, 촬영 전에 정함. 어느 로봇의 결과도 보지 않았다):
  명령을 표의 순서로 놓고 지형을 계단 -> 상자 -> 경사 -> 거친 땅으로 돌려 가며 배정한다.
  그 지형 종류에서 가장 높은 레벨, 그중 번호가 가장 작은 로봇을 찍는다. 세 정책이 같은 번호다.
카메라 규칙: 9 월 축 2 와 같은 자리 (뒤 2.5 m · 왼쪽 1.55 m · 위 1.25 m, 앞 1.1 m 를 봄). 로봇의 위치는 따라가고 «방향은 출발 때 것으로 고정» 한다.
  9 월은 방향까지 따라갔는데, 그러면 제자리 회전에서 로봇이 가만히 있고 땅이 도는 것처럼 보인다.
"""
import json
import math
import os

KINDS = ("pyramid_stairs", "boxes", "hf_pyramid_slope", "random_rough")


def pick(index, tiles):
    """명령 순번과 칸 표 (kind · level) 로 찍을 env 번호를 정한다. 결과 값은 받지 않는다."""
    kind = KINDS[index % len(KINDS)]
    rows = [(int(t["level"]), i) for i, t in enumerate(tiles) if t["kind"] == kind]
    top = max(level for level, _ in rows)
    return min(i for level, i in rows if level == top), kind, top


def prepare(env_cfg, width=1920, height=1080, plane=False):
    """env 를 만들기 전에: 화면 크기와 겉모습 (하늘 조명 · 땅 무늬) 만 세 정책이 같게. 정책 입력은 광선이라 영향이 없다."""
    from isaaclab.envs import ViewerCfg
    from isaaclab_tasks.manager_based.locomotion.velocity.config.go2.rough_env_cfg import UnitreeGo2RoughEnvCfg

    look = UnitreeGo2RoughEnvCfg().scene
    # 기본 뷰어를 새로 놓는다. 로봇을 따라가는 뷰어 (asset_root) 가 남아 있으면 우리가 놓은 카메라를 매 장 덮어쓴다.
    env_cfg.viewer = ViewerCfg(resolution=(width, height), origin_type="world")
    for name in [n for n in vars(env_cfg.scene) if "light" in n]:
        setattr(env_cfg.scene, name, None)
    env_cfg.scene.sky_light = look.sky_light
    env_cfg.scene.terrain.visual_material = look.terrain.visual_material
    if plane:        # 무한 평면은 무늬를 못 받고 색 하나만 받는다. 안 주면 검은 바닥이라 다리가 안 보인다
        import isaaclab.sim as sim_utils

        env_cfg.scene.terrain.visual_material = sim_utils.PreviewSurfaceCfg(diffuse_color=(0.42, 0.44, 0.47))
    env_cfg.commands.base_velocity.debug_vis = False


class Film:
    def __init__(self, raw, out, policy):
        self.raw, self.out, self.policy = raw, out, policy
        raw.render_mode = "rgb_array"
        os.makedirs(out, exist_ok=True)

    def _aim(self):
        p = [float(v) for v in self.raw.scene["robot"].data.root_pos_w[self.env]]
        if self.at is None or math.dist(p, self.at) > 0.7:      # 처음이거나 다시 시작해 자리가 바뀜
            self.at = p
        else:                                                    # 걸음마다의 잔떨림만 누른다
            self.at = [a + 0.25 * (b - a) for a, b in zip(self.at, p)]
        (x, y, z), (fx, fy) = self.at, self.dir
        lx, ly = -fy, fx
        self.raw.sim.set_camera_view(eye=(x - 2.5 * fx + 1.55 * lx, y - 2.5 * fy + 1.55 * ly, z + 1.25),
                                     target=(x + 1.1 * fx, y + 1.1 * fy, z - 0.14))

    def begin(self, name, cmd, index=None, tiles=None, env=None):
        """`env` 를 주면 그 번호를, 안 주면 `pick` 규칙으로 고른다."""
        import imageio.v2 as imageio

        self.name, self.cmd, self.rows, self.at, self.fell = name, [float(v) for v in cmd], [], None, None
        self.cmds = []
        self.env, self.kind, self.level = pick(index, tiles) if env is None else (env, "plane", 0)
        w, x, y, z = (float(v) for v in self.raw.scene["robot"].data.root_quat_w[self.env])
        yaw = math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))
        self.dir = (math.cos(yaw), math.sin(yaw))
        self.dt = float(self.raw.step_dt)
        self.path = os.path.join(self.out, "%s.raw.mp4" % name)
        self.writer = imageio.get_writer(self.path, fps=round(1 / self.dt), codec="libx264", quality=None, macro_block_size=8,
                                         pixelformat="yuv420p", output_params=["-crf", "14", "-preset", "fast"])
        self._aim()
        for _ in range(8):
            self.raw.render()

    def frame(self, dones, cmd=None):
        from render_capture import capture_lit_frame

        d, e = self.raw.scene["robot"].data, self.env
        done = bool(dones[e])
        if done and self.fell is None:
            self.fell = len(self.rows)
        self.rows.append([float(d.root_lin_vel_b[e, 0]), float(d.root_lin_vel_b[e, 1]), float(d.root_ang_vel_b[e, 2]), done])
        self.cmds.append([float(v) for v in (self.cmd if cmd is None else cmd)])
        self._aim()
        self.raw.render()                                        # 카메라를 옮긴 직후 한 장은 버린다 (9 월과 같은 까닭)
        self.writer.append_data(capture_lit_frame(self.raw)[0])

    def end(self):
        self.writer.close()
        json.dump({"policy": self.policy, "command_name": self.name, "command": self.cmd, "env": self.env, "kind": self.kind, "level": self.level,
                   "dt": self.dt, "reset_frames": [i for i, r in enumerate(self.rows) if r[3]], "columns": ["vx", "vy", "wz", "done"], "rows": self.rows, "commands": self.cmds},
                  open(os.path.join(self.out, "%s.json" % self.name), "w"))
        print("FILM", self.policy, self.name, "env", self.env, self.kind, "L%d" % self.level, "fell", self.fell, flush=True)
