"""EX42_EDGE_COLUMN_LOG (lead 2026-11-29 23:56 · 처방 EDGE 의 첫 update 점검): 지정한 열에서 foot_edge 값이 실제로 0 이 아닌지 본다.

기본 꺼짐. 안 정하거나 빈 값이면 아무것도 안 하고 (값 · 보상 · 줄 그대로) 아무것도 안 찍는다.
값은 열 번호 쉼표 목록 (예: "56,62"). 0 이상 정수 · 중복 없음이 아니면 ValueError.

켜면 foot_edge_term (합친 메시 경로) 이 매 스텝 그 열 env 의 원값 (가중치 곱하기 전, 0 이상) 을 쌓고,
PPO 반복이 바뀔 때 (common_step_counter // 24, penalty_log 와 같은 셈) 지난 반복의 열별 줄을 처음 MAX_ITERS 번만 찍는다:

  EX42_EDGE_COLUMN_LOG start edge_columns=<붙은 마스크 열 전부> extra_columns=<EX42_EDGE_EXTRA_KINDS 로 붙은 열> watch=<지정 열>
  EX42_EDGE_COLUMN_LOG it=<n> weight=<w> col=<c>:envs=<그 열 env 수 평균>,nz=<0 아닌 env-스텝 비율>,mean=<원값 평균>,effect=<w x 원값 평균> ...

effect 는 그 열 env 한 스텝당 foot_edge 보상 몫 (가중치 x 원값) 의 평균이다. 보상 값은 바꾸지 않는다 (읽기만).
"""
from __future__ import annotations

import os

ENV_SWITCH = "EX42_EDGE_COLUMN_LOG"
STEPS_PER_ITER = 24
MAX_ITERS = 10


def watch_columns(environ=None) -> tuple[int, ...]:
    raw = (environ if environ is not None else os.environ).get(ENV_SWITCH, "").strip()
    if not raw:
        return ()
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    try:
        cols = tuple(int(p) for p in parts)
    except ValueError:
        raise ValueError(f"{ENV_SWITCH} needs a comma list of column numbers (got {raw!r})") from None
    if not cols or any(c < 0 for c in cols) or len(set(cols)) != len(cols):
        raise ValueError(f"{ENV_SWITCH} needs distinct non-negative column numbers (got {raw!r})")
    return cols


class EdgeColumnLog:
    def __init__(self, cols: tuple[int, ...]):
        self.cols = cols
        self.iteration = None
        self.printed = 0
        self.started = False
        self._reset()

    def _reset(self):
        self.steps = 0
        self.envs = {c: 0.0 for c in self.cols}
        self.nz = {c: 0.0 for c in self.cols}
        self.total = {c: 0.0 for c in self.cols}

    def start_line(self, mesh) -> str:
        base = sorted(int(c) for c in (mesh.col_to_k >= 0).nonzero().flatten().tolist())
        extra = sorted(int(e["col"]) for e in getattr(mesh, "extra", []))
        return (f"{ENV_SWITCH} start edge_columns={','.join(map(str, sorted(set(base) | set(extra))))} "
                f"extra_columns={','.join(map(str, extra)) or 'none'} watch={','.join(map(str, self.cols))}")

    def line(self, it: int, weight: float) -> str:
        cells = []
        for c in self.cols:
            n = self.envs[c]
            mean = self.total[c] / n if n else 0.0
            nz = self.nz[c] / n if n else 0.0
            cells.append(f"col={c}:envs={n / max(self.steps, 1):.1f},nz={nz:.4f},mean={mean:.5f},effect={weight * mean:.5f}")
        return f"{ENV_SWITCH} it={it} weight={weight:g} " + " ".join(cells)

    def add(self, value, types):
        self.steps += 1
        for c in self.cols:
            on = types == c
            n = int(on.sum())
            if n:
                v = value[on]
                self.envs[c] += n
                self.nz[c] += float((v != 0).sum())
                self.total[c] += float(v.sum())


def _weight(env) -> float:
    try:
        return float(env.reward_manager.get_term_cfg("foot_edge").weight)
    except (ValueError, KeyError, AttributeError):
        return float("nan")


def observe(env, mesh, value, types) -> None:
    """foot_edge_term 의 합친 메시 경로에서 부른다. 꺼져 있으면 바로 돌아간다."""
    log = getattr(env, "_ex42_edge_column_log", None)
    if log is None:
        cols = watch_columns()
        if not cols:
            return
        log = env._ex42_edge_column_log = EdgeColumnLog(cols)
    if not log.started:
        print(log.start_line(mesh), flush=True)
        log.started = True
    it = int(env.common_step_counter // STEPS_PER_ITER)
    if log.iteration is None:
        log.iteration = it
    elif it != log.iteration:
        if log.printed < MAX_ITERS:
            print(log.line(log.iteration, _weight(env)), flush=True)
            log.printed += 1
        log.iteration = it
        log._reset()
    if log.printed < MAX_ITERS:
        log.add(value, types)
