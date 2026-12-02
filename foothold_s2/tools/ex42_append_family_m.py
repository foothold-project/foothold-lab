"""Append family M (MVP v2 seven, terrains/mvp_preset.py) to an existing measured A~E combined mesh, into a NEW folder (CPU, no Kit).

    python -m foothold_s2.tools.ex42_append_family_m --src <A~E mesh folder, e.g. b2m_rpy_lv> --dst <new folder> [--seed 42]

START review B1 needs the canon training mesh (b2m_rpy_lv: build -> flags -> edge -> ladder splice -> beam splice) plus the seven M
columns. Rebuilding that chain with M would need a Kit run for the first step; instead this keeps every A~E byte and joins M after E
along y (columns 76..82), the same placement ex42_mesh_build's combine_family_parts gives (M's minimum y touches E's maximum).

  vertices / faces   source bytes, then M (mvp_terrain_cpu.build_family_m(seed): the installed Isaac generator on CPU, RNG pinned by
                     seeded_mesh_rng(seed) for M alone), faces offset by the source vertex count
  origins / column_family / flags   source columns, then M's (flags from ex42_flag_producer.family_flags, shifted like the mesh)
  edge_* arrays      source bytes (family A columns only)
  mesh_manifest.json source fields, with the counts / shape / sha / offsets / bounds rewritten and a `family_m_append` block
  terrain_manifest.json, aggregate and other side files   copied unchanged

Measurements are NOT redone: the aggregate file and the manifest `aggregates` / `ray_measurement` / `memory_measurement` stay the
source's (76 columns). `family_m_append.measurements_inherited` names that source. new_kit_validation stays False.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import time
from pathlib import Path

import numpy as np

SIDE_FILES = ("terrain_manifest.json", "aggregate_measurements.json", "beam_rows.json")


def _sha(path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def family_m_part(seed: int = 42) -> dict:
    """M in its own centred frame: vertices, faces, origins, kinds, flags (+ metadata), generation seconds."""
    from foothold_s2.terrains import mvp_preset
    from foothold_s2.terrains.ex42_flag_producer import family_flags
    from foothold_s2.tools.mvp_terrain_cpu import build_family_m

    t0 = time.perf_counter()
    vertices, faces, origins, kinds = build_family_m(seed)
    seconds = time.perf_counter() - t0
    if list(kinds) != list(mvp_preset.KINDS) or origins.shape != (10, len(mvp_preset.KINDS), 3):
        raise ValueError(f"family M layout differs: kinds={kinds} origins={origins.shape}")
    flags, meta = family_flags(vertices, faces, origins, "M", list(kinds), mvp_preset.TILE_SIZE)
    return {"vertices": vertices, "faces": faces, "origins": origins, "kinds": list(kinds), "flags": flags, "flag_metadata": meta,
            "seconds": seconds}


def append(src: Path, dst: Path, seed: int = 42) -> dict:
    src, dst = Path(src).resolve(strict=True), Path(dst)
    if dst.exists():
        raise FileExistsError(f"{dst} exists; the output must be a new folder")
    manifest = json.loads((src / "mesh_manifest.json").read_text(encoding="utf-8-sig"))
    if manifest.get("families_present") != list("ABCDE") or manifest.get("seed") != seed:
        raise ValueError("the source must be a seed-matched A~E mesh without M")
    with np.load(src / "terrain_mesh.npz") as z:
        arrays = {k: z[k] for k in z.files}
    v0, f0 = arrays["vertices"], arrays["faces"]
    if hashlib.sha256(v0.astype(np.float32).tobytes() + f0.astype(np.int32).tobytes()).hexdigest() != manifest["mesh_sha256"]:
        raise ValueError("the source npz does not match its manifest mesh_sha256")
    m = family_m_part(seed)
    axis = int(manifest.get("join_axis", 1))
    shift = float(v0[:, axis].astype(np.float64).max()) - float(m["vertices"][:, axis].min())
    mv = m["vertices"].copy(); mv[:, axis] += shift
    mo = m["origins"].copy(); mo[..., axis] += shift
    mf = m["flags"].astype(np.float32).copy(); mf[..., axis] += np.float32(shift)          # NaN cells stay NaN
    out = dict(arrays)
    out["vertices"] = np.concatenate([v0, mv.astype(np.float32)])
    out["faces"] = np.concatenate([f0, (m["faces"] + len(v0)).astype(np.int32)])
    out["origins"] = np.concatenate([arrays["origins"], mo], axis=1)
    out["column_family"] = np.concatenate([arrays["column_family"], np.array(["M"] * mo.shape[1])])
    out["flags"] = np.concatenate([arrays["flags"], mf], axis=1)
    dst.mkdir(parents=True)
    np.savez_compressed(dst / "terrain_mesh.npz", **out)
    for name in SIDE_FILES:
        if (src / name).is_file():
            shutil.copyfile(src / name, dst / name)
    mesh_sha = hashlib.sha256(out["vertices"].tobytes() + out["faces"].tobytes()).hexdigest()
    m_geom = hashlib.sha256(mv.astype(np.float32).tobytes() + m["faces"].astype(np.int32).tobytes()).hexdigest()
    fp = dict(manifest["flag_provenance"])
    col0 = arrays["origins"].shape[1]
    fp.update(shape=list(out["flags"].shape), sha256=hashlib.sha256(out["flags"].tobytes()).hexdigest(),
              finite_cells=int(np.isfinite(out["flags"]).all(axis=(2, 3)).sum()),
              straight_fallback_cells=int(np.isnan(out["flags"]).all(axis=(2, 3)).sum()),
              cells=list(fp.get("cells", [])) + [{**c, "family": "M", "column": col0 + c["local_column"]} for c in m["flag_metadata"]])
    new = dict(manifest)
    new.update(
        families_present=list("ABCDEM"), vertex_count=int(len(out["vertices"])), face_count=int(len(out["faces"])),
        origins_shape=list(out["origins"].shape), mesh_sha256=mesh_sha, mesh_file_sha256=_sha(dst / "terrain_mesh.npz"),
        columns_by_family={**manifest["columns_by_family"], "M": int(mo.shape[1])},
        offsets_m={**manifest["offsets_m"], "M": shift},
        bounds_m=[out["vertices"].min(axis=0).astype(float).tolist(), out["vertices"].max(axis=0).astype(float).tolist()],
        generation_seconds_by_family={**manifest.get("generation_seconds_by_family", {}), "M": m["seconds"]},
        flag_provenance=fp,
        family_m_append={
            "NOT_FOR_TRAINING": False, "new_kit_validation": False, "tool": "foothold_s2/tools/ex42_append_family_m.py",
            "source_mesh_dir": str(src), "source_manifest_sha256": _sha(src / "mesh_manifest.json"),
            "source_npz_sha256": _sha(src / "terrain_mesh.npz"), "source_geometry_sha256": manifest["mesh_sha256"],
            "source_columns": col0, "m_columns": list(range(col0, col0 + mo.shape[1])), "m_kinds": m["kinds"],
            "m_generator": f"foothold_s2.tools.mvp_terrain_cpu.build_family_m({seed}) (Isaac TerrainGenerator on CPU, seeded_mesh_rng({seed}) for M alone)",
            "m_geometry_sha256": m_geom, "m_shift_m": shift, "join_axis": axis,
            "measurements_inherited": {"note": "M 측정값 물려받음 · 출처: aggregates / ray_measurement / memory_measurement 는 원본 76 열 메시의 값 그대로 (M 열은 재지 않음)",
                                       "source_aggregate_file": manifest.get("aggregate_file"),
                                       "source_aggregate_inherited_from": (manifest.get("beam_splice") or {}).get("aggregate_inherited_from")},
        })
    (dst / "mesh_manifest.json").write_text(json.dumps(new, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"dst": str(dst), "mesh_sha256": mesh_sha, "mesh_file_sha256": new["mesh_file_sha256"], "columns": int(out["origins"].shape[1]),
            "m_shift_m": shift, "m_geometry_sha256": m_geom, "m_seconds": round(m["seconds"], 2)}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--src", type=Path, required=True)
    p.add_argument("--dst", type=Path, required=True)
    p.add_argument("--seed", type=int, default=42)
    a = p.parse_args(argv)
    print(json.dumps(append(a.src, a.dst, a.seed), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
