"""Family M (MVP v2 seven terrains) on the START board: generation, 32 x 16 map, one kinematic rollout. CPU only.

Run with CUDA_VISIBLE_DEVICES empty. The terrain is the installed Isaac Lab generator (no Kit); the rollout is
kinematic (base moved at the command speed over the real mesh), not PhysX.
"""
from __future__ import annotations

import ast
from pathlib import Path

import numpy as np
import pytest
import yaml

from foothold_s2.terrains import mvp_preset
from foothold_s2.terrains.ex42_column_reset import build_column_table
from foothold_s2.terrains.ex42_mesh_mount import MeshHeights

cpu = pytest.importorskip("foothold_s2.tools.mvp_terrain_cpu")
REPO = Path(__file__).resolve().parents[2]
A_TO_E = ["A"] * 50 + ["B"] * 12 + ["C"] * 7 + ["D"] * 3 + ["E"] * 4
DRAFT = REPO / "foothold_s2/curriculum/ex42-b1-mvp7.DRAFT.yaml"


@pytest.fixture(scope="module")
def family_m():
    try:
        vertices, faces, origins, kinds = cpu.build_family_m(42)
    except ImportError as exc:
        pytest.skip(str(exc))
    return dict(vertices=vertices, faces=faces, origins=origins, kinds=kinds, heights=MeshHeights(vertices, faces))


def _literal(node):
    if isinstance(node, ast.Call):           # ObjectCfg(...) -> dict of its keywords
        return {kw.arg: _literal(kw.value) for kw in node.keywords}
    return ast.literal_eval(node)


def test_specs_are_the_v2_evaluation_values():
    tree = ast.parse((REPO / mvp_preset.SOURCE_PATH).read_text(encoding="utf-8"))
    subs = next(kw.value for node in ast.walk(tree) if isinstance(node, ast.Call)
                for kw in node.keywords if kw.arg == "sub_terrains")
    source = {ast.literal_eval(k): v for k, v in zip(subs.keys, subs.values)}
    for kind in mvp_preset.KINDS:
        call = source[kind]
        assert call.func.attr == mvp_preset.SPECS[kind][0]
        kwargs = {kw.arg: _literal(kw.value) for kw in call.keywords if kw.arg != "proportion"}
        assert kwargs == mvp_preset.SPECS[kind][1], kind
    assert set(source) - set(mvp_preset.KINDS) == {"discrete_obstacles", "stepping_stones", "gap"}


def test_generation_layout(family_m):
    assert family_m["kinds"] == list(mvp_preset.KINDS)
    o = family_m["origins"]
    assert o.shape == (10, 7, 3) and np.isfinite(o).all()
    assert np.allclose(np.diff(o[:, :, 0], axis=0), 8.0) and np.allclose(np.diff(o[:, :, 1], axis=1), 8.0)
    again = cpu.build_family_m(42)
    assert np.array_equal(again[0], family_m["vertices"]) and np.array_equal(again[1], family_m["faces"])


def test_column_table_reset_flags_and_map_switch(family_m):
    table = build_column_table(A_TO_E + ["M"] * 7)
    m_rows = table[-7:]
    assert [r["kind"] for r in m_rows] == list(mvp_preset.KINDS)
    assert all(r["ranges"]["yaw"] == (-0.05, 0.05) and r["from_declaration"] for r in m_rows)
    assert all(r["ranges"]["yaw"] == (-3.14, 3.14) for r in table[:76] if not r["from_declaration"])
    from foothold_s2.terrains.ex42_flag_producer import family_flags
    flags, meta = family_flags(family_m["vertices"], family_m["faces"], family_m["origins"], "M",
                               family_m["kinds"], mvp_preset.TILE_SIZE)
    assert flags.shape == (10, 7, 4, 2) and np.isnan(flags).all()
    assert {m["rule"] for m in meta} == {"existing_continuous_straight"}
    from foothold_s2.runners.map_switch import is_sparse_name
    assert all(is_sparse_name(f"M/{kind}") for kind in mvp_preset.KINDS)   # map never switched off on M


def _forward_maps(heights, origin, steps=200, speed=1.0, dt=0.02):
    """Base moved +x from the tile origin at `speed`; one 32 x 16 map per policy step."""
    maps = []
    for k in range(steps):
        xy = origin[:2] + np.array([speed * dt * k, 0.0])
        ground = heights.at(xy[None], radius=1.0)[0]
        maps.append(cpu.gt_map(heights, xy, 0.0, ground + cpu.BASE_HEIGHT_M))
    return np.stack(maps)


@pytest.mark.parametrize("col,kind", list(enumerate(mvp_preset.KINDS)))
def test_each_kind_is_visible_in_the_map_at_the_mvp_row(family_m, col, kind):
    origin = family_m["origins"][mvp_preset.MVP_EVAL_ROW, col]
    maps = _forward_maps(family_m["heights"], origin)
    assert maps.shape == (200, 32, 16) and np.isfinite(maps).all() and np.abs(maps).max() <= 1.0
    relief = (maps.max(axis=(1, 2)) - maps.min(axis=(1, 2))).max()
    assert relief >= 0.04, f"{kind}: map relief {relief:.3f} m along the 4 m path"


def test_one_kinematic_rollout_from_the_column_reset(family_m):
    """Reset pose from the M column table, 4 s at 1.0 m/s across the MVP row of every kind."""
    rng = np.random.default_rng(0)
    for col, row in enumerate(build_column_table(["M"] * 7)):
        r = row["ranges"]
        offset = np.array([rng.uniform(*r["x"]), rng.uniform(*r["y"])])
        yaw = rng.uniform(*r["yaw"])
        start = family_m["origins"][mvp_preset.MVP_EVAL_ROW, col][:2] + offset
        heights = family_m["heights"]
        for k in range(200):
            xy = start + 0.02 * k * np.array([np.cos(yaw), np.sin(yaw)])
            ground = heights.at(xy[None], radius=1.0)[0]
            assert np.isfinite(ground), (row["kind"], k)
            m = cpu.gt_map(heights, xy, yaw, ground + cpu.BASE_HEIGHT_M)
            assert m.shape == (32, 16) and np.isfinite(m).all()


def test_draft_exposure_resolves_on_the_83_column_table():
    from foothold_s2.terrains.ex42_exposure import exposure_by_column
    doc = yaml.safe_load(DRAFT.read_text(encoding="utf-8"))
    terrain = doc["terrain"]
    table = build_column_table(A_TO_E + ["M"] * 7)
    exposure, caps = exposure_by_column(terrain, table, stage_id=doc["stage_id"])
    total = sum(exposure)
    share = {}
    for row, value in zip(table, exposure):
        share[(row["family"], row["kind"])] = share.get((row["family"], row["kind"]), 0.0) + value / total
    m = sum(share[("M", k)] for k in mvp_preset.KINDS)
    sparse = sum(v for (f, k), v in share.items() if f != "A" or k in ("gaps", "stepping_stones_low"))
    assert m == pytest.approx(0.14) and sparse == pytest.approx(0.30)
    assert all(caps[i] == 9 for i, r in enumerate(table) if r["family"] == "M")
    assert doc["launch"] is False


def test_playlist_rows_pick_every_kind_the_way_run_one2_splits_them():
    lines = (REPO / "foothold_s2/eval/playlists/BATCH-MVP7.tsv").read_text(encoding="utf-8").splitlines()
    header, rows = lines[0].split("\t"), [line.split("\t") for line in lines[1:]]
    assert header[:8] == ["label", "group", "mode", "cmd", "suite", "terrain", "level", "steps"]
    assert all(len(r) == len(header) for r in rows)
    picked = {(r[5].split(":", 1)[0], r[5].split(":", 1)[1], r[2]) for r in rows}
    assert picked == {("M", k, mode) for k in mvp_preset.KINDS for mode in ("eval_gt", "eval_pred")}
    assert all(r[0] == f"{r[2]}_{r[3]}_M_{r[5].split(':')[1]}_L{r[6]}" and r[6] == str(mvp_preset.MVP_EVAL_ROW) for r in rows)


def test_mesh_build_accepts_family_m_as_opt_in():
    from foothold_s2.scripts import ex42_mesh_build as mb
    assert "M" in mb.SUPPORTED_FAMILIES and "M" not in mb.ALL_FAMILIES
    with cpu.isaac_terrains_on_cpu():
        generator = mb._family_generator("M", 42)
    assert (generator.num_rows, generator.num_cols) == (10, 7) and list(generator.sub_terrains) == list(mvp_preset.KINDS)
    assert mb.aggregate_files(list("ABCDEM"), {k: 1.0 for k in mb.AGGREGATE_KEYS})[0] == "aggregate_measurements.json"
