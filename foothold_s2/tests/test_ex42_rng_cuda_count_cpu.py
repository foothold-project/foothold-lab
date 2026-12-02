"""CPU test: a checkpoint saved with two visible CUDA cards restores on a one-card machine (lp1203_c8a 12/03)."""

from __future__ import annotations

import random

import numpy as np
import torch

from foothold_s2.runners.start_runner import StartRunner


def _saved(n_cuda: int) -> dict:
    return {"torch": torch.get_rng_state(), "numpy": np.random.get_state(), "python": random.getstate(),
            "cuda": [torch.full((16,), i, dtype=torch.uint8) for i in range(n_cuda)]}


def _fake_cuda(monkeypatch, visible: int) -> list:
    restored = []
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(torch.cuda, "device_count", lambda: visible)

    def set_all(states):
        if len(states) > visible:  # what torch does: default_generators[idx] -> IndexError
            raise IndexError("tuple index out of range")
        restored.extend(states)

    monkeypatch.setattr(torch.cuda, "set_rng_state_all", set_all)
    return restored


def test_two_saved_states_one_visible_card(monkeypatch, capsys):
    restored = _fake_cuda(monkeypatch, 1)
    StartRunner.set_rng_state(_saved(2))
    assert len(restored) == 1 and int(restored[0][0]) == 0
    assert "EX42_RNG_CUDA_COUNT saved=2 visible=1 restored=1" in capsys.readouterr().out


def test_same_count_restores_all_without_line(monkeypatch, capsys):
    restored = _fake_cuda(monkeypatch, 2)
    StartRunner.set_rng_state(_saved(2))
    assert [int(s[0]) for s in restored] == [0, 1]
    assert "EX42_RNG_CUDA_COUNT" not in capsys.readouterr().out
