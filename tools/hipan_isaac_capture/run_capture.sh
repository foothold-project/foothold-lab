#!/usr/bin/env bash
# 분류: HiPAN 결과 영상 · Isaac 3D 촬영 한 명령 (Pod · 로컬 공용)
# 작성: Claude 세션 (오흥재 지시, sauger)
# 근거: local_1202/start_1202_3d.py · launch.sh (같은 환경 변수 · 같은 factory) · 12/03 05:45 isaac-lab:2.3.2 Pod 실패 둘 (python3 없음 rc 127 · 드라이버 595.112 에서 Kit RTX 기동 segfault)
# 요지: 묶음 폴더와 출력 폴더를 받아 Room 163 · 190 을 촬영한다. GPU 한 장 (기본 0) 만 쓴다
# 상태: 로컬 (Isaac Sim 5.1 · 드라이버 580.178) Kit 스모크 확인 · Pod 전체 실행 미확인
#   bash run_capture.sh <묶음 bundle 폴더> <출력 폴더> [GPU 번호] [capture_isaac3d.py 추가 인자 ...]
#   예: bash bundle/tools/run_capture.sh /workspace/bundle /workspace/isaac3d-out 0
#   멈춤 막이: CAPTURE_TIMEOUT 초 (기본 2700 = 45 분) 뒤 강제 종료
#   파이썬 (python3 는 쓰지 않는다): ISAAC_PY > /isaac-sim/python.sh (isaac-lab 2.3.2 이미지) > /workspace/isaaclab/isaaclab.sh -p (Lab 3 이미지) > $ISAAC311_PYTHON (로컬)
#   드라이버 관문: Isaac Sim 5.x (Lab 2) 에서 드라이버 590 이상이면 Kit 을 띄우기 전에 rc 3 으로 멈춘다
#     (595.112 Pod 에서 librtx.scenedb segfault, 로컬 580.178 은 됨). 일부러 넘기려면 ALLOW_UNVALIDATED_DRIVER=1
set -euo pipefail
B=$(realpath "$1"); O=$(realpath -m "$2"); G=${3:-0}; shift 3 || shift $#
[ -e "$O/capture.json" ] && { echo "output already has capture.json: $O" >&2; exit 1; }
mkdir -p "$O"
(cd "$B" && sha256sum --quiet -c SHA256SUMS) || { echo "bundle sha mismatch" >&2; exit 1; }

if [ -r /proc/1/environ ]; then while IFS= read -r -d '' kv; do export "$kv" 2>/dev/null || :; done < /proc/1/environ; fi
if [ -n "${ISAAC_PY:-}" ]; then PY=($ISAAC_PY)
elif [ -x /isaac-sim/python.sh ]; then PY=(/isaac-sim/python.sh)
elif [ -x /workspace/isaaclab/isaaclab.sh ]; then PY=(/workspace/isaaclab/isaaclab.sh -p)
else PY=("${ISAAC311_PYTHON:?set ISAAC_PY or source foothold-linux.env}"); fi
export ACCEPT_EULA=Y OMNI_KIT_ACCEPT_EULA=YES PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

# factory 경로를 묶음 안으로 (Isaac 파이썬으로 · 이미지에 python3 가 없을 수 있다)
cat > "$O/write_factory.py" <<'PYF'
import json, sys
b, o = sys.argv[1], sys.argv[2]
c = json.load(open(f"{b}/factory.template.json"))
c.update(lower_checkpoint=f"{b}/lower.pt", room_dir=f"{o}/rooms", device="cuda:0",
         grade_table=f"{b}/eval-src/foothold_s2/nav/grade_table_draft.yaml",
         bench_tasks_dir=f"{b}/eval-src/foothold_s2/nav/bench_tasks_wfc_s0_body25_stand")
json.dump(c, open(f"{o}/factory.json", "w"), indent=2)
try:
    from importlib.metadata import version
    head = int(version("isaaclab").split(".")[0])
    print(2 if head == 0 else 3 if head >= 28 else "")
except Exception:
    print("")
PYF
DETECTED=$("${PY[@]}" "$O/write_factory.py" "$B" "$O" | tail -1)
[ -s "$O/factory.json" ] || { echo "factory.json not written (python: ${PY[*]})" >&2; exit 1; }
if [ -z "${FOOTHOLD_LAB_MAJOR:-}" ]; then
  [ -n "$DETECTED" ] || { echo "cannot tell Isaac Lab major from the isaaclab package; set FOOTHOLD_LAB_MAJOR=2 or 3" >&2; exit 1; }
  FOOTHOLD_LAB_MAJOR=$DETECTED
fi
export FOOTHOLD_LAB_MAJOR

DRIVER=$(nvidia-smi --query-gpu=driver_version --format=csv,noheader | head -1 | tr -d ' ')
NGPU=$(nvidia-smi -L | wc -l)
echo "CAPTURE_ENV python=${PY[*]} lab_major=$FOOTHOLD_LAB_MAJOR driver=$DRIVER gpus=$NGPU" | tee "$O/env.txt"
if [ "$FOOTHOLD_LAB_MAJOR" = 2 ] && [ "${DRIVER%%.*}" -ge 590 ] && [ "${ALLOW_UNVALIDATED_DRIVER:-0}" != 1 ]; then
  echo "DRIVER_GATE driver $DRIVER is not validated for Isaac Sim 5.1 (RTX renderer segfaults in librtx.scenedb on 595.112). Use a host with driver 580.x (RunPod gpu.allowedCudaVersions [\"13.0\"]) or ALLOW_UNVALIDATED_DRIVER=1" | tee -a "$O/env.txt" >&2
  exit 3
fi

EXTRA_PATH=""
if [ "$FOOTHOLD_LAB_MAJOR" = 3 ] && [ -d /opt/isaaclab-venv ]; then
  # Lab 3 이미지: hl_bench setup.sh 와 같은 준비 (venv · rsl-rl-lib 3.1.2 를 /tmp/rsl312 에)
  VIRTUAL_ENV=${VIRTUAL_ENV:-/opt/isaaclab-venv}; export VIRTUAL_ENV PATH="$VIRTUAL_ENV/bin:$PATH"
  RSL=/tmp/rsl312
  if [ ! -d "$RSL/rsl_rl" ]; then
    mkdir -p "$RSL"
    timeout 240 bash -c "uv pip install --python '$VIRTUAL_ENV/bin/python' --no-deps --target '$RSL' rsl-rl-lib==3.1.2 || '$VIRTUAL_ENV/bin/python' -m pip install --no-deps --target '$RSL' rsl-rl-lib==3.1.2" > "$O/rsl-install.log" 2>&1 || { echo "rsl-rl-lib 3.1.2 install failed (see $O/rsl-install.log)" >&2; exit 1; }
  fi
  EXTRA_PATH="$RSL:"
elif [ -d /tmp/rsl312/rsl_rl ]; then
  EXTRA_PATH="/tmp/rsl312:"
fi
export PYTHONPATH="$EXTRA_PATH$B/eval-src:$B/tools" HIPAN_FACTORY_CONFIG="$O/factory.json"
export EX42_PERCEPTION_VX_CORR=1 EX42_PERCEPTION_VX_CORR_B=0.009
export CUDA_DEVICE_ORDER=PCI_BUS_ID
# GPU 가 한 장이면 CUDA_VISIBLE_DEVICES 를 두지 않는다 (Kit 경고: 장치 번호가 어긋나 crash 날 수 있음)
if [ "$NGPU" -gt 1 ]; then export CUDA_VISIBLE_DEVICES="$G"; else unset CUDA_VISIBLE_DEVICES; fi
cd "$B/eval-src"
set +e
timeout -s KILL "${CAPTURE_TIMEOUT:-2700}" "${PY[@]}" "$B/tools/capture_isaac3d.py" --model "$B/model_2400.pt" --archive "$B/archive" --out "$O" "$@" 2>&1 | tee "$O/run.log"
rc=${PIPESTATUS[0]}
set -e
# Isaac 은 예외 뒤에도 0 으로 끝날 수 있다: 산출물로 판정
if [ -e "$O/FAILED.txt" ] || [ ! -e "$O/capture.json" ]; then echo "CAPTURE FAILED rc=$rc (see $O/run.log)" >&2; exit 1; fi
tail -c 2000 "$O/capture.json"
