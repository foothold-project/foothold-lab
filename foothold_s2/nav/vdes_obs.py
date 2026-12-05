"""v_des 를 teacher 관측에 한 칸 넣는 손잡이 (12/05 갈래 V · 기본 꺼짐). numpy 만 (torch 는 widen_checkpoint 안에서만).

까닭: r3 = exp(-|v_des - 속력| / 0.3) 은 에피소드마다 v_des ~ U[0.3, 1.0] 을 뽑는데 관측에는 v_des 가 없었다.
정책은 「얼마나 빨리 가라는지」 를 볼 수 없어 평균 속력에 머문다. 켜면 관측이 2,401 -> 2,402 칸 (부목표 2 칸 바로 뒤).

HIPAN_VDES_OBS=1   관측에 v_des 한 칸 (학습 · 평가 둘 다 같은 값이어야 저장본이 맞물린다)
HIPAN_VDES_FIXED=x 에피소드 v_des 를 x 로 고정 (평가 전용 · 0.3 ~ 1.0)
옛 저장본 (2,401) 에서 이어 받을 때는 widen_checkpoint 가 첫 Linear 에 0 열을 끼우고 Adam 상태도 같이 늘린다 (처음 출력은 옛 정책과 같다).
"""
from __future__ import annotations

import os

OBS_SWITCH = "HIPAN_VDES_OBS"
FIXED_SWITCH = "HIPAN_VDES_FIXED"
MIX_KEY = "0.mix.0.weight"          # actor · critic = Sequential(Encoder, ...) · Encoder.mix[0] = 고유감각 + 지도 특징을 받는 첫 Linear


def enabled() -> bool:
    v = os.environ.get(OBS_SWITCH, "")
    if v not in ("", "0", "1"):
        raise ValueError(f"{OBS_SWITCH} must be 0 or 1 (got {v!r})")
    return v == "1"


def obs_cols() -> int:
    return 1 if enabled() else 0


def fixed():
    v = os.environ.get(FIXED_SWITCH, "")
    if v == "":
        return None
    x = float(v)
    if not 0.3 <= x <= 1.0:
        raise ValueError(f"{FIXED_SWITCH} must be in [0.3, 1.0] (got {v!r})")
    return x


def widen_checkpoint(ck: dict, actor, critic, col: int) -> bool:
    """옛 저장본 dict (actor · critic · optimizer) 를 제자리에서 넓힌다. 이미 맞으면 False. 열 하나 차이가 아니면 오류."""
    import torch

    n_actor = len(list(actor.parameters()))
    changed = []
    for key, net, base in (("actor", actor, 0), ("critic", critic, n_actor)):
        want = net.state_dict()[MIX_KEY].shape
        w = ck[key][MIX_KEY]
        if tuple(w.shape) == tuple(want):
            changed.append(False)
            continue
        if w.shape[0] != want[0] or w.shape[1] + 1 != want[1]:
            raise ValueError(f"{key} {MIX_KEY} is {tuple(w.shape)}, model wants {tuple(want)}: not a one-column widening")

        def pad(t):
            return torch.cat([t[:, :col], torch.zeros_like(t[:, :1]), t[:, col:]], dim=1)

        ck[key][MIX_KEY] = pad(w)
        idx = base + [n for n, _ in net.named_parameters()].index(MIX_KEY)
        st = ck["optimizer"]["state"].get(idx)
        if st is not None:
            for m in ("exp_avg", "exp_avg_sq"):
                if tuple(st[m].shape) != tuple(w.shape):
                    raise ValueError(f"optimizer state {idx} {m} is {tuple(st[m].shape)}, expected {tuple(w.shape)} (parameter order changed?)")
                st[m] = pad(st[m])
        changed.append(True)
    if changed[0] != changed[1]:
        raise ValueError("actor and critic disagree on observation width")
    return changed[0]
