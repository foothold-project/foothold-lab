"""ex42_append_family_m on the real canon training mesh (b2m_rpy_lv): A~E bytes, edge masks and M columns."""
import json
from pathlib import Path

import numpy as np
import pytest

SRC = Path("/home/jay/data/foothold/sonnet_beam_mesh_1119/b2m_rpy_lv")

pytestmark = pytest.mark.skipif(not (SRC / "terrain_mesh.npz").is_file(), reason="canon mesh b2m_rpy_lv is not on this machine")


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    from foothold_s2.tools.ex42_append_family_m import append
    dst = tmp_path_factory.mktemp("m83") / "mesh"
    record = append(SRC, dst, 42)
    with np.load(SRC / "terrain_mesh.npz") as a, np.load(dst / "terrain_mesh.npz") as b:
        old, new = {k: a[k] for k in a.files}, {k: b[k] for k in b.files}
    return record, dst, old, new


def test_a_to_e_bytes_and_edge_masks_unchanged(built):
    _, _, old, new = built
    n_v, n_f, cols = len(old["vertices"]), len(old["faces"]), old["origins"].shape[1]
    assert new["vertices"][:n_v].tobytes() == old["vertices"].tobytes()
    assert new["faces"][:n_f].tobytes() == old["faces"].tobytes()
    assert new["origins"][:, :cols].tobytes() == old["origins"].tobytes()
    assert new["column_family"][:cols].tolist() == old["column_family"].tolist()
    assert np.array_equal(new["flags"][:, :cols], old["flags"], equal_nan=True)
    for k in ("edge_inner_bits", "edge_outer_bits", "edge_columns", "edge_meta"):
        assert new[k].tobytes() == old[k].tobytes(), k
    assert new["origins"].shape == (10, 83, 3) and new["column_family"][cols:].tolist() == ["M"] * 7


def test_m_columns_are_build_family_m_42(built):
    from foothold_s2.tools.mvp_terrain_cpu import build_family_m
    record, _, old, new = built
    v, f, o, _kinds = build_family_m(42)
    shift = record["m_shift_m"]
    mv = new["vertices"][len(old["vertices"]):].astype(np.float64)
    mv[:, 1] -= shift
    assert np.allclose(mv, v.astype(np.float32).astype(np.float64), atol=1e-4)
    assert np.array_equal(new["faces"][len(old["faces"]):] - len(old["vertices"]), f.astype(np.int32))
    mo = new["origins"][:, 76:].copy(); mo[..., 1] -= shift
    assert np.allclose(mo, o)
    assert mv[:, 1].min() + shift == pytest.approx(float(old["vertices"][:, 1].max()))     # M touches E, no overlap


def test_manifest_pins_the_new_bytes_and_names_the_inherited_measurements(built):
    from foothold_s2.eval.ex42_mesh_eval import preflight
    from foothold_s2.terrains.ex42_mesh_mount import load_combined_mesh
    record, dst, _, _ = built
    m = json.loads((dst / "mesh_manifest.json").read_text(encoding="utf-8"))
    assert m["families_present"] == list("ABCDEM") and m["columns_by_family"]["M"] == 7
    assert load_combined_mesh(dst / "terrain_mesh.npz", m["mesh_sha256"])["mesh_sha256"] == record["mesh_sha256"]
    assert m["family_m_append"]["measurements_inherited"]["note"].startswith("M 측정값 물려받음")
    assert m["family_m_append"]["new_kit_validation"] is False
    assert preflight(dst)["column_family"][76:] == ["M"] * 7
