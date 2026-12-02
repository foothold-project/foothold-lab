"""Family M (MVP v2 seven) on CPU: the installed Isaac Lab TerrainGenerator without Kit, and the START 32 x 16 map.

`isaac_terrains_on_cpu()` imports isaaclab.terrains leaf modules (terrain_generator, trimesh, height_field) with
only `pxr` stubbed; the package __init__ files that pull Kit are skipped. sys.modules is restored on exit.
The mesh is the real Isaac kernel output (same functions Kit calls); PhysX mounting is not covered.

`gt_map()` is the START gt_map_scan geometry (foothold_s2/sensors/start_obs.py:105-111): 32 x 16 cells,
0.05 m, centre 0.3 m ahead of the base, yaw-aligned, h = z_hit - z_base clipped to [-1, 1].
"""
from __future__ import annotations

from contextlib import contextmanager
import importlib.util
from pathlib import Path
import sys
import types
from unittest import mock

import numpy as np

MAP_X, MAP_Y, MAP_RES, MAP_AHEAD = 32, 16, 0.05, 0.3
BASE_HEIGHT_M = 0.32        # nominal Go2 standing base height above the ground under it (assumption for CPU maps)


@contextmanager
def isaac_terrains_on_cpu():
    spec = importlib.util.find_spec("isaaclab")
    if spec is None or spec.origin is None:
        raise ImportError("installed Isaac Lab source (isaaclab) is required")
    root = Path(spec.origin).parent
    before = set(sys.modules)
    saved = {name: sys.modules.get(name) for name in ("pxr", "isaaclab", "isaaclab.terrains")}
    try:
        if "pxr" not in sys.modules:
            sys.modules["pxr"] = mock.MagicMock()
        pkg = types.ModuleType("isaaclab"); pkg.__path__ = [str(root)]
        sub = types.ModuleType("isaaclab.terrains"); sub.__path__ = [str(root / "terrains")]
        sys.modules["isaaclab"], sys.modules["isaaclab.terrains"] = pkg, sub
        from isaaclab.terrains.terrain_generator import TerrainGenerator
        yield TerrainGenerator
    finally:
        for name in set(sys.modules) - before:
            if name == "pxr" or name.startswith("isaaclab"):
                del sys.modules[name]
        for name, module in saved.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module


def build_family_m(seed: int = 42):
    """(vertices, faces, origins (10, 7, 3), kinds) of family M from the real Isaac generator, RNG pinned as the mesh build."""
    from foothold_s2.terrains import mvp_preset
    from foothold_s2.terrains.columns import column_types
    from foothold_s2.terrains.mesh_rng import seeded_mesh_rng

    with isaac_terrains_on_cpu() as TerrainGenerator, seeded_mesh_rng(seed):
        cfg = mvp_preset.build_family_generator(seed=seed)
        kinds = column_types({k: v.proportion for k, v in cfg.sub_terrains.items()}, cfg.num_cols)
        gen = TerrainGenerator(cfg, device="cpu")
        mesh = gen.terrain_mesh
        return (np.asarray(mesh.vertices, dtype=np.float64), np.asarray(mesh.faces, dtype=np.int64),
                np.asarray(gen.terrain_origins, dtype=np.float64), kinds)


def map_points(xy, yaw):
    """World xy of the 32 x 16 cells (yx ordering: x index slow, as the reshape(32, 16) readers use)."""
    xs = MAP_AHEAD + (np.arange(MAP_X) - (MAP_X - 1) / 2) * MAP_RES
    ys = (np.arange(MAP_Y) - (MAP_Y - 1) / 2) * MAP_RES
    gx, gy = np.meshgrid(xs, ys, indexing="ij")
    c, s = np.cos(yaw), np.sin(yaw)
    return np.stack([xy[0] + c * gx - s * gy, xy[1] + s * gx + c * gy], axis=-1).reshape(-1, 2)


def gt_map(heights, xy, yaw, base_z):
    """(32, 16) map; `heights` is MeshHeights. A ray that hits nothing reads -1 (the START miss convention)."""
    z = heights.at(map_points(xy, yaw), radius=1.5)
    h = np.where(np.isfinite(z), z - base_z, -1.0)
    return np.clip(h, -1.0, 1.0).reshape(MAP_X, MAP_Y)
