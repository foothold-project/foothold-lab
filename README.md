<!--
분류: 공개 README (foothold-lab · 학습 · 실험 허브)
작성: Claude 작업자 (오흥재 지시, task_5ca367ec6f20) · 2026-12-19 20:4x
근거: docs/research 계보 0~9 문서 · v2 종합보고서 (09/28) · experiments/EX-41 · EX-42.yaml · models/foothold-v2.json · 최종 발표 덱 (12/10)
요지: FOOTHOLD 보행 정책의 학습 · 평가 · 연구 기록이 사는 곳. rsl_rl 출발점에서 START · AME-2 정책까지의 실험 계보와 재현 입구
상태: 초안 · 이전 README (팀 내부 허브 안내) 는 git 이력에 있음
-->

# FOOTHOLD · Lab

**Go2 험지 보행 정책의 학습 · 실험 · 연구 기록**

Training, evaluation and research notes behind the FOOTHOLD Go2 locomotion policies: from an NVIDIA rsl_rl baseline to START- and AME-2-style perceptive policies in Isaac Lab.

[![Research log](https://img.shields.io/badge/research%20log-foothold--project.vercel.app-161c26)](https://foothold-project.vercel.app)
[![Live app](https://img.shields.io/badge/live%20app-app.foothold--project.dev-0e7a6e)](https://app.foothold-project.dev)
[![Org](https://img.shields.io/badge/GitHub-foothold--project-161c26?logo=github)](https://github.com/foothold-project)
![Sim](https://img.shields.io/badge/Isaac%20Lab-v2.3.2-76b900)
![rsl_rl](https://img.shields.io/badge/rsl__rl-3.1.2-4a5566)

여기서 학습한 정책은 [foothold-go2](https://github.com/foothold-project/foothold-go2) 에서 ONNX 계약으로 묶여 실기 Go2 X 에 올라가고, [foothold-app](https://github.com/foothold-project/foothold-app) 관제 앱의 시뮬 로봇과 실기가 같은 정책으로 걷습니다.

<p align="center">
  <img src="docs/media/ame2-gap-early-to-teacher.gif" width="640" alt="AME-2 학습 초기에 틈에서 떨어지는 모습과, 학습한 teacher 가 같은 틈 지형을 지도 attention 을 보며 건너는 모습">
  <br>
  <sub>AME-2: 학습 초기에는 틈에서 떨어지고 (위), 학습한 teacher 는 같은 지형에서 높이 지도를 보며 건넙니다 (아래). 2 배속.</sub>
</p>

## 실험 계보

```mermaid
flowchart LR
  N["NVIDIA rsl_rl<br/>Go2 rough 정책"] --> V["MVP v1 · v2<br/>보상 · 명령 · 지형 조정<br/>(09/29)"]
  V -- "몸 감각만으로는<br/>디딜 곳을 못 고름" --> E40["EX-40<br/>처음부터 기본 명령<br/>m6000"]
  E40 --> E41["EX-41<br/>m12000"]
  E41 --> E42["EX-42<br/>복원 지도 · 지형 학습<br/>START 정본 m20500"]
  V --> A2["AME-2 재해석<br/>정본 teacher m30001"]
  E42 --> H["HiPAN 항법<br/>E m5750"]
  E42 --> GO2["foothold-go2<br/>ONNX 묶음 → 실기"]
  A2 --> GO2
```

| 단계 | 무엇을 바꿨나 | 결과 | 기록 |
|---|---|---|---|
| 출발점 | NVIDIA Isaac Lab rsl_rl Go2 rough 정책 | 학습에 없던 여덟 지형 43.9 % | [v2 종합보고서](docs/research/20260928-v2-mvp-report.md) |
| MVP v2 | 보상 (feet_air_time 0.01 → 0.1) · 명령 · 학습 지형 | 같은 여덟 지형 88.5 %, 징검돌만 8.0 % | 같은 문서 · [방향 전환 기록](docs/research/20260928-rl-lineage.md) |
| EX-40 | 부모 없이 m0 부터 한 프로세스로 기본 명령 보행 | m6000 에서 평지 · 낮은 지형 13 명령을 지도 셋 모두로 거의 다 해냄 | [계보 0](docs/research/20261108-lineage-0-why-ex40.md) · [계보 1](docs/research/20261108-lineage-1-ex40.md) |
| EX-41 | EX-40 위 커리큘럼 단계 | 저장본 m12000 | [계보 2](docs/research/20261103-ex40-ex41-curriculum-lineage-v1.md) |
| EX-42 기본 보행 | 복원 지도로 0 단계 → E0 · E1 · E1F | 저장본 m15500 (지형 학습 직전). 느린 전진 0.1 m/s 를 64 대 중 55 ~ 59 대가 기준 안 | [계보 4](docs/research/20261108-lineage-4-ex42-stage0.md) · [5](docs/research/20261119-lineage-5-ex42-m12000-to-m15500.md) · [6](docs/research/20261119-lineage-6-canon3-m15500.md) |
| EX-42 지형 | 지형을 행동 묶음으로 다시 짠 E2 · Sport 모드 걸음 스타일 보상 | **START 정본 m20500** (Gamp3s2 m250 raw · 누적 20,900). 13 명령 × 지도 셋에서 64 대 중 최소 63 대가 끝까지 섬 | [계보 7](docs/research/20261119-lineage-7-ex42-terrain-1119.md) · [계보 8](docs/research/20261129-lineage-8-canon-gamp3s2-m250.md) |
| AME-2 | 공개 코드의 이족 (G1) teacher 를 Go2 로 옮겨 재해석 (논문 실험은 사족 ANYmal-D). teacher 정답 지도 + attention, student 추정 지도 | **AME-2 teacher m30001** (누적 30,001). 12 지형 × 10 단계 목표 도달 90.00 %. 실기: student · mapper ONNX 를 Jetson 에 올려 깊이 처리까지 돌림 (12/03). START → AME-2 전환 연결과 실기 보행 검증은 못 함 | [AME-2 Go2 v1~v6](docs/research/20261007-ame2-go2-v1-v6.md) |
| HiPAN | START 위 상위 항법 | HiPAN E m5750, 세 시드 도달 0.584 | [계보 9](docs/research/20261206-lineage-9-hipan-canon-e5750.md) |

정본은 앞으로 비교하고 보완할 기준 저장본입니다. 모든 목표를 통과했다는 뜻은 아니어서, 계보 문서마다 진 칸과 알려진 약점을 함께 적었습니다.

<table>
  <tr>
    <td width="50%"><img src="docs/media/start-terrain.gif" alt="START 정책이 시뮬 험지에서 제자리 회전과 전진을 하는 모습"></td>
    <td width="50%"><img src="docs/media/train-parallel-10x.gif" alt="MVP 때 Isaac Lab 에서 여러 환경을 병렬로 학습하는 화면, 10 배속"></td>
  </tr>
  <tr>
    <td><sub>START 시뮬 시험 장면 (m20500 · 복원 지도).</sub></td>
    <td><sub>MVP 때 병렬 학습 화면 (4,096 환경 중 600 개만 그림, 10 배속).</sub></td>
  </tr>
</table>

## 실험 카드

긴 학습은 실험 카드 하나로 정의하고, 카드가 학습 · 평가 · 영상 장치와 결과 폴더 규칙을 정합니다.

| 카드 | 무엇 | 낸 저장본 |
|---|---|---|
| [`experiments/EX-41.yaml`](experiments/EX-41.yaml) | EX-41 운영 (학습 cuda:0 · 평가와 영상 cuda:1) | m12000 |
| [`experiments/EX-42.yaml`](experiments/EX-42.yaml) | EX-42 단계 · 부모 저장본 sha · 커리큘럼 · 관문 파일 | 앞 저장본 m15500 → **START 정본 m20500** |
| [`experiments/TEMPLATE.yaml`](experiments/TEMPLATE.yaml) | 새 실험 카드 틀 | |

실험마다 한 번에 하나만 바꾸고 기준 곡선과 대조했습니다. 결정과 실측은 원장 (`inbox/jay/20261104-ex41-restart/decisions.tsv`) 에 시각과 함께 한 줄씩 쌓았고, 계보 문서는 그 행 번호를 근거로 답니다.

## 재현

### 받기

```bash
git clone https://github.com/foothold-project/foothold-lab
cd foothold-lab
git lfs install
git lfs pull          # 저장본 (.pt) · 영상 (.mp4) 은 LFS
```

### 학습 환경

| 항목 | 값 |
|---|---|
| Isaac Sim | 5.1.0.0 (pip) |
| Isaac Lab | v2.3.2 태그 (`37ddf62`) |
| Python | 3.11 |
| PyTorch | 2.7.0+cu128 |
| rsl_rl | 3.1.2 |
| 물리 | PhysX |

장비 설정 예시는 [`machines/`](machines/) 에 있습니다 (`check_linux_env.py` 로 점검).

### 학습 장비

| 단계 | 장비 | 환경 수 | 근거 |
|---|---|---|---|
| MVP (rsl_rl) | 워크스테이션 AI-WS01 · RTX 5080 × 1 | 4,096 | 2026-08-05 실측: 21,248 ~ 21,385 steps/s, iteration 한 번 4.4 ~ 4.6 초, 1,500 iteration 약 113 분 |
| START (EX-42 E0 부터 두 장) | 워크스테이션 RTX 5080 × 2 | 3,072 × 2 = 6,144 | [`experiments/EX-42.yaml`](experiments/EX-42.yaml) `training` 칸 |
| AME-2 teacher | Runpod | 4,096 (초기) | 저장본이 Runpod 볼륨에 있음 (foothold-go2 `release/policies` 조건표) |
| HiPAN | Runpod | | 12/04 Pod 기록 |

### MVP 정책 (rsl_rl) 돌려 보기

`models/foothold-v2.pt` 는 MVP v2 배포본 (iter3000 · sha256 은 [`models/foothold-v2.json`](models/foothold-v2.json)) 입니다. 학습 설정 원본은 같은 폴더의 `foothold-v2.env.yaml` · `foothold-v2.agent.yaml` 입니다. Isaac Lab 의 기본 play 스크립트로 NVIDIA 출발점 정책을 먼저 확인할 수 있습니다.

```bash
# Isaac Lab 폴더에서
./isaaclab.sh -p scripts/reinforcement_learning/rsl_rl/play.py \
  --task Isaac-Velocity-Rough-Unitree-Go2-Play-v0 \
  --use_pretrained_checkpoint --headless --video --video_length 200
```

일반화 평가 (학습 밖 지형 16 종) 의 환경과 스크립트는 [`sim/eval/`](sim/eval/) (`generalization_env_cfg.py` · `eval_generalization.py`) 에 있습니다.

### START · AME-2 학습

START 학습기는 rsl_rl 3.1.2 `OnPolicyRunner` 를 물려받아 지각 (깊이 → 높이 지도) 학습을 한 iteration 안에 넣은 [`foothold_s2/runners/start_runner.py`](foothold_s2/runners/start_runner.py) 입니다. 커리큘럼은 [`foothold_s2/curriculum/`](foothold_s2/curriculum/), 평가는 [`foothold_s2/eval/`](foothold_s2/eval/), 단계 사이를 잇는 실행기는 [`foothold_s2/chain/`](foothold_s2/chain/) 에 있습니다. 실험 카드와 실행 스크립트는 우리 워크스테이션 경로를 기준으로 적혀 있어, 다른 장비에서는 카드의 경로 · 장치 칸을 바꿔야 합니다. 정본 저장본 자체는 이 저장소에 없고, 실기용 ONNX 묶음은 foothold-go2 에 있습니다.

## 폴더 지도

| 폴더 | 무엇 |
|---|---|
| `foothold_s2/` | START · EX-40~42 학습기 · 커리큘럼 · 보상 · 평가 · 실행 사슬 |
| `sim/` | MVP 때 학습 설정 (`policy/`) · 지형 (`terrain/`) · 일반화 평가 (`eval/`) · 디지털 트윈 (`twin/`) |
| `experiments/` | 실험 카드 |
| `models/` | MVP 배포 정책 v1 · v2 와 모델 카드 |
| `nav/` | 항법 · 지각 (지도 · 인식) |
| `docs/research/` | 연구 기록 (계보 0~9 · 종합보고서 · 진단) |
| `docs/` | 협업 규칙 · 결정 기록 · 회의록 · 주간 요약 |
| `deliverables/` | 공식 제출물 원본 (기획 · 중간 · 최종) |
| `gallery/` | 평가 영상 갤러리 |
| `inbox/` | 팀원별 작업 기록과 원장 |
| `machines/` | 장비별 환경 설정 |
| `tools/` · `web/` | 문서 · 사이트 생성 도구 (공개 사이트는 [foothold-site](https://github.com/foothold-project/foothold-site) 로 옮겨 냄) |

`deliverables/FOOTHOLD_UnitreeGo2_RL_Data_Deliverable/` 에 든 저장본 (`model_15500.pt` · `model_27000.pt`) 은 11 월 제출 판입니다. 최종 정본은 START m20500 · AME-2 m30001 입니다.

## 산출물

- 최종 발표 (12/10): [발표 덱 html](https://foothold-project.vercel.app/assets/final-deck-1210/deck.html) · [안내 쪽](https://foothold-project.vercel.app/deliverable-final-presentation.html) · [최종 보고서](https://foothold-project.vercel.app/deliverable-final-report.html)
- MVP 종합보고서 (rsl_rl 기준): [PDF](https://foothold-project.vercel.app/assets/deliverables/mvp-submission.pdf) · [html](https://foothold-project.vercel.app/assets/deliverables/mvp-submission-presented.html) · [MVP 발표 덱](https://foothold-project.vercel.app/assets/mvp-deck/index.html)
- [전체 산출물 목록](https://foothold-project.vercel.app/deliverables.html) · [연구 기록 사이트](https://foothold-project.vercel.app)

인공지능사관학교 7 기 실증 02 팀 FOOTHOLD 의 결과물이며, 2026-12-10 최종 발표에서 정보통신산업진흥원장상 (우수상) 을 받았습니다.

## 감사

- [Isaac Lab](https://github.com/isaac-sim/IsaacLab) · [rsl_rl](https://github.com/leggedrobotics/rsl_rl): 학습 틀과 출발점 정책
- START · AME-2 · HiPAN 논문 저자들: 정책 구조의 바탕
- [Unitree Robotics](https://github.com/unitreerobotics): Go2 모델과 SDK
- 인공지능사관학교 7 기 운영진과 멘토
