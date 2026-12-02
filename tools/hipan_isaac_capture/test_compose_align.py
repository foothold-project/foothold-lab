"""compose_isaac3d.check_alignment 시험 (CPU): 같은 틱 축 · 빠진 틱 · 어긋남 상한."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compose_isaac3d import check_alignment  # noqa: E402


class FakeTask:
    def __init__(self, xy):
        self.runs = {"base": {"xy": xy, "n": len(xy)}}


def poses(xy, shift=0.0, drop=()):
    return [{"tick": t, "x": float(x) + shift, "y": float(y), "pinned": False}
            for t, (x, y) in enumerate(xy) if t not in drop]


def test_same_ticks_pass():
    xy = np.cumsum(np.full((20, 2), .03), axis=0)
    ok, missing, rep = check_alignment(FakeTask(xy), "base", poses(xy), .15)
    assert ok and not missing and rep["max_dev_m"] == 0.0


def test_offset_over_limit_fails():
    xy = np.zeros((10, 2))
    ok, _, rep = check_alignment(FakeTask(xy), "base", poses(xy, shift=.2), .15)
    assert not ok and abs(rep["max_dev_m"] - .2) < 1e-9


def test_missing_ticks_reported():
    xy = np.zeros((10, 2))
    ok, missing, rep = check_alignment(FakeTask(xy), "base", poses(xy, drop=(3, 7)), .15)
    assert ok and missing == [3, 7] and rep["missing"] == 2
