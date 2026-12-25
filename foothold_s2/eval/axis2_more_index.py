"""axis2.json 의 명령 13 종 뒤에 9 월 아홉 시나리오 (세 정책) 와 START 만의 시험 (밀기 · 계단 · 빔) 묶음을 더한다.

분류: 색인 도구
작성: Claude 세션 (오흥재 지시, opaleye) · 2026-12-25
근거: SPEC-R4b · SPEC-R4c. 아홉은 오늘 잰 runs2, 계단은 오늘 잰 runs3/stairs, 밀기 · 빔은 11 월 원자료 (시드 셋 · 둘) 에서 직접 센다
요지: 13 종의 칸은 한 글자도 안 바꾼다. 다시 돌린 밀기 · 빔이 11 월 판과 비트까지 같은지도 여기서 대조해 다르면 멈춘다
상태: 사용 중

    python -m foothold_s2.eval.axis2_more_index --work <gallery-v3-axis2> --gallery <gallery/v3> [--partial]
"""
import argparse
import datetime
import hashlib
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "sim", "eval"))
import gallery_axis2 as sep                                      # 9 월 색인의 이름 · 막대 · 자를 그대로 쓴다

START = "start-m20900"
WHO = {"baseline": "nvidia", "foothold-v2": "v2", START: "start"}
PUSH = "/home/jay/data/foothold/lead_axes_1127/push/cand1_%s%s/push_ladder.npz"
BEAM = "/home/jay/data/foothold/planner_night_eval_1125/noise_ns/%s_bbeam_s%d/env_arrays_eval_pred_fwd0.5.npz"
WATCH = {"stop": "4 초에 명령이 0 이 됩니다. 그 뒤에 서는지, 넘어지는지를 봅니다. 「서는 데 걸린 시간」 은 속도가 1 초 동안 이어서 0.05 m/s 아래였던 첫 시점까지입니다.",
         "hold": "20 초 내내 명령이 0 입니다. 서 있는 동안 흔들리거나 미끄러지는지를 봅니다.",
         "turn": "회전 명령이 -1.0, -0.5, 0, +0.5, +1.0 rad/s 순서로 3 초마다 바뀝니다. 따라 도는지, 도는 중에 넘어지는지를 봅니다.",
         "turn_rest": "회전 명령 사이에 1.5 초씩 쉽니다. 쉬면 덜 넘어지는지를 봅니다.",
         "turn_rev": "회전 순서를 뒤집어 +1.0 rad/s 가 먼저 나옵니다. 순서가 바뀌면 달라지는지를 봅니다."}
LABEL = {"fell_ratio": "넘어진 비율", "residual_speed_mps": "끝 1 초 속도", "joint_target_delta_tail": "끝 구간 관절 떨림", "yaw_follow_ratio": "회전 비"}


def clip(gallery, stem, seconds, resets):
    path = "axis2/clips/%s.mp4" % stem
    blob = open(os.path.join(gallery, path), "rb").read()
    assert os.path.isfile(os.path.join(gallery, "axis2/posters/%s.jpg" % stem)), stem
    return {"file": path, "poster": "axis2/posters/%s.jpg" % stem, "bytes": len(blob), "sha256": hashlib.sha256(blob).hexdigest(),
            "seconds": round(seconds, 2), "reset_frames": resets}


def september(work, gallery, skip):
    """9 월 아홉 시나리오. 값은 오늘 판 (촬영과 같은 실행) 의 것이다."""
    cells, scenarios = [], []
    for group, names in (("gate9", ["stop", "hold", "turn"]), ("ext", ["slow010", "slow020", "slow030", "slow040", "turn_rest", "turn_rev"])):
        for name in names:
            head, seconds = sep.HEADLINE[name], None
            for model, who in WHO.items():
                run = os.path.join(work, "runs2fix" if (who, group) == ("start", "gate9") else "runs2", "%s-%s" % (who, "gate" if group == "gate9" else "ext"))
                if skip and not os.path.isfile(os.path.join(run, "axis2_summary.json")):
                    continue
                row = json.load(open(os.path.join(run, "axis2_summary.json")))[name]
                film = json.load(open(os.path.join(work, "film2", who, name + ".json")))
                seconds = len(film["rows"]) * film["dt"]
                extra = {k: sep.rnd(row.get(k)) for k in sep.EXTRA[name] if k != "fell_ratio"}
                extra.update({"yaw " + k: sep.rnd(v) for k, v in sorted(row["yaw_follow_ratio"].items(), key=lambda kv: float(kv[0]))})
                lines = [] if head["metric"] == "fell_ratio" else ["%d 대 가운데 넘어진 로봇 %d" % (row["envs"], row["fell_count"])]
                if name == "stop":
                    lines.append("1 초 동안 이어서 멈춘 로봇 %d / %d" % (row["stop_reached_count"], row["envs"]))
                if film["reset_frames"]:
                    lines.append("찍은 한 대: %.2f 초에 넘어져 다시 시작" % (film["reset_frames"][0] * film["dt"]))
                cells.append({"id": "sep-%s|%s" % (name, model), "scenario": "sep-" + name, "group": group, "model": model, "envs": row["envs"], "judged": False,
                              "headline": {"metric": head["metric"], "value": sep.rnd(row[head["metric"]]), "good": head["good"]},
                              "extra": extra, "yaw_follow_ratio": row["yaw_follow_ratio"], "lines": lines,
                              "clip": clip(gallery, "sep-%s-%s" % (name, model), seconds, film["reset_frames"]), "source": os.path.relpath(run, work)})
            limits = [dict(t, label=LABEL[t["metric"]]) for t in sep.thresholds_for(name)]
            speed = "전진 명령 %.2f m/s 를 20 초 동안 줍니다. " % (int(name[4:]) / 100) if name.startswith("slow") else ""
            scenarios.append({"id": "sep-" + name, "label": sep.SCENARIO_LABEL[name], "group": group, "duration_s": seconds, "skip_s": 5 if speed else None,
                              "what": "평지 · 64 대 · 시드 42", "watch": speed + ("명령과 실제 속도의 차이를 봅니다." if speed else WATCH[name]),
                              "headline_metric": head["metric"], "good": head["good"], "thresholds": limits,
                              "headline_threshold": next((t for t in limits if t["metric"] == head["metric"]), None), "bar": sep.BAR[head["metric"]],
                              "badge": "2026-12-25 측정" + ("" if group == "gate9" else " · 자 없음")})
    return cells, scenarios


def push(work):
    """밀기 넷. 11/27 원자료 시드 셋을 세고, 오늘 촬영 판 (시드 42) 이 그 시드 42 판과 같은지 본다."""
    out = []
    for key, name in (("stand", "서서"), ("walk_0.5", "걸으며 (전진 0.5 m/s)")):
        packs = [np.load(PUSH % (key, s)) for s in ("", "_s43", "_s44")]
        again = os.path.join(work, "runs3", "push-" + key, "push_ladder.npz")
        if os.path.isfile(again):
            new = np.load(again)
            if not all(np.array_equal(packs[0][k], new[k], equal_nan=True) for k in packs[0].files):
                raise SystemExit("밀기 촬영 판이 11/27 기록과 다르다: " + key)
        held = [json.load(open((PUSH % (key, s)).replace(".npz", ".json")))["summary"]["maximum_tolerated_worst_direction_mps"] for s in ("", "_s43", "_s44")]
        for level in (2.5, 3.0):
            n, alive = 0, 0
            each = []
            for z in packs:
                m = np.isclose(z["magnitude_mps"], level)
                n += int(m.sum())
                each.append(int(z["alive"][-1][m].sum()))
            alive = sum(each)
            out.append({"id": "push-%s-%.1f" % (key.split("_")[0], level), "film": "push-%s-%.1f" % (key.split("_")[0], level),
                        "label": "%s %.1f m/s 로 밀리기" % (name, level), "badge": "정답 지도 · 평지 · 2026-11-27 기록", "envs": n,
                        "what": "2 초에 네 방향으로 몸통 속도를 %.1f m/s 만큼 한 번에 더합니다. 7 초 동안 봅니다" % level,
                        "watch": "한 화면의 네 대가 서로 다른 방향으로 밀립니다. 밀린 뒤 다시 서는지를 봅니다." if key == "stand" else "한 화면의 네 대가 걷다가 서로 다른 방향으로 밀립니다. 밀린 뒤 계속 걷는지를 봅니다.",
                        "big": {"label": "끝까지 선 수 (시드 42 · 43 · 44)", "text": "%d / %d" % (alive, n)},
                        "lines": ["시드마다 %s / %d" % (" · ".join(map(str, each)), n // 3), "방향 넷에 시드마다 64 대씩", "네 방향 모두 열에 아홉 이상 버틴 가장 센 밀기: 시드마다 %s m/s" % " · ".join("%.1f" % v for v in held)],
                        "source": "lead_axes_1127/push/cand1_%s" % key})
    return out


def stairs(work):
    """계단 넷. 오늘 처음 잰 판. 계단 두 종류에 선 로봇만 센다."""
    folder = os.path.join(work, "runs3", "stairs")
    doc = json.load(open(os.path.join(folder, "terrain_skill.json")))
    names = {"stairs_side_left": ("계단 옆걸음 (왼쪽)", "왼쪽 옆걸음 0.5 m/s 를 6 초 동안 줍니다", "옆으로 계단을 오르고 내리는지를 봅니다. 위 두 대는 바깥이 낮은 계단, 아래 두 대는 바깥이 높은 계단입니다."),
             "stairs_side_right": ("계단 옆걸음 (오른쪽)", "오른쪽 옆걸음 0.5 m/s 를 6 초 동안 줍니다", "옆으로 계단을 오르고 내리는지를 봅니다. 위 두 대는 바깥이 낮은 계단, 아래 두 대는 바깥이 높은 계단입니다."),
             "stairs_fwd_turn_return": ("계단에서 돌아 되돌아오기", "전진 0.5 m/s 4 초, 왼쪽 회전 1.2 rad/s 2.6 초, 전진 0.5 m/s 4 초", "아래 두 대는 올라갔다가 계단 위에서 돌아 내려오고, 위 두 대는 내려갔다가 돌아 올라옵니다."),
             "stairs_fwd_back_return": ("계단에서 뒷걸음으로 되돌아오기", "전진 0.5 m/s 4 초, 후진 0.5 m/s 4 초", "아래 두 대는 올라갔다가 뒷걸음으로 내려오고, 위 두 대는 내려갔다가 뒷걸음으로 올라옵니다.")}
    out = []
    for name, (label, what, watch) in names.items():
        row = doc["modes"]["eval_pred"][name]
        z = np.load(os.path.join(folder, row["raw_file"]), allow_pickle=True)
        seen, ratio, back = {}, {}, {}
        for kind in ("pyramid_stairs_inv", "pyramid_stairs"):
            rows = [r for r in row["per_env"] if r["kind"] == kind]
            if any(r["level"] != 5 for r in rows):
                raise SystemExit("계단 레벨이 5 가 아니다: " + name)
            seen[kind] = (sum(r["alive_end"] for r in rows), len(rows))
            back[kind] = sum(r["alive_end"] and abs(r["phases"][-1]["dz_m"]) <= 0.10 for r in rows)
            m, first, ratio[kind] = z["terrain_kind"] == kind, 0, []
            for (cmd, _sec), last in zip(doc["cases"][name]["phases"], np.cumsum(z["phase_steps"])):
                cmd, part = np.asarray(cmd), slice(first, last)
                move = z["vx"][part][:, m] * cmd[0] + z["vy"][part][:, m] * cmd[1] + z["wz"][part][:, m] * cmd[2]
                live = z["valid"][part][:, m]
                ratio[kind].append(float(np.median((move * live).sum(0) / np.maximum(live.sum(0), 1) / (cmd ** 2).sum())))
                first = last
        up, down = "pyramid_stairs_inv", "pyramid_stairs"
        lines = ["계단에 선 로봇만 셌습니다 (64 대 가운데 %d 대)" % sum(n for _, n in seen.values())]
        if len(ratio[up]) == 1:
            lines += ["속도 비: 오르는 쪽 %.2f, 내려가는 쪽 %.2f" % (ratio[up][0], ratio[down][0])]
        else:
            way = "돌아서" if name.endswith("turn_return") else "뒷걸음으로"
            lines += ["올라갔다가 %s 처음 높이 (±10 cm) 로 내려온 로봇 %d / %d" % (way, back[up], seen[up][1]),
                      "내려갔다가 %s 처음 높이 (±10 cm) 로 올라온 로봇 %d / %d" % (way, back[down], seen[down][1]),
                      "되돌아올 때 속도 비: 내려오기 %.2f, 올라오기 %.2f" % (ratio[up][-1], ratio[down][-1])]
            m = z["terrain_kind"] == down
            ends = np.cumsum(z["phase_steps"]) - 1
            far, end = (float(np.median(z["z"][i][m] - z["z0"][m])) for i in (ends[0], ends[-1]))
            if len(ends) == 3:
                yaw = np.degrees(np.unwrap(z["yaw"][:, m], axis=0))
                turned = yaw[ends[1]] - yaw[ends[0]]
                lines.append("내려간 쪽 중앙값: %.2f m 내려갔다가 처음 높이보다 %.2f m 아래까지 올라옴. 도는 구간에 돈 각도는 %.0f ~ %.0f 도 (명령은 %.0f 도)" % (
                    -far, -end, turned.min(), turned.max(), np.degrees(1.2 * 2.6)))
            else:
                lines.append("내려간 쪽 중앙값: %.2f m 내려갔다가 처음 높이보다 %.2f m 아래에서 끝남" % (-far, -end))
            if len(ratio[up]) == 3:
                lines.append("도는 동안 회전 비: 올라간 쪽 %.2f, 내려간 쪽 %.2f" % (ratio[up][1], ratio[down][1]))
        out.append({"id": name.replace("_", "-"), "film": name, "label": label, "badge": "2026-12-25 처음 잼 · 합격선 없음", "envs": sum(n for _, n in seen.values()),
                    "what": "%s · 복원 지도 · 계단 레벨 5 (단 높이 14 ~ 16 cm) · 시드 42" % what, "watch": watch,
                    "big": {"label": "끝까지 선 수", "text": "%d / %d" % tuple(map(sum, zip(*seen.values())))}, "lines": lines, "source": "runs3/stairs/" + row["raw_file"]})
    return out


def beam(work):
    """빔 넷. 11/30 원자료 시드 둘에서 걸음 120 뒤에 떨어진 대를 센다. 촬영 판은 시드 42 다."""
    out = []
    for film, run, label, watch, want in (("beam-none", "tmsw_none", "지도를 내내 켬", "발 놓을 자리를 지도로 보며 건넙니다.", 1),
                                          ("beam-p2off", "bmsw120_p2off", "2.4 초에 지도가 꺼짐", "2.4 초부터 지도 없이 걷습니다. 그 뒤 빔에서 떨어지는지를 봅니다.", 59),
                                          ("beam-off2p", "bmsw120_off2p", "2.4 초에 지도가 켜짐", "지도 없이 출발해 2.4 초부터 지도를 씁니다.", 2),
                                          ("beam-alloff", "tmsw_alloff", "지도를 내내 끔", "처음부터 끝까지 지도 없이 걷습니다.", 94)):
        packs = [np.load(BEAM % (run, s)) for s in (42, 43)]
        alive = np.concatenate([z["alive"].astype(bool) for z in packs], 1)
        late = int((alive[:120].all(0) & ~alive.all(0)).sum())
        if late != want or not alive[:120].all():
            raise SystemExit("빔 기록이 표와 다르다: %s %d" % (run, late))
        again = os.path.join(work, "runs3", film, "env_arrays_eval_pred_fwd0.5.npz")
        if os.path.isfile(again):
            new = np.load(again)
            if not all(np.array_equal(packs[0][k], new[k], equal_nan=True) for k in packs[0].files if packs[0][k].dtype.kind in "biuf"):
                raise SystemExit("빔 촬영 판이 11/30 기록과 다르다: " + film)
        n = alive.shape[1]
        out.append({"id": film, "film": film, "label": "빔 위에서 " + label, "badge": "EX-42 · 2026-11-30 기록", "envs": n,
                    "what": "빔 레벨 5 · 전진 0.7 m/s · 12 초 · 복원 지도", "watch": watch,
                    "big": {"label": "2.4 초 뒤에 떨어진 로봇 (시드 42 · 43)", "text": "%d / %d" % (late, n)},
                    "lines": ["끝까지 떨어지지 않은 로봇 %d / %d" % (int(alive.all(0).sum()), n)], "source": "planner_night_eval_1125/noise_ns/%s_bbeam_s42 · s43" % run})
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--work", required=True)
    p.add_argument("--gallery", required=True)
    p.add_argument("--partial", action="store_true", help="화면 시험용. 아직 안 구운 칸을 건너뛴다")
    a = p.parse_args()
    path = os.path.join(a.gallery, "axis2.json")
    doc = json.load(open(path))
    old = {k: [x for x in doc[k] if x["group"] == "cmd13"] for k in ("cells", "scenarios")}
    assert (len(old["cells"]), len(old["scenarios"])) == (39, 13)
    cells, scenarios = september(a.work, a.gallery, a.partial)
    for t in push(a.work) + stairs(a.work) + beam(a.work):
        film = os.path.join(a.work, "film3", t["film"] + ".json")
        if a.partial and not os.path.isfile(film):
            continue
        f = json.load(open(film))
        falls = [next((i for i, r in enumerate(rows) if r[9]), None) for rows in f["rows"]]
        fell = [round(i * f["dt"], 2) for i in falls if i is not None]
        verb = "떨어짐" if t["id"].startswith("beam") else "넘어짐"
        shown = "찍은 네 대: " + ("%d 대 %s (%s 초)" % (len(fell), verb, ", ".join("%.2f" % v for v in fell)) if fell else "모두 끝까지 섬")
        seconds = len(f["rows"][0]) * f["dt"]
        stem = t["film"].replace("_", "").replace(".", "") + "-" + START
        scenarios.append({"id": t["id"], "label": t["label"], "group": "start-only", "duration_s": seconds, "skip_s": None, "what": t["what"], "watch": t["watch"],
                          "thresholds": [], "headline_threshold": None, "bar": None, "badge": t["badge"]})
        cells.append({"id": "%s|%s" % (t["id"], START), "scenario": t["id"], "group": "start-only", "model": START, "envs": t["envs"], "judged": False, "big": t["big"],
                      "lines": t["lines"] + [shown], "extra": {}, "clip": clip(a.gallery, stem, seconds, [i for i in falls if i is not None]), "source": t["source"]})
    if not a.partial and (len(cells), len(scenarios)) != (27 + 12, 9 + 12):
        raise SystemExit("칸 수가 다르다: %d · %d" % (len(cells), len(scenarios)))
    first = next(g for g in doc["groups"] if g["id"] == "cmd13")
    if "about" not in first:
        first["about"] = doc["about"]
    old_v2 = json.load(open(os.path.join(a.gallery, "..", "v2", "axis2.json")))["cells"]
    rest = tuple(round(next(c for c in group if c["id"] == name)["headline"]["value"] * 64) for group, name in ((old_v2, "turn_rest|foothold-v2"), (cells, "sep-turn_rest|foothold-v2")))
    doc["title"] = "같은 명령에 세 정책이 어떻게 움직이나"
    doc["about"] = ["시뮬레이션에서 로봇에게 명령을 주고 움직임을 찍은 영상과, 여러 대로 잰 값입니다. 명령 13 종과 9 월 시험은 MVP v2 · NVIDIA 공개 정책 · START m20900 에 똑같이 걸었고, 마지막 묶음은 START m20900 만 찍었습니다. 잰 날짜와 조건은 묶음마다 다르므로 묶음 사이의 값을 견주지 마십시오."]
    doc["clip_note"] = ["칸의 수치는 여러 대를 잰 값입니다. ", "영상은 그 가운데 한 대이고, START 만의 시험은 네 대입니다. 영상 한 편을 전체 성적으로 읽지 마십시오."]
    doc["foot"] = "시뮬레이션 (Isaac Lab) · 명령 13 종 2026-12-24 측정 · 9 월 시험과 계단 2026-12-25 측정 · 밀기 2026-11-27 기록 · 빔 2026-11-30 기록"
    doc["badge"] = "시뮬레이션 · 시드 42"
    doc["groups"] = [first,
        {"id": "gate9", "label": "9 월 시험: 자가 있는 셋", "note": "", "about": [
            "9 월에 MVP v2 를 고를 때 쓴 시험을 세 정책에 다시 걸었습니다. 평지, 64 대, 시드 42 로 9 월과 조건이 같고, 값은 모두 2026-12-25 에 같은 도구로 잰 것입니다. START m20900 은 복원 지도를 썼습니다. 모터 설정은 각 정책이 학습 때 쓴 것이고, 출발 방향은 같은 범위에서 뽑지만 START m20900 에서 뽑힌 값은 나머지 둘과 다릅니다.",
            "이 셋은 넘어야 하는 값이 9 월부터 정해져 있어 시나리오마다 적었습니다. 막대의 굵은 세로 선이 그 값입니다. 이 화면에서는 합격 · 불합격을 붙이지 않습니다.",
            "MVP v2 와 NVIDIA 공개 정책의 9 월 기록은 gallery-v2 에 있습니다. 2026-12-25 에는 9 월과 다른 도구로 쟀습니다. 이날 다시 잰 값은 그 기록과 몇 칸이 다릅니다. 가장 큰 차이는 MVP v2 의 회전 · 쉼 넣기에서 넘어진 로봇이 64 대 가운데 %d 대에서 %d 대로 늘어난 것이고, 까닭은 확인하지 못했습니다." % rest]},
        {"id": "ext", "label": "9 월 시험: 자가 아직 없는 여섯 (기록만)", "note": "", "about": [
            "조건은 위 셋과 같습니다. 넘어야 하는 값을 정한 적이 없어 기록만 남깁니다. 저속 넷의 추종비는 실제 전진 속도를 명령 속도로 나눈 값이고 1 이면 명령대로입니다."]},
        {"id": "start-only", "label": "START 만의 시험", "note": "", "models": [START], "about": [
            "9 월 시험에는 없고 START 를 만들면서 따로 잰 시험입니다. 밀기와 빔 위 지도 전환은 11 월 실험 기록의 값이고, 계단 옆걸음과 계단 위 회전은 2026-12-25 에 처음 잰 값입니다. START m20900 만 찍었습니다. 지도를 켜고 끄는 빔 시험은 지도를 쓰지 않는 MVP v2 와 NVIDIA 공개 정책에는 성립하지 않습니다.",
            "밀기 · 빔 영상은 11 월 시험의 시드 42 판을 똑같이 다시 돌려 찍었습니다. 로봇의 움직임이 기록과 같습니다. 밀기의 방향은 카메라에서 본 방향이고, 세기의 단위는 순간에 더한 속도 (m/s) 입니다.",
            "영상 하나에 네 대를 함께 담았습니다. 찍을 로봇과 카메라는 결과를 보기 전에 정했습니다. 넘어지거나 떨어진 로봇은 처음 자리에서 다시 시작하는 모습까지 그대로 나옵니다."]}]
    m = {k: dict(v) for k, v in sep.METRIC_TEXT.items()}
    m["fell_ratio"]["label"], m["residual_speed_mps"]["label"], m["joint_target_delta_tail"]["label"] = (LABEL[k] for k in ("fell_ratio", "residual_speed_mps", "joint_target_delta_tail"))
    m.update({"yaw " + k: {"label": "회전 비 (명령 %s rad/s)" % k, "unit": "", "what": "실제 회전 속도 / 명령"} for k in ("-1.00", "-0.50", "+0.50", "+1.00")})
    doc["metrics"] = dict(m, **{k: doc["metrics"][k] for k in ("speed_ratio", "stationary_share")})
    doc["cells"], doc["scenarios"] = old["cells"] + cells, old["scenarios"] + scenarios
    doc["counts"] = {"cells": len(doc["cells"]), "scenarios": len(doc["scenarios"]), "models": 3, "clips": len(doc["cells"])}
    doc["facets"] = {"scenario": [s["id"] for s in doc["scenarios"]], "group": [g["id"] for g in doc["groups"]], "model": sorted(WHO)}
    assert len(set(doc["facets"]["scenario"])) == len(doc["scenarios"])
    doc["built_at"] = datetime.datetime.now().isoformat(timespec="seconds")
    json.dump(doc, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("칸 %d (13 종 39 + 9 월 %d + START 만 %d) · 시나리오 %d" % (len(doc["cells"]), sum(c["group"] in ("gate9", "ext") for c in cells), sum(c["group"] == "start-only" for c in cells), len(doc["scenarios"])))
    for c in cells:
        print(c["id"], c.get("headline", {}).get("value", c.get("big", {}).get("text")), c["extra"], c["lines"])
    new = [c["clip"]["bytes"] for c in cells]
    print("새 영상 합 %.2f MB, 가장 큰 것 %.2f MB" % (sum(new) / 1e6, max(new) / 1e6))


if __name__ == "__main__":
    main()
