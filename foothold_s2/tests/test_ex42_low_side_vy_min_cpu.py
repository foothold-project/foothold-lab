"""EX42_LOW_SIDE_VY_MIN (lead 2026-11-29 18:00 · planner 처방 ②): the lower end of the slow side band U[min, 0.3].

Unset or "0.1" is the old sampler and the old step check bit for bit. 0.05 moves the slow side draws to U[0.05, 0.3]
(same RNG stream, so every other draw is the same), and the step check (continuous.command_bad) accepts |vy| down to 0.05
for the side slots (without it the contract check would mark those commands bad). Bad values are refused."""
from __future__ import annotations

import types
from dataclasses import replace

import pytest
import torch

from foothold_s2.commands import mixed_core as mc
from foothold_s2.curriculum import continuous
from foothold_s2.tests.test_ex42_segment_adjust_cpu import plan, source, view  # noqa: F401

N = 200_000
SIDE = (mc.EX39_SLOTS.index("side_left"), mc.EX39_SLOTS.index("side_right"))


def _draw(stage, seed=21):
    out = mc.resample_stage(mc.make_generator(seed), N, stage, torch.zeros(N))
    return out, torch.isin(out["slot"], torch.tensor(SIDE))


def _bad(out, stage):
    return continuous.command_bad(out["cmd"], out["slot"], out["heading"], torch.zeros(N, dtype=torch.long),
                                  types.SimpleNamespace(stages=[stage]))


@pytest.mark.parametrize("raw", [None, "0.1"])
def test_default_is_the_old_sampler_and_check_bit_for_bit(monkeypatch, view, raw):
    stage = replace(view.stages[0], low_side_fraction=0.4)
    assert tuple(stage.ranges["side_vy_abs"])[0] == pytest.approx(0.1)
    monkeypatch.delenv(mc.LOW_SIDE_VY_MIN_ENV, raising=False)
    ref, side = _draw(stage)
    if raw is not None:
        monkeypatch.setenv(mc.LOW_SIDE_VY_MIN_ENV, raw)
    got, _ = _draw(stage)
    for key in ("cmd", "slot", "stand", "spin", "heading", "psi_star"):
        assert torch.equal(ref[key], got[key])
    assert float(got["cmd"][side, 1].abs().min()) >= 0.1
    assert not bool(_bad(got, stage).any())
    probe = {"cmd": torch.tensor([[0.0, 0.07, 0.0]]), "slot": torch.tensor([SIDE[0]]), "heading": torch.zeros(1, dtype=torch.bool)}
    assert bool(continuous.command_bad(probe["cmd"], probe["slot"], probe["heading"], torch.zeros(1, dtype=torch.long),
                                       types.SimpleNamespace(stages=[stage]))[0])        # 0.07 stays bad while the knob is off


def test_005_moves_the_slow_side_band_and_nothing_else(monkeypatch, view):
    """Slow side share 0.4, U[0.05, 0.3]: the share of side draws below 0.1 is 0.4 x 0.05 / 0.25 = 0.08 (old: 0)."""
    stage = replace(view.stages[0], low_side_fraction=0.4)
    monkeypatch.delenv(mc.LOW_SIDE_VY_MIN_ENV, raising=False)
    off, side = _draw(stage)
    monkeypatch.setenv(mc.LOW_SIDE_VY_MIN_ENV, "0.05")
    on, side_on = _draw(stage)
    assert torch.equal(side, side_on) and torch.equal(off["slot"], on["slot"])
    assert torch.equal(off["cmd"][~side], on["cmd"][~side])                  # every non-side command is the same draw
    assert torch.equal(off["cmd"][side][:, [0, 2]], on["cmd"][side][:, [0, 2]])
    vy = on["cmd"][side, 1].abs()
    assert 0.05 <= float(vy.min()) < 0.051 and float(vy.max()) <= 0.8 + 1e-6
    assert abs(float((vy < 0.1).float().mean()) - 0.08) < 0.005
    assert float((off["cmd"][side, 1].abs() < 0.1).float().mean()) == 0.0
    fast = off["cmd"][side, 1].abs() >= 0.3
    assert torch.equal(off["cmd"][side][fast], on["cmd"][side][fast])         # the fast side draws do not move
    assert not bool(_bad(on, stage).any())                                     # the step check accepts the new band
    monkeypatch.delenv(mc.LOW_SIDE_VY_MIN_ENV)
    assert bool(_bad(on, stage)[side].any())                                   # ... and the old check would not


def test_check_floor_is_the_knob_and_not_lower(monkeypatch, view):
    stage = replace(view.stages[0], low_side_fraction=0.4)
    monkeypatch.setenv(mc.LOW_SIDE_VY_MIN_ENV, "0.05")
    cmd = torch.tensor([[0.0, 0.05, 0.0], [0.0, -0.06, 0.0], [0.0, 0.04, 0.0], [0.0, 0.0, 0.0], [0.1, 0.07, 0.0]])
    slot = torch.tensor([SIDE[0], SIDE[1], SIDE[0], SIDE[0], SIDE[0]])
    bad = continuous.command_bad(cmd, slot, torch.zeros(5, dtype=torch.bool), torch.zeros(5, dtype=torch.long),
                                 types.SimpleNamespace(stages=[stage]))
    assert bad.tolist() == [False, False, True, True, True]


@pytest.mark.parametrize("raw", ["0", "-0.05", "0.3", "0.5", "nan", "low"])
def test_bad_values_are_refused(monkeypatch, raw):
    monkeypatch.setenv(mc.LOW_SIDE_VY_MIN_ENV, raw)
    with pytest.raises(ValueError):
        mc.low_side_vy_min()


@pytest.mark.parametrize("raw", [None, "0.05"])
def test_start_line_only_when_set(monkeypatch, capsys, raw):
    from foothold_s2.runners import start_runner as sr
    from foothold_s2.tests.test_ex42_flag_command_contract_cpu import e1f_term

    class Fix:
        disable_logs = False

        def __init__(self, command):
            self._term = command

        def _command_term(self):
            return self._term

    command, _, _ = e1f_term(monkeypatch, {})
    if raw is None:
        monkeypatch.delenv(mc.LOW_SIDE_VY_MIN_ENV, raising=False)
    else:
        monkeypatch.setenv(mc.LOW_SIDE_VY_MIN_ENV, raw)
    fix = Fix(command)
    sr.StartRunner._command_cells_log(fix, 1)
    lines = capsys.readouterr().out.splitlines()
    cells = [ln for ln in lines if ln.startswith("EX42_COMMAND_CELLS")]
    knob = [ln for ln in lines if ln.startswith("EX42_LOW_SIDE_VY_MIN")]
    assert cells == ["EX42_COMMAND_CELLS it=1 low_side_fraction=0.4 low_forward_fraction=0.5 slow_hold_range_s=6-8"]
    if raw is None:
        assert knob == []
    else:
        assert knob == ["EX42_LOW_SIDE_VY_MIN it=1 min=0.05 slow_side_band=0.05-0.3 low_side_fraction=0.4 side_vy_abs=0.1-0.8"
                        " slow_track_speed_min=none slow_progress_speed_min=none w86_moving_min=0.1"]   # 처방 ③: three values appended (no env here)
