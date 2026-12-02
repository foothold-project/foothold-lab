"""START 검토 B1 · B2 실행 설정 (정본 Gamp3s2 m250 부모 · +500 회). 계획 폴더와 실행 환경 파일을 만든다. 학습은 띄우지 않는다.

    python -m foothold_s2.tools.ex42_b1b2_configs --variant B1 --mesh-dir <A~E + M 메시> --out <새 폴더>
    python -m foothold_s2.tools.ex42_b1b2_configs --variant B2 [--b2 swing_low|air_time] --out <새 폴더>

근거: /home/jay/data/foothold/owner-0124/start-review.md 6 절 (B1 · B2 행 · 판정 줄 128 행) · DECISION-0306.md (팀장 03:06).

계획은 정본 계획 폴더 (rx2qcmdbGamp3s2_m250) 를 ex42_e2_reentry_draft.draft 로 옮긴다: 부모 = Gamp3s2 실행의 model_250.pt,
나머지 계획 칸은 정본 그대로. 바뀌는 것:
  B1  메시 = A~E + M (--mesh-dir) · 계열 M kind_task (push 끔) · 단일 종류 몫 (curriculum/ex42-b1-mvp7.DRAFT.yaml 의
      exposure_at_B1M: 평균대 0.14 그대로 + 구멍 넷 0.04 씩 + M 일곱 0.02 씩 = 0.44, 연속 0.56) ·
      EX42_B1_FRONT_KINDS = 연속 일곱 종류 (짝수 env 만 yaw ±0.3).
  B2  메시 · 몫 그대로 (keep_mesh) · 처방 하나만:
      swing_low (기본)  EX42_B2_SWING_LOW=1 (ex41_swing 아래쪽만 · -10 -> -40)
      air_time          e2-update-adjust.json 의 1 회 칸 rewards 에 feet_air_time 0.1 · feet_air_time_threshold 0.25
                        (울타리 curriculum/ex42-reward-adjust-limits.yaml: feet_air_time [0, 0.5] · 문턱 [0.04, 0.5] 밖이면 거절)
둘 다 EX42_W86_LOG=1 (항별 기록 ex41_w86.jsonl) · EX42_AUTO_SEGMENT_END=500.
실행 환경은 정본을 띄운 환경 파일 (--canon-env) 을 그대로 옮기고 위 칸만 바꾼다 (AMP · 명령 스위치 등은 정본 값).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import yaml

CANON_DIR = Path("/home/jay/data/foothold/sonnet_beam_mesh_1119/rx2qcmdbGamp3s2_m250")
CANON_RUN = Path("/mnt/win-d/mai/data/foothold/s2_lab/ex42_main_20261120_193344_r2/main/EX-42-B-E2_20261126_125758")
CANON_ENV = Path("/home/jay/mai/tmp/lead/e2n/rx2qcmdbGamp3s2_m250/e2_switch_rx2qcmdbGamp3s2_m250.env")
CANON_PLAN_SHA = "0cccade2cb4b6f4e49356d278b70b9b1f189418206961a157f4a839acc7b5498"
PARENT_SHA_16 = "3a5f4670d03a3f1e"           # Gamp3s2 model_250.pt (freeze_F_1126 README)
DRAFT = Path(__file__).resolve().parents[1] / "curriculum" / "ex42-b1-mvp7.DRAFT.yaml"
SEGMENT_END = 500                            # start-review B1 · B2 「정본 부모 +500 회」
B2_AIR = {"feet_air_time": 0.1, "feet_air_time_threshold": 0.25}       # start-review B2 둘째 처방 (v2 값)
# start-review.md 128 행의 판정 줄 그대로 (결과 전에 고정). 128 행 sha256 앞 16: 924bad3bee337880
VERDICT_SOURCE = "/home/jay/data/foothold/owner-0124/start-review.md:128"
VERDICT = {"B1": "B1 은 구멍 계열 네 칸 중 셋 이상이 두 시드 모두 +10/128 이고 지킬 칸 하락 −5 안",
           "B2": "B2 는 평지 0.5 · 1.0 발 정점 중앙 ≥ 0.05 m 이고 전진 0.1 R ≥ 0.85 · 지킬 칸 하락 −5 안"}
# env 파일에서 이 도구가 다시 쓰는 칸 (나머지는 정본 그대로)
REWRITTEN = ("EX42_AUTO_PLAN", "EX42_AUTO_APPROVALS", "EX42_AUTO_PARENT_MANIFEST", "EX42_AUTO_PARENT_CHECKPOINT",
             "EX42_AUTO_GATE_RECEIPT", "EX42_AUTO_GATE_SHA256", "EX42_UPDATE_ADJUST", "EX42_AUTO_SEGMENT_END",
             "EX42_MESH_DIR_E2", "EX42_MESH_SHA256_E2", "EX42_SOURCE_REF", "EX42_F_ONE_GPU")
SOURCE_REF = "origin/feat/start-b1b2-1203"


def _sha(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def b1_terrain(draft_path: Path = DRAFT) -> dict:
    """{kind_task, add_kinds, kind_shares, front_kinds} from the B1 draft (exposure_at_B1M, kind_task.M, kind_task.continuous)."""
    doc = yaml.safe_load(Path(draft_path).read_text(encoding="utf-8"))
    rows = [r for r in doc["terrain"]["exposure_at_B1M"]["positive"] if "kind" in r and "share" in r]
    shares = {f"{r['family']}/{r['kind']}": float(r["share"]) for r in rows}
    caps = {f"{r['family']}/{r['kind']}": int(r["level_cap"]) for r in rows}
    return {"kind_task": {"M": doc["terrain"]["kind_task"]["M"]}, "shares": shares, "caps": caps,
            "front_kinds": [f"A/{k}" for k in doc["terrain"]["kind_task"]["continuous"]]}


def check_air_fence(values: dict, limits_path=None) -> dict:
    """B2 air_time 값이 울타리 안인지 (ex42-reward-adjust-limits.yaml). 밖이면 ValueError. 돌려줌: {cell: [low, high]}."""
    from foothold_s2.commands.ex42_segment_adjust import REWARD_LIMITS, reward_limits
    limits = reward_limits(limits_path or REWARD_LIMITS)
    if limits is None:
        raise ValueError("the reward adjust limits file is missing")
    fence = {}
    for cell, value in values.items():
        low, high = limits["cells"][cell]
        if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
            raise ValueError(f"{cell}={value} is outside the fence [{low}, {high}] (team lead approval needed)")
        fence[cell] = [low, high]
    return fence


def add_air_time(adjust_path: Path, values: dict) -> dict:
    """e2-update-adjust.json 의 1 회 칸 rewards 에 B2 air_time 값을 더한다 (이미 있는 칸은 거절)."""
    fence = check_air_fence(values)
    doc = json.loads(adjust_path.read_text(encoding="utf-8"))
    rewards = doc["changes"]["1"]["rewards"]
    clash = sorted(set(values) & set(rewards))
    if clash:
        raise ValueError(f"the update-1 entry already sets {clash}")
    rewards.update(values)
    doc["changes"]["1"]["evidence"] += " · START 검토 B2 둘째 처방 feet_air_time 0.1 · 문턱 0.25 (start-review.md 6 절 · 팀장 12/03 03:06)"
    adjust_path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return {"cells": values, "fence": fence}


def read_env(path: Path) -> list[tuple[str, str]]:
    out = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.lstrip().startswith("#"):
            key, sep, value = line.partition("=")
            if not sep or not key.startswith("EX42_"):
                raise ValueError(f"unexpected env line in {path}: {line!r}")
            out.append((key, value))
    return out


def build(variant: str, out: Path, *, b2: str = "swing_low", mesh_dir: Path | None = None, source_dir: Path = CANON_DIR,
          run_dir: Path = CANON_RUN, canon_env: Path = CANON_ENV) -> dict:
    from foothold_s2.tools.ex42_e2_reentry_draft import draft, mesh_profile

    if variant not in ("B1", "B2") or b2 not in ("swing_low", "air_time"):
        raise ValueError("--variant B1|B2, --b2 swing_low|air_time")
    if _sha(Path(source_dir) / "ex42-prep.yaml") != CANON_PLAN_SHA:
        raise ValueError("the source plan is not the canon Gamp3s2 plan")
    if not _sha(Path(run_dir) / "model_250.pt").startswith(PARENT_SHA_16):
        raise ValueError("the run's model_250.pt is not the canon Gamp3s2 m250")
    env_in = read_env(canon_env)
    # EX42_PARENT_AMP_DISC=1: the parent's AMP discriminator comes along (every AMP-parent continuation Gamp3c* · cd* did so; unset = a new
    # discriminator against a policy that already walks). EX42_PARENT_POLICY_EMA stays unset: the canon is the raw actor (freeze_F_1126 README).
    switches: dict[str, str] = {"EX42_W86_LOG": "1", "EX42_PARENT_AMP_DISC": "1"}
    extra = {}
    if variant == "B1":
        if mesh_dir is None:
            raise ValueError("B1 needs --mesh-dir (the A~E + M mesh)")
        families = json.loads((Path(mesh_dir) / "mesh_manifest.json").read_text(encoding="utf-8-sig"))["families_present"]
        if sorted(families) != list("ABCDEM"):
            raise ValueError(f"B1 mesh must carry families A B C D E M, has {families}")
        t = b1_terrain()
        plan = yaml.safe_load((Path(source_dir) / "ex42-prep.yaml").read_text(encoding="utf-8-sig"))
        have = {f"{r['family']}/{r['kind']}" for r in next(r for r in plan["stages"] if r["id"] == "E2")["terrain"]["exposure_at_E2"]["positive"]
                if "kind" in r and "share" in r}
        record = draft(source_dir, run_dir, 250, mesh_dir, out, profile="b1_mvp7", promotion=None,
                       adjust_from=Path(source_dir) / "e2-update-adjust.json",
                       add_kinds={k: c for k, c in t["caps"].items() if k not in have}, kind_shares=t["shares"],
                       add_kind_task=t["kind_task"], old_profile="e2_easy10_beam_edge")
        switches["EX42_B1_FRONT_KINDS"] = ",".join(t["front_kinds"])
        mesh = mesh_profile(mesh_dir)
        mesh_pin = {"EX42_MESH_DIR_E2": mesh["directory"], "EX42_MESH_SHA256_E2": mesh["geometry_sha256"]}
    else:
        record = draft(source_dir, run_dir, 250, source_dir, out, promotion=None, keep_mesh=True,
                       adjust_from=Path(source_dir) / "e2-update-adjust.json")
        mesh_pin = {k: v for k, v in env_in if k in ("EX42_MESH_DIR_E2", "EX42_MESH_SHA256_E2")}
        if b2 == "swing_low":
            switches["EX42_B2_SWING_LOW"] = "1"
        else:
            extra["air_time"] = add_air_time(out / "e2-update-adjust.json", dict(B2_AIR))
    run_dir = Path(run_dir).resolve()
    env = {"EX42_AUTO_PLAN": str(out.absolute() / "ex42-prep.yaml"), "EX42_AUTO_APPROVALS": str(out.absolute() / "ex42-approvals.yaml"),
           "EX42_AUTO_PARENT_MANIFEST": str(run_dir / "manifest.json"), "EX42_AUTO_PARENT_CHECKPOINT": str(run_dir / "model_250.pt"),
           "EX42_UPDATE_ADJUST": str(out.absolute() / "e2-update-adjust.json"), "EX42_AUTO_SEGMENT_END": str(SEGMENT_END),
           "EX42_SOURCE_REF": SOURCE_REF, **mesh_pin, **switches}
    name = f"{variant}" + ("" if variant == "B1" else f"-{b2}")
    head = [f"# 분류: START 검토 {name} 실행 환경 (런처 scripts/ex42_stage_launcher.py 가 읽는다 · set -a; . 이 파일)",
            "# 작성: Claude 세션 (오흥재 지시, isonade) · foothold_s2/tools/ex42_b1b2_configs.py",
            f"# 근거: start-review.md 6 절 · DECISION-0306.md · 정본 환경 {canon_env} · 정본 계획 {CANON_PLAN_SHA[:16]}",
            f"# 요지: 부모 정본 Gamp3s2 m250 ({PARENT_SHA_16}) · +{SEGMENT_END} 회 · 새 plan sha256 {record['new_plan_sha256'][:16]}",
            "# 상태: 기동 전 · 메시 굽기와 학습은 lead",
            f"# 판정 줄 ({VERDICT_SOURCE} 그대로, 결과 전에 고정): {VERDICT[variant]}",
            "# 정본 환경에서 빼거나 바꾼 칸: " + ", ".join(REWRITTEN) + " (EX42_F_ONE_GPU 는 뺐다: RunPod 두 장 = 두 rank)"]
    kept = [f"{k}={v}" for k, v in env_in if k not in REWRITTEN and k not in env]
    body = kept + [f"{k}={v}" for k, v in env.items()]
    (out / "b1b2-run.env").write_text("\n".join(head + body) + "\n", encoding="utf-8")
    receipt = {"variant": variant, "b2": b2 if variant == "B2" else None, "verdict": VERDICT[variant], "verdict_source": VERDICT_SOURCE,
               "segment_end": SEGMENT_END, "switches": switches, "new_plan_sha256": record["new_plan_sha256"], **extra}
    (out / "b1b2.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return receipt


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--variant", required=True, choices=("B1", "B2"))
    p.add_argument("--b2", default="swing_low", choices=("swing_low", "air_time"))
    p.add_argument("--mesh-dir", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--source-dir", type=Path, default=CANON_DIR)
    p.add_argument("--run-dir", type=Path, default=CANON_RUN)
    p.add_argument("--canon-env", type=Path, default=CANON_ENV)
    a = p.parse_args(argv)
    print(json.dumps(build(a.variant, a.out, b2=a.b2, mesh_dir=a.mesh_dir, source_dir=a.source_dir, run_dir=a.run_dir,
                           canon_env=a.canon_env), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
