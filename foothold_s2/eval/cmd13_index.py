"""명령 13 종의 축 2 색인 (axis2.json) 을 12/24 원자료에서 뽑아 만든다. 화면 수치는 촬영 판이 아니라 12/24 판의 값이다.

분류: 색인 도구
작성: Claude 세션 (오흥재 지시, opaleye) · 2026-12-25
근거: reeval/runs/c13_{m20900,v2_s42,nvidia_s42} · 채점은 R2 표 A 를 낸 reeval/tab13.py 를 그대로 부른다
요지: 칸 39 의 수치 · 합격을 뽑아 R2 표 A 와 대조하고, 촬영 판이 12/24 판과 같은지도 대조한다. 어긋나면 쓰지 않고 멈춘다
상태: 사용 중

    python -m foothold_s2.eval.cmd13_index --reeval <폴더> --runs <촬영 판 폴더> --film <film 폴더> --gallery <gallery/v3> --r2 <R2 문서>
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import sys

import numpy as np

from foothold_s2.eval.cmd13_hud import MODEL, along
from foothold_s2.eval.map_mode_cells import commands

SRC = {"baseline": ("nvidia", "c13_nvidia_s42", "true", "eval_gt"), "foothold-v2": ("v2", "c13_v2_s42", "true", "eval_gt"),
       "start-m20900": ("start", "c13_m20900", "eval_pred", "eval_pred")}
NAME = {"baseline": "NVIDIA 공개 정책", "foothold-v2": "MVP v2", "start-m20900": "START m20900"}
LABEL = [("fwd0.5", "전진 0.5 m/s"), ("fwd1.0", "전진 1.0 m/s"), ("back0.5", "후진 0.5 m/s"), ("back1.0", "후진 1.0 m/s"),
         ("side+0.5", "왼쪽 옆걸음 0.5 m/s"), ("side-0.5", "오른쪽 옆걸음 0.5 m/s"),
         ("diag-fwd+side+", "앞 왼쪽 대각 0.5 · 0.5 m/s"), ("diag-fwd+side-", "앞 오른쪽 대각 0.5 · 0.5 m/s"),
         ("diag-back+side+", "뒤 왼쪽 대각 0.5 · 0.5 m/s"), ("diag-back+side-", "뒤 오른쪽 대각 0.5 · 0.5 m/s"),
         ("spin+1.2", "왼쪽 제자리 회전 1.2 rad/s"), ("spin-1.2", "오른쪽 제자리 회전 1.2 rad/s"), ("stop", "정지")]
R2_ROW = {"fwd0.5": "전진 0.5", "fwd1.0": "전진 1.0", "spin+1.2": "왼쪽 회전 1.2", "spin-1.2": "오른쪽 회전 1.2", "back0.5": "후진 0.5", "back1.0": "후진 1.0",
          "side+0.5": "왼쪽 옆 0.5", "side-0.5": "오른쪽 옆 0.5", "diag-fwd+side+": "앞 왼쪽 대각", "diag-fwd+side-": "앞 오른쪽 대각",
          "diag-back+side+": "뒤 왼쪽 대각", "diag-back+side-": "뒤 오른쪽 대각", "stop": "정지"}
WHY = {"생존": "넘어짐", "vx": "앞뒤 속도", "vy": "옆 속도", "wz": "회전 속도"}
KIND = {"pyramid_stairs": "계단", "boxes": "상자", "hf_pyramid_slope": "경사", "random_rough": "거친 땅"}


def score(tab, folder, mode, line):
    """한 정책의 13 칸. 끝까지 선 수 · 속도 비 · 불합격 까닭."""
    rows = json.load(open(os.path.join(folder, "map_modes.json")))["modes"][mode]
    out = {}
    for name, cmd in commands("extended").items():
        _med, alive, bad = tab.cell(rows[name], cmd, name, line)
        out[name] = (int(alive), float(tab.follow(folder, mode, name, cmd)), [WHY[b] for b in bad])
    return out


def r2_table(path):
    """R2 표 A 의 v2 · NVIDIA · m20900 복원 열을 읽는다."""
    out = {}
    lines = open(path, encoding="utf-8").read().split("\n## 4. 표 A", 1)[1].splitlines()
    for name, label in R2_ROW.items():
        line = next(ln for ln in lines if ln.startswith("| %s |" % label))
        cells = [c.strip() for c in line.split("|")[2:]]
        for model, i in (("foothold-v2", 0), ("baseline", 1), ("start-m20900", 3)):
            m = re.match(r"(\*\*)?(\d+) · (-?[\d.]+)", cells[i])
            why = re.search(r"\((.+)\)", cells[i])
            out[name, model] = (int(m[2]), float(m[3]), not m[1], [WHY.get(w, w) for w in why[1].split("·")] if why else [])
    return out


def same_run(old, new, mode, name):
    a, b = (np.load(os.path.join(d, "env_arrays_%s_%s.npz" % (mode, name)), allow_pickle=True) for d in (old, new))
    return all(np.array_equal(a[k], b[k], equal_nan=True) for k in ("vx", "vy", "wz", "alive"))


def main():
    p = argparse.ArgumentParser()
    for name in ("--reeval", "--runs", "--film", "--gallery", "--r2"):
        p.add_argument(name, required=True)
    a = p.parse_args()
    sys.path.insert(0, a.reeval)
    import tab13

    want, cells, diff, identical = r2_table(a.r2), [], [], 0
    manifest = json.load(open(os.path.join(a.gallery, "manifest.json")))
    films = {}
    for model, (who, run, mode, line) in SRC.items():
        old, new = os.path.join(a.reeval, "runs", run), os.path.join(a.runs, who)
        base, again = score(tab13, old, mode, line), score(tab13, new, mode, line)
        assert MODEL[who] == model
        for name, cmd in commands("extended").items():
            alive, ratio, why = base[name]
            got = (alive, round(ratio, 2), not why, why)
            if got != want[name, model]:
                raise SystemExit("R2 표 A 와 다르다: %s %s %s %s" % (name, model, got, want[name, model]))
            exact = same_run(old, new, mode, name)
            identical += exact
            if not exact:
                diff.append("%s|%s 12/24 %d · %.3f, 촬영 판 %d · %.3f, 합격 %s -> %s" % (
                    name, model, alive, ratio, again[name][0], again[name][1], not why, not again[name][2]))
            film = json.load(open(os.path.join(a.film, who, name + ".json")))
            films.setdefault(name, set()).add((film["env"], film["kind"], film["level"]))
            fell = film["reset_frames"][0] if film["reset_frames"] else None
            speed, size, _unit = along(film["rows"], cmd)
            own = float(np.mean(speed[:fell]) / size) if size and fell != 0 else None
            stem = "%s-%s" % (name.replace("+", "p").replace("-", "m"), model)
            clip = "axis2/clips/%s.mp4" % stem
            blob = open(os.path.join(a.gallery, clip), "rb").read()
            assert os.path.isfile(os.path.join(a.gallery, "axis2/posters/%s.jpg" % stem))
            stop = name == "stop"
            cells.append({
                "id": "%s|%s" % (name, model), "scenario": name, "group": "cmd13", "model": model, "envs": 64, "judged": True,
                "pass": not why, "fail_reasons": why, "alive_at_end": alive,
                "headline": {"metric": "stationary_share" if stop else "speed_ratio", "value": round(ratio, 2), "good": "high" if stop else "one"},
                "raw_value": round(ratio, 6), "extra": {}, "yaw_follow_ratio": {},
                "filmed": {"env": film["env"], "kind": film["kind"], "level": film["level"], "same_run": exact,
                           "fell_at_s": None if fell is None else round(fell * film["dt"], 2), "speed_ratio": None if own is None else round(own, 2)},
                "clip": {"file": clip, "poster": "axis2/posters/%s.jpg" % stem, "bytes": len(blob), "sha256": hashlib.sha256(blob).hexdigest(),
                         "seconds": round(len(film["rows"]) * film["dt"], 2), "reset_frames": film["reset_frames"]},
                "source": "reeval/runs/%s (%s)" % (run, mode)})
    if any(len(v) != 1 for v in films.values()):
        raise SystemExit("정책마다 찍은 로봇이 다르다: %s" % films)
    passed = {m: sum(c["pass"] for c in cells if c["model"] == m) for m in SRC}
    if passed != {"start-m20900": 13, "baseline": 11, "foothold-v2": 3}:
        raise SystemExit("합격 수가 다르다: %s" % passed)
    order = [n for n, _ in LABEL]
    cells.sort(key=lambda c: (list(SRC).index(c["model"]), order.index(c["scenario"])))
    scenarios = []
    for name, label in LABEL:
        env, kind, level = next(iter(films[name]))
        stop = name == "stop"
        scenarios.append({"id": name, "label": label, "group": "cmd13", "command": list(commands("extended")[name]), "duration_s": 6.0, "commanded_vx_mps": None,
                          "skip_s": None, "what": "찍은 로봇 env %d · %s 레벨 %d" % (env, KIND[kind], level), "watch": None,
                          "headline_metric": "stationary_share" if stop else "speed_ratio", "good": "high" if stop else "one", "headline_threshold": None, "thresholds": [],
                          "bar": {"kind": "ratio0", "min": 0.0, "max": 1.0} if stop else {"kind": "around1", "min": 0.0, "max": 2.0, "mid": 1.0}})
    if not diff:
        filmed = "영상은 64 대 가운데 결과를 보기 전에 정한 규칙으로 고른 한 대이고, 12 월 24 일 시험을 다시 돌리며 찍은 것으로 64 대의 움직임이 그때와 같습니다."
    else:
        filmed = "영상은 64 대 가운데 결과를 보기 전에 정한 규칙으로 고른 한 대이고, 12 월 24 일 시험과 같은 조건으로 다시 돌려 찍은 것입니다."
    doc = {
        "schema": "foothold-gallery-axis2/1", "version": "v3", "axis": "command", "label": "축 2 · 명령 응답",
        "built_at": datetime.datetime.now().isoformat(timespec="seconds"), "evaluated_at": manifest["evaluated_at"],
        "judged": True, "badge": "시뮬레이션 · 시드 42", "title": "명령 13 종을 세 정책에 똑같이 준다",
        "about": [
            "명령 13 종마다 세 정책이 같은 명령을 받고 6 초 동안 걷는 모습입니다. 지형은 계단 · 상자 · 경사 · 거친 땅 (레벨 0 ~ 2) 이고 시드는 42 입니다. 모든 값은 시뮬레이션에서 잰 것입니다.",
            "칸의 수치는 2026-12-24 에 명령마다 64 대로 잰 값입니다. 「끝까지 선 수」 는 6 초 동안 넘어지거나 발이 땅 밑으로 빠지지 않은 대수이고, 「속도 비」 는 명령한 방향으로 낸 속도를 명령값으로 나눈 것의 중앙값입니다 (1 이면 명령대로). 정지 명령은 2 ~ 4 초에 멈춰 있던 로봇의 몫입니다.",
            "합격선은 START 의 11 월 26 일 단계 성적에서 정한 것입니다. 끝까지 선 수가 그 기록보다 6 대 넘게 줄지 않고, 속도 오차 중앙값이 그 기록보다 0.05125 m/s (회전은 0.05 rad/s) 넘게 나빠지지 않으면 합격입니다. 합격 수는 START m20900 13, NVIDIA 공개 정책 11, MVP v2 3 이고 시드 43 에서도 같습니다. MVP v2 는 전진 (0.4 ~ 1.5 m/s) 과 회전만 배웠고 후진과 옆걸음은 배우지 않았습니다.",
            "같게 두지 못한 것이 있습니다. 출발 위치와 방향은 세 정책이 같은 범위에서 뽑지만, START m20900 에서 뽑힌 값은 나머지 두 정책과 다릅니다. 모터 설정은 각 정책이 학습 때 쓴 것입니다.",
            filmed + " 한 대를 찍은 것이라 칸의 수치와 다르게 보일 수 있습니다."],
        "clip_note": ["칸의 수치는 2026-12-24 에 잰 값입니다. ", "컷은 64 대 가운데 한 대입니다."],
        "protocol": {"harness": "foothold_s2/eval/eval_map_modes.py · cmd13_isaaclab.py", "num_envs": 64, "seed": 42, "terrain": "계단 · 상자 · 경사 · 거친 땅 레벨 0 ~ 2",
                     "filming_rule": "명령을 시험 순서로 놓고 지형을 계단 · 상자 · 경사 · 거친 땅으로 돌려 배정한다. 그 종류에서 가장 높은 레벨의 가장 작은 번호를 찍는다. 세 정책이 같은 번호다"},
        "models": {m: {"checkpoint_sha256": manifest["models"][m]["checkpoint_sha256"], "label": NAME[m]} for m in SRC},
        "metrics": {"speed_ratio": {"label": "속도 비", "unit": "", "what": "명령한 방향으로 낸 속도 / 명령값의 중앙값"},
                    "stationary_share": {"label": "멈춘 몫", "unit": "", "what": "2 ~ 4 초에 멈춰 있던 로봇의 몫"}},
        "groups": [{"id": "cmd13", "label": "명령 13 종", "note": ""}],
        "scenarios": scenarios, "cells": cells, "counts": {"cells": len(cells), "scenarios": len(scenarios), "models": len(SRC), "clips": len(cells)},
        "facets": {"scenario": order, "group": ["cmd13"], "model": sorted(SRC)}}
    json.dump(doc, open(os.path.join(a.gallery, "axis2.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("R2 표 A 와 일치 39 / 39 · 합격", passed, "· 촬영 판이 12/24 와 비트까지 같은 칸 %d / 39" % identical)
    print("\n".join(diff))
    print("영상 합 %.2f MB, 가장 큰 것 %.2f MB" % (sum(c["clip"]["bytes"] for c in cells) / 1e6, max(c["clip"]["bytes"] for c in cells) / 1e6))


if __name__ == "__main__":
    main()
