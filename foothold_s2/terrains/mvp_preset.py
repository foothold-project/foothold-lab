"""Opt-in EX-42 family M: the seven MVP v2 (NVIDIA resume line) terrains that the START board never had.

Source of every number below: sim/eval/generalization_env_cfg.py (GO2_UNSEEN_TERRAINS_CFG, the v2 evaluation
harness; `rails` is also the v2a/v2g2 training value, sim/policy/v2a_env_cfg.py:17-18). Same Isaac Lab
functions, same ranges, same 8 x 8 m tile, horizontal 0.1 m, vertical 0.005 m, slope threshold 0.75.

Only the layout differs. v2 evaluated one row at difficulty 0.5 (difficulty_range=(0.5, 0.5)). Here the seven
kinds get the START board layout: 10 rows, difficulty_range (0, 1), so row r holds difficulty in
[r/10, (r+1)/10) and row MVP_EVAL_ROW (5) is the band that starts at the v2 evaluation difficulty 0.5.

Reset: every kind starts facing +x within +-0.05 rad, the v1/v2 start (start-review.md section 3), instead of the
EX-42 default yaw +-3.14. The tiles are centred (platform in the middle, obstacles around it), so +x always
crosses the obstacles. Flags: none (straight fallback, like the A continuous columns); v2 had no flags either.

Family M is opt-in (like F). The default A-E mesh, the 76-column receipts and the canon run are unchanged.
"""
from __future__ import annotations

from typing import Any

KINDS = ("wave", "pit", "rails", "star", "floating_ring", "repeated_boxes", "repeated_cylinders")
PRESET_ID = "mvp_v2_unseen7"
SOURCE_PATH = "sim/eval/generalization_env_cfg.py"
TILE_SIZE = (8.0, 8.0)
LAYOUT_ROWS = 10
MVP_EVAL_DIFFICULTY = 0.5
MVP_EVAL_ROW = 5
BORDER_WIDTH = 20.0
RESET_RANGES = {kind: {"yaw": (-0.05, 0.05)} for kind in KINDS}
# 이름표 (영상 · 보고). 촬영 목록은 foothold_s2/eval/playlists/BATCH-MVP7.tsv (지형 칸 「M:<kind>」).
LABELS_KO = {"wave": "물결 둔덕", "pit": "구덩이", "rails": "레일", "star": "별 모양 막대",
             "floating_ring": "뜬 고리", "repeated_boxes": "흩어진 상자", "repeated_cylinders": "흩어진 원기둥"}

# (Isaac cfg class, kwargs) exactly as GO2_UNSEEN_TERRAINS_CFG, minus `proportion`.
_BOX = dict(degrees=True)
SPECS: dict[str, tuple[str, dict[str, Any]]] = {
    "wave": ("HfWaveTerrainCfg", dict(amplitude_range=(0.03, 0.12), num_waves=4, border_width=0.25)),
    "pit": ("MeshPitTerrainCfg", dict(pit_depth_range=(0.10, 0.30), platform_width=1.5, double_pit=False)),
    "rails": ("MeshRailsTerrainCfg", dict(rail_thickness_range=(0.08, 0.18), rail_height_range=(0.05, 0.18),
                                          platform_width=1.5)),
    "star": ("MeshStarTerrainCfg", dict(num_bars=5, bar_width_range=(0.30, 0.70), bar_height_range=(0.05, 0.16),
                                        platform_width=1.5)),
    "floating_ring": ("MeshFloatingRingTerrainCfg", dict(ring_width_range=(0.25, 0.60), ring_height_range=(0.05, 0.16),
                                                         ring_thickness=0.12, platform_width=1.5)),
    "repeated_boxes": ("MeshRepeatedBoxesTerrainCfg", dict(
        object_params_start=dict(num_objects=25, height=0.08, size=(0.35, 0.35), max_yx_angle=0.0, **_BOX),
        object_params_end=dict(num_objects=45, height=0.16, size=(0.50, 0.50), max_yx_angle=15.0, **_BOX),
        platform_width=1.5)),
    "repeated_cylinders": ("MeshRepeatedCylindersTerrainCfg", dict(
        object_params_start=dict(num_objects=25, height=0.08, radius=0.12, max_yx_angle=0.0, **_BOX),
        object_params_end=dict(num_objects=45, height=0.16, radius=0.20, max_yx_angle=15.0, **_BOX),
        platform_width=1.5)),
}


def _cfg_classes():
    """Import the cfg classes from their leaf modules (works in Kit and in the CPU test loader)."""
    from isaaclab.terrains.height_field import hf_terrains_cfg as hf
    from isaaclab.terrains.trimesh import mesh_terrains_cfg as mesh
    return {name: getattr(hf if name.startswith("Hf") else mesh, name) for name, _ in SPECS.values()}


def subterrains(proportions: dict[str, float] | None = None) -> dict[str, Any]:
    """The seven Isaac sub-terrain cfgs, one column each by default (equal proportions, KINDS order)."""
    proportions = {kind: 1.0 / len(KINDS) for kind in KINDS} if proportions is None else dict(proportions)
    if set(proportions) != set(KINDS) or any(not v > 0 for v in proportions.values()):
        raise ValueError("family M proportions must name all seven kinds with positive values")
    classes = _cfg_classes()
    out: dict[str, Any] = {}
    for kind in KINDS:
        name, kwargs = SPECS[kind]
        cls = classes[name]
        kwargs = dict(kwargs)
        for key in ("object_params_start", "object_params_end"):
            if key in kwargs:
                kwargs[key] = cls.ObjectCfg(**kwargs[key])
        out[kind] = cls(proportion=proportions[kind], **kwargs)
    return out


def build_family_generator(*, seed: int):
    """10 rows x 7 columns, KINDS order (Isaac curriculum layout, difficulty (0, 1))."""
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("family M seed must be an explicit uint32")
    from isaaclab.terrains.terrain_generator_cfg import TerrainGeneratorCfg
    return TerrainGeneratorCfg(seed=seed, size=TILE_SIZE, border_width=BORDER_WIDTH, num_rows=LAYOUT_ROWS,
                               num_cols=len(KINDS), horizontal_scale=0.1, vertical_scale=0.005,
                               slope_threshold=0.75, curriculum=True, difficulty_range=(0.0, 1.0),
                               use_cache=False, sub_terrains=subterrains())
