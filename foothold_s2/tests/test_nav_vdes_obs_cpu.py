"""갈래 V (12/05): HIPAN_VDES_OBS=1 이면 teacher 관측 2,402 칸 (부목표 뒤 v_des) · 옛 2,401 저장본은 0 열을 끼워 이어 받는다.

1) 꺼짐이면 관측 폭 · 인코더가 옛것과 같다 (2,401).
2) 켜짐이면 NavTask.observation 이 2,402 칸이고 v_des 칸 = task.v_des.
3) 넓힌 저장본의 actor 출력은 v_des 값과 상관없이 옛 actor 출력과 같다 (실제 정본 m3200 이 있으면 그것으로, 없으면 새 무작위 정책).
4) 넓힌 Adam 상태로 optimizer 한 걸음이 돈다 · 폭이 두 칸 이상 다르면 거절.
5) HIPAN_VDES_FIXED 는 에피소드 v_des 를 고정한다.
"""
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

torch = pytest.importorskip("torch")

from foothold_s2.nav import grade_map as gm
from foothold_s2.nav import hl_ppo_cfg as cfg
from foothold_s2.nav import nav_task as nt
from foothold_s2.nav import room_generator as rg
from foothold_s2.nav import teacher_obs
from foothold_s2.nav import vdes_obs

NAV = Path(__file__).resolve().parents[1] / "nav"
TABLE = gm.load_grade_table(NAV / "grade_table_draft.yaml")
M3200 = Path("/home/jay/data/foothold/hipan/runpod_hipan_g3/20261204_043739_shp_r03_nd_sa_rs/remote/out/model_3200.pt")
COL = 45 + 3 + 6 + 2


@pytest.fixture(scope="module")
def assets():
    return [nt.make_asset(rg.make_room(s, rg.FIRST_ROUND_CFG, TABLE)[1], TABLE) for s in (3,)]


def _state(n, xy):
    return SimpleNamespace(pos_local=np.c_[xy, np.full(n, 0.3)], quat_w=np.tile([1.0, 0, 0, 0], (n, 1)), vel_b=np.zeros((n, 3)),
                           yaw_rate=np.zeros(n), ang_vel_b=np.zeros((n, 3)), applied=np.zeros((n, 5)), modified=np.zeros(n, bool),
                           collision=np.zeros(n, bool), q=np.zeros((n, 12)), q0=np.zeros(12), proprio=np.zeros((n, 45)))


def test_off_is_old_width(monkeypatch, assets):
    monkeypatch.delenv("HIPAN_VDES_OBS", raising=False)
    assert teacher_obs.TeacherObsLayout().total == 2401
    t = nt.NavTask(assets, 2, np.random.default_rng(0)); t.reset_envs(np.arange(2))
    assert t.observation(_state(2, t.start - teacher_obs.ROOM_ORIGIN_XY))["flat"].shape == (2, 2401)


def test_on_obs_has_v_des(monkeypatch, assets):
    monkeypatch.setenv("HIPAN_VDES_OBS", "1")
    lay = teacher_obs.TeacherObsLayout()
    assert lay.total == 2402 and lay.offsets["v_des"] == (COL, COL + 1)
    t = nt.NavTask(assets, 3, np.random.default_rng(0)); t.reset_envs(np.arange(3))
    flat = t.observation(_state(3, t.start - teacher_obs.ROOM_ORIGIN_XY))["flat"]
    assert flat.shape == (3, 2402)
    np.testing.assert_allclose(flat[:, COL], t.v_des.astype(np.float32))
    assert ((t.v_des >= 0.3) & (t.v_des <= 1.0)).all() and len(set(t.v_des)) == 3


def test_fixed(monkeypatch, assets):
    monkeypatch.setenv("HIPAN_VDES_FIXED", "1.0")
    t = nt.NavTask(assets, 4, np.random.default_rng(0)); t.reset_envs(np.arange(4))
    assert (t.v_des == 1.0).all()
    monkeypatch.setenv("HIPAN_VDES_FIXED", "1.5")
    with pytest.raises(ValueError):
        vdes_obs.fixed()


def _old_ck(monkeypatch):
    monkeypatch.delenv("HIPAN_VDES_OBS", raising=False)
    if M3200.exists():
        return torch.load(M3200, map_location="cpu", weights_only=False)
    from foothold_s2.nav import hl_train
    ppo = cfg.TeacherPPO()
    a, c, s = hl_train._policy_parts(ppo)
    opt = torch.optim.Adam(list(a.parameters()) + list(c.parameters()) + [s])
    sum(p.sum() for p in a.parameters()).backward(); sum(p.sum() for p in c.parameters()).backward(); opt.step()
    return {"actor": a.state_dict(), "critic": c.state_dict(), "log_std": s.data, "optimizer": opt.state_dict(), "ppo": ppo.as_dict()}


def test_widen_keeps_actions(monkeypatch):
    from foothold_s2.nav import hl_train
    ck = _old_ck(monkeypatch)
    ppo = cfg.TeacherPPO(**{k: (tuple(v) if isinstance(v, list) else v) for k, v in ck["ppo"].items()})
    old_a, _ = cfg.build_actor_critic(ppo); old_a.load_state_dict(ck["actor"]); old_a.eval()
    monkeypatch.setenv("HIPAN_VDES_OBS", "1")
    a, c, s = hl_train._policy_parts(ppo)
    opt = torch.optim.Adam(list(a.parameters()) + list(c.parameters()) + [s], lr=1e-4)
    assert vdes_obs.widen_checkpoint(ck, a, c, COL) is True
    a.load_state_dict(ck["actor"]); c.load_state_dict(ck["critic"]); opt.load_state_dict(ck["optimizer"]); a.eval()
    g = torch.Generator().manual_seed(0)
    x = torch.rand(8, 2401, generator=g)
    with torch.no_grad():
        y0 = old_a(x)
        for v in (0.3, 0.65, 1.0):
            xv = torch.cat([x[:, :COL], torch.full((8, 1), v), x[:, COL:]], dim=1)
            torch.testing.assert_close(a(xv), y0, rtol=0, atol=1e-6)
    a.train()
    loss = a(torch.cat([x[:, :COL], torch.full((8, 1), 0.9), x[:, COL:]], dim=1)).pow(2).sum() + c(torch.rand(8, 2402)).sum()
    loss.backward(); opt.step()                                       # 넓힌 Adam 상태 모양이 맞아야 돈다
    w = a.state_dict()[vdes_obs.MIX_KEY][:, COL]
    assert torch.count_nonzero(w) > 0                                  # 새 열이 배우기 시작했다
    assert vdes_obs.widen_checkpoint(ck, a, c, COL) is False           # 두 번째는 아무것도 안 함


def test_widen_rejects_other_widths(monkeypatch):
    ck = _old_ck(monkeypatch)
    ck["actor"][vdes_obs.MIX_KEY] = ck["actor"][vdes_obs.MIX_KEY][:, :-1]
    monkeypatch.setenv("HIPAN_VDES_OBS", "1")
    a, c = cfg.build_actor_critic(cfg.TeacherPPO(**{k: (tuple(v) if isinstance(v, list) else v) for k, v in ck["ppo"].items()}))
    with pytest.raises(ValueError):
        vdes_obs.widen_checkpoint(ck, a, c, COL)
