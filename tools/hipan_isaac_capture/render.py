"""(사본: layout-1203/src/render.py · 바뀐 것은 3D 칸 글을 LABEL3D 로 뺀 것 하나)
HiPAN 결과 영상 배치 시안 셋 (갑 · 을 · 병) 을 1920x1080 정지 그림 · 짧은 영상으로. CPU (matplotlib) 만.

  python render.py stills            # 안 셋 x 과제 둘 x 시작 · 중간 · 끝
  python render.py video 190 base    # 추천 안 (갑) 영상
"""
import json
import math
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import Polygon, Rectangle, Circle, FancyBboxPatch  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection, Line3DCollection  # noqa: E402

for f in ("NanumBarunGothic.ttf", "NanumBarunGothicBold.ttf"):
    font_manager.fontManager.addfont(f"/usr/share/fonts/truetype/nanum/{f}")
plt.rcParams["font.family"] = "NanumBarunGothic"
plt.rcParams["axes.unicode_minus"] = False

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
W, H, DPI = 1920, 1080, 100
TICK = 0.1

# 앱 공통 톤: 검정 · 회색 바탕, 강조 초록 · 주황
BG, PANEL, LINE = "#0d0e10", "#16181b", "#2b2e33"
TXT, MUTED, DIM = "#eceef0", "#9aa0a6", "#5f656d"
GREEN, GREEN_D, ORANGE, WHITE = "#3ddc84", "#1f6e45", "#ff8a1f", "#f4f5f6"
FLOOR, ROUGH, WALL, LOWC = (31, 34, 38), (40, 44, 49), (126, 132, 140), (78, 72, 64)

REASON = {"reached": "목표 도달", "timeout": "시간 초과", "stuck": "정체", "fall": "낙상"}
RUNNAME = {"base": "m2400 (최종 목표만 받음)", "cand": "지도 기억 후보 (스스로 중간 목표)"}
SHORT = {"base": "m2400", "cand": "지도 기억 후보"}


def px(x, y):
    return x / W, y / H


def axes(fig, x, y, w, h, **kw):
    return fig.add_axes([x / W, y / H, w / W, h / H], **kw)


class Task:
    def __init__(self, task_id):
        z = np.load(DATA / f"prep_{task_id}.npz")
        self.z = {k: z[k] for k in z.files}
        self.meta = json.loads((DATA / f"prep_{task_id}.json").read_text())
        self.id = task_id
        cell, clr = self.z["cell"], self.z["clearance"]
        img = np.zeros(cell.shape + (3,), np.uint8)
        img[:] = FLOOR
        img[(cell == 1) | (cell == 2)] = ROUGH
        img[(cell == 6) | (cell == 7)] = WALL
        low = (cell == 8) & (clr < 0.5)
        img[low] = LOWC
        img[(cell == 8) & ~low] = ROUGH
        self.map_rgb = img.transpose(1, 0, 2)          # [y, x]
        self.boxes = self.z["boxes"]
        self.P, self.s = self.z["P"], self.z["s"]
        self.sub_xy, self.sub_s = self.z["sub_xy"], self.z["sub_s"]
        self.L = float(self.s[-1])
        self.D0 = float(self.z["D"][tuple((self.z["start"] / 0.1).astype(int))])
        gy, gx = np.gradient(self.z["D"].T)            # D[x, y] -> 전치해서 [y, x]
        self.grad = (gx.T, gy.T)
        self.runs = {}
        for tag in ("base", "cand"):
            tr = self.z[f"{tag}_tr"]
            f = {n: i for i, n in enumerate(self.meta[tag]["fields"])}
            yaw = np.unwrap(tr[:, f["yaw"]])
            k = 31
            pad = np.pad(yaw, (k // 2, k // 2), mode="edge")
            yaw_s = np.convolve(pad, np.ones(k) / k, mode="valid")
            vx, vy = tr[:, f["vx_b"]], tr[:, f["vy_b"]]
            c, s_ = np.cos(tr[:, f["yaw"]]), np.sin(tr[:, f["yaw"]])
            vw = np.stack([c * vx - s_ * vy, s_ * vx + c * vy], 1)
            remain = self.z[f"{tag}_remain"]
            prog = np.clip(self.L * (1 - remain / self.D0), 0, self.L)
            xy = tr[:, [f["x"], f["y"]]]
            ij = np.clip((xy / 0.1).astype(int), 0, 199)
            dx, dy = -self.grad[0][ij[:, 0], ij[:, 1]], -self.grad[1][ij[:, 0], ij[:, 1]]
            gdir = self.z["goal"] - xy
            cosang = (dx * gdir[:, 0] + dy * gdir[:, 1]) / (np.hypot(dx, dy) * np.linalg.norm(gdir, axis=1) + 1e-9)
            detour = (cosang < math.cos(math.radians(70))) & (remain > 1.0)
            problems = np.stack([self.z[f"{tag}_sit"][:, 0], self.z[f"{tag}_ahead_blk"] & (remain > 1.0), detour], 1)
            self.runs[tag] = dict(xy=xy, yaw=tr[:, f["yaw"]], yaw_s=yaw_s, vw=vw, vb=np.stack([vx, vy], 1),
                                  cmd=tr[:, [f["cmd_vx"], f["cmd_vy"], f["cmd_wz"]]], remain=remain, prog=prog,
                                  problems=problems, n=len(tr), meta=self.meta[tag],
                                  wp=self.z.get("cand_wp") if tag == "cand" else None,
                                  wp_mode=self.z.get("cand_mode") if tag == "cand" else None)
        a, b = self.runs["base"]["xy"], self.runs["cand"]["xy"]
        n = min(len(a), len(b))
        d = np.linalg.norm(a[:n] - b[:n], axis=1)
        hit = np.flatnonzero(d > 1.0)
        self.diverge = int(hit[0]) if len(hit) else None

    def next_sub(self, prog):
        """참고 중간 목표 번호 (0 부터): 아직 안 지난 첫 점. 지남 = 지도 위 남은 길 기준 진행이 그 점 호길이 - 0.3 m 를 넘음."""
        k = int(np.searchsorted(self.sub_s - 0.3, prog, side="right"))
        return min(k, len(self.sub_s) - 1)


# ---------- 2D 지도 ----------

def robot_poly(x, y, yaw, size):
    f = np.array([math.cos(yaw), math.sin(yaw)])
    n = np.array([-f[1], f[0]])
    p = np.array([x, y])
    return [p + f * size * .62, p - f * size * .38 + n * size * .36, p - f * size * .18, p - f * size * .38 - n * size * .36]


def draw_map(ax, T, tag, t, *, robot_m=0.95, ghost=None, show_legend_text=False, mark_diverge=False, zoom=None):
    R = T.runs[tag]
    t = min(t, R["n"] - 1)
    ax.set_facecolor(BG)
    ax.imshow(T.map_rgb, origin="lower", extent=(0, 20, 0, 20), interpolation="nearest", zorder=0)
    for b in T.boxes:                                   # 낮은 천장 상자에 빗금
        x0, x1, y0, y1, z0, z1 = b
        if 0.2 < z0 < 0.5:
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, hatch="////", edgecolor="#a89a86", lw=0, zorder=1))
    # 참고 경로 · 참고 중간 목표
    ax.plot(T.P[:, 0], T.P[:, 1], ls=(0, (4, 3)), color=GREEN, lw=1.6, alpha=.55, zorder=2)
    prog = R["prog"][t]
    k = T.next_sub(prog)
    for i, (q, s_) in enumerate(zip(T.sub_xy[:-1], T.sub_s[:-1])):
        passed = i < k
        ax.add_patch(Circle(q, .22, facecolor=GREEN_D if passed else BG, edgecolor=GREEN if not passed else GREEN_D, lw=1.6, zorder=3))
    # 다른 정책 궤적 (흐린 회색)
    if ghost is not None:
        G = T.runs[ghost]
        tg = min(t, G["n"] - 1)
        ax.plot(G["xy"][:tg + 1, 0], G["xy"][:tg + 1, 1], color="#c9ccd1", lw=1.6, alpha=.55, ls=(0, (2, 2)), zorder=4)
        gp = robot_poly(*G["xy"][tg], G["yaw"][tg], robot_m * .75)
        ax.add_patch(Polygon(gp, closed=True, facecolor="none", edgecolor="#c9ccd1", lw=1.6, alpha=.8, zorder=4))
    # 지나간 길: 최근 5 초 진하게
    xy = R["xy"][:t + 1]
    cut = max(0, t - 50)
    if cut > 0:
        ax.plot(xy[:cut + 1, 0], xy[:cut + 1, 1], color=ORANGE, lw=2.2, alpha=.42, zorder=5, solid_capstyle="round")
    ax.plot(xy[cut:, 0], xy[cut:, 1], color=ORANGE, lw=3.6, alpha=1, zorder=5, solid_capstyle="round")
    # 출발 · 목표
    st = T.z["start"]
    ax.add_patch(Rectangle((st[0] - .28, st[1] - .28), .56, .56, facecolor=BG, edgecolor=MUTED, lw=2, zorder=6))
    g = T.z["goal"]
    for r_, fc in ((.62, GREEN), (.42, BG), (.22, GREEN)):
        ax.add_patch(Circle(g, r_, facecolor=fc, edgecolor="none", zorder=7))
    # 다음 중간 목표 (참고) 와 지금 겨누는 점
    nxt = T.sub_xy[k]
    is_goal = k == len(T.sub_s) - 1
    if not is_goal:
        ax.add_patch(Circle(nxt, .42, facecolor="none", edgecolor=GREEN, lw=3, zorder=8))
        ax.add_patch(Circle(nxt, .22, facecolor=GREEN, edgecolor="none", zorder=8))
    p = R["xy"][t]
    target = nxt
    if R["wp"] is not None:                            # 후보: 실제로 겨눈 중간 목표 (CPU 재생)
        target = R["wp"][t]
        if np.linalg.norm(target - g) > .05:
            ax.add_patch(Polygon([target + (0, .34), target + (.34, 0), target - (0, .34), target - (.34, 0)],
                                 closed=True, facecolor=WHITE, edgecolor=GREEN, lw=2.2, zorder=9))
    ax.plot([p[0], target[0]], [p[1], target[1]], color=GREEN, lw=1.4, ls=(0, (1, 2)), zorder=8)
    # 로봇: 주황 화살 (몸 방향) + 흰 화살 (실제 진행 방향)
    ax.add_patch(Polygon(robot_poly(p[0], p[1], R["yaw"][t], robot_m), closed=True, facecolor=ORANGE,
                         edgecolor=WHITE, lw=2, zorder=11))
    v = R["vw"][t]
    sp = float(np.hypot(*v))
    if sp > .08:
        u = v / sp
        L = .55 + 1.1 * min(sp, 1.0)
        ax.annotate("", xy=(p[0] + u[0] * L, p[1] + u[1] * L), xytext=(p[0], p[1]),
                    arrowprops=dict(arrowstyle="-|>,head_length=0.6,head_width=0.35", color=WHITE, lw=2.4), zorder=12)
    if mark_diverge and T.diverge is not None and t >= T.diverge:
        q = R["xy"][T.diverge]
        ax.add_patch(Circle(q, .55, facecolor="none", edgecolor=WHITE, lw=1.8, ls=(0, (3, 2)), zorder=10))
        ax.text(q[0] + .7, q[1] + .55, f"갈라짐 {T.diverge * TICK:.1f}초", color=WHITE, fontsize=12, zorder=13,
                bbox=dict(facecolor=BG, edgecolor="none", alpha=.75, pad=2))
    gl = (g[0] + .75, "left") if g[0] < 16.5 else (g[0] - .75, "right")
    ax.text(gl[0], g[1] - .25, "목표", ha=gl[1], color=GREEN, fontsize=15, weight="bold", zorder=13,
            bbox=dict(facecolor=BG, edgecolor="none", alpha=.7, pad=1.5))
    ax.text(st[0] + .45, st[1] + .35, "출발", color=MUTED, fontsize=12, zorder=13,
            bbox=dict(facecolor=BG, edgecolor="none", alpha=.7, pad=1.5))
    if zoom:
        cx, cy, r = zoom
        ax.set_xlim(cx - r, cx + r)
        ax.set_ylim(cy - r, cy + r)
    else:
        ax.set_xlim(0, 20)
        ax.set_ylim(0, 20)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp_ in ax.spines.values():
        sp_.set_color(LINE)
    return k


def legend(fig, x, y, w, cand=False, cols=2, fs=13):
    ax = axes(fig, x, y, w, 120 if cols == 2 else 220)
    ax.set_xlim(0, w)
    ax.set_ylim(0, 120 if cols == 2 else 220)
    ax.axis("off")
    items = [("robot", "로봇 (주황 화살 = 몸 방향)"), ("vel", "흰 화살 = 실제로 가는 방향"),
             ("goal", "최종 목표"), ("next", "다음 중간 목표 (참고)"),
             ("path", "참고 최단 경로 · 2 m 중간 목표"), ("trail", "지나간 길 (진한 쪽 = 최근 5초)"),
             ("low", "낮은 천장 (서서 못 지남)"), ("wall", "벽 · 장애물")]
    if cand:
        items.insert(4, ("wp", "후보가 지금 겨누는 점"))
    per = math.ceil(len(items) / cols)
    cw = w / cols
    rh = (120 if cols == 2 else 220) / per
    for i, (kind, label) in enumerate(items):
        cx = (i // per) * cw + 18
        cy = (120 if cols == 2 else 220) - (i % per + .5) * rh
        if kind == "robot":
            ax.add_patch(Polygon(robot_poly(cx, cy, 0, 26), closed=True, facecolor=ORANGE, edgecolor=WHITE, lw=1.5))
        elif kind == "vel":
            ax.annotate("", xy=(cx + 16, cy), xytext=(cx - 14, cy), arrowprops=dict(arrowstyle="-|>", color=WHITE, lw=2))
        elif kind == "goal":
            for r_, fc in ((11, GREEN), (7, PANEL), (4, GREEN)):
                ax.add_patch(Circle((cx, cy), r_, facecolor=fc))
        elif kind == "next":
            ax.add_patch(Circle((cx, cy), 9, facecolor="none", edgecolor=GREEN, lw=2.2))
            ax.add_patch(Circle((cx, cy), 4.5, facecolor=GREEN))
        elif kind == "wp":
            ax.add_patch(Polygon([(cx, cy + 9), (cx + 9, cy), (cx, cy - 9), (cx - 9, cy)], closed=True, facecolor=WHITE, edgecolor=GREEN, lw=1.8))
        elif kind == "path":
            ax.plot([cx - 16, cx + 16], [cy, cy], color=GREEN, ls=(0, (4, 3)), lw=1.6, alpha=.7)
            ax.add_patch(Circle((cx, cy), 4.5, facecolor=BG, edgecolor=GREEN, lw=1.4))
        elif kind == "trail":
            ax.plot([cx - 16, cx], [cy, cy], color=ORANGE, lw=2, alpha=.42)
            ax.plot([cx, cx + 16], [cy, cy], color=ORANGE, lw=3.4)
        elif kind == "low":
            ax.add_patch(Rectangle((cx - 13, cy - 8), 26, 16, facecolor=np.array(LOWC) / 255, hatch="////", edgecolor="#a89a86", lw=0))
        elif kind == "wall":
            ax.add_patch(Rectangle((cx - 13, cy - 8), 26, 16, facecolor=np.array(WALL) / 255))
        ax.text(cx + 30, cy, label, color=TXT, fontsize=fs, va="center")


# ---------- 3D 간이 ----------

def box_faces(x0, x1, y0, y1, z0, z1):
    v = np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0], [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]])
    idx = [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [2, 3, 7, 6], [1, 2, 6, 5], [0, 3, 7, 4]]
    return [v[i] for i in idx]


ZOOM3D = 1.0
# compose_isaac3d.py 가 Isaac 촬영본으로 바꿀 때 이 글과 draw3d 를 갈아 끼운다
LABEL3D = "3D (간이 · 로봇 뒤에서) · 다리 동작 없음, 실측 위치 · 방향 재생"


def draw3d(fig, rect, T, tag, t, R3=4.2):
    """3D 는 정사각 화면으로만 그려지므로, 폭 x 폭 정사각으로 따로 그린 뒤 가운데 띠를 잘라 칸에 붙인다."""
    x, y, w, h = rect
    sub = plt.figure(figsize=(w / DPI, w / DPI), dpi=DPI, facecolor=PANEL)
    _draw3d(sub, T, tag, t, R3)
    sub.canvas.draw()
    img = np.asarray(sub.canvas.buffer_rgba())[..., :3]
    plt.close(sub)
    top = int((w - h) * .62)
    ax = axes(fig, x, y, w, h)
    ax.imshow(img[top:top + h], interpolation="bilinear")
    ax.axis("off")
    return ax


def _draw3d(sub, T, tag, t, R3):
    R = T.runs[tag]
    t = min(t, R["n"] - 1)
    ax = sub.add_axes([0, 0, 1, 1], projection="3d", computed_zorder=False)
    ax.set_facecolor(PANEL)
    ax.xaxis.set_pane_color((0, 0, 0, 0))
    ax.yaxis.set_pane_color((0, 0, 0, 0))
    ax.zaxis.set_pane_color((0, 0, 0, 0))
    ax.set_axis_off()
    p = R["xy"][t]
    yaw = R["yaw_s"][t]
    f = np.array([math.cos(yaw), math.sin(yaw)])
    c = p + f * 1.6                                    # 카메라 중심을 로봇 앞쪽으로
    lo, hi = c - R3, c + R3
    # 바닥 (지도 그림을 바닥 무늬로)
    i0, i1 = int(max(lo[0], 0) / .1), int(min(hi[0], 20) / .1)
    j0, j1 = int(max(lo[1], 0) / .1), int(min(hi[1], 20) / .1)
    step = 2
    xs = np.arange(i0, i1 + 1, step) * .1
    ys = np.arange(j0, j1 + 1, step) * .1
    X, Y = np.meshgrid(xs, ys)
    img = T.map_rgb[j0:j1 + 1:step, i0:i1 + 1:step] / 255.0
    img = img[:X.shape[0], :X.shape[1]]
    X, Y = X[:img.shape[0], :img.shape[1]], Y[:img.shape[0], :img.shape[1]]
    img = np.clip(img * 0.85, 0, 1)
    ax.plot_surface(X, Y, np.zeros_like(X), facecolors=img, shade=False, rstride=1, cstride=1, linewidth=0, antialiased=False, zorder=0)
    # 참고 경로 · 지나간 길 (바닥)
    ax.plot(T.P[:, 0], T.P[:, 1], .02, color=GREEN, lw=1.5, alpha=.6, ls=(0, (4, 3)), zorder=1)
    xy = R["xy"][:t + 1]
    ax.plot(xy[:, 0], xy[:, 1], .03, color=ORANGE, lw=3, zorder=2)
    # 상자: 카메라에서 먼 것부터 (화가 순서)
    cam = p - f * 6
    near = []
    for b in T.boxes:
        x0, x1, y0, y1, z0, z1 = b
        if x1 < lo[0] - .5 or x0 > hi[0] + .5 or y1 < lo[1] - .5 or y0 > hi[1] + .5:
            continue
        bx0, bx1 = max(x0, lo[0]), min(x1, hi[0])
        by0, by1 = max(y0, lo[1]), min(y1, hi[1])
        if bx1 <= bx0 or by1 <= by0:
            continue
        d = np.hypot((bx0 + bx1) / 2 - cam[0], (by0 + by1) / 2 - cam[1])
        near.append((d, (bx0, bx1, by0, by1, z0, z1)))
    near.sort(key=lambda q: -q[0])
    for zi, (_, b) in enumerate(near):
        low = 0.2 < b[4] < 0.5
        col = "#8d8273" if low else "#7e848c"
        pc = Poly3DCollection(box_faces(*b), facecolor=col, edgecolor="#2b2e33", lw=.6, alpha=.78 if low else .95, zorder=3 + zi)
        ax.add_collection3d(pc)
    zt = 4 + len(near)
    # 목표 · 다음 중간 목표 기둥
    g = T.z["goal"]
    if lo[0] - 3 < g[0] < hi[0] + 3 and lo[1] - 3 < g[1] < hi[1] + 3:
        ax.plot([g[0], g[0]], [g[1], g[1]], [0, 1.6], color=GREEN, lw=9, zorder=zt)
    k = T.next_sub(R["prog"][t])
    q = T.sub_xy[k] if R["wp"] is None else R["wp"][t]
    ax.plot([q[0], q[0]], [q[1], q[1]], [0, .7], color=GREEN if R["wp"] is None else WHITE, lw=4, zorder=zt)
    ax.scatter([q[0]], [q[1]], [.7], s=90, color=GREEN if R["wp"] is None else WHITE, edgecolor=GREEN, zorder=zt)
    # 로봇 상자
    yr = R["yaw"][t]
    fr, nr = np.array([math.cos(yr), math.sin(yr)]), np.array([-math.sin(yr), math.cos(yr)])
    corners = [p + fr * a + nr * b for a, b in ((.35, .15), (.35, -.15), (-.35, -.15), (-.35, .15))]
    bot = [np.r_[cc, .22] for cc in corners]
    top = [np.r_[cc, .42] for cc in corners]
    faces = [top, bot] + [[bot[i], bot[(i + 1) % 4], top[(i + 1) % 4], top[i]] for i in range(4)]
    ax.add_collection3d(Poly3DCollection(faces, facecolor=ORANGE, edgecolor=WHITE, lw=1, zorder=zt + 1))
    v = R["vw"][t]
    if np.hypot(*v) > .08:
        u = v / np.hypot(*v)
        ax.plot([p[0], p[0] + u[0] * 1.2], [p[1], p[1] + u[1] * 1.2], [.5, .5], color=WHITE, lw=3, zorder=zt + 2)
    # 목표 방향 (화면 밖일 때도): 로봇 머리 위 초록 화살
    gd = g - p
    if np.linalg.norm(gd) > .3:
        u = gd / np.linalg.norm(gd)
        ax.plot([p[0], p[0] + u[0] * .9], [p[1], p[1] + u[1] * .9], [.95, .95], color=GREEN, lw=3.5, zorder=zt + 2)
        ax.scatter([p[0] + u[0] * .9], [p[1] + u[1] * .9], [.95], marker="o", s=40, color=GREEN, zorder=zt + 2)
    ax.set_xlim(lo[0], hi[0])
    ax.set_ylim(lo[1], hi[1])
    ax.set_zlim(0, 2.0)
    ax.set_box_aspect((1, 1, 2.0 / (2 * R3)), zoom=ZOOM3D)
    ax.view_init(elev=32, azim=math.degrees(yaw) + 180)
    ax.set_proj_type("persp", focal_length=.45)
    return ax


# ---------- 막대 · 그래프 ----------

def progress_bar(fig, x, y, w, h, T, tag, t, fs=13, label=True):
    R = T.runs[tag]
    t = min(t, R["n"] - 1)
    ax = axes(fig, x, y, w, h)
    ax.set_xlim(-.4, T.L + .4)
    ax.set_ylim(0, 1)
    ax.axis("off")
    prog = R["prog"][t]
    best = R["prog"][:t + 1].max()
    ax.add_patch(FancyBboxPatch((0, .38), T.L, .24, boxstyle="round,pad=0,rounding_size=.1", facecolor=LINE, edgecolor="none"))
    ax.add_patch(FancyBboxPatch((0, .38), max(best, .01), .24, boxstyle="round,pad=0,rounding_size=.1", facecolor=GREEN_D, edgecolor="none"))
    ax.add_patch(FancyBboxPatch((0, .38), max(prog, .01), .24, boxstyle="round,pad=0,rounding_size=.1", facecolor=GREEN, edgecolor="none"))
    k = T.next_sub(prog)
    for i, s_ in enumerate(T.sub_s):
        last = i == len(T.sub_s) - 1
        passed = i < k
        ax.plot([s_], [.5], marker="o", ms=(20 if last else 14) if i != k else 18, mfc=GREEN if passed else BG,
                mec=GREEN if (passed or i == k) else DIM, mew=3 if i == k else 1.5, zorder=3)
        if label:
            ax.text(s_, .06, "목표" if last else str(i + 1), color=GREEN if (passed or i == k) else DIM,
                    ha="center", va="bottom", fontsize=fs - 1, weight="bold" if i == k else "normal")
    ax.plot([prog], [.5], marker="v", ms=16, color=ORANGE, mec=WHITE, mew=1.5, zorder=5)
    ax.plot([prog, prog], [.62, .86], color=ORANGE, lw=2, zorder=4)
    if label:
        ax.text(-.4, .93, "출발", color=MUTED, fontsize=fs - 1, va="top")
    return ax


def remain_graph(fig, x, y, w, h, T, tags, t, title="목표까지 남은 길 (지도 위 최단 거리, m) · 평평 = 제자리", diverge=False):
    ax = axes(fig, x, y, w, h)
    ax.set_facecolor(PANEL)
    tmax = max(T.runs[g]["n"] for g in tags) * TICK
    colors = {"base": ORANGE, "cand": "#d8dbe0"} if len(tags) > 1 else {tags[0]: ORANGE}
    ends = {}
    for g in tags:
        R = T.runs[g]
        tt = np.arange(R["n"]) * TICK
        ax.plot(tt, R["remain"], color=colors[g], lw=1.2, alpha=.35)
        n = min(t, R["n"] - 1) + 1
        ax.plot(tt[:n], R["remain"][:n], color=colors[g], lw=2.6)
        if len(tags) > 1:
            yl = R["remain"][-1]
            for (xe, ye) in ends.values():
                if abs(ye - yl) < T.D0 * .14 and abs(xe - tt[-1]) < tmax * .3:
                    yl = ye + T.D0 * .16
            ends[g] = (tt[-1], yl)
            ax.text(tt[-1] + tmax * .01, yl, f"{SHORT[g]} · {REASON[R['meta']['reason']]}", color=colors[g], fontsize=12, va="center")
    ax.axvline(t * TICK, color=WHITE, lw=1)
    if diverge and T.diverge is None:
        ax.text(tmax * .02, T.D0 * .08, "갈라지지 않음 (끝까지 두 로봇이 1 m 안)", color=WHITE, fontsize=12)
    if diverge and T.diverge is not None:
        ax.axvline(T.diverge * TICK, color=WHITE, lw=1.2, ls=(0, (3, 2)))
        ax.text(T.diverge * TICK + tmax * .01, T.D0 * .08, f"갈라짐 {T.diverge * TICK:.1f}초 (두 로봇 1 m 넘게 벌어짐)", color=WHITE, fontsize=12)
    ax.set_xlim(0, tmax * (1.18 if len(tags) > 1 else 1.0))
    ax.set_ylim(0, T.D0 * 1.05)
    ax.tick_params(colors=MUTED, labelsize=11)
    for sp_ in ax.spines.values():
        sp_.set_color(LINE)
    ax.set_xlabel("초", color=MUTED, fontsize=11, labelpad=1)
    ax.set_title(title, color=TXT, fontsize=13, loc="left", pad=4)
    return ax


def header(fig, name, intent, T, tag, t):
    fig.text(*px(40, 1040), name, color=TXT, fontsize=24, weight="bold", va="center")
    fig.text(*px(40 + 26 * len(name) * .9 + 30, 1040), intent, color=GREEN, fontsize=17, va="center")
    R = T.runs[tag]
    m = R["meta"]
    fig.text(*px(1880, 1040), f"Room 과제 {T.id} · {SHORT[tag] if tag else ''}", color=MUTED, fontsize=14, va="center", ha="right")


def status_text(T, tag, t):
    R = T.runs[tag]
    t = min(t, R["n"] - 1)
    end = t >= R["n"] - 1
    res = REASON[R["meta"]["reason"]] if end else "주행 중"
    return R, t, end, res


# ---------- 안 셋 ----------

def plan_gap(T, tag, t, path):
    """갑 · 지도가 주인공."""
    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI, facecolor=BG)
    header(fig, "갑 · 지도가 주인공", "한눈에: 로봇이 어디 있고 어디로 가는지, 목표와 다음 중간 목표가 어디인지", T, tag, t)
    ax = axes(fig, 40, 40, 960, 960)
    draw_map(ax, T, tag, t, robot_m=1.0)
    R, t, end, res = status_text(T, tag, t)
    x0 = 1040
    k = T.next_sub(R["prog"][t])
    n_sub = len(T.sub_s) - 1
    fig.text(*px(x0, 975), f"{t * TICK:5.1f}초", color=TXT, fontsize=30, weight="bold", va="center")
    fig.text(*px(x0 + 175, 975), res, color=(GREEN if R["meta"]["reason"] == "reached" else ORANGE) if end else MUTED, fontsize=22, va="center", weight="bold")
    fig.text(*px(x0 + 400, 975), f"남은 길 {R['remain'][t]:4.1f} m", color=ORANGE, fontsize=26, weight="bold", va="center")
    fig.text(*px(x0 + 690, 975), f"/ {T.D0:.1f} m", color=MUTED, fontsize=18, va="center")
    fig.text(*px(x0, 918), f"참고 중간 목표 {min(k, n_sub)}/{n_sub} 지남" + (" · 이제 최종 목표" if k >= n_sub else f" · 다음 {k + 1}번"),
             color=GREEN, fontsize=16, va="center")
    progress_bar(fig, x0, 830, 840, 70, T, tag, t)
    fig.text(*px(x0, 805), LABEL3D, color=MUTED, fontsize=12, va="center")
    draw3d(fig, (x0, 370, 840, 425), T, tag, t)
    remain_graph(fig, x0 + 40, 175, 800, 160, T, [tag], t)
    legend(fig, x0, 30, 840, cand=tag == "cand", fs=12)
    fig.savefig(path, facecolor=BG)
    plt.close(fig)


PROBLEMS = ("낮은 천장", "목표 쪽이 막힘", "돌아가는 길")
PROB_NOTE = ("몸 둘레 1.2 m 안에 서서 못 지나는 천장", "목표 직선 1.5 m 안에 벽 · 장애물", "최단 길이 목표 직선과 70도 넘게 어긋남")


def plan_eul(T, tag, t, path):
    """을 · 문제 → 방법 → 결과 이야기 띠."""
    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI, facecolor=BG)
    header(fig, "을 · 문제 → 방법 → 결과", "한눈에: 지금 무엇에 막혀 있고, 로봇이 무엇을 하며, 그래서 길이 줄고 있는지", T, tag, t)
    R, t, end, res = status_text(T, tag, t)
    # 위 띠: 문제 | 방법 | 결과
    y0, hh = 820, 185
    for i, (title, x, w) in enumerate((("문제 · 지금 넘는 장애물", 40, 600), ("방법 · 로봇이 하는 일 (상위 명령)", 660, 600), ("결과 · 남은 길", 1280, 600))):
        fig.patches.append(FancyBboxPatch((x / W, y0 / H), w / W, hh / H, boxstyle="round,pad=0,rounding_size=0.006",
                                          transform=fig.transFigure, facecolor=PANEL, edgecolor=LINE, zorder=-5))
        fig.text(*px(x + 18, y0 + hh - 24), title, color=MUTED, fontsize=14, va="center")
        if i < 2:
            fig.text(*px(x + w + 10, y0 + hh / 2), "→", color=DIM, fontsize=22, va="center")
    pr = R["problems"][t]
    for j, (nm, note) in enumerate(zip(PROBLEMS, PROB_NOTE)):
        on = bool(pr[j])
        cx = 58 + j * 196
        fig.patches.append(FancyBboxPatch((cx / W, (y0 + 62) / H), 180 / W, 64 / H, boxstyle="round,pad=0,rounding_size=0.01",
                                          transform=fig.transFigure, facecolor=ORANGE if on else BG, edgecolor=ORANGE if on else LINE, lw=1.5, zorder=-4))
        fig.text(*px(cx + 90, y0 + 94), nm, color=BG if on else DIM, fontsize=17, weight="bold", ha="center", va="center")
    if not pr.any():
        msg = "막힌 것 없음 · 목표 쪽으로 열려 있음"
    else:
        msg = " · ".join(n for n, o in zip(PROB_NOTE, pr) if o)
    fig.text(*px(58, y0 + 30), msg, color=TXT if pr.any() else MUTED, fontsize=13, va="center")
    # 방법: 명령 막대 셋 + 말
    cmd = R["cmd"][t]
    names = (("앞뒤 vx", 1.0, "m/s"), ("옆 vy", .8, "m/s"), ("회전 wz", 1.5, "rad/s"))
    for j, ((nm, lim, unit), v) in enumerate(zip(names, cmd)):
        yy = y0 + 122 - j * 34
        fig.text(*px(680, yy), nm, color=TXT, fontsize=14, va="center")
        a = axes(fig, 780, yy - 11, 330, 22)
        a.set_xlim(-lim, lim)
        a.set_ylim(0, 1)
        a.axis("off")
        a.add_patch(Rectangle((-lim, .3), 2 * lim, .4, facecolor=LINE))
        a.add_patch(Rectangle((0, .1), v, .8, facecolor=ORANGE if j else GREEN))
        a.axvline(0, color=MUTED, lw=1)
        fig.text(*px(1120, yy), f"{v:+.2f} {unit}", color=TXT, fontsize=13, va="center")
    vb = R["vb"][t]
    sp = float(np.hypot(*vb))
    rev = int(np.sum(np.diff(np.sign(R["cmd"][max(0, t - 50):t + 1, 0][np.abs(R["cmd"][max(0, t - 50):t + 1, 0]) > .1])) != 0)) if t > 0 else 0
    if sp < .12 and abs(cmd[2]) > .35:
        act = "제자리에서 돈다"
    elif sp < .12:
        act = "거의 멈춰 있다"
    elif vb[0] < -.1:
        act = "뒤로 간다"
    else:
        side = abs(math.degrees(math.atan2(vb[1], vb[0])))
        act = f"앞으로 간다 · 옆걸음 각 {side:.0f}도" if side > 20 else "앞으로 간다"
    if rev >= 3:
        act += f" · 최근 5초 앞뒤 전환 {rev}번 (왕복)"
    fig.text(*px(680, y0 + 20), act, color=ORANGE if rev >= 3 or sp < .12 else TXT, fontsize=14, va="center")
    # 결과
    d5 = R["remain"][t] - R["remain"][max(0, t - 50)]
    fig.text(*px(1300, y0 + 108), f"{R['remain'][t]:4.1f} m", color=ORANGE, fontsize=40, weight="bold", va="center")
    fig.text(*px(1520, y0 + 118), f"/ 처음 {T.D0:.1f} m", color=MUTED, fontsize=15, va="center")
    trend = "시작 직후" if t < 50 else "최근 5초 " + (f"{-d5:.1f} m 줄었다" if d5 < -.2 else ("늘었다 (멀어짐)" if d5 > .2 else "그대로 (제자리)"))
    fig.text(*px(1520, y0 + 88), trend, color=GREEN if d5 < -.2 else ORANGE, fontsize=15, va="center")
    fig.text(*px(1300, y0 + 30), f"{t * TICK:.1f}초 · {res}", color=(GREEN if R["meta"]["reason"] == "reached" else ORANGE) if end else MUTED, fontsize=16, va="center", weight="bold" if end else "normal")
    # 가운데: 3D 크게 + 2D 작은 지도
    fig.text(*px(40, 790), LABEL3D, color=MUTED, fontsize=12, va="center")
    draw3d(fig, (30, 220, 1400, 560), T, tag, t, R3=4.6)
    ax = axes(fig, 1460, 330, 440, 440)
    draw_map(ax, T, tag, t, robot_m=1.25)
    legend(fig, 1460, 215, 440, cand=tag == "cand", cols=2, fs=10)
    # 아래: 중간 목표 진행 막대 + 시간 띠
    fig.text(*px(40, 196), "중간 목표 진행 (참고 최단 경로 위 2 m 간격 · 초록 = 지남, 옅은 초록 = 가장 멀리 갔던 곳)", color=MUTED, fontsize=12, va="center")
    progress_bar(fig, 40, 120, 1840, 70, T, tag, t, fs=12)
    a = axes(fig, 160, 22, 1720, 78)
    a.set_facecolor(PANEL)
    n = R["n"]
    tt = np.arange(n) * TICK
    for j in range(3):
        on = R["problems"][:, j]
        a.fill_between(tt, 2 - j - .4, 2 - j + .4, where=on, color=ORANGE, alpha=.35, step="mid", lw=0)
        a.fill_between(tt[:t + 1], 2 - j - .4, 2 - j + .4, where=on[:t + 1], color=ORANGE, alpha=.95, step="mid", lw=0)
        a.text(-n * TICK * .008, 2 - j, PROBLEMS[j], color=MUTED, fontsize=11, ha="right", va="center")
    a.axvline(t * TICK, color=WHITE, lw=1.2)
    a.set_xlim(0, n * TICK)
    a.set_ylim(-.6, 2.6)
    a.set_yticks([])
    a.tick_params(colors=MUTED, labelsize=10, pad=1)
    for sp_ in a.spines.values():
        sp_.set_color(LINE)
    fig.savefig(path, facecolor=BG)
    plt.close(fig)


def plan_byeong(T, tag, t, path):
    """병 · 기준선과 후보 나란히."""
    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI, facecolor=BG)
    fig.text(*px(40, 1040), "병 · 기준선과 후보 나란히", color=TXT, fontsize=24, weight="bold", va="center")
    fig.text(*px(400, 1040), "한눈에: 같은 과제에서 두 정책이 어디서 갈라지고, 누가 먼저 목표에 닿는지", color=GREEN, fontsize=17, va="center")
    fig.text(*px(1880, 1040), f"Room 과제 {T.id} · 같은 시작 · 목표 · 시드 0", color=MUTED, fontsize=14, va="center", ha="right")
    for i, g in enumerate(("base", "cand")):
        R = T.runs[g]
        x = 40 + i * 940
        ax = axes(fig, x, 250, 740, 740)
        draw_map(ax, T, g, t, robot_m=1.0, ghost="cand" if g == "base" else "base", mark_diverge=True)
        tt = min(t, R["n"] - 1)
        end = tt >= R["n"] - 1
        res = REASON[R["meta"]["reason"]] if end else "주행 중"
        fig.text(*px(x, 1000), RUNNAME[g], color=TXT, fontsize=18, weight="bold", va="center")
        xs = x + 770
        fig.text(*px(xs, 960), f"{tt * TICK:.1f}초", color=TXT, fontsize=22, weight="bold", va="center")
        fig.text(*px(xs, 920), res, color=(GREEN if R["meta"]["reason"] == "reached" else ORANGE) if end else MUTED, fontsize=17, va="center", weight="bold")
        fig.text(*px(xs, 870), "남은 길", color=MUTED, fontsize=13, va="center")
        fig.text(*px(xs, 840), f"{R['remain'][tt]:.1f} m", color=ORANGE, fontsize=22, weight="bold", va="center")
        rv = int(np.sum(np.diff(np.sign(R["cmd"][:tt + 1, 0][np.abs(R["cmd"][:tt + 1, 0]) > .1])) != 0)) if tt else 0
        fig.text(*px(xs, 790), "앞뒤 전환", color=MUTED, fontsize=13, va="center")
        fig.text(*px(xs, 762), f"{rv}번", color=TXT, fontsize=18, va="center")
        if g == "cand":
            mode = R["wp_mode"][tt]
            fig.text(*px(xs, 712), "겨누는 곳", color=MUTED, fontsize=13, va="center")
            fig.text(*px(xs, 684), {"direct": "최종 목표", "route": "중간 목표", "scan": "둘러보기"}[mode], color=GREEN, fontsize=17, va="center")
    legend(fig, 1040 + 0, 150, 840, cand=True, cols=3, fs=11) if False else None
    leg = [("주황 화살 = 이 정책의 로봇 · 흰 화살 = 실제 가는 방향", ORANGE), ("회색 점선 · 빈 화살 = 다른 정책 (겹쳐 보기)", "#c9ccd1"),
           ("초록 과녁 = 목표 · 초록 점선 = 참고 최단 경로 · 흰 마름모 = 후보가 겨누는 점", GREEN)]
    for j, (s_, c) in enumerate(leg):
        fig.text(*px(40 + (0, 560, 1100)[j], 222), s_, color=c, fontsize=12, va="center")
    remain_graph(fig, 80, 30, 1500, 140, T, ["base", "cand"], t, title="", diverge=True)
    fig.text(*px(80, 185), "목표까지 남은 길 (지도 위 최단 거리, m)", color=TXT, fontsize=13, va="center")
    fig.savefig(path, facecolor=BG)
    plt.close(fig)


PLANS = {"gap": plan_gap, "eul": plan_eul, "byeong": plan_byeong}


def moments(T, tag):
    n = T.runs[tag]["n"] if tag != "both" else max(T.runs[g]["n"] for g in ("base", "cand"))
    mid = n // 2
    if tag == "both" and T.diverge is not None:
        mid = min(T.diverge + 60, n - 1)
    return {"1start": 8, "2mid": mid, "3end": n - 1}


def _job(a):
    plan, task, tag, t, path = a
    T = Task(task)
    PLANS[plan](T, tag, t, path)
    return path


def stills():
    jobs = []
    for task in (163, 190):
        T = Task(task)
        for plan in PLANS:
            tag = "base"
            ms = moments(T, "both" if plan == "byeong" else tag)
            for nm, t in ms.items():
                jobs.append((plan, task, tag, t, str(ROOT / "stills" / f"{plan}-room{task}-{nm}.png")))
    (ROOT / "stills").mkdir(exist_ok=True)
    with Pool(9) as pool:
        for p in pool.imap_unordered(_job, jobs):
            print(p, flush=True)


def _frame(a):
    plan, task, tag, t, path = a
    global _T
    if "_T" not in globals() or _T.id != task:
        _T = Task(task)
    PLANS[plan](_T, tag, t, path)
    return path


def video(task, tag, plan="gap", step=2, hold=30):
    T = Task(task)
    n = T.runs[tag]["n"]
    ticks = list(range(0, n, step)) + [n - 1] * hold
    d = ROOT / f"frames-{plan}-{task}-{tag}"
    d.mkdir(exist_ok=True)
    jobs = [(plan, task, tag, t, str(d / f"f{i:04d}.png")) for i, t in enumerate(ticks)]
    with Pool(12) as pool:
        for i, _ in enumerate(pool.imap(_frame, jobs, chunksize=4)):
            if i % 50 == 0:
                print(i, len(jobs), flush=True)
    print("frames", len(jobs))


if __name__ == "__main__":
    if sys.argv[1] == "stills":
        stills()
    elif sys.argv[1] == "one":
        plan, task, tag, t = sys.argv[2], int(sys.argv[3]), sys.argv[4], int(sys.argv[5])
        PLANS[plan](Task(task), tag, t, str(ROOT / f"test-{plan}.png"))
    else:
        video(int(sys.argv[2]), sys.argv[3])
