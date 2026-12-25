"""명령 13 종 영상에 「명령 대 실제」 를 겹쳐 그리고, 표지와 확인용 묶음 그림을 만든다.

분류: 촬영 도구
작성: Claude 세션 (오흥재 지시, opaleye) · 2026-12-25
근거: sim/eval/overlay/hud.py 의 글꼴 · 색 · 자리. 그 평지 판에는 옆걸음 (vy) 칸이 없어 세 축을 다 그리는 판을 따로 둔다
요지: 왼쪽 시계, 가운데 명령한 방향의 속도 곡선, 오른쪽 vx · vy · wz 세 줄. 넘어지면 그 시각을 적고 곡선을 끊는다. 영상은 끝까지 간다
상태: 사용 중

    python -m foothold_s2.eval.cmd13_hud --film <film 폴더> --out <폴더> --sheets <폴더>
"""
import argparse
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "sim", "eval"))
from overlay import hud as H  # noqa: E402

TITLE = {"start": "START m20900", "v2": "MVP v2", "nvidia": "NVIDIA"}
MODEL = {"start": "start-m20900", "v2": "foothold-v2", "nvidia": "baseline"}


def along(rows, cmd):
    """명령한 방향의 속도. 정지는 수평 속도의 크기."""
    r = np.asarray(rows, float)
    if cmd[2]:
        return r[:, 2] * math.copysign(1, cmd[2]), abs(cmd[2]), "rad/s"
    size = math.hypot(cmd[0], cmd[1])
    if size:
        return (r[:, 0] * cmd[0] + r[:, 1] * cmd[1]) / size, size, "m/s"
    return np.hypot(r[:, 0], r[:, 1]), 0.0, "m/s"


def profile(doc):
    """시간에 따라 변하는 명령 (평지 시나리오): (그릴 속도, 장마다의 명령, 아래 · 위 눈금, 단위)."""
    r, c = np.asarray(doc["rows"], float), np.asarray(doc["commands"], float)
    axis = 2 if c[:, 2].any() else 0
    top = np.abs(c[:, axis]).max()
    if not c.any():
        return np.hypot(r[:, 0], r[:, 1]), c[:, 0], 0.0, 0.5, "m/s"
    if axis == 0 and top <= 0.4:                                 # 저속 넷은 실제 속도가 명령을 크게 넘는다. 넷 모두 같은 눈금
        return r[:, 0], c[:, 0], -0.1, 0.6, "m/s"
    low = -1.6 if c[:, axis].min() < 0 else -0.4
    return r[:, axis], c[:, axis], low * top, 1.6 * top, "rad/s" if axis == 2 else "m/s"


class Panel:
    def __init__(self, size, doc, who):
        self.w, self.h = size
        self.s = self.h / 720.0
        self.f, self.doc = H.Fonts(), doc
        self.rows = [r[:3] for r in doc["rows"]]
        self.n, self.dt = len(self.rows), doc["dt"]
        self.fell = doc["reset_frames"][0] if doc["reset_frames"] else None
        self.end = self.fell if self.fell is not None else self.n
        self.cmds = doc.get("commands") or [doc["command"]] * self.n
        self.plane = doc["kind"] == "plane"
        if self.plane:
            self.y, self.want, self.lo, self.hi, self.unit = profile(doc)
        else:
            self.y, size, self.unit = along(self.rows, doc["command"])
            self.want = np.full(self.n, size)
            self.lo, self.hi = (-0.4 * size, 1.6 * size) if size else (0.0, 0.5)
        s = self.s
        self.box = (18 * s, 18 * s, self.w - 18 * s, 178 * s)
        self.chart = (330 * s, 58 * s, 830 * s, 152 * s)
        self.right = (872 * s, self.w - 36 * s)
        self.base = self._static(who)

    def xy(self, k, v):
        x0, y0, x1, y1 = self.chart
        v = min(max(v, self.lo), self.hi)
        return x0 + (x1 - x0) * k / (self.n - 1), y1 - (y1 - y0) * (v - self.lo) / (self.hi - self.lo)

    def _static(self, who):
        s, f = self.s, self.f
        im = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle(self.box, radius=12 * s, fill=H.PANEL, outline=H.EDGE)
        d.text((33 * s, 32 * s), "%s · %s" % (self.doc["command_name"], TITLE[who]), font=f.get(17 * s, True), fill=H.INK)
        d.text((33 * s, 150 * s), "env %d · " % self.doc["env"] + ("flat" if self.plane else "%s L%d" % (self.doc["kind"], self.doc["level"])), font=f.get(12.5 * s), fill=H.MUTED)
        x0, y0, x1, y1 = self.chart
        if self.doc["command_name"].startswith("slow"):          # 저속 넷은 앞 5 초를 재지 않는다 (9 월 정의)
            end = self.xy(5.0 / self.dt, 0)[0]
            d.rectangle((x0, y0, end, y1), fill=(52, 58, 72, 255))
            d.text((x0 + 8 * s, y0 + 6 * s), "측정 제외", font=f.get(12.5 * s), fill=H.MUTED)
        d.text((x0, 30 * s), "속도", font=f.get(15 * s, True), fill=H.INK)
        d.text((x0 + 36 * s, 32 * s), "명령 대 실제", font=f.get(14 * s), fill=H.MUTED)
        for v in {self.lo, 0.0, self.hi}:
            y = self.xy(0, v)[1]
            d.line((x0, y, x1, y), fill=H.GRID)
            d.text((x0 - 6 * s, y), "%.1f" % v, font=f.get(11.5 * s), fill=H.MUTED, anchor="rm")
        for sec in range(1, int(self.n * self.dt) + 1) if self.n * self.dt < 9 else range(2, int(self.n * self.dt) + 1, 2):
            x = min(self.xy(sec / self.dt, 0)[0], x1)
            d.line((x, y0, x, y1), fill=H.GRID)
            d.text((x, y1 + 3 * s), "%d" % sec, font=f.get(11.5 * s), fill=H.MUTED, anchor="ma")
        d.line([self.xy(i, v) for i, v in enumerate(self.want)], fill=H.CMD_LINE, width=max(1, round(2 * s)))
        return im

    def draw(self, frame, k):
        s, f = self.s, self.f
        im = self.base.copy()
        d = ImageDraw.Draw(im)
        fallen = self.fell is not None and k >= self.fell
        t = "%.2f" % (k * self.dt)
        big = f.get(36 * s, True)
        d.text((33 * s, 98 * s), t, font=big, fill=H.INK, anchor="ls")
        d.text((33 * s + d.textlength(t, font=big) + 5 * s, 98 * s), "초", font=f.get(16 * s), fill=H.MUTED, anchor="ls")
        if fallen:
            d.text((33 * s, 122 * s), "넘어짐 %.2f초" % (self.fell * self.dt), font=f.get(16 * s, True), fill=H.BAD)
        last = min(k, self.end - 1)
        pts = [self.xy(i, self.y[i]) for i in range(last + 1)]
        if len(pts) > 1:
            d.line(pts, fill=H.INK, width=max(1, round(2 * s)), joint="curve")
        held = min(k - k % 5, self.end - 1)                      # 숫자는 0.1 초마다 바꾼다. 매 장 바꾸면 못 읽는다
        if not fallen:
            x, y = pts[-1]
            d.ellipse((x - 4 * s, y - 4 * s, x + 4 * s, y + 4 * s), fill=H.WARN)
            d.text((self.chart[2], 26 * s), "%s %.2f" % (self.unit, self.y[held]), font=f.get(19 * s, True), fill=H.INK, anchor="ra")
        a, b = self.right
        mid = (a + b) / 2
        for i, (name, full, unit) in enumerate((("전진", 1.6, "m/s"), ("좌우", 1.0, "m/s"), ("방향", 1.8, "rad/s"))):
            top = (30 + 49 * i) * s
            cmd, now = self.cmds[k][i], self.rows[held][i]
            d.text((a, top), name, font=f.get(14 * s, True), fill=H.INK)
            text = "명령 %+.2f" % cmd + ("" if fallen else " · 실제 %+.2f" % now) + " " + unit
            d.text((b, top + 1 * s), text, font=f.get(13 * s), fill=H.MUTED, anchor="ra")
            y0, y1 = top + 23 * s, top + 33 * s
            d.rounded_rectangle((a, y0, b, y1), radius=5 * s, fill=(52, 58, 72, 255))
            at = lambda v: mid + (b - a) / 2 * min(max(v / full, -1), 1)  # noqa: E731
            if not fallen:
                lo, hi = sorted((mid, at(self.rows[min(k, self.end - 1)][i])))
                d.rectangle((lo, y0, hi, y1), fill=H.WARN)
            d.line((mid, y0 - 2 * s, mid, y1 + 2 * s), fill=H.IDLE, width=max(1, round(s)))
            d.line((at(cmd), y0 - 4 * s, at(cmd), y1 + 4 * s), fill=H.INK, width=max(2, round(3 * s)))
        out = frame.convert("RGBA")
        out.alpha_composite(im)
        return out.convert("RGB")


def bake(film, who, name, out, sheets):
    import imageio.v2 as imageio

    doc = json.load(open(os.path.join(film, who, name + ".json")))
    reader = imageio.get_reader(os.path.join(film, who, name + ".raw.mp4"))
    stem = "%s-%s" % (name.replace("+", "p").replace("-", "m"), MODEL[who])    # 주소에 + 가 들어가면 빈칸으로 풀릴 수 있다
    mp4 = os.path.join(out, "clips", stem + ".mp4")
    panel, small, dark, n, total = None, [], 0, 0, len(doc["rows"])
    cover = 50 if total == 300 else total // 3                   # 표지: 명령 13 종은 1 초, 긴 시나리오는 3 분의 1 지점
    with imageio.get_writer(mp4, fps=round(1 / doc["dt"]), codec="libx264", quality=None, macro_block_size=8, pixelformat="yuv420p",
                            output_params=["-crf", "24", "-preset", "slow", "-movflags", "+faststart"]) as writer:
        for k, raw in enumerate(reader):
            dark += raw.mean() < 25
            frame = Image.fromarray(raw)
            panel = panel or Panel(frame.size, doc, who)
            done = panel.draw(frame, k)
            writer.append_data(np.asarray(done))
            n += 1
            if k == cover:
                done.resize((1280, 720)).save(os.path.join(out, "posters", stem + ".jpg"), quality=85)
            if k in {min(i * total // 5, total - 1) for i in range(6)}:
                small.append(done.resize((640, 360)))
    if n != len(doc["rows"]):
        raise SystemExit("%s: 영상 %d 장, 기록 %d 줄" % (stem, n, len(doc["rows"])))
    sheet = Image.new("RGB", (1920, 720))
    for i, im in enumerate(small):
        sheet.paste(im, (640 * (i % 3), 360 * (i // 3)))
    sheet.save(os.path.join(sheets, stem + ".jpg"), quality=85)
    print(stem, n, "장", "어두운 장", dark, "%.2f MB" % (os.path.getsize(mp4) / 1e6), "다시 시작", doc["reset_frames"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for name in ("--film", "--out", "--sheets"):
        p.add_argument(name, required=True)
    p.add_argument("--who", default="start,v2,nvidia")
    p.add_argument("--only", default="")
    a = p.parse_args()
    for sub in ("clips", "posters"):
        os.makedirs(os.path.join(a.out, sub), exist_ok=True)
    from concurrent.futures import ProcessPoolExecutor

    from foothold_s2.eval.map_mode_cells import commands

    todo = [(w, c) for w in a.who.split(",") for c in (a.only.split(",") if a.only else commands("extended"))]
    with ProcessPoolExecutor(6) as pool:
        for job in [pool.submit(bake, a.film, w, c, a.out, a.sheets) for w, c in todo]:
            job.result()
