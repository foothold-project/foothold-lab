"""START 검토 B1 · B2 스위치 (전부 환경 변수 · 기본 꺼짐 · 꺼져 있으면 env cfg · 보상 · 영수증이 옛 것과 같다). Isaac 없이 읽힌다.

근거: /home/jay/data/foothold/owner-0124/start-review.md 6 절 B1 · B2 행 (팀장 12/03 03:06 확인 · DECISION-0306.md).

  EX42_B1_FRONT_KINDS   B1 지형 정면 시작. family/kind 목록 (A/pyramid_stairs,A/boxes,... 처럼). 그 열에 놓인 env 중 **짝수 env 번호
                        (절반)** 만 yaw 를 「면 법선 ± EX42_B1_FRONT_YAW」 에서 뽑는다. 나머지 절반 (홀수) 과 다른 열은 열 표의 범위 그대로
                        (연속 열은 ±3.14, 회전 능력 보존). 면 법선 = 타일 +x (피라미드 계단 · 상자 · 경사는 네 면이 대칭이라 +x 가 한 면의 법선).
  EX42_B1_FRONT_YAW     정면 폭 (rad). 비우면 0.3 (start-review 값). (0, 3.14] 밖이면 오류.
  EX42_B2_SWING_LOW     B2 첫째 처방. 1 이면 ex41_swing 비용을 발이 목표보다 낮을 때만 (아래쪽만) 세고 가중치 -10 -> -40.
                        B2 둘째 처방 (feet_air_time 0.1 · 문턱 0.25) 은 스위치가 아니라 update-adjust 파일의 rewards 칸으로 간다
                        (울타리 curriculum/ex42-reward-adjust-limits.yaml · tools/ex42_b1b2_configs.py 가 만든다). 둘을 같이 켜면 오류.
  EX42_W86_LOG          1 이면 EX-42 실행에서도 W86 항별 기록 (ex41_w86.jsonl, rank r>0 은 ex41_w86_rank<r>.jsonl) 을 매 update 남긴다.
                        보상 값은 안 바뀐다 (기록 뒤 합계를 비우는 것뿐).

값이 틀리면 (모양 · 열 표에 없는 이름 · 범위 밖) ValueError. 조용히 꺼지지 않는다.
"""
from __future__ import annotations

import math
import os
from typing import Any

ENV_FRONT = "EX42_B1_FRONT_KINDS"
ENV_FRONT_YAW = "EX42_B1_FRONT_YAW"
ENV_SWING_LOW = "EX42_B2_SWING_LOW"
ENV_W86_LOG = "EX42_W86_LOG"
FRONT_YAW_DEFAULT = 0.3          # start-review B1 「면 법선 ±0.3 rad」
SWING_LOW_WEIGHT = -40.0         # start-review B2 「가중치 -10 -> -40」
SWING_PLAN_WEIGHT = -10.0        # 정본 ex41.yaml first stage rewards.swing


def _flag(name: str, environ) -> bool:
    raw = environ.get(name, "").strip()
    if raw not in ("", "0", "1"):
        raise ValueError("%s must be empty, 0 or 1 (got %r)" % (name, raw))
    return raw == "1"


def front_yaw(environ=None) -> float:
    environ = os.environ if environ is None else environ
    raw = environ.get(ENV_FRONT_YAW, "").strip()
    if not raw:
        return FRONT_YAW_DEFAULT
    try:
        value = float(raw)
    except ValueError as exc:
        raise ValueError("%s must be a number in (0, 3.14]" % ENV_FRONT_YAW) from exc
    if not math.isfinite(value) or not 0.0 < value <= 3.14:
        raise ValueError("%s must be in (0, 3.14] (got %r)" % (ENV_FRONT_YAW, raw))
    return value


def read_switches(table: list[dict[str, Any]], environ=None) -> dict[str, Any]:
    """{front_kinds, front_columns, front_yaw, swing_low, w86_log}. 모두 꺼져 있으면 front_kinds=() · 나머지 False."""
    from foothold_s2.ex42_gap_switches import columns_of, parse_kinds

    environ = os.environ if environ is None else environ
    kinds = parse_kinds(ENV_FRONT, table, environ)
    if not kinds and environ.get(ENV_FRONT_YAW, "").strip():
        raise ValueError("%s is set without %s" % (ENV_FRONT_YAW, ENV_FRONT))
    return {"front_kinds": kinds, "front_columns": columns_of(kinds, table),
            "front_yaw": front_yaw(environ) if kinds else None,
            "swing_low": _flag(ENV_SWING_LOW, environ), "w86_log": _flag(ENV_W86_LOG, environ)}


def receipt(sw: dict[str, Any]) -> dict[str, Any]:
    """env 영수증 칸 (켠 것만). 다 꺼져 있으면 빈 dict."""
    out: dict[str, Any] = {}
    if sw["front_kinds"]:
        out["front_reset"] = {"kinds": list(sw["front_kinds"]), "columns": list(sw["front_columns"]),
                              "yaw_half_width_rad": sw["front_yaw"], "envs": "even env ids (half)"}
    if sw["swing_low"]:
        out["swing_low"] = {"lower_only": True, "weight": SWING_LOW_WEIGHT, "plan_weight": SWING_PLAN_WEIGHT}
    if sw["w86_log"]:
        out["w86_log"] = True
    return {"b1b2_switches": out} if out else {}


def check_feet_air_time_off(env_cfg) -> None:
    """B2 두 처방은 하나만 (한 칸 원칙): 첫째 (swing_low) 를 켜면 feet_air_time 가중치가 0 이어야 한다."""
    term = getattr(env_cfg.rewards, "ex41_feet_air_time", None)
    if term is not None and float(term.weight) != 0.0:
        raise ValueError("%s=1 with ex41_feet_air_time weight %s: B2 takes one prescription only" % (ENV_SWING_LOW, term.weight))


def apply_cfg(env_cfg, sw: dict[str, Any], table: list[dict[str, Any]]) -> None:
    """gym.make 전 env cfg 에 켠 것을 건다. 정면 시작은 이미 깔린 열 reset 을 바꾸고, swing_low 는 ex41_swing 가중치를 -40 으로."""
    if sw["front_kinds"]:
        from foothold_s2.terrains.ex42_column_reset import apply_front_reset

        apply_front_reset(env_cfg, table, sw["front_columns"], sw["front_yaw"])
    if sw["swing_low"]:
        term = getattr(env_cfg.rewards, "ex41_swing", None)
        if term is None:
            raise ValueError("%s=1 needs the registered ex41_swing term (W86)" % ENV_SWING_LOW)
        if float(term.weight) != SWING_PLAN_WEIGHT:
            raise ValueError("%s=1 expects the plan swing weight %s, found %s" % (ENV_SWING_LOW, SWING_PLAN_WEIGHT, term.weight))
        check_feet_air_time_off(env_cfg)
        term.weight = SWING_LOW_WEIGHT


def w86_log_name(rank: int) -> str:
    return "ex41_w86.jsonl" if rank == 0 else "ex41_w86_rank%d.jsonl" % rank


# ---- 순수 torch 식 (Isaac 없이 시험) ------------------------------------------------------------------------------------------------------

def front_env_mask(env_ids, columns, front_lut):
    """(len(env_ids),) bool: 짝수 env 번호이고 그 env 의 열이 정면 열. front_lut (columns,) bool."""
    return (env_ids.long() % 2 == 0) & front_lut.to(columns.device)[columns.long()]
