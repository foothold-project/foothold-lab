from foothold_s2.eval.cmd13_film import KINDS, pick


def test_pick_uses_only_kind_level_and_number():
    tiles = [{"kind": k, "level": lv} for lv in (0, 1, 2) for k in KINDS for _ in range(2)]
    tiles += [{"kind": "stage_stairs", "level": 9}]
    assert [pick(i, tiles) for i in range(5)] == [(16, KINDS[0], 2), (18, KINDS[1], 2), (20, KINDS[2], 2), (22, KINDS[3], 2), (16, KINDS[0], 2)]


def test_pick_takes_highest_level_a_kind_has():
    tiles = [{"kind": KINDS[2], "level": 0}, {"kind": KINDS[2], "level": 1}, {"kind": KINDS[2], "level": 1}, {"kind": KINDS[0], "level": 2}]
    assert pick(2, tiles) == (1, KINDS[2], 1)
