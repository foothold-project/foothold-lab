"""하위 교체 이어 학습 (lead 2026-11-29 21:02 · 기본 꺼짐) · 실제 진입점 train_nav_teacher.main 경로 (가짜 환경 · Kit 없음).

꺼짐: 다른 하위로 이어 받으면 옛 그대로 거절. 켜짐 (--lower-swap-from 옛 start_receipt.json, 또는 HIPAN_LOWER_SWAP_FROM): 옛 영수증과
lower 칸 하나만 다를 때만 받고, LOWER_SWAP 줄 · lower_swap.jsonl 에 옛 · 새 하위 sha 를 남기고, 새 저장본은 새 영수증 sha 를 품는다."""
import hashlib
import json

import pytest
import torch

from foothold_s2.scripts import train_nav_teacher as tnt
from foothold_s2.tests.test_train_nav_teacher_entry_cpu import files  # noqa: F401


def _swap_base(tmp, base, payload=b"lower-new"):
    new = tmp / "lower_new.pt"; new.write_bytes(payload)
    out = []
    it = iter(base)
    for a in it:
        if a == "--lower-checkpoint":
            out += [a, str(new)]; next(it)
        elif a == "--lower-sha256":
            out += [a, hashlib.sha256(payload).hexdigest()]; next(it)
        else:
            out.append(a)
    return out


def _first_run(tmp, base):
    old = tmp / "old"
    assert tnt.main(base + ["--out-dir", str(old), "--iterations", "2"]) == 0
    return old


def test_off_keeps_refusing_another_lower(files, monkeypatch):
    tmp, base = files
    monkeypatch.delenv("HIPAN_LOWER_SWAP_FROM", raising=False)
    old = _first_run(tmp, base)
    rc = tnt.main(_swap_base(tmp, base) + ["--out-dir", str(tmp / "n"), "--iterations", "2", "--resume", str(old / "model_2.pt")])
    assert rc == 1 and "different start receipt" in (tmp / "n" / "FAILED.txt").read_text()     # hl_train 의 옛 거절 (학습 칸 안 · FAILED.txt)
    assert not list((tmp / "n").glob("model_*.pt"))


@pytest.mark.parametrize("by_env", [False, True])
def test_on_accepts_the_swap_and_records_both_lower_shas(files, monkeypatch, capsys, by_env):
    tmp, base = files
    old = _first_run(tmp, base)
    new_out = tmp / "new"
    args = _swap_base(tmp, base) + ["--out-dir", str(new_out), "--iterations", "2", "--resume", str(old / "model_2.pt")]
    if by_env:
        monkeypatch.setenv("HIPAN_LOWER_SWAP_FROM", str(old / "start_receipt.json"))
    else:
        monkeypatch.delenv("HIPAN_LOWER_SWAP_FROM", raising=False)
        args += ["--lower-swap-from", str(old / "start_receipt.json")]
    capsys.readouterr()
    assert tnt.main(args) == 0
    text = capsys.readouterr().out
    line = next(ln for ln in text.splitlines() if ln.startswith("LOWER_SWAP "))
    swap = json.loads(line[len("LOWER_SWAP "):])
    assert swap["old_lower_sha256"] == hashlib.sha256(b"lower").hexdigest()
    assert swap["new_lower_sha256"] == hashlib.sha256(b"lower-new").hexdigest()
    old_text = (old / "start_receipt.json").read_text(encoding="utf-8").strip()
    new_text = (new_out / "start_receipt.json").read_text(encoding="utf-8").strip()
    assert swap["old_receipt_sha256"] == hashlib.sha256(old_text.encode()).hexdigest()
    assert swap["new_receipt_sha256"] == hashlib.sha256(new_text.encode()).hexdigest()
    assert json.loads((new_out / "lower_swap.jsonl").read_text().splitlines()[0]) == swap
    ck_old = torch.load(old / "model_2.pt", weights_only=False)
    ck_new = torch.load(new_out / "model_4.pt", weights_only=False)             # 2 회 저장본에서 +2 -> 4 회
    assert ck_old["receipt_sha256"] == swap["old_receipt_sha256"] and ck_new["receipt_sha256"] == swap["new_receipt_sha256"]
    assert int(ck_new["iteration"]) == 4
    # 새 저장본에서 같은 새 하위로 다시 이을 때는 손잡이가 필요 없다 (영수증이 같음)
    monkeypatch.delenv("HIPAN_LOWER_SWAP_FROM", raising=False)
    plain = [a for a in args if a not in ("--lower-swap-from", str(old / "start_receipt.json"))]
    plain[plain.index("--resume") + 1] = str(new_out / "model_4.pt")
    assert tnt.main(plain) == 0 and (new_out / "model_6.pt").is_file()


def test_on_refuses_a_receipt_that_differs_beyond_the_lower_cell(files, monkeypatch):
    tmp, base = files
    monkeypatch.delenv("HIPAN_LOWER_SWAP_FROM", raising=False)
    old = _first_run(tmp, base)
    other = [("0.010" if a == "0.009" else a) for a in _swap_base(tmp, base)]
    with pytest.raises(ValueError, match="beyond the lower cell"):
        tnt.main(other + ["--out-dir", str(tmp / "n2"), "--iterations", "1", "--resume", str(old / "model_2.pt"),
                          "--lower-swap-from", str(old / "start_receipt.json")])


def test_on_refuses_the_same_lower_and_a_missing_resume(files, monkeypatch):
    tmp, base = files
    monkeypatch.delenv("HIPAN_LOWER_SWAP_FROM", raising=False)
    old = _first_run(tmp, base)
    with pytest.raises(ValueError, match="same"):
        tnt.main(base + ["--out-dir", str(tmp / "n3"), "--iterations", "1", "--resume", str(old / "model_2.pt"),
                         "--lower-swap-from", str(old / "start_receipt.json")])
    with pytest.raises(ValueError, match="needs --resume"):
        tnt.main(_swap_base(tmp, base) + ["--out-dir", str(tmp / "n4"), "--iterations", "1", "--lower-swap-from", str(old / "start_receipt.json")])


def test_real_m2000_receipt_shape_differs_only_in_lower_when_the_pod_paths_are_kept():
    """실제 상위 m2000 실행 (20261120_095045) 의 영수증으로: 같은 경로 (Pod 가 출발 영수증 경로에 하위를 놓음) 에 하위 sha 만 바꾼 글은 받고,
    plan sha 가 다르면 거절."""
    from pathlib import Path
    src = Path("/home/jay/data/foothold/hipan/runpod_hipan_g3/20261120_095045_shp_r03_nd_sa_nsm_rs/remote/out/start_receipt.json")
    if not src.is_file():
        pytest.skip("m2000 receipt not on this machine")
    old_text = src.read_text(encoding="utf-8").strip()
    new = json.loads(old_text)
    new["lower"]["sha256"] = "3a5f4670d03a3f1e7f61eb5c9c6e58f92cb620599b8dbdc30ab2b384766b094e"
    ident = json.dumps(new, ensure_ascii=False, indent=2, sort_keys=True)
    swap = tnt.lower_swap(str(src), ident, "/tmp/resume.pt")
    assert swap["old_receipt_sha256"] == hashlib.sha256(old_text.encode()).hexdigest()
    assert swap["old_lower_sha256"].startswith("13caeb4a") and swap["new_lower_sha256"].startswith("3a5f4670")
    new["plan"]["sha256"] = "0" * 64
    with pytest.raises(ValueError, match="plan"):
        tnt.lower_swap(str(src), json.dumps(new, ensure_ascii=False, indent=2, sort_keys=True), "/tmp/resume.pt")
