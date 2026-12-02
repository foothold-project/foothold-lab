#!/usr/bin/env bash
# 분류: HiPAN 결과 영상 · Isaac 3D 촬영 묶음 만들기 (로컬)
# 작성: Claude 세션 (오흥재 지시, sauger)
# 근거: local_1202/start_1202_3d.py (m2400 평가 factory · model_2400 · EX42_PERCEPTION_VX_CORR) · m2400 기록 out
# 요지: Pod 에 올릴 묶음 하나 (잠근 평가 코드 eval-src · 저장본 · 하위 정책 · 기록 · 촬영 스크립트) 와 sha 목록을 만든다
# 상태: 로컬에서 만든 묶음으로 Kit 스모크 확인
#   bash pack_bundle.sh <묶음 폴더>   ->  <묶음 폴더>/bundle/ · <묶음 폴더>/hipan-isaac3d-bundle.tgz
set -euo pipefail
L=${HIPAN_LOCAL:-/home/jay/data/foothold/hipan/local_1202}
RUN=$L/runs/m2400/20261202T052748_114422
MODEL=$L/runs/train_to_m2700_behavior/20261202T042944_960317/out/model_2400.pt
HERE=$(cd "$(dirname "$0")" && pwd)
D=$(realpath -m "$1"); B=$D/bundle
[ -e "$B" ] && { echo "already exists: $B" >&2; exit 1; }
mkdir -p "$B/archive" "$B/tools"
LOWER=$(python3 -c "import json;print(json.load(open('$RUN/factory.json'))['lower_checkpoint'])")
rsync -a --exclude __pycache__ "$L/eval-src/" "$B/eval-src/"
cp "$MODEL" "$B/model_2400.pt"
cp "$LOWER" "$B/lower.pt"
cp "$RUN/factory.json" "$B/factory.template.json"
cp "$RUN/out/episodes.jsonl" "$RUN/out/room_s0_traj.npz" "$RUN/out/bench.json" "$RUN/out/MANIFEST.sha256" "$B/archive/"
cp "$HERE/capture_isaac3d.py" "$HERE/review_scene_3d.py" "$HERE/run_capture.sh" "$B/tools/"
(cd "$B" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
tar -C "$D" -czf "$D/hipan-isaac3d-bundle.tgz" bundle
du -sh "$B" "$D/hipan-isaac3d-bundle.tgz"
sha256sum "$D/hipan-isaac3d-bundle.tgz"
