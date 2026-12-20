<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/foothold-project/foothold-brand/main/assets/logo/v1/foothold-lockup-primary-dark.svg">
    <img src="https://raw.githubusercontent.com/foothold-project/foothold-brand/main/assets/logo/v1/foothold-lockup-primary-light.svg" width="300" alt="FOOTHOLD">
  </picture>
</p>

<h2 align="center">FOOTHOLD Lab · 험지 보행 정책을 학습하고, 고르고, 기록한 곳</h2>

<p align="center">Training, evaluation and decision records behind the FOOTHOLD Go2 locomotion policies, from an NVIDIA rsl_rl baseline to START- and AME-2-style perceptive policies in Isaac Lab.</p>

<p align="center"><b>한국어</b> · <a href="README.en.md">English</a></p>

<p align="center">
  <a href="https://foothold-project.vercel.app"><img src="https://img.shields.io/badge/research%20log-foothold--project.vercel.app-161c26" alt="Research log"></a>
  <a href="https://app.foothold-project.dev"><img src="https://img.shields.io/badge/live%20app-app.foothold--project.dev-0e7a6e" alt="Live app"></a>
  <a href="https://github.com/foothold-project/foothold-go2/releases/tag/policies-1210"><img src="https://img.shields.io/badge/policies-policies--1210-4a5566" alt="Policies"></a>
  <img src="https://img.shields.io/badge/Isaac%20Lab-v2.3.2-76b900" alt="Isaac Lab">
  <img src="https://img.shields.io/badge/rsl__rl-3.1.2-4a5566" alt="rsl_rl">
</p>

<p align="center">
  <a href="#결과">결과</a> ·
  <a href="#실험-계보">실험 계보</a> ·
  <a href="#주요-결정">주요 결정</a> ·
  <a href="#못-한-것과-다음-걸음">못 한 것</a> ·
  <a href="#재현">재현</a> ·
  <a href="#기록이-있는-곳">기록</a>
</p>

<p align="center">
  <img src="docs/media/lab-hero.gif" width="860" alt="여덟 칸. 윗줄은 학습 중 넘어진 장면 넷: AME-2 학습 초기 틈에 빠짐, AME-2 학습 초기 계단에서 구름, START 정본이 지도 없이 상자 L3 를 전진하다 넘어짐, START 후속 갈래가 높은 징검돌에서 넘어짐. 아랫줄은 같은 종류 지형을 넘는 장면 넷: AME-2 teacher 가 틈을 건넘, AME-2 student 가 계단을 내려감, START 정본이 상자 L3 위에서 제자리 회전, START 정본이 연속 단차 L3 를 전진">
</p>
<p align="center"><sub>윗줄은 학습 중 넘어진 판, 아랫줄은 같은 종류 지형을 넘는 판입니다. 왼쪽부터 틈 · 계단 · 상자 · 단차. 셋째 칸 위는 정본 START m20900 이 지도를 끄고 상자 L3 를 전진 1.0 m/s 로 가다 넘어지는 장면으로, 정본이 진 칸입니다 (아래 「주요 결정 5」). 모두 Isaac Lab 시뮬, 1 배속.</sub></p>

&nbsp;

이 저장소는 FOOTHOLD 의 학습 · 실험 저장소입니다. Unitree Go2 가 처음 보는 험지를 걷게 하는 보행 정책을 Isaac Lab 에서 PPO 로 학습했고, 그 과정의 실험 카드 · 평가 장치 · 결정 기록이 여기 있습니다. 여기서 고른 정본은 [foothold-go2](https://github.com/foothold-project/foothold-go2) 가 ONNX 계약으로 묶어 실기 Go2 X 에 올리고, [foothold-app](https://github.com/foothold-project/foothold-app) 관제 앱의 시뮬 로봇도 같은 파일로 걷습니다.

| | |
|---|---|
| 과정 | 인공지능사관학교 7 기 실증 02 팀 FOOTHOLD. 2026-12-10 최종 발표에서 정보통신산업진흥원장상 (우수상) |
| 기간 | 2026-08-07 저장소 시작 · 08-20 착수 · 09-30 MVP 중간 발표 · 12-01 산출물 제출 · 12-10 최종 발표 |
| 학습 틀 | Isaac Sim 5.1.0 · Isaac Lab v2.3.2 · rsl_rl 3.1.2 PPO · PyTorch 2.7.0+cu128 |
| 장비 | 워크스테이션 RTX 5080 × 2 (EX-42 E0, 11/11 부터 두 장을 묶어 3,072 환경씩 6,144). AME-2 는 Runpod RTX 4090 4,096 환경 |

## 결과

| 정책 | 정본 | 시뮬 성적 | 남은 약점 | 실기 |
|---|---|---|---|---|
| START · 명령대로 걷기 | **START m20900** (원본 실행 이름 Gamp3s2 m250 raw · 누적 PPO 학습 20,900 회) | 기본 명령 13 가지 × 지도 셋 (정답 · 복원 · 끔) 에서 64 대 중 가장 나쁜 칸도 63 대가 끝까지 섬 | 상자 L3 생존이 앞 판보다 줄었고 (GT 238 → 175 / 256), 평균대 L5 는 판정 줄 아래 (GT 15 / 32) | Go2 X 에서 보행 검증 |
| AME-2 · 지형을 보고 목표까지 | **teacher m30001** (누적 30,001 회) | 12 지형 × 10 단계, 48,000 에피소드에서 목표 도달 90.00 % | 징검돌 54.6 % · 빔 78.6 % | teacher 는 시뮬 전용. 증류한 student m20000 과 mapper 를 Jetson 에 올렸고 (12/03), 실기 보행 검증은 못 함 |
| HiPAN · 상위 항법 | **E m5750** (START m20900 위) | 1,200 과제 세 시드 도달 0.584 (전 정본 0.540) | 속도 명령 오차 0.253 (판정 줄 0.15), 목표 앞 머뭇거림 | 실기 시험 기록 없음 |

정본은 앞으로 비교하고 보완할 기준 저장본입니다. 모든 목표를 통과했다는 뜻이 아니어서 진 칸을 함께 적었습니다.

## 실험 계보

<p align="center">
  <img src="docs/media/lab-lineage.png" width="900" alt="네 줄 계보 그림. MVP rsl_rl 줄의 MVP v1 · v2 에서 처음부터 학습으로 내려와 START 줄의 처음부터 다시 (EX-34 ~ 39), EX-40 · EX-41, EX-42 를 거쳐 START m20900 정본에 이른다. START m20900 은 HiPAN E m5750 의 하위 보행이 된다. AME-2 줄은 v1 ~ v14 직접 구현에서 공개 코드 이식 teacher m30001, student · mapper 로 간다">
</p>

| 단계 | 바꾼 것 | 결과 | 기록 |
|---|---|---|---|
| 출발점 (8 월) | NVIDIA Isaac Lab rsl_rl Go2 rough 정책 | 학습에 없던 여덟 지형 43.9 % | [v2 종합보고서](docs/research/20260928-v2-mvp-report.md) |
| MVP v2 (9/28) | 보상 (feet_air_time 0.01 → 0.1) · 명령 · 학습 지형 | 같은 여덟 지형 88.5 %, 징검돌만 8.0 % | 같은 문서 · [방향 전환 기록](docs/research/20260928-rl-lineage.md) |
| 처음부터 (10 월) | NVIDIA 위 이어 배우기를 버리고 m0 부터. EX-34 ~ 39 에서 부모 저장본을 이어 붙이며 명령을 늘림 | EX-39 에서 13 명령 모두 64 대 중 63 대 이상 | [계보 0](docs/research/20261108-lineage-0-why-ex40.md) |
| EX-40 (10/31 ~ 11/01) | 이어 붙이기를 m0 부터 한 프로세스 · 한 설정으로 다시 쌓음. DR 0 → 0.5 | m6000. 평지 · 낮은 지형 13 명령 26 칸 모두 64 대 중 60 대 이상 | [계보 1](docs/research/20261108-lineage-1-ex40.md) |
| EX-41 (11/04 ~ 11/06) | DR 1.0, 지형을 성적에 따라 L5 까지 | 정본 m12000 | [계보 2](docs/research/20261103-ex40-ex41-curriculum-lineage-v1.md) · [m12000](docs/research/20261107-ex41-canon-m12000.md) |
| EX-42 0 단계 · E0 · E1 · E1F (11/08 ~ 11/17) | 복원 지도 학습, GPU 두 장, 느린 걸음 처방 | 정본 3 m15500 | [계보 4](docs/research/20261108-lineage-4-ex42-stage0.md) · [5](docs/research/20261119-lineage-5-ex42-m12000-to-m15500.md) · [6](docs/research/20261119-lineage-6-canon3-m15500.md) |
| EX-42 지형 · Gamp3s2 (11/17 ~ 11/29) | 지형을 행동 묶음으로 다시 짠 E2 → E2b, AMP 걸음 꼴 보상 250 회 | **START m20900** | [계보 7](docs/research/20261119-lineage-7-ex42-terrain-1119.md) · [계보 8](docs/research/20261129-lineage-8-canon-gamp3s2-m250.md) |
| AME-2 (9/24 ~ 12/03) | 직접 구현 v1 ~ v14 → 저자 공개 코드의 teacher 를 Go2 로 이식 → student · mapper 증류 | **teacher m30001** · student m20000 | [AME-2 Go2 v1 ~ v6](docs/research/20261007-ame2-go2-v1-v6.md) · [m30001 계약](inbox/lim/20261103-policy-handoff/ame2-m30001/CONTRACT.md) |
| HiPAN (11 월 ~ 12/06) | START 위 상위 항법. 행동 보상과 목표 앞 앞뒤 바꿈 벌점 | **E m5750** | [계보 9](docs/research/20261206-lineage-9-hipan-canon-e5750.md) |

<p align="center">
  <img src="docs/media/start-curriculum.png" width="820" alt="START 커리큘럼 단계 그림. 가로는 누적 학습 회차. EX-40 m6000, EX-41 정본 m12000, EX-42 0 단계 m13000, E0 · E1 · E1F 정본 3 m15500, E2 지형 E2b 20,650, Gamp3s2 정본 m20900">
</p>
<p align="center"><sub>START 를 쌓은 순서와 학습량. 위 계보 그림과 달리 가로가 누적 학습 회차입니다.</sub></p>

## 어떻게 평가했나

- **기본 명령 13 가지 × 지도 셋 × 64 대.** 전진 0.5 · 1.0, 제자리 회전 ± 1.2, 후진 0.5 · 1.0, 옆 ± 0.5, 대각 넷, 서 있기. 지도는 정답 지도 (GT), 깊이로 복원한 지도 (PRED), 지도 끔 셋입니다. 칸마다 64 대를 끝까지 세웠는지 셉니다 ([`foothold_s2/eval/map_mode_cells.py`](foothold_s2/eval/map_mode_cells.py)).
- **지형 칸은 256 대.** 정본을 고를 때 지형 유지 비교는 칸마다 256 대 끝 생존으로 셌습니다.
- **판정 줄은 결과 전에.** 실험 카드와 원장에 통과 기준을 먼저 적고, 결과를 본 뒤 줄을 옮기지 않았습니다.
- **한 번에 하나만 바꿈.** 같은 출발 저장본에서 처방 하나씩 바꿔 기준 곡선과 대조했습니다.
- **지형 학습 중에도 기본 걸음 탐침.** 50 회마다 느린 전진을 재서, 지형을 배우다 이미 되던 걸음이 무너지는지 봤습니다.

## 주요 결정

결정마다 문제 · 그때 본 자료 · 판단 · 결과 · 의미 순서로 적었습니다. foothold-go2 의 「기술 여정」 이 같은 결정을 요약하고, 여기에는 견준 후보와 진 칸까지 적습니다.

### 1. MVP 뒤: 보상과 명령을 더 만지지 않고 관측으로

- 문제: MVP 의 v2 는 학습에 없던 여덟 지형 중 일곱에서 99.7 % 이상이었지만 징검돌은 8.0 % 였습니다.
- 그때 본 자료: v2 종합보고서의 1,182 줄 실측 (지형마다 속도마다 100 에피소드). 보상 · 명령을 바꾼 판들이 같은 칸에서 막혔습니다.
- 판단: 몸 감각만으로는 디딜 곳을 고를 수 없다고 보고, 다음 실험을 지형 관측 (높이 지도) 을 넣는 구조로 정했습니다. 9 월 말 [방향 문서](docs/research/20260929-locomotion-direction.md) 에서 AME-2 · MARG · START 를 견줬습니다.
- 의미: MVP 는 「어디까지 되는가」 를 이름 붙인 칸 하나로 남긴 판입니다. 근거: [v2 종합보고서](docs/research/20260928-v2-mvp-report.md)

<p align="center">
  <img src="docs/media/mvp-unseen.png" width="860" alt="NVIDIA 공개 정책 · v1 · v2 의 평균 성공률을 네 묶음으로 견준 그림. 48 칸 전체 41.2 · 88.9 · 94.2, 셋 다 배운 6 지형 50.8 · 99.3 · 100.0, 아무도 안 배운 8 지형 43.9 · 86.7 · 88.5, 징검돌 뺀 7 지형 50.1 · 99.1 · 100.0">
</p>
<p align="center"><sub>난이도 0.5 · 지형마다 속도마다 100 에피소드 · 값은 성공 %. 출처: v2 종합보고서 그림 2 (docs/assets/visual/v2-generalization-summary.svg)</sub></p>

### 2. NVIDIA 위 이어 배우기를 버리고 처음부터

- 문제: MVP 첫 배포본 foothold-v1 은 NVIDIA 저장본에서 1,501 회 이어 배운 것이었고, 명령은 전진 0.5 ~ 1.5 m/s 하나였습니다. 옆 · 회전 명령 범위는 0 이었습니다.
- 판단: 9/27 ~ 9/28 이어 배우기를 그만두고 m0 부터 학습했습니다. 명령을 나중에 넓히는 대신 처음부터 넓게 배우게 했습니다.
- 결과: 10 월 EX-34 ~ 39 에서 명령을 하나씩 늘려 13 명령 모두 64 대 중 63 대 이상까지 갔습니다. 그런데 판마다 부모 저장본과 인자가 달라 한 판으로 다시 만들 수 없었습니다.
- 의미: 명령을 처음부터 넓게 배우는 것은 맞았고, 남은 문제는 재현성이었습니다. 근거: [계보 0](docs/research/20261108-lineage-0-why-ex40.md)

### 3. 이어 붙이기를 EX-40 한 판으로

- 문제: EX-34 ~ 39 의 성적은 이어 붙인 사슬 전체를 거쳐야 나왔습니다.
- 판단: 같은 명령 순서를 m0 부터 한 프로세스 · 한 설정으로 다시 쌓았습니다 (전진 → 걸으며 돌기 · 후진 · 옆 → 대각 → 느린 회전 · 느린 전진 0.1). 서 있기와 DR 도 처음부터 넣었습니다.
- 결과: m6000 에서 평지 · 낮은 지형 13 명령 26 칸 모두 64 대 중 60 대 이상, 서 있기는 지도 셋 모두 64/64. EX-41 이 그 위에 DR 1.0 과 L5 지형을 얹어 정본 m12000 을 냈습니다.
- 의미: 이후 모든 START 판은 실험 카드 하나와 출발 저장본 sha 로 다시 만들 수 있게 됐습니다. 근거: [계보 1](docs/research/20261108-lineage-1-ex40.md) · [계보 2](docs/research/20261103-ex40-ex41-curriculum-lineage-v1.md)

### 4. 느린 걸음 0.1 m/s 에서 엿새

- 문제: 지형 직전 저장본 m13250 은 느린 전진 0.1 m/s 명령에 시킨 속도의 0.11 배만 갔습니다.
- 판단: 11/13 결정으로 느린 전진은 반드시 배워 넣기로 하고, 같은 출발점에서 처방을 하나씩 바꿨습니다. 발 미끄러짐 벌점 −0.25 → −0.15, 느린 명령 몫 0.2 → 0.5, 느린 진행 보상, 작은 잡음 환경, 판정은 순간 속도 대신 0.5 초 창 평균.
- 결과: 오르다 무너지기를 되풀이했고 11/11 ~ 11/16 사이 E1 실행 폴더가 44 개 생겼습니다. 지각 학습률을 2.5e-4 로 단계 내내 고정한 v29c 에서 추종 비가 0.920 (GT) · 0.916 (PRED) 까지 올랐고, 3,500 회를 더 배운 m15500 이 정본 3 이 되었습니다.
- 의미: 결과를 보며 설정을 그때그때 바꾸는 동안에는 풀리지 않았고, 고정한 판에서 풀렸습니다. 근거: [계보 5](docs/research/20261119-lineage-5-ex42-m12000-to-m15500.md) · [계보 6](docs/research/20261119-lineage-6-canon3-m15500.md)

### 5. 지형을 「행동 묶음」 으로 다시 짜고, 다섯 축으로 정본을 고름

- 문제: 정본 3 에서 지형 학습을 시작하자 징검돌 열이 든 판은 느린 전진이 300 회 언저리에서 꺾였고, 꺾임을 막으면 징검돌 생존이 늘지 않았습니다.
- 판단: 11/18 지형을 종류별이 아니라 행동 묶음으로 다시 짰습니다 (E2 틈 · 넓은 빔 · 평균대 → E3 → E4 → E5). 지형을 배운 E2b (누적 20,650) 가 저속에서 더 흔들리자, E2b 에 AMP 걸음 꼴 보상 (weight 0.4, 참조는 실기 Go2 순정 걸음 기록 11/23) 을 더해 250 회 배운 Gamp3s2 를 비교 후보 s4 와 같은 장치 · 시드 짝으로 견줬습니다. 저속 흔들림 · 빠른 걸음 · 지형 · 밀기 · 명령 전환 다섯 축입니다.
- 결과: 넓은 빔은 32 대 중 0 대에서 32 대 (L2) 로 올랐습니다. Gamp3s2 m250 은 저속 몸 굴림 각속도 rms 0.312 → 0.249, 지형 일곱 칸 중 다섯 칸에서 s4 보다 높고, 3.0 단 밀기 생존 합 (/768) 은 걷기 706 대 586 이었습니다. 진 칸도 있습니다: 상자 L3 (GT 238 → 175 / 256), 빠른 제자리 회전 1.5 · 2.0, 평균대 L5 (GT 15 / 32), 느린 옆 +0.1 추종 비 0.460. HiPAN 하위로 넣었을 때도 도달이 49.5 % → 44.8 % 로 줄었습니다. 11/29 이 판을 START m20900 으로 채택했습니다.
- 의미: 정본은 다 이긴 판이 아니라 걸음 꼴 · 밀림 · 지형 걷기를 먼저 보고 고른 판이고, 진 칸은 다음 보완의 목록입니다. 근거: [계보 7](docs/research/20261119-lineage-7-ex42-terrain-1119.md) · [계보 8](docs/research/20261129-lineage-8-canon-gamp3s2-m250.md)

<p align="center">
  <img src="docs/media/start-release-choice.png" width="820" alt="정본을 고른 근거와 진 칸. 저속 몸 굴림 각속도 rms 는 E2b 에서 채택 판으로 느린 전진 0.312 → 0.249, 느린 옆 0.382 → 0.312, 느린 회전 0.331 → 0.291 로 줄었다. 밀기 3.0 단 생존 (768 중) 은 s4 에서 채택 판으로 서 있기 541 → 612, 걷기 586 → 706. 상자 L3 끝까지 생존 (256 중) 은 E2b 에서 채택 판으로 GT 238 → 175, PRED 244 → 183 으로 졌다">
</p>
<p align="center"><sub>칸마다 비교 판이 다릅니다 (저속 · 상자는 E2b, 밀기는 s4). 출처: 계보 8 의 2 절 · 3 절 표. 그림 원본: docs/media/src/release_choice_fig.py</sub></p>

### 6. AME-2 를 본선에서 빼고, 공개 코드로 다시 세움

- 문제: AME-2 논문 학습 예산은 RTX 4090 기준 ANYmal-D 약 60 GPU 일 · TRON1 약 30 GPU 일입니다. 우리 장비로 환산하면 약 43 · 21 일이라 마감 안에 같은 반복 수를 채울 수 없었습니다. 9/24 ~ 10/7 직접 구현한 v1 ~ v14 는 12 종 험지를 처음부터 배우게 하자 네 발로 뛰는 걸음이 나왔고, 평지로 물러나 목표 도달 85.10 % 까지 갔습니다.
- 판단: 10/18 본선을 START (보행) → HiPAN (항법) 으로 정하고 AME-2 는 따로 이어 갔습니다. 논문 실험은 사족 ANYmal-D 와 이족 LimX TRON1 이고, 저자 공개 코드 (ame2_minimal) 의 teacher 는 이족 (휴머노이드) G1 입니다. 이 teacher 를 Go2 로 옮겨 (Kp 25 · Kd 0.5 · 50 Hz · 지도 29 × 13) 12 종 험지에서 다시 학습하고, student 가 센서로 추정한 지도로 teacher 를 따라 배우게 나눴습니다.
- 결과: teacher m30001 이 12 지형 × 10 단계에서 목표 도달 90.00 %. student m20000 과 mapper 를 ONNX 로 만들어 12/03 Jetson 에 설치했고, 깊이 처리와 코어 할당까지 돌렸습니다. mapper 의 PyTorch 대 ONNX 높이 차이는 계단에서 0.167 mm 로 기준 0.1 mm 를 넘었습니다.
- 의미: 실기 보행 검증은 START 로만 했습니다. AME-2 는 시뮬 teacher 와 Jetson 위 깊이 처리까지 왔고, START 에서 AME-2 로 넘어가는 연결이 남았습니다. 근거: [AME-2 Go2 v1 ~ v6](docs/research/20261007-ame2-go2-v1-v6.md) · [방향 문서](docs/research/20260929-locomotion-direction.md)

### 7. HiPAN 정본을 바꾼 기준

- 문제: 상위 항법 전 정본 m3200 은 세 시드 도달 0.540 이었고 목표 앞에서 앞뒤로 오가며 머뭇거렸습니다.
- 판단: 판정 줄 J1 ~ J8 을 결과 전에 적고, 같은 1,200 과제에서 E 판 (행동 보상 · 목표 근처 앞뒤 바꿈 벌점 1.0 · 제자리 회전 벌점 0.2) 을 쟀습니다.
- 결과: 도달 0.584 (줄 0.573) · A* 경유 0.662 · 걸린 시간 0.93 배는 통과, 속도 명령 오차 0.253 (줄 0.15) · 목표 앞 앞뒤 바꿈 1,445 (줄 782) · 출발 방향 2.0 s (줄 1.6 s) 는 미달. 12/06 E m5750 을 정본으로 바꾸고 m3200 은 되돌리기용으로 남겼습니다.
- 의미: 통과 셋 · 미달 셋을 같은 표에 두고 바꿨습니다. 근거: [계보 9](docs/research/20261206-lineage-9-hipan-canon-e5750.md)

## 못 한 것과 다음 걸음

| 못 한 것 | 실패에서 얻은 것 | 다음 |
|---|---|---|
| 저속 걸음 보완을 끝내지 못했다. m20900 의 저속 몸 굴림 0.249 는 첫 기준 0.237 을 넘지 못했고, 느린 옆 +0.1 추종 비는 0.460 이다 | 지형 학습이 저속 걸음을 흔든다는 것을 다섯 축 평가로 판마다 볼 수 있었다 | 저속 명령 구간을 지형 학습과 함께 지키는 단계를 따로 둔다 |
| 순정 Classic · Sports 걸음을 융합해 성적을 올린 판을 내지 못했다. Gamp3s2 는 11/23 실기 순정 걸음 기록을 AMP 참조로 쓴 판이지만 걸음 꼴 보완에 그쳤다 | 실기 걸음 기록을 판별기 참조로 학습에 넣는 길은 열었다 | 두 걸음을 섞은 참조로 weight · 기간을 나눠 다시 잰다 |
| L5 이상 여러 지형을 넘지 못했다. 평균대 L5 는 GT 15 / 32, 상자 L3 는 앞 판보다 나빠졌고, 12/04 지형을 더 넣은 두 갈래 (2,000 회) 도 구멍 칸에서 정본보다 나빠 채택하지 않았다 | 지형을 넓히면 이미 되던 칸이 무너질 수 있어서 정본과 같은 칸으로 비교해야 했다 | 지형을 넓힐 때 정본 칸 성적을 관문으로 건다 |
| AME-2 를 실기에서 걷게 하지 못했다. student · mapper 는 Jetson 에서 돌았지만 START → AME-2 전환 연결과 실기 보행 검증이 남았다 | teacher · student 를 나눈 구조는 시뮬에서 90.00 % 까지 확인했다 | 모드 관리자에서 전환을 잇고 매달기 시험부터 |
| 실기 계단 내리기에서 m20900 이 앞 저장본 m15500 보다 무겁게 내려왔다 (팀장 오흥재 관찰, 측정 기록 없음) | 시뮬 성적이 나은 판이 실기의 특정 동작에서는 나쁠 수 있다 | 계단 내리기 자세를 시뮬 평가 항목에 넣는다 |

운영에서 되풀이한 실수와 막는 장치 (가짜 입력 시험은 통과했는데 실제 Isaac 첫 실행에서 죽음, 화면용 GPU 에 촬영을 올려 학습이 느려짐 등) 는 [실패 로그](inbox/jay/20261019-design/FAILURE-LOG.md) 에 R · M 번호로 모았습니다.

## 재현

아래 명령은 2026-12-21 이 문서를 쓰며 새 clone 에서 다시 돌렸습니다 (Ubuntu 24.04 · Python 3.12 · CPU). 돌린 결과를 명령마다 적었고, GPU 학습처럼 다시 돌리지 않은 것은 그렇게 적었습니다.

### 1. 받기

```bash
git clone https://github.com/foothold-project/foothold-lab
cd foothold-lab
git lfs install
git lfs pull          # 저장본 (.pt) · 영상 (.mp4) 680 파일은 LFS
```

결과: clone 221 초, 작업 폴더 4.5 GB (그중 LFS 1.8 GB). git-lfs 가 깔려 있으면 clone 이 LFS 파일까지 받아 `git lfs pull` 은 바로 끝났습니다.

### 2. 평가 하네스 시험 (GPU · Isaac 없이)

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install Pillow fonttools
python .github/scripts/run_sim_tests.py sim/eval/tests
```

결과: 479 개를 찾아 417 개가 돌았고 실패 0 · 오류 0, 1.4 초. 건너뛴 62 개는 torch · PyAV · pyarrow 가 없거나 학습 기록이 이 기계에 없는 시험입니다 (스크립트가 이유를 셉니다). `foothold_s2/tests` 는 Isaac Sim 과 torch 가 있어야 합니다. 없는 환경에서는 213 파일이 import 에서 멈춰 이 문서 작성 때 결과를 내지 않았습니다.

### 3. 정본 정책을 받아 한 번 돌리기

```bash
pip install onnxruntime numpy
B=https://github.com/foothold-project/foothold-go2/releases/download/policies-1210
for f in start-F-Gamp3s2-m250_map_on.onnx start-F-Gamp3s2-m250_map_off.onnx start-m20500-contract.json SHA256SUMS.txt; do curl -sSLO "$B/$f"; done
sha256sum -c --ignore-missing SHA256SUMS.txt
python - <<'PY'
import json, numpy as np, onnxruntime as ort
c = json.load(open("start-m20500-contract.json"))
dt = {"tensor(float)": np.float32, "tensor(bool)": np.bool_}
for f in ("start-F-Gamp3s2-m250_map_on.onnx", "start-F-Gamp3s2-m250_map_off.onnx"):
    s = ort.InferenceSession(f, providers=["CPUExecutionProvider"])
    feed = {i.name: np.zeros(c["input_shapes"][i.name], dtype=dt[c["input_types"][i.name]]) for i in s.get_inputs()}
    out = dict(zip([o.name for o in s.get_outputs()], s.run(None, feed)))
    print(f, "action", out["action"].shape)
PY
```

결과: 세 파일 sha256 OK, 두 ONNX 모두 관절 목표 12 개 (`action (1, 12)`) 를 냈고 받기부터 2.6 초 (onnxruntime 1.32.0). 입력은 모두 0 이라 걸음의 옳고 그름은 보지 않습니다. 시험 벡터와 출력을 맞대는 대조는 [foothold-go2 재현](https://github.com/foothold-project/foothold-go2#재현) 에 있습니다. 파일 이름의 `m20500` 은 legacy artifact ID 이고 정책 이름은 START m20900 입니다 (go2 「정책 받기」 절).

### 4. 학습 · 평가 (GPU, 이 문서 작성 때 다시 돌리지 않음)

| 항목 | 값 |
|---|---|
| Isaac Sim | 5.1.0.0 (pip) |
| Isaac Lab | v2.3.2 태그 (`37ddf62`) |
| Python · PyTorch | 3.11 · 2.7.0+cu128 |
| rsl_rl | 3.1.2 |

- MVP 정책: `models/foothold-v2.pt` (iter3000 · sha256 은 [`models/foothold-v2.json`](models/foothold-v2.json)), 학습 설정 원본은 같은 폴더의 `foothold-v2.env.yaml` · `foothold-v2.agent.yaml`. NVIDIA 출발점 정책은 Isaac Lab 폴더에서 `./isaaclab.sh -p scripts/reinforcement_learning/rsl_rl/play.py --task Isaac-Velocity-Rough-Unitree-Go2-Play-v0 --use_pretrained_checkpoint --headless --video --video_length 200` 로 봅니다. 일반화 평가 (학습 밖 지형 16 종) 는 [`sim/eval/`](sim/eval/).
- START: 학습기는 rsl_rl `OnPolicyRunner` 를 물려받아 지각 (깊이 → 높이 지도) 학습을 한 iteration 안에 넣은 [`foothold_s2/runners/start_runner.py`](foothold_s2/runners/start_runner.py), 커리큘럼은 [`foothold_s2/curriculum/`](foothold_s2/curriculum/), 평가는 [`foothold_s2/eval/`](foothold_s2/eval/). 학습은 실험 카드 [`experiments/EX-42.yaml`](experiments/EX-42.yaml) 이 단계 · 부모 저장본 sha · 관문 파일을 정합니다. 카드와 실행 스크립트는 우리 워크스테이션 경로 기준이라 다른 장비에서는 경로 · 장치 칸을 바꿔야 합니다 (장비 예시 [`machines/`](machines/)).
- 학습 속도 참고: MVP 때 RTX 5080 한 장 4,096 환경에서 21,248 ~ 21,385 steps/s, iteration 한 번 4.4 ~ 4.6 초 (2026-08-05 측정).

## 기록이 있는 곳

| 기록 | 무엇 |
|---|---|
| [`docs/research/`](docs/research/) 계보 문서 0 ~ 9 | 단계마다 막힌 것 · 바꾼 것 · 실측 · 진 칸. 위 「실험 계보」 표가 각 문서로 이어집니다 |
| [실험 원장 `decisions.tsv`](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv) | 결정과 실측을 시각과 함께 한 줄씩 (3,299 줄). 계보 문서가 이 판의 행 번호를 근거로 답니다 |
| [이슈 #555](https://github.com/foothold-project/foothold-lab/issues/555) | 2 단계 (START · AME-2 논문 충실 구현) 진행 기록, 댓글 1,285 개 |
| [`experiments/`](experiments/) | 실험 카드 (EX-41 · EX-42 · 틀) |
| [실패 로그](inbox/jay/20261019-design/FAILURE-LOG.md) | 되풀이한 실수와 막는 장치 |
| [최종 보고서 (강화학습 실험 종합 보고서 PDF)](https://foothold-project.vercel.app/assets/deliverables/final-07-rl-experiment-report.pdf) | 12/01 제출본 |
| [최종 발표 덱 (12/10)](https://foothold-project.vercel.app/assets/final-deck-1210/deck.html) · [전체 산출물](https://foothold-project.vercel.app/deliverables.html) | 발표 화면과 제출 문서 |
| [MVP 종합보고서 PDF](https://foothold-project.vercel.app/assets/deliverables/mvp-submission.pdf) · [MVP 발표 덱](https://foothold-project.vercel.app/assets/mvp-deck/index.html) | 9/30 중간 발표 (rsl_rl 기준) |
| [연구 기록 사이트](https://foothold-project.vercel.app) | 이 저장소에서 만들어 [foothold-site](https://github.com/foothold-project/foothold-site) 로 옮겨 냅니다 |

## 폴더 지도

| 폴더 | 무엇 |
|---|---|
| `foothold_s2/` | START · EX-40 ~ 42 학습기 · 커리큘럼 · 보상 · 평가 · 실행 사슬 |
| `sim/` | MVP 학습 설정 (`policy/`) · 지형 (`terrain/`) · 일반화 평가 (`eval/`) · 디지털 트윈 (`twin/`) |
| `experiments/` | 실험 카드 |
| `models/` | MVP 배포 정책 v1 · v2 와 모델 카드 |
| `nav/` | 항법 · 지각 |
| `docs/research/` | 연구 기록 (계보 0 ~ 9 · 종합보고서 · 진단) |
| `docs/` | 협업 규칙 · 결정 기록 · 회의록 · 주간 요약 |
| `deliverables/` | 공식 제출물 원본 (기획 · 중간 · 최종) |
| `inbox/` | 팀원별 작업 기록과 원장 |
| `gallery/` · `machines/` · `tools/` · `web/` | 평가 영상 · 장비 설정 · 문서와 사이트 생성 도구 |

`deliverables/FOOTHOLD_UnitreeGo2_RL_Data_Deliverable/` 의 저장본 (`model_15500.pt` · `model_27000.pt`) 은 11 월 제출 판입니다. 최종 정본은 START m20900 · AME-2 teacher m30001 입니다. README 그림의 생성기는 [`docs/media/src/readme_figs.py`](docs/media/src/readme_figs.py) 입니다.

## 팀

| 이름 | 포지션 | 맡은 일 |
|---|---|---|
| 오흥재 (팀장) | Physical AI Robotics Lead | 팀 총괄 · START 보행 정책 학습 · 실기 Go2 X 통합 |
| 임석헌 | Robot Learning Engineer | AME-2 사족보행 이식 · 험지 정책 학습 |
| 오현민 | Robot Operations Engineer | 로봇 관제 · 연결 · 앱 시뮬 통합 시스템 개발 |
| 이민우 | Autonomous Navigation Engineer | 라이다 기반 자율 주행 (Point-LIO · SLAM · Nav2 · A*) |

역할 근거는 [팀 구성 문서](deliverables/final/team-roles.md) 입니다.

| 저장소 | 하는 일 |
|---|---|
| [foothold-go2](https://github.com/foothold-project/foothold-go2) | 실기 이식 계약과 정책 묶음 (처음 읽을 곳) |
| **foothold-lab** (여기) | 학습 · 실험 · 연구 기록 |
| [foothold-app](https://github.com/foothold-project/foothold-app) | 관제 웹 · 관제 서버 · Jetson 에이전트 |
| [foothold-site](https://github.com/foothold-project/foothold-site) | 공개 연구 기록 사이트 |

## 감사

- [Isaac Lab](https://github.com/isaac-sim/IsaacLab) · [rsl_rl](https://github.com/leggedrobotics/rsl_rl): 학습 틀과 출발점 정책
- START · AME-2 · HiPAN 논문 저자들, 그리고 [ame2_minimal](https://github.com/leggedrobotics/ame2_minimal) 공개 코드
- [Unitree Robotics](https://github.com/unitreerobotics): Go2 모델과 SDK
- 인공지능사관학교 7 기 운영진과 멘토
