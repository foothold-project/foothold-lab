"""네 대를 한 화면에 묶은 원본 (ex_replay_film) 에 이름 · 시간 · 명령 · 속도 · 넘어진 시각을 적고 표지와 확인용 묶음 그림을 만든다.

분류: 촬영 도구
작성: Claude 세션 (오흥재 지시, opaleye) · 2026-12-25
근거: SPEC-R4c
요지: 칸마다 위쪽 띠 하나. 밀기는 2 초에 미는 방향과 세기, 빔은 지도 켬 · 끔을 그 순간의 값으로 적는다. 영상은 자르지 않는다
상태: 사용 중

    python -m foothold_s2.eval.ex_quad_hud --film <film3> --out <폴더> --sheets <폴더>
"""
import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = os.path.expanduser("~/.local/share/fonts/Pretendard/Pretendard-%s.otf")
PUSH = ("화면 안쪽", "왼쪽", "카메라 쪽", "오른쪽")              # 세계 좌표 0 · 90 · 180 · 270 도를 카메라에서 본 방향
KIND = {"pyramid_stairs": "바깥이 낮은 계단", "pyramid_stairs_inv": "바깥이 높은 계단"}
MAP = {"beam-none": lambda k: True, "beam-alloff": lambda k: False, "beam-p2off": lambda k: k < 120, "beam-off2p": lambda k: k >= 120}


def note(doc, q, k):
    """그 칸의 이름과 지금 상태. (이름, 상태, 상태를 눈에 띄게 할까)"""
    name = doc["name"]
    if name.startswith("push"):
        return "%s로 %s m/s 밀기" % (PUSH[q], name.split("-")[-1]), "미는 순간" if 100 <= k < 125 else "", True
    if name.startswith("beam"):
        on = MAP[name](k)
        return "로봇 %d" % doc["envs"][q], "지도 켬" if on else "지도 끔", not on
    return "%s · 로봇 %d" % (KIND[doc["kinds"][q]["kind"]], doc["envs"][q]), "", False


def bake(film, name, out, sheets):
    import imageio.v2 as imageio

    doc = json.load(open(os.path.join(film, name + ".json")))
    big, small = ImageFont.truetype(FONT % "SemiBold", 26), ImageFont.truetype(FONT % "Medium", 22)
    fell = [next((i for i, r in enumerate(rows) if r[9]), None) for rows in doc["rows"]]
    reader = imageio.get_reader(os.path.join(film, name + ".raw.mp4"))
    total = len(range(0, len(doc["rows"][0]), doc["every"]))
    stem = name.replace("_", "").replace(".", "")
    mp4, picks, dark, n = os.path.join(out, "clips", stem + "-start-m20900.mp4"), [], 0, 0
    cover = 58 if name.startswith("push") else total // 3
    with imageio.get_writer(mp4, fps=round(1 / (doc["dt"] * doc["every"])), codec="libx264", quality=None, macro_block_size=8, pixelformat="yuv420p",
                            output_params=["-crf", "25", "-preset", "slow", "-movflags", "+faststart"]) as writer:
        for f, raw in enumerate(reader):
            dark += raw.mean() < 25
            im = Image.fromarray(raw)
            d, k = ImageDraw.Draw(im), f * doc["every"]
            for q in range(4):
                x, y = 960 * (q % 2), 540 * (q // 2)
                d.rectangle((x, y, x + 960, y + 76), fill=(11, 15, 23))
                title, state, loud = note(doc, q, k)
                r = doc["rows"][q][k]
                d.text((x + 18, y + 8), title, font=big, fill=(244, 246, 250))
                d.text((x + 942, y + 8), "%.2f 초" % (k * doc["dt"]), font=big, fill=(244, 246, 250), anchor="ra")
                text = "명령 전진 %+.1f · 옆 %+.1f · 회전 %+.1f   실제 %+.2f · %+.2f · %+.2f" % (*r[6:9], *r[3:6])
                d.text((x + 18, y + 43), text.replace("-0.0 ", "+0.0 "), font=small, fill=(160, 170, 188))
                if fell[q] is not None and k >= fell[q]:
                    what = "떨어짐" if name.startswith("beam") else "넘어짐"
                    d.text((x + 942, y + 43), "%s %.2f 초 · 다시 시작" % (what, fell[q] * doc["dt"]), font=small, fill=(255, 122, 122), anchor="ra")
                elif state:
                    d.text((x + 942, y + 43), state, font=small, fill=(245, 184, 76) if loud else (120, 214, 170), anchor="ra")
            d.line((960, 0, 960, 1080), fill=(244, 246, 250), width=3)
            d.line((0, 540, 1920, 540), fill=(244, 246, 250), width=3)
            writer.append_data(np.asarray(im))
            n += 1
            if f == cover:
                im.resize((1280, 720)).save(os.path.join(out, "posters", stem + "-start-m20900.jpg"), quality=85)
            if f in {min(i * total // 5, total - 1) for i in range(6)}:
                picks.append(im.resize((960, 540)))
    if n != total:
        raise SystemExit("%s: 영상 %d 장, 기록 %d 장" % (name, n, total))
    sheet = Image.new("RGB", (1920, 1620))
    for i, p in enumerate(picks):
        sheet.paste(p, (960 * (i % 2), 540 * (i // 2)))
    sheet.save(os.path.join(sheets, stem + "-start-m20900.jpg"), quality=85)
    print(stem, n, "장", "어두운 장", dark, "%.2f MB" % (os.path.getsize(mp4) / 1e6), "로봇", doc["envs"], "넘어진 초", [None if v is None else round(v * doc["dt"], 2) for v in fell], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for name in ("--film", "--out", "--sheets"):
        p.add_argument(name, required=True)
    p.add_argument("--only", default="")
    a = p.parse_args()
    for sub in ("clips", "posters"):
        os.makedirs(os.path.join(a.out, sub), exist_ok=True)
    names = a.only.split(",") if a.only else sorted(f[:-5] for f in os.listdir(a.film) if f.endswith(".json"))
    with ProcessPoolExecutor(6) as pool:
        for job in [pool.submit(bake, a.film, n, a.out, a.sheets) for n in names]:
            job.result()
