"""새 축 2 의 `stop_time_s` 가 9월 `sim/eval/command_response_metrics.py` 와 같은 답을 내는가."""

import importlib.util
from pathlib import Path

import numpy as np

from foothold_s2.eval import axis2_metrics

SOURCE = Path(__file__).resolve().parents[2] / "sim/eval/command_response_metrics.py"


def _old():
    spec = importlib.util.spec_from_file_location("_old_response_metrics", SOURCE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_matches_september_definition():
    old, rng, dt = _old(), np.random.default_rng(0), 0.02
    seen = set()

    for case in range(60):
        n = 260
        cmd = np.zeros((n, 3))
        cmd[:100, 0] = 1.0
        speed = np.abs(rng.normal(0.02, 0.002 + 0.0003 * case, n))
        speed[:100 + case] = 0.5
        rows = [dict(cmd_vx_mps=c[0], cmd_vy_mps=c[1], cmd_wz_rps=c[2], speed_mps=s) for c, s in zip(cmd, speed)]
        want, _why = old.stop_time_s(rows, dt)
        got = axis2_metrics.stop_time_s(speed, cmd, dt)
        assert (want is None) == (got is None)
        assert want is None or abs(want - got) < 1e-9
        seen.add(want is None)

    assert seen == {True, False}       # 멈춘 판과 못 멈춘 판을 둘 다 봤다


def test_last_partial_window_is_not_a_stop():
    speed = np.full(100, 0.5)
    speed[-20:] = 0.0
    assert axis2_metrics.stop_time_s(speed, np.zeros((100, 3)), 0.02) is None


def test_first_sample_zero_command_is_not_the_stop():
    """reset 직후 한 표본만 0 인 명령 기록 (START 계열) 도 같은 값이다."""
    dt, cmd = 0.02, np.zeros((500, 3))
    cmd[:200, 0] = 1.0
    speed = np.r_[np.full(228, 0.9), np.full(272, 0.01)]
    want = axis2_metrics.stop_time_s(speed, cmd, dt)
    cmd[0] = 0.0
    speed[0] = 0.0
    assert abs(want - 0.56) < 1e-9
    assert axis2_metrics.stop_time_s(speed, cmd, dt) == want
    assert axis2_metrics.stop_time_s(np.zeros(500), np.zeros((500, 3)), dt) == 0.0
