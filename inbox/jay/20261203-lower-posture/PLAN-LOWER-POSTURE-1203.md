분류: 실험 준비 · 하위 후보 1 자세 명령 (몸 높이 · roll) 이어 학습 (경로 A)
작성: Claude 세션 (오흥재 지시, task_26cacfdd87a9)
근거: 팀장 12/03 03:06 · lead 03:11 · 03:34 (경로 A 승인) · DECISION-0306.md · B-LOWER-POSTURE.md (11/21) · 원장 3a06f0724 · 7641d99ae · b6c52894b · 32b689657 (11/22 자세 하위 세 판) · CURRICULUM-GATES v0.17c E6a · E6b · C8a~C8c 행 · go2.urdf 218~345 행 · mai 04:06 (C8b 천장 · Pod 한 명령, task_59dc5314b12a)
요지: 11/22 자세 코드 여덟 커밋을 후보 1 학습 코드 cc664bc26 위로 옮기고, 자세 명령이 관절 기본 자세를 움직이는 「망 밖 기본 자세」 (EX42_POSTURE_BASE_POSE) 를 더했다. 기구학으로는 명령 높이 0.10~0.34 m 를 1e-6 m 안에서 따른다. 학습 · Kit 기동은 아직 없다.
상태: CPU 시험 통과 · Kit 스모크 전 · GPU · RunPod 미사용 · 가지 feat/lower-posture-1203

# 하위 후보 1 자세 명령 이어 학습 준비 · 12/03

## 1. 11/22 실패와 무엇이 다른가

11/22 의 세 판 (rx2pf2 · rx2ps · rx2ps2) 은 자세를 「망이 입력 두 칸 (actor 96:98) 을 보고 스스로 배우는 것」 에만 맡겼다. 보상 폭은 고쳐서 신호는 생겼지만 (높이 추종 보상 0.016 → 0.45, 원장 a3f3a5ac3), 모든 EX-41 저장본에서 그 두 칸의 첫 층 가중치가 정확히 0 이라 출발점에서 기울기가 거의 없었다. Adam 이 신호 방향을 뒤집었고, 무작위로 깨운 열도 뒤 층이 걸러 내 행동 차가 0.007 · slope 0.001 에 그쳤다 (원장 32b689657). 이번에는 자세 명령이 망 밖에서 먼저 몸을 움직인다. 행동 목표가 「기본 자세 + 0.25 × 행동」 인데, 그 기본 자세를 명령 높이 · roll 에 맞는 관절 각도 (Go2 다리 역기구학) 로 바꾼다. 그러면 망이 96:98 을 하나도 안 써도 몸은 이미 명령 높이 근처에 있고, 망이 배울 일은 「낮아진 기본 자세 위에서 넘어지지 않고 걷기」 와 남은 오차 보정이다. 이 일은 지금 망이 이미 쓰는 관측 (관절 위치 · 중력 방향) 만으로 배울 수 있다. 관측의 관절 위치는 여전히 원래 기본 자세 기준이라, 몸이 낮아진 것이 관측에 바로 드러난다. 자세 명령 0 인 env 는 보정이 정확히 0 이라 지금 걸음과 바이트가 같다.

## 2. 예전 E6a · E6b 에 있던 것

| 단계 | 범위 | 보상 | 관문 | 코드 |
|---|---|---|---|---|
| E6a (CG v0.17c) | 경계 셋 고정: ① Δh [−0.06, +0.04] m ② Δh [−0.22, +0.08] m ③ roll [−1, 1] rad · 자세 명령 env 20 % | HiPAN Table III 높이 exp(−\|h_c − h_B\|/0.0025) w 0.2 · roll exp(−\|θ_c − θ\|/0.05) w 0.2 | 경계마다 높이 추종 오차 ≤ 0.02 m (①②) · roll ≤ 0.05 rad (③) 두 창 + 유지표 · 250~1,000 회 + 500 | plan 행만 있고 연결 없음 (ex42-prep.yaml:1503) |
| C8a~C8c (CG 보존 절) | 절대 높이 C8a U[0.28, 0.34] → C8b U[0.1, 0.4] → C8c roll | 같음 | 구간마다 중앙 오차 ≤ 0.02 m · 기울기 ≥ 0.8 · 계단 응답 1 s · C8b 낮은 통로 통과 ≥ 0.9 | 없음 |
| E6b | high_ledge 0.3 → 0.45 → 0.6 · crawl 여유 0.3 → 0.25 m · wall (치수 미정) | 지형 단계 | 세 종류 대표 레벨 두 창 | 지형 생성 hipan_posture.py 만 (학습 등록 없음) |
| 11/21~22 구현 | EX42_POSTURE (원문 범위 h 0.1~0.4 · roll ±1) · 띠 커리큘럼 · σ 넓게 시작 · 자세 env 벌 가림 · 입력 열 학습률 배수 · 열 초기화 | Table III, σ 0.10 m · 0.5 rad 에서 원문 값까지 절반씩 | 원장 06:26 줄: +250 에 slope_h · slope_roll 둘 다 0.5 위 = 따라감 · 0.2 아래 = 실패 | origin/feature/opus-code-e2-posture-sigma-1122 (이번에 옮김) |

## 3. 이 가지에 있는 것 (feat/lower-posture-1203, 바탕 cc664bc26)

- 옮긴 11/22 커밋 여덟 (cherry-pick -x): e17e832b3 · 5a64ac21d · 33188503a · f64c124d1 · 897f2966e · 69b372ab8 · 1148fb6b7 · add295dbd. 충돌 둘 (ex42_segment_adjust.py 등록 줄 · start_runner.py 시작 직후 블록) 은 양쪽 줄을 모두 살렸다.
- 새 `foothold_s2/commands/posture_base_pose.py`: 망 밖 기본 자세. EX42_POSTURE_BASE_POSE=1 (EX42_POSTURE=1 필요) 일 때 자세 관측 함수가 매 스텝 행동 항의 기본 자세 (`_offset`) 를 「원래 기본 자세 + 역기구학 보정」 으로 바꾼다. 다리마다 기본 발 x 를 그대로 두고 발 깊이를 dh ± 0.142 · sin(roll) 만큼 바꿔 두 마디 다리를 풀고 (종아리 URDF 한계 안), 엉덩이 옆 관절은 −roll.
- `ex42_posture.set_external` 과 `nav/lower_adapter.apply_command`: HiPAN 상위가 낸 [dh, roll] 이 하위 env 관측과 기본 자세에 닿는다. 전에는 apply_command 가 자세 두 칸을 확인만 하고 버렸다.
- `lower_adapter.POSE_STAGES` 에 `P1-posture` 를 더했다. 이 단계 통과 영수증 (단계 id · 저장본 sha · passed) 이 있는 저장본만 자세 스위치가 켜진다.
- start_runner 의 0 확인은 EX42_POSTURE=1 일 때만 「유한 · 범위 안」 확인으로 바뀐다 (11/22 커밋 그대로). 꺼짐이면 옛 0 확인.

## 4. 망 밖 보정만으로 몸이 명령 높이로 가는가 (기구학 · CPU)

기본 자세 hip ±0.1 · thigh 앞 0.8 뒤 1.0 · calf −1.5, 네 발 평지 접지, 발 구 반지름 0.022 m. 기구학 기본 높이 0.3287 m. H0 0.31 (코드 기본값) 으로 명령을 dh 로 바꿔 넣은 값.

| 명령 절대 높이 (m) | dh | 보정 뒤 기구학 높이 | 기본 높이 + dh | 종아리 최소 (rad) |
|---|---|---|---|---|
| 0.10 | −0.21 | 0.119 | 0.119 | −2.66 |
| 0.20 | −0.11 | 0.219 | 0.219 | −2.15 |
| 0.26 | −0.05 | 0.279 | 0.279 | −1.82 |
| 0.29 | −0.02 | 0.309 | 0.309 | −1.63 |
| 0.34 | +0.03 | 0.359 | 0.359 | −1.29 |
| 0.40 | +0.09 | 0.407 | 0.419 | −0.84 (한계) |

- 높이 변화는 dh 를 그대로 따른다 (시험: dh −0.12 ~ +0.05 에서 오차 1e-6 m 안). 끝 0.40 은 종아리 한계 −0.84 에 막혀 0.012 m 모자란다.
- 기구학 기본 높이 0.329 와 코드 H0 0.31 이 0.019 m 다르다. 보상 목표는 H0 + dh, 보정은 기본 높이 + dh 라서 이 차이만큼 보상과 보정이 어긋난다. 그래서 기동 전에 H0 를 「자세 0 평지에서 실제로 선 높이」 로 맞춘다 (`EX42_POSTURE_H0`). 이 값은 아직 재지 않았다. PD 처짐이 있어 0.329 보다 낮을 것으로 본다 (추정).
- roll 0.2 rad 에서 왼쪽 다리가 길어지고 엉덩이 옆 관절이 −0.2 가 된다 (시험).
- 이것은 정적 기구학이다. 걷는 중 실제 높이, 낮은 자세의 넘어짐은 Kit 에서만 잴 수 있다 (미확인).

## 5. 기동 설정 (경계마다 한 축 · C8a → C8b → C8c)

부모: start-F-Gamp3s2-m250 raw (sha 3a5f4670d03a3f1e7f61eb5c9c6e58f92cb620599b8dbdc30ab2b384766b094e). 학습 진입은 후보 1 과 같은 train_start.py · E2 계열 줄에 아래 env 를 더한다 (E2_launch_FGamp3s2 의 인자 그대로).

| 구간 | 회 | env |
|---|---|---|
| 공통 | | EX42_POSTURE=1 · EX42_POSTURE_BASE_POSE=1 · EX42_POSTURE_SIGMA_ANNEAL=1 · EX42_POSTURE_PEN_MASK=1 · EX42_POSTURE_H0=auto (C8a 첫 10 회에 실측, 12/03 추가) · C8b 부터는 그 숫자 · EX42_POSTURE_COL_INIT=1 · EX42_POSTURE_COL_LR 끔 (rx2ps2 에서 배수 5 가 KL 을 키워 학습률이 떨어졌다) |
| C8a | 0~250 | EX42_POSTURE_H_RANGE=0.28,0.34 · EX42_POSTURE_ROLL_RANGE=0,0 |
| C8b | 250~500 | EX42_POSTURE_H_RANGE=0.10,0.40 · ROLL 0,0 · EX42_POSTURE_CEILING=1 (낮은 천장 상자, 11 절 첫 줄) |
| C8c | 500~750 | EX42_POSTURE_ROLL_RANGE=-0.3,0.3 (그 뒤 ±1.0 은 결과 보고 정함) |

HiPAN 평가 방의 낮은 상자는 아래 여유 0.28~0.46 m 다. 몸통 윗면이 기준점 위 0.057 m 이고 여유를 0.05 m 둔다 (CG C8b 식). 그러면 명령 높이 0.17~0.35 m 가 필요하다. 그래서 C8b 까지 가야 HiPAN 에 쓸 수 있다.

## 6. 판정 줄 (결과 보기 전 고정)

경계 (250 회) 마다 멈춤 · 평가 · 이어 가기, EX-42 와 같다.

| 칸 | 따라감 (PASS) | 실패 | 근거 |
|---|---|---|---|
| 높이 추종 | EX42_POSTURE_CHECK slope_h ≥ 0.8 · 높이 중앙 오차 ≤ 0.02 m (C8a · C8b) | slope_h < 0.2 | CG C8a · 원장 06:26 |
| 첫 50 회 조기 신호 | slope_h ≥ 0.5 (망 밖 보정이 있으므로 첫 점검부터 높아야 한다) | slope_h < 0.2 면 보정 연결 · H0 를 먼저 의심 (학습 멈춤 · 원 로그 확인) | 이번 가정 |
| roll (C8c) | slope_roll ≥ 0.8 · 중앙 오차 ≤ 0.05 rad | slope_roll < 0.2 | CG E6a ③ |
| 지킬 칸 | 자세 명령 0 에서 후보 1 의 지킬 칸 (P1 평가 칸: 느린 전진 · 옆 · yaw · 지형 종류 × GT · PRED) 이 모두 부모 대비 하락 −5 (점수 점, 64 env 기준) 안 | 한 칸이라도 −5 넘게 하락하면 그 구간 저장본은 채택하지 않고 직전 저장본으로 돌아가 원인 확인 | 팀장 · lead 03:28 지시 |
| 넘어짐 | 자세 명령 env 의 평지 넘어짐 ≤ 3 % | 넘으면 C8b 로 넓히지 않음 | 이번 가정 |
| Pod 첫 10~20 분 (스모크) | 10 절 표 | 10 절 표 | mai 04:06 |

## 7. HiPAN 상위가 자세 명령을 내기 위해 바꿀 곳 (HiPAN 학습 사본 local_1202/train-src 기준)

| 자리 | 지금 | 바꿀 것 |
|---|---|---|
| 상위 출력 칸 | hl_ppo_cfg.ACTION_DIM 3 · hl_student action_dim 3 | 5 칸 [vx vy wz dh roll]: c52e9c2c3 (origin/feature/opus-code-hipan-fidelity-1121, HIPAN_POSE_ACTIONS · pose_actions.py · teacher_obs c_prev 5 · 보상 5 열) 를 사본에 옮긴다. 사본에는 아직 없다 |
| 하위 영수증 | lower_adapter 가 E6a 영수증만 앎 | 이 가지에서 P1-posture 추가 · 통과 저장본의 영수증 json 을 nav_env_cfg.make 의 pose_receipt 로 넘김 (지금 None) |
| 명령 전달 | apply_command 가 자세 두 칸을 버림 | 이 가지에서 고침 (set_external) · 사본의 lower_adapter.py 도 같게 |
| 하위 관측 | ex41_eval_loader 가 자세 칸 0 생산자만 받음 (첫 관측 0 검사) | 자세 켬 저장본이면 posture_command_obs 를 붙이고 EX42_POSTURE=1 · EX42_POSTURE_BASE_POSE=1 로 하위 env 를 만듦 (ex41_eval_loader · nav_env_cfg.make) |
| 경로 계획 | grade_map.make_grade_map(pose_active) 가 crawl_clearance_m 0.3 이상만 「숙여 통과」 · room_generator.free_mask 는 여유 < 0.5 를 막힘으로 | pose_active 로 등급 지도를 만들고 crawl_clearance_m 를 0.28 로 (평가 방 상자 0.28~0.46 전부 통과 칸) · 과제표는 자세 켬 경로로 다시 (bench_tasks_stand 는 자세 없는 표) |
| 높이 명령의 출처 | 없음 | 상위가 dh 를 배우게 둘지, 경로 계획의 머리 위 여유에서 dh = 여유 − 0.057 − 0.05 − H0 를 정해 넣을지 정함 (팀장 · lead 논의) |
| 학습 방 | 낮은 상자 방마다 1~6 개 | 방마다 20~30 개 · 아래 여유 0.28~0.46 m (DECISION-0306) |
| 상위 보상 r4 · r5 · r6 | 3 열 | 5 열 (c52e9c2c3 의 rewards_hl pose_active) |

## 8. 배포 쪽 (ONNX 밖 보정 자리)

관절 목표 = 기본 자세 + 0.25 × 행동 은 이미 ONNX 밖이다. 자세를 켠 저장본을 내보낼 때 바꿀 곳:

| 자리 | 바꿀 것 |
|---|---|
| ONNX 입력 | 지금은 자세 두 칸을 그래프 안 0 으로 고정 (make_start_app_bundle.py:308~317 · make_canon3_app_bundle.py:372~387) → pose_cmd 를 ONNX 입력 [dh, roll] 으로 꺼냄 · contract.json pose_cmd 칸을 「입력」 으로 |
| 행동 처리 (ONNX 밖) | 목표 = default + posture_base_pose.base_pose_offset(default, dh, roll) + 0.25 × 행동. 같은 함수를 numpy 로 옮겨 앱 실행기 · Jetson 노드 (foothold-go2) · deploy/DESIGN-policy-node.md 56~57 행에 |
| 관측 | 바꾸지 않음: 관절 위치 관측은 원래 기본 자세 기준 (s1_env_cfg joint_pos_rel · deploy/obs.py 37 행) 이다 |
| 안전 | deploy/safety.py 관절 범위에 종아리 −2.72 한계 · 낮은 자세에서 몸 높이 하한 · roll 상한을 더함 |
| 시험 벡터 | 자세 0 · dh −0.1 · roll 0.2 세 벡터로 시뮬 기록과 ONNX 밖 처리 대조 (checkPolicyVectors 꼴) |

## 9. 예상 회차 · 시간 (4090 한 장)

- 실측 근거: 후보 1 을 만든 E2 실행 (RTX 5080 · 3,072 env) 은 250 회 평균 23.6 초/회 (e2_launch_125757.log). 4090 은 비슷하거나 조금 빠를 것으로 본다 (추정, 4090 에서 이 env 는 재지 않음).
- C8a 250 회 약 1.6 시간 · C8b 250 회 약 1.6 시간 · C8c 250 회 약 1.6 시간. 경계 평가 (P1 지킬 칸 · 회당 약 15~25 분, 추정) 를 더하면 750 회에 약 5.5~6 시간. 연장 (+250) 이 한 번 들면 약 7.5 시간.
- Kit 스모크 (실제 기동 · 첫 update · 시작 줄 셋 확인) 30 분이 학습 앞에 필요하다.
- 일요일 판단: 오늘 (목) 안에 스모크 · C8a 를 시작하면 금요일 오전에 C8b 까지 끝난다 (추정). 상위 재학습은 7 절 고칠 곳 (c52e9c2c3 옮김 · 하위 관측 연결 · 등급 지도) 이 반나절이고, 그 뒤 1~2 일이다. 그래서 하위가 C8a 첫 점검에서 따라가면 일요일 안에 상위 결과를 볼 수 있다. C8a 에서 slope 0.5 를 못 넘으면 일요일 안 완성은 어렵다.

## 10. Pod 한 명령 (4090 x1 · lead-lx 가 띄움 · 12/03 04:06 지시)

묶음 env 는 rx2ps2_pod env 를 바탕으로 한다. EX42_POSTURE* 와 EX42_SOURCE_REF 줄을 이 폴더의 `c8a-posture.env` 로 바꾸고, 부모 두 줄을 Gamp3s2 m250 (EX-42-B-E2_20261126_125758/manifest.json · model_250.pt) 로 바꾼다. C8a 를 따로 띄우지 않는다. 같은 실행의 첫 10~20 분이 스모크이고, 통과하면 그대로 C8a 가 된다.

```
bash /home/jay/mai/tmp/sonnet-code-lx/make_ex42_pod_bundle.sh lp1203_c8a <기동 사본 (feat/lower-posture-1203 HEAD)> origin/feat/lower-posture-1203 <위 env> <Gamp3s2 E2 draft 인자 파일>
python3 /home/jay/mai/tmp/sonnet-code-lx/runpod_ex42_ssh.py --bundle <묶음 tar> --name lp1203_c8a --gpus 1 --boundary 250 --max-hours 3 --print   # 먼저 확인
systemd-run --user --slice=work.slice --scope -- python3 /home/jay/mai/tmp/sonnet-code-lx/runpod_ex42_ssh.py --bundle <묶음 tar> --name lp1203_c8a --gpus 1 --boundary 250 --max-hours 3 --execute
```

- 상한: 4090 x1 · `--max-hours 3` (0.89 USD/h 로 약 2.7 USD). 근거: 250 회 × 23.6 초 = 1.6 시간 (5080 실측) + 설치 · 기동 · H0 10 회 0.5 시간. 경계 250 에서 멈추고 Pod 를 지운다.
- `--smoke-pattern` 은 쓰지 않는다. 그 인자는 줄이 나오면 학습을 끄기 때문이다. 스모크 실패는 코드가 Traceback 으로 멈추게 했다.

| 시각 (기동 뒤) | 볼 줄 (train.log) | 통과 | 멈춤 (Pod 지움) |
|---|---|---|---|
| ~5 분 | Traceback · Error | 0 개 | 1 개라도 (Isaac 은 예외 뒤에도 종료 0 이므로 로그로 본다) |
| ~5 분 | 시작 줄 `EX42_POSTURE where=start` · `EX42_POSTURE_BASE_POSE where=start` | 둘 다 있음 · BASE_POSE 줄 default_height_m 0.32~0.34 | 없음 |
| ~10 분 | 첫 update 회당 시간 | ≤ 40 초 | > 60 초 (지연 경로 · CPU 병목 의심) |
| ~15 분 | `EX42_POSTURE_H0_MEASURED` json | h0 0.25~0.40 · samples ≥ 500 · nearest_of 기록 | 줄 없음 또는 smoke FAIL |
| ~20 분 (H0 뒤 첫 몇 회) | 자세 env 넘어짐 · Mean episode length | 부모 대비 크게 줄지 않음 | 판 길이가 절반 밑 |
| 50 회 | `EX42_POSTURE_CHECK` slope_h | ≥ 0.5 (6 절 조기 신호) | < 0.2 면 멈추고 원 로그 확인 |
| 250 회 (경계) | 6 절 판정 줄 · 지킬 칸 −5 | 6 절 | 6 절 |

- C8b 는 C8a 경계가 통과한 뒤에 띄운다. `c8b-posture.env` 의 줄을 더하고, H0 에는 C8a 에서 잰 숫자를 넣는다. auto 를 다시 쓰지 않는다. 부모는 C8a model_250 이다.
- 로컬 GPU 두 장은 쓰지 않는다 (mai 04:06: lead 영상 렌더 중).

## 11. 안 한 것 · 남은 위험

- 낮은 천장 상자는 12/03 04:06 지시로 만들었다 (foothold_s2/commands/posture_ceiling.py · EX42_POSTURE_CEILING). env 마다 몸만 닿는 kinematic 상자 하나를 /World/ground 밖 prim 에 둔다. 지도 · 발 스캔 · depth 는 /World/ground 만 쏘므로 상자를 보지 않는다 (Q12). 새 판의 자세 명령 env 가운데 절반 (FRACTION 0.5) 이 상자를 받는다. 상자는 몸 앞 1.1~2.0 m 에 놓고, 아랫면 = 바닥 + 명령 높이 + 0.08~0.14 m 다. 판 중간에 명령이 바뀌면 상자를 치운다 (로봇 위로 옮기지 않는다). CPU 시험만 했고 Kit 에서 상자가 실제로 몸에 닿는지는 미확인이다 (C8b 첫 update 의 `EX42_POSTURE_CEILING first_place` 줄과 넘어짐으로 본다). 상자를 보는 센서가 없으므로 정책은 명령 높이로만 통과한다. 이것은 HiPAN 이 위 계층에서 높이를 주는 방식과 같다.
- Kit 에서 한 번도 돌리지 않았다. 행동 항 `_offset` 을 매 스텝 바꾸는 방식은 DelayedJointPositionAction 의 지연 · 정지 유지 경로 (`_prev` · `_hold_target`) 와 같이 쓴다. 이 두 경로의 상호작용은 Kit 스모크에서 확인해야 한다.
- H0 는 C8a 첫 10 회에 학습 안에서 잰다 (EX42_POSTURE_H0=auto · posture_h0_auto.py). 그동안 자세 명령은 모든 env 에서 0 이고 높이 보상도 0 이다. 50 스텝이 지난 env 에서 24 스텝마다 body_height 를 모아 중앙값 (1 mm) 을 H0 로 둔다. 표본이 500 개보다 적거나 값이 0.25~0.40 밖이면 RuntimeError 로 멈춘다 (smoke FAIL). 이 10 회는 지킬 칸 학습으로 남는다.
- 지연 · 정지 유지 경로 (delayed_action.py) 는 코드로만 확인했다. `_prev` 는 직전 processed_actions (그때의 `_offset` 포함) 이고 `_hold_target` 은 직전에 적용한 목표다. 그래서 자세 보정이 바뀌어도 지연 · 정지 동안에는 옛 자세가 한두 스텝 유지된다. 실제 지연과 같은 뜻이므로 고치지 않았다. Kit 에서는 스모크 표의 회당 시간과 넘어짐으로 본다.
- 자세 env 의 무거운 벌 (hip L1 · thigh_calf L1) 은 11/22 값으로 낮춘다 (PEN_MASK). 망 밖 보정으로 낮아진 자세에서 joint_deviation (−0.01) 은 그대로 남는다. 이 벌이 보정과 반대로 당기는지는 첫 점검의 벌 평균으로 본다.
- 평가 스크립트는 만들지 않았다 (coordinator 03:30 지시: 11/21 조사에서 자세 칸 가중치 0 이 이미 확인됨).
