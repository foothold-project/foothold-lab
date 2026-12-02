#!/usr/bin/env bash
# 분류: HiPAN 결과 영상 · Isaac 3D 촬영 한 명령 (Pod · 로컬 공용)
# 작성: Claude 세션 (오흥재 지시, sauger)
# 근거: local_1202/start_1202_3d.py · launch.sh (같은 환경 변수 · 같은 factory)
# 요지: 묶음 폴더와 출력 폴더를 받아 Room 163 · 190 을 촬영한다. GPU 한 장 (기본 0) 만 쓴다
# 상태: 로컬 Kit 스모크 확인 · Pod 전체 실행 미확인
#   bash run_capture.sh <묶음 bundle 폴더> <출력 폴더> [GPU 번호] [capture_isaac3d.py 추가 인자 ...]
#   예: bash bundle/tools/run_capture.sh /workspace/bundle /workspace/isaac3d-out 0
#   멈춤 막이: CAPTURE_TIMEOUT 초 (기본 2700 = 45 분) 뒤 강제 종료
#   파이썬: ISAAC_PY 가 있으면 그것, 없으면 /workspace/isaaclab/isaaclab.sh -p (Pod), 없으면 $ISAAC311_PYTHON (로컬)
set -euo pipefail
B=$(realpath "$1"); O=$(realpath -m "$2"); G=${3:-0}; shift 3 || shift $#
[ -e "$O/capture.json" ] && { echo "output already has capture.json: $O" >&2; exit 1; }
mkdir -p "$O"
(cd "$B" && sha256sum --quiet -c SHA256SUMS) || { echo "bundle sha mismatch" >&2; exit 1; }
python3 - "$B" "$O" <<'PY'
import json, sys
b, o = sys.argv[1], sys.argv[2]
c = json.load(open(f"{b}/factory.template.json"))
c.update(lower_checkpoint=f"{b}/lower.pt", room_dir=f"{o}/rooms", device="cuda:0",
         grade_table=f"{b}/eval-src/foothold_s2/nav/grade_table_draft.yaml",
         bench_tasks_dir=f"{b}/eval-src/foothold_s2/nav/bench_tasks_wfc_s0_body25_stand")
json.dump(c, open(f"{o}/factory.json", "w"), indent=2)
PY
POD=0; [ -x /workspace/isaaclab/isaaclab.sh ] && POD=1
EXTRA_PATH=""
if [ "$POD" = 1 ]; then
  # Pod: hl_bench setup.sh 와 같은 준비 (pid1 환경 · venv · rsl-rl-lib 3.1.2 를 /tmp/rsl312 에 · Lab 3)
  if [ -r /proc/1/environ ]; then while IFS= read -r -d '' kv; do export "$kv" 2>/dev/null || :; done < /proc/1/environ; fi
  VIRTUAL_ENV=${VIRTUAL_ENV:-/opt/isaaclab-venv}; export VIRTUAL_ENV PATH="$VIRTUAL_ENV/bin:$PATH"
  RSL=/tmp/rsl312
  if [ ! -d "$RSL/rsl_rl" ]; then
    mkdir -p "$RSL"
    timeout 240 bash -c "uv pip install --python '$VIRTUAL_ENV/bin/python' --no-deps --target '$RSL' rsl-rl-lib==3.1.2 || '$VIRTUAL_ENV/bin/python' -m pip install --no-deps --target '$RSL' rsl-rl-lib==3.1.2" > "$O/rsl-install.log" 2>&1 || { echo "rsl-rl-lib 3.1.2 install failed (see $O/rsl-install.log)" >&2; exit 1; }
  fi
  EXTRA_PATH="$RSL:"
fi
if [ -n "${ISAAC_PY:-}" ]; then PY=($ISAAC_PY)
elif [ "$POD" = 1 ]; then PY=(/workspace/isaaclab/isaaclab.sh -p)
else PY=("${ISAAC311_PYTHON:?set ISAAC_PY or source foothold-linux.env}"); fi
export FOOTHOLD_LAB_MAJOR=${FOOTHOLD_LAB_MAJOR:-$([ "$POD" = 1 ] && echo 3 || echo 2)}
export PYTHONPATH="$EXTRA_PATH$B/eval-src:$B/tools" HIPAN_FACTORY_CONFIG="$O/factory.json"
export EX42_PERCEPTION_VX_CORR=1 EX42_PERCEPTION_VX_CORR_B=0.009
export ACCEPT_EULA=Y OMNI_KIT_ACCEPT_EULA=YES PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES="$G"
cd "$B/eval-src"
set +e
timeout -s KILL "${CAPTURE_TIMEOUT:-2700}" "${PY[@]}" "$B/tools/capture_isaac3d.py" --model "$B/model_2400.pt" --archive "$B/archive" --out "$O" "$@" 2>&1 | tee "$O/run.log"
rc=${PIPESTATUS[0]}
set -e
# Isaac 은 예외 뒤에도 0 으로 끝날 수 있다: 산출물로 판정
if [ -e "$O/FAILED.txt" ] || [ ! -e "$O/capture.json" ]; then echo "CAPTURE FAILED rc=$rc (see $O/run.log)" >&2; exit 1; fi
tail -c 2000 "$O/capture.json"
