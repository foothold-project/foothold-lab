"""처방 ③ (lead 2026-11-29 18:22): one definition of the slow side band's lower end, 0.05.

(1) command: EX42_LOW_SIDE_VY_MIN (999c7d55b, test_ex42_low_side_vy_min_cpu.py).
(2) slow_track / slow_progress: the plan row cell slow_track_speed_min (draft --slow-band-min 0.05; slow_progress follows the
    slow_track band in ex42_segment_adjust.apply_reward_params). Here: the two value functions at a 0.07 side command.
(3) W86 `moving` (feet_air_time, swing): EX42_W86_MOVING_MIN, unset or 0.1 = the old `>= 0.1` edge.
The start line carries the three values when a knob is set."""
from __future__ import annotations

from types import SimpleNamespace

import pytest
import torch

from foothold_s2.rewards import ex42_slow_progress as sp
from foothold_s2.rewards import ex42_slow_track as st
from foothold_s2.rewards import w86_runtime as wr
from foothold_s2.tests.test_w86_runtime_cpu import sample

SIDE_007 = [0.0, 0.07, 0.0]


def _swing(tmp_path, cmd):
    env = SimpleNamespace(num_envs=1, device="cpu", step_dt=.02, common_step_counter=1)
    d = sample(1); d["command"] = torch.tensor([cmd])
    env._ex41_w86 = wr.W86Runtime(env, tmp_path, source=lambda: d)
    return float(wr.reward_term(env, "swing")[0])


def _air(tmp_path, cmd, air_steps=15):
    """One foot up for 15 steps of 0.02 s (0.30 s) then down: feet_air_time at touchdown is 0.30 - 0.5 when moving, 0 when not."""
    env = SimpleNamespace(num_envs=1, device="cpu", step_dt=.02, common_step_counter=0)
    frames = [100.] + [0.] * air_steps + [100.]
    state = {"i": 0}

    def source():
        d = sample(1)
        d["forces"][:, :, 2] = 100.
        d["forces"][0, 0, 2] = frames[state["i"]]
        d["command"] = torch.tensor([cmd])
        return d

    env._ex41_w86 = wr.W86Runtime(env, tmp_path, source=source)
    for i in range(len(frames)):
        state["i"] = i; env.common_step_counter = i + 1
        value = wr.reward_term(env, "feet_air_time")
    return float(value[0])


@pytest.mark.parametrize("raw", [None, "0.1"])
def test_w86_default_keeps_the_old_edge(monkeypatch, tmp_path, raw):
    if raw is None:
        monkeypatch.delenv(wr.MOVING_MIN_ENV, raising=False)
    else:
        monkeypatch.setenv(wr.MOVING_MIN_ENV, raw)
    assert wr.moving_min() == 0.1
    assert _swing(tmp_path / "a", SIDE_007) == 0.0 and _air(tmp_path / "b", SIDE_007) == 0.0
    assert _swing(tmp_path / "c", [0.0, 0.1, 0.0]) > 0.0
    assert _air(tmp_path / "d", [0.0, 0.1, 0.0]) == pytest.approx(0.30 - 0.5)


def test_w86_005_turns_air_time_and_swing_on_for_a_007_side_command(monkeypatch, tmp_path):
    monkeypatch.setenv(wr.MOVING_MIN_ENV, "0.05")
    assert _swing(tmp_path / "a", SIDE_007) > 0.0
    assert _air(tmp_path / "b", SIDE_007) == pytest.approx(0.30 - 0.5)        # not 0: the touchdown is scored
    assert _swing(tmp_path / "c", [0.0, 0.04, 0.0]) == 0.0 and _air(tmp_path / "d", [0.0, 0.04, 0.0]) == 0.0
    monkeypatch.delenv(wr.MOVING_MIN_ENV)
    assert _air(tmp_path / "e", SIDE_007) == 0.0                                # the same frames with the knob off


@pytest.mark.parametrize("raw", ["0", "-0.05", "0.3", "nan", "x"])
def test_w86_bad_values_are_refused(monkeypatch, raw):
    monkeypatch.setenv(wr.MOVING_MIN_ENV, raw)
    with pytest.raises(ValueError):
        wr.moving_min()


def test_slow_track_and_slow_progress_at_a_007_side_command():
    """The plan band 0.1 (B1c) gives 0 at |c| 0.07; the band 0.05 (draft --slow-band-min 0.05) gives a value."""
    vel, cmd, wz = torch.tensor([[0.0, 0.07]]), torch.tensor([[0.0, 0.07]]), torch.zeros(1)
    old = dict(speed_min=0.1, speed_max=0.3)
    new = dict(speed_min=0.05, speed_max=0.3)
    assert float(st.slow_track_value(vel, cmd, wz, sigma=0.5, **old)[0]) == 0.0
    assert float(st.slow_track_value(vel, cmd, wz, sigma=0.5, **new)[0]) == pytest.approx(1.0)
    assert float(sp.slow_progress_value(vel, cmd, wz, taper_from=0.25, **old)[0]) == 0.0
    assert float(sp.slow_progress_value(vel, cmd, wz, taper_from=0.25, **new)[0]) > 0.0
    still = torch.zeros(1, 2)
    assert float(st.slow_track_value(still, cmd, wz, sigma=0.5, **new)[0]) < 0.02             # standing still is not paid


@pytest.mark.parametrize("knobs", [{}, {"EX42_LOW_SIDE_VY_MIN": "0.05", "EX42_W86_MOVING_MIN": "0.05"}])
def test_start_line_carries_the_three_values(monkeypatch, capsys, knobs):
    from foothold_s2.commands import mixed_core as mc
    from foothold_s2.runners import start_runner as sr
    from foothold_s2.tests.test_ex42_flag_command_contract_cpu import e1f_term

    for k in (mc.LOW_SIDE_VY_MIN_ENV, wr.MOVING_MIN_ENV):
        monkeypatch.delenv(k, raising=False)
    for k, v in knobs.items():
        monkeypatch.setenv(k, v)
    command, _, _ = e1f_term(monkeypatch, {})
    rewards = SimpleNamespace(ex42_slow_track=SimpleNamespace(params={"speed_min": 0.05, "speed_max": 0.3}),
                              ex42_slow_progress=SimpleNamespace(params={"speed_min": 0.05, "speed_max": 0.3}))

    class Fix:
        disable_logs = False
        env = SimpleNamespace(unwrapped=SimpleNamespace(cfg=SimpleNamespace(rewards=rewards)))

        def _command_term(self):
            return command

    sr.StartRunner._command_cells_log(Fix(), 1)
    lines = [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("EX42_LOW_SIDE_VY_MIN")]
    if not knobs:
        assert lines == []
    else:
        assert lines == ["EX42_LOW_SIDE_VY_MIN it=1 min=0.05 slow_side_band=0.05-0.3 low_side_fraction=0.4 side_vy_abs=0.1-0.8 "
                         "slow_track_speed_min=0.05 slow_progress_speed_min=0.05 w86_moving_min=0.05"]
