분류: HiPAN 결과 영상 · Isaac 3D 칸 촬영과 합성 사용법
작성: Claude 세션 (오흥재 지시, sauger)
근거: layout-1203 README (갑 틀 · 3D 칸은 CPU 간이판) · local_1202/capture_1202_3d.py (--room-view, 기록과 끝 틱 7/7 일치) · 팀장 12/03 03:46 「간이 3D 말고 실제로」
요지: 갑 틀의 3D 칸을 실제 Isaac 렌더로 바꾼다. Pod 에서 한 명령으로 Room 163 · 190 을 틱마다 찍고, 로컬 CPU 에서 2D 칸과 같은 틱 축으로 합성한다.
상태: 로컬 Kit 스모크 (6 · 30 틱) 와 합성 스모크 통과. Pod (Isaac Lab 3) 전체 실행은 아직 안 함.

# HiPAN Isaac 3D 칸

## 무엇을 하나

| 파일 | 하는 일 | 도는 곳 |
|---|---|---|
| `pack_bundle.sh` | Pod 에 올릴 묶음을 만든다. 잠근 평가 코드 `local_1202/eval-src`, m2400 저장본, 하위 정책, m2400 기록 (`episodes.jsonl` · `room_s0_traj.npz` · `bench.json` · `MANIFEST.sha256`), 촬영 스크립트, `SHA256SUMS` 가 들어간다 | 로컬 |
| `run_capture.sh` | 한 명령 촬영. 묶음 sha 를 대조하고 factory 경로를 묶음 안으로 바꿔 쓴 뒤 `capture_isaac3d.py` 를 GPU 한 장에서 돌린다 | Pod · 로컬 |
| `capture_isaac3d.py` | 고정 평가 (m2400 · 시드 0 · 수준 99 · 1,200 env) 를 다시 돌리며 두 과제를 틱마다 한 장씩 찍는다 (뒤따름 카메라 · 실제 방 · 목표 기둥 · 지나간 길) | Isaac |
| `review_scene_3d.py` | 방 · 목표 · 길 표시. `local_1202` 것을 그대로 옮겼다 | Isaac |
| `compose_isaac3d.py` | 갑 틀을 같은 틱 축으로 다시 그리고 3D 칸만 그 틱의 Isaac 그림으로 바꾼다. 틱마다 위치 차이를 재서 상한을 넘으면 멈춘다 | 로컬 CPU |
| `render.py` | layout-1203 갑 · 을 · 병 틀 사본. 바꾼 것은 3D 칸 글을 `LABEL3D` 로 뺀 것 하나 | 로컬 CPU |

## 시각을 어떻게 맞추나

- 기록 `traj[t]` 는 t+1 번째 상위 step 뒤의 상태다 (`hl_bench.BenchRecorder.observe`). 촬영도 t+1 번째 `env.step` 뒤에 `f<t>.jpg` 를 찍는다. 그래서 2D 칸이 틱 t 에 그리는 자리와 3D 그림 t 가 같은 순간이다.
- 갑 영상의 프레임 i 는 틱 `min(2i, n-1)` 을 쓰고, 끝에서 n-1 을 30 장 멈춘다 (`render.video` 와 같다). 30 fps 이므로 6 배속이다.
- `poses.json` 에 틱마다 Isaac 위치, 기록과의 차이 (`dev_m` · `dev_deg`), 되돌림 여부를 적는다. `compose_isaac3d.py` 는 이것을 2D 기록과 대조한다 (기본 상한 0.15 m).
- `--pin auto` (기본): 기록과 위치가 0.03 m, 또는 yaw 가 3 도 넘게 어긋난 틱이 생기면 몸 뿌리 자세를 기록값으로 되돌린다. 되돌린 자세는 다음 step 부터 반영되고, 그 틱 그림은 되돌리기 전 자세다. 로컬 (Isaac Lab 2) 에서는 30 틱 동안 어긋남이 0.0 m 라 한 번도 되돌리지 않았다. Pod 은 Isaac Lab 3 이라 물리가 갈라질 수 있어서 이 장치를 둔다. 되돌린 틱 수는 `capture.json` 의 `pins` 에 남는다.

## 실행

```bash
# 1. 로컬: 묶음 만들기 (만들어 둔 것: /home/jay/data/foothold/hipan/isaac3d-1203/hipan-isaac3d-bundle.tgz)
bash tools/hipan_isaac_capture/pack_bundle.sh /home/jay/data/foothold/hipan/isaac3d-1203

# 2. Pod: 풀고 한 명령 (GPU 0 하나만 씀)
tar xzf hipan-isaac3d-bundle.tgz -C /workspace
bash /workspace/bundle/tools/run_capture.sh /workspace/bundle /workspace/isaac3d-out 0
#   끝 판정: /workspace/isaac3d-out/capture.json 이 있고 FAILED.txt 가 없음 (종료 코드만 믿지 않는다)
#   받을 것: isaac3d-out/ 전부 (room163/ · room190/ 의 jpg 와 poses.json, capture.json, run.log)

# 3. 로컬 CPU: 합성
for t in 163 190; do
  /home/jay/miniforge3/envs/isaac311/bin/python tools/hipan_isaac_capture/compose_isaac3d.py \
    --layout /home/jay/data/foothold/hipan/layout-1203 --isaac <받은 isaac3d-out> --task $t \
    --out /home/jay/data/foothold/hipan/isaac3d-1203/gap3d-room$t-m2400.mp4
done
```

## 미확인 · 위험

- **드라이버**: isaac-lab:2.3.2 이미지 (Isaac Sim 5.1) 는 드라이버 595.112 호스트에서 Kit RTX 기동 중 `librtx.scenedb` segfault 로 죽었다 (12/03 05:45 Pod 둘). 로컬 580.178 에서는 된다. 포럼에도 「595 는 5.1 과 검증되지 않았고 같은 자리에서 죽는다」 는 보고가 있다 (NVIDIA 공식 문서가 아니라 포럼 답이다). 그래서 `run_capture.sh` 는 Lab 2 에서 드라이버가 590 이상이면 Kit 을 띄우기 전에 rc 3 으로 멈춘다. Pod 를 만들 때 `gpu.allowedCudaVersions: ["13.0"]` (드라이버 580 계열) 로 호스트를 고른다.
- 이미지에 python3 가 없어도 된다. factory 를 쓰고 Lab 판을 읽는 일은 Isaac 파이썬 (`/isaac-sim/python.sh`) 으로 한다.

- Pod 의 Isaac Lab 3 에서 이 촬영 경로 (replicator 카메라 · `ReviewScene` · 자세 쓰기 API) 는 한 번도 돌지 않았다. 처음 몇 분 안에 실패하면 `run.log` 와 `FAILED.txt` 에 남는다. 자세 쓰기가 실패하면 되돌림을 끄고 계속 찍고, `pin_error` 에 남긴다.
- 걸리는 시간은 로컬 30 틱 실측 (2 카메라 0.64 초/틱) 에서 외삽한 값이다. 797 틱이면 약 9 분, Kit 기동과 장면 구성까지 더하면 15 분 안팎이다. Pod 4090 실측은 없다. 멈춤 막이로 45 분 뒤 강제 종료한다 (`CAPTURE_TIMEOUT`).
- 로컬 60 틱 스모크 한 번은 첫 step 에서 `CUDNN_STATUS_INTERNAL_ERROR` 로 멈췄다. lead 렌더와 GPU 0 을 같이 쓰던 때였고, 같은 코드로 다시 돌린 30 틱은 통과했다. 원인은 확인하지 않았다.
