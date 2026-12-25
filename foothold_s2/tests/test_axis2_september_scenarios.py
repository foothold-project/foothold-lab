"""축 2 여섯 시나리오의 명령과 저속 추종비가 9월 `sim/eval` 과 같은가."""
import ast
import importlib.util
import math
from pathlib import Path

import numpy as np

from foothold_s2.eval import axis2_metrics

ROOT = Path(__file__).resolve().parents[2]


def _functions(path, names):
    """Kit 없이 명령 함수와 표만 꺼낸다."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    keep = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.Assign)) and
            {getattr(n, "name", None)} | {getattr(t, "id", None) for t in getattr(n, "targets", [])} & names]
    keep = [n for n in keep if (getattr(n, "name", None) or n.targets[0].id) in names]
    space = {}
    exec(compile(ast.Module(keep, []), str(path), "exec"), space)
    return space


def test_commands_match_september():
    old = _functions(ROOT / "sim/eval/eval_command_response.py",
                     {"_stop_profile", "_ramp_profile", "_turn_profile", "_hold_profile", "TURN_STEPS", "TURN_LEAD_S", "TURN_HOLD_S", "TURN_REST_S",
                      "_turn_steps_profile", "_turn_rest_profile", "_turn_rev_profile", "_slow010_profile", "_slow020_profile", "_slow030_profile",
                      "_slow040_profile", "SLOW_SETTLE_SKIP_S", "SCENARIOS"})["SCENARIOS"]
    new = _functions(ROOT / "foothold_s2/eval/axis2_run.py",
                     {"TURN_STEPS", "_stop", "_ramp", "_turn", "_hold", "_turn_steps", "SLOW", "SLOW_SKIP_S", "SCENARIOS"})
    assert set(old) == set(new["SCENARIOS"]) and new["SLOW_SKIP_S"] == 5.0
    for name, (profile, duration) in new["SCENARIOS"].items():
        assert duration == old[name]["duration_s"]
        for k in range(int(round(duration / 0.02))):
            assert profile(k * 0.02) == old[name]["profile"](k * 0.02), (name, k)


def test_slow_ratio_matches_september():
    spec = importlib.util.spec_from_file_location("_old", ROOT / "sim/eval/command_response_metrics.py")
    old = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old)
    vx = np.random.default_rng(0).normal(0.2, 0.1, 1000)
    rows = [{"vx_mps": v, "vy_mps": 0.0} for v in vx]
    want = old.slow_walk_metrics(rows, 0.02, [], 0.2, 5.0)
    got = axis2_metrics.slow_ratio([{"tracked_vx_mps": axis2_metrics.tracked_vx(vx, 0.02, 5.0)}, {"tracked_vx_mps": None}], 0.2)
    assert math.isclose(got["tracking_ratio"], want["tracking_ratio"], rel_tol=1e-9)
    assert axis2_metrics.tracked_vx(vx[:200], 0.02, 5.0) is None
