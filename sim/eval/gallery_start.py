"""gallery/v3 색인. 주 모델은 START 최종 정책 m20900, 견줄 두 모델은 v2 색인에서 그대로 가져온다.

분류: 운영
작성: Claude 세션 (오흥재 지시, opaleye) · 2026-12-24
근거: `gallery_manifest.py` 의 schema 2 와 같은 칸. 그 도구는 9월 하네스 폴더만 읽어서 `foothold_s2.eval.run_eval` 결과를 못 읽는다
요지: 평가 48칸 (지형 16 x 속도 3, 칸마다 100판) 과 컷 48편을 묶고, 배포 전 검사 (`gallery_versions.read_version`) 를 통과시킨다
상태: 확정

    python sim/eval/gallery_start.py --runs <run_eval 결과 폴더> --clips <render_gallery 의 web 폴더> \
        --cuts <render_gallery 의 cuts 폴더> --site <foothold-site/gallery> --out gallery/v3
"""
import argparse
import csv
import datetime
import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gallery_build
import gallery_manifest as gm
import gallery_versions

MAIN = "start-m20900"
COMPARE = ("foothold-v2", "baseline")
NOTE = ("컷 48편은 m20900 것이다. v2 와 NVIDIA 는 9월에 잰 숫자와 영상을 그대로 가리킨다. "
        "m20900 은 12/24 에 같은 지형 · 시드 42 · 종료 조건 (몸통 접촉 1 N) · 마찰 (0.8/0.6) 로 쟀고 복원 지도를 썼다. "
        "모터 토크 한계와 로봇 모형 설정은 START 학습 때 것이라 9월과 다르다. "
        "START 는 징검돌 · 틈 · 평균대 종류를 학습했으므로 「미경험」 이 아니다. "
        "넘어지면 그 자리에서 다시 시작하는 모습까지 영상에 남는다 (reset_frames). 영상은 시연 1회, 성적은 칸마다 100판이다.")


def main():
    p = argparse.ArgumentParser()
    for name in ("runs", "clips", "cuts", "site", "out", "headline"):
        p.add_argument("--" + name, required=True)
    p.add_argument("--report", default="")
    a = p.parse_args()
    prev = json.load(open(os.path.join(a.site, "v2", "manifest.json"), encoding="utf-8"))
    evals, shas, ended = [], set(), []

    for tset in ("unseen10", "rough6"):
        for speed in (0.5, 1.0, 1.5):
            run = "a1_m20900_%s_v%s_sep26_pred" % (tset, speed)
            man = json.load(open(os.path.join(a.runs, run, "run_manifest.json"), encoding="utf-8"))
            assert man["start_cond"] == "sep26" and man["map_mode"] == "eval_pred" and man["seed"] == 42, run
            shas.add(man["checkpoint_sha256"]); ended.append(man["finished_at"])
            for r in csv.DictReader(open(os.path.join(a.runs, run, "axis1_summary.csv"), encoding="utf-8")):
                assert int(r["episodes"]) == 100, (run, r["terrain"])
                evals.append({"id": gm.eval_id(r["terrain"], MAIN, speed), "terrain": r["terrain"], "terrain_set": tset,
                              "model": MAIN, "speed_mps": speed, "difficulty": 0.5, "episodes": 100,
                              "successes": int(r["overall_success_k"]), "success_rate": float(r["overall_success_k"]),
                              "engagement": None, "engagement_n": 0, "run_id": run,
                              "eval_duration_s": {0.5: 12.0, 1.0: 6.0, 1.5: 4.0}[speed], "clips": []})

    assert len(shas) == 1 and len(evals) == 48, (shas, len(evals))
    clips_dir, posters = os.path.join(a.out, "clips"), os.path.join(a.out, "posters")
    os.makedirs(clips_dir, exist_ok=True); os.makedirs(posters, exist_ok=True)

    for name in sorted(os.listdir(a.clips)):
        if name.endswith(".mp4"):
            shutil.copy2(os.path.join(a.clips, name), clips_dir)
            gallery_build.poster_from(os.path.join(clips_dir, name), os.path.join(posters, name[:-4] + ".jpg"))

    clips = gm.read_clips(clips_dir, MAIN, "clips/")
    by_id = {e["id"]: e for e in evals}

    for c in clips:
        c["poster"] = "posters/%s.jpg" % c["id"]
        cell = by_id[c["evaluation_id"]]
        cell["clips"].append(c["id"])
        c.update(success_rate=cell["success_rate"], engagement=None, episodes=100)
        folder = os.path.join(a.cuts, c["id"])
        rec = next(f for f in os.listdir(folder) if f.startswith("flat_army") and f.endswith(".json"))
        rec = json.load(open(os.path.join(folder, rec), encoding="utf-8"))
        assert rec["policy_sha256"] in shas and rec["start_map"] == "eval_pred" and rec["terrain"] == c["terrain"], c["id"]
        c["view"] = rec["camera"]["view"]
        c["reset_frames"] = [d["frame"] for d in rec["done_frames"] if d["frame"] < c["frames"] and d["terms"] != ["time_out"]]

    for c in prev["clips"]:
        if c["model"] in COMPARE:
            c = dict(c, role="compare", reused=True, reused_from=c.get("reused_from", "v2"))
            if c["model"] == "foothold-v2":
                c["id"] += "-v2"      # 주 모델 컷과 이름이 겹치지 않게
                c["file"], c["poster"] = "../v2/" + c["file"], "../v2/" + c["poster"]
            clips.append(c)

    for e in prev["evaluations"]:
        if e["model"] in COMPARE:
            evals.append(dict(e, clips=[x + "-v2" for x in e["clips"]] if e["model"] == "foothold-v2" else e["clips"]))

    ids = [c["id"] for c in clips]
    assert len(set(ids)) == len(ids) == 144 and all(e["clips"] for e in evals), len(ids)
    models = {k: dict(prev["models"][k], role="compare") for k in COMPARE}
    models[MAIN] = {"role": "main", "checkpoint_sha256": shas.pop(), "checkpoint_name": "start-m20500-Gamp3s2-model_250.pt", "runs": 6}
    names = sorted(models)
    data = dict(prev, version="v3", built_at=datetime.datetime.now().isoformat(timespec="seconds"),
                evaluated_at=datetime.datetime.strptime(max(ended), "%Y-%m-%d %H:%M:%S").astimezone(datetime.timezone.utc).isoformat(),
                main_model=MAIN, models=models, evaluations=evals, clips=clips)
    data["counts"] = dict(prev["counts"], clips=len(clips), evaluations=len(evals), evaluations_without_clip=0,
                          models=names, comparison_clips=96, with_poster=len(clips))
    data["facets"] = dict(prev["facets"], model=names)

    for name, body in (("manifest.json", data), ("release.json", {"headline": a.headline, "report": a.report, "note": NOTE})):
        with open(os.path.join(a.out, name), "w", encoding="utf-8", newline="\n") as f:
            json.dump(body, f, ensure_ascii=False, indent=2); f.write("\n")

    # 배포할 때의 자리 (v1 · v2 · v3 가 나란히) 를 흉내 내어 크기 · 해시까지 검사한다.
    with tempfile.TemporaryDirectory() as root:
        for v in ("v1", "v2"):
            os.symlink(os.path.abspath(os.path.join(a.site, v)), os.path.join(root, v))

        shutil.copytree(a.out, os.path.join(root, "v3"))      # 링크로 두면 "../v2" 가 원래 자리의 부모로 풀린다
        entry, why = gallery_versions.read_version(root, "v3")

    if why:
        raise SystemExit(why)

    print(json.dumps(entry, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
