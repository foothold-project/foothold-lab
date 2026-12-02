"""분류: HiPAN 결과 영상 · 갑 틀에 Isaac 3D 칸 합성
작성: Claude 세션 (오흥재 지시, sauger)
근거: render.py (layout-1203 갑 틀 사본) video(): 프레임 i 의 틱 = min(i*step, n-1), 끝에 n-1 을 hold 장 · capture_isaac3d.py 출력 f<틱>.jpg · poses.json
요지: 2D 갑 틀을 같은 틱 축으로 다시 그리며 3D 칸 (840x425) 만 그 틱의 Isaac 그림으로 바꾸고, 틱마다 Isaac 위치와 2D 기록 위치의 차이를 재서 넘으면 멈춘다.
상태: 로컬 스모크 촬영본 (몇 틱) 으로 확인.

  python compose_isaac3d.py --layout /home/jay/data/foothold/hipan/layout-1203 --isaac <촬영 out> --task 190 --out gap3d-room190-m2400.mp4
CPU 만 (isaac311 파이썬: matplotlib · imageio_ffmpeg · 나눔 글꼴).
"""
import argparse
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render  # noqa: E402

PANEL = (840, 425)   # render.plan_gap: draw3d(fig, (x0, 370, 840, 425), ...)
LABEL = "3D · Isaac 실제 렌더 (m2400 · 시드 0 · 같은 틱) · 로봇 뒤 2 m 카메라"
_CTX = {}


def isaac_frame(t):
    d, last = _CTX["dir"], _CTX["last"]
    f = d / f"f{min(t, last):04d}.jpg"
    return np.asarray(Image.open(f).convert("RGB").resize(PANEL, Image.Resampling.LANCZOS))


def draw3d_isaac(fig, rect, T, tag, t, R3=4.2):
    x, y, w, h = rect
    ax = render.axes(fig, x, y, w, h)
    ax.imshow(isaac_frame(min(t, T.runs[tag]["n"] - 1)), interpolation="bilinear")
    ax.axis("off")
    return ax


def _init(layout, isaac_dir, last):
    render.DATA = Path(layout) / "data"
    render.LABEL3D = LABEL
    render.draw3d = draw3d_isaac
    _CTX.update(dir=Path(isaac_dir), last=last)


def _job(a):
    task, tag, t, path = a
    T = _CTX.get("T")
    if T is None or T.id != task:
        T = _CTX["T"] = render.Task(task)
    render.plan_gap(T, tag, t, path)
    return path


def check_alignment(T, tag, poses, max_dev):
    xy = T.runs[tag]["xy"]
    n = T.runs[tag]["n"]
    got = {p["tick"]: (p["x"], p["y"]) for p in poses}
    missing = [t for t in range(n) if t not in got]
    dev = np.array([np.hypot(got[t][0] - xy[t, 0], got[t][1] - xy[t, 1]) for t in range(n) if t in got])
    report = {"ticks_2d": n, "ticks_3d": len(got), "missing": len(missing),
              "max_dev_m": round(float(dev.max()), 4) if len(dev) else None,
              "p95_dev_m": round(float(np.percentile(dev, 95)), 4) if len(dev) else None,
              "pinned_ticks": sum(1 for p in poses if p.get("pinned"))}
    ok = len(dev) > 0 and dev.max() <= max_dev
    return ok, missing, report


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--layout", type=Path, required=True, help="layout-1203 폴더 (data/prep_<과제>.npz · json)")
    p.add_argument("--isaac", type=Path, required=True, help="capture_isaac3d.py --out 폴더")
    p.add_argument("--task", type=int, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--tag", default="base")
    p.add_argument("--step", type=int, default=2)
    p.add_argument("--hold", type=int, default=30)
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--jobs", type=int, default=12)
    p.add_argument("--max-dev", type=float, default=0.15, help="Isaac 위치와 2D 기록 위치 차이 상한 (m)")
    p.add_argument("--partial", action="store_true", help="스모크: 찍힌 틱까지만 합성")
    args = p.parse_args()

    d = args.isaac / f"room{args.task}"
    poses = json.loads((d / "poses.json").read_text())
    _init(args.layout, d, max(p["tick"] for p in poses))
    T = render.Task(args.task)
    ok, missing, rep = check_alignment(T, args.tag, poses, args.max_dev)
    print("ALIGN " + json.dumps(rep), flush=True)
    if missing and not args.partial:
        raise SystemExit(f"Isaac frames missing for {len(missing)} ticks (first {missing[:5]})")
    if not ok:
        raise SystemExit(f"Isaac pose differs from the 2D record by {rep['max_dev_m']} m > {args.max_dev} m")
    n = T.runs[args.tag]["n"]
    if args.partial:
        n = min(n, max(p["tick"] for p in poses) + 1)
        ticks = list(range(0, n, args.step))
    else:
        ticks = list(range(0, n, args.step)) + [n - 1] * args.hold
    frames = args.out.parent / f"{args.out.stem}-frames"
    frames.mkdir(parents=True, exist_ok=True)
    jobs = [(args.task, args.tag, t, str(frames / f"f{i:04d}.png")) for i, t in enumerate(ticks)]
    with Pool(args.jobs, initializer=_init, initargs=(args.layout, d, max(p["tick"] for p in poses))) as pool:
        for i, _ in enumerate(pool.imap(_job, jobs, chunksize=4)):
            if i % 100 == 0:
                print(f"frame {i}/{len(jobs)}", flush=True)
    import imageio_ffmpeg
    w = imageio_ffmpeg.write_frames(str(args.out), (render.W, render.H), fps=args.fps, codec="libx264",
                                    pix_fmt_in="rgb24", pix_fmt_out="yuv420p", output_params=["-crf", "18"])
    w.send(None)
    for _, _, _, f in jobs:
        w.send(np.asarray(Image.open(f).convert("RGB")).tobytes())
    w.close()
    nf, secs = imageio_ffmpeg.count_frames_and_secs(str(args.out))
    rep.update(frames=nf, seconds=round(secs, 2), expected_frames=len(jobs), out=str(args.out))
    (args.out.with_suffix(".json")).write_text(json.dumps(rep, indent=1) + "\n")
    print("COMPOSE_DONE " + json.dumps(rep), flush=True)
    if nf != len(jobs):
        raise SystemExit(f"encoded {nf} frames, expected {len(jobs)}")


if __name__ == "__main__":
    main()
