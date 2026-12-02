분류: 촬영 목록 설명
작성: Claude 세션 (오흥재 지시, sablefish) · 2026-12-03
근거: /home/jay/data/foothold-video-final-1201/batch_v3.sh · run_one2.sh (lead-lx 12/03 촬영기) · foothold_s2/terrains/mvp_preset.py
요지: BATCH-MVP7.tsv 는 batch_v3.sh 와 같은 열 (label · group · mode · cmd · suite · terrain · level · steps · scene · schedule · push · scene_label) 로 MVP v2 일곱 지형을 「M:<종류>」 로 고른다
상태: 목록만 · 촬영하지 않음 · 아래 세 가지가 끝나야 찍힌다

# BATCH-MVP7.tsv

일곱 지형 x (정답 지도 eval_gt · 복원 지도 eval_pred) = 14 줄. 모두 전진 1.0 m/s (공식 판정 속도, start-review.md 5 번), 줄 5
(v2 평가 난이도 0.5 가 시작하는 띠), 600 걸음. 이름표는 `mvp_preset.LABELS_KO`.

run_one2.sh 는 `terrain` 칸을 `FAM=${TER%%:*}` · `KND=${TER#*:}` 로 나눈다. 그래서 `M:pit` 은 SLOWFWD_KIND_FAMILY=M ·
SLOWFWD_KIND_NAME=pit 이 된다. 시험 `test_mvp_preset_cpu.py::test_playlist_rows_pick_every_kind_the_way_run_one2_splits_them` 이 이 나눔을 본다.

## 찍기 전에 남은 것

1. **M 열이 든 mesh.** run_one2.sh 의 `MESHD` 는 A~E 76 열 판 (b2m_rpy_lv) 하나로 고정돼 있다. Kit 대기열에서
   `python -m foothold_s2.scripts.ex42_mesh_build --family A --family B --family C --family D --family E --family M --seed 42 --out <새 폴더>`
   로 83 열 판을 굽고, 평가 빔 splice 판을 쓰려면 그 splice 도 다시 한다. 그 폴더를 MESHD 로 준다.
2. **촬영기 사본 갱신.** rec_code 는 nprime-c-run-e30 사본이라 M 을 모른다. 이 가지의 다섯 파일
   (terrains/mvp_preset.py · terrains/ex42_column_reset.py · terrains/ex42_flag_producer.py · eval/ex42_mesh_eval.py · runners/map_switch.py)
   을 사본에 넣어야 preflight 가 10 x 83 판을 받는다.
3. **정본은 M 을 배운 적이 없다.** Gamp3s2 m250 으로 찍으면 「미경험 지형」 영상이다. 학습 뒤 판과 나란히 보여 줄 때만 「배웠나」 를 말할 수 있다.
