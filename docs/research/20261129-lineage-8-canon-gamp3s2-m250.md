<!-- 승격: 2026-11-29 · 원본 inbox/jay/20261104-ex41-restart/CANON-ADOPTION-1129.md (analyst-lx 초안 · 121aee668) · 원장 링크는 e7a74b333 고정 · 승격 lead-lx (오흥재 지시) · 이슈 #555 -->
# [계보 8] 정본 채택 · Gamp3s2 m250 raw (누적 20,900 회)

> 분류: 리서치
> 작성: Claude 세션 (오흥재 지시, lead-lx) · 2026-11-29 22:47
> 근거: analyst-lx 초안 (11/29 17:02 · 121aee668) · 원장 `inbox/jay/20261104-ex41-restart/decisions.tsv` 의 결정·실측 기록만 사용 · 각 표에 행 번호와 원장 시각 표시
> 요지: Gamp3s2 m250 raw를 후속 보완과 앱 적용의 기준으로 채택하되, 미달한 보행·지형·항법 성적은 그대로 남긴다.
> 상태: 검토중 (채택 결정은 팀장 11/29 05:56 확정 · 숫자는 원장 옮김 · 재측정 안 함)
> 판: v1.0
> 입구: result
> 연재: m250 (E2b → Gamp3s2)
> 연재 제목: 정본 채택 · Gamp3s2
> 연재 설명: 왜 골랐나 · 알려진 약점 · 다음 보완

팀장은 후보 1을 정본으로 골랐다. 이 문서에서 정본은 앞으로 비교하고 보완할 기준 저장본을 뜻한다. 모든 목표를 통과했다는 뜻은 아니다. 아래 수치는 원장에 적힌 실측 기록을 옮긴 것이며, 이번 문서 작성 중 재측정하지 않았다. [3257행 · 11/29 05:56](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3257)

## 채택 대상과 계보

| 항목 | 채택 내용 | 근거 행 · 시각 |
|---|---|---|
| 저장본 | **후보 1 · Gamp3s2 m250 raw**. EMA 정책 저장본으로 바꿔 읽지 않는다. | [3257 · 11/29 05:56](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3257) |
| 식별 해시 | `3a5f4670d03a` · 원장에 적힌 SHA 앞부분 | [3257 · 11/29 05:56](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3257) |
| 누적 학습량 | **20,900회 = E2b 20,650회 + 250회** | [3257 · 11/29 05:56](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3257) |
| 앱 적용 대상 | `app_freeze_F_1126/start-F-Gamp3s2-m250-app` · 보정값 `b=0.009` · `_b010` 묶음과 구분 | [3257 · 11/29 05:56](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3257) |
| 지도 켬·끔 묶음 | `map_on` 해시 `b1437db3f03f` · `map_off` 해시 `d2b1c4ed775d` | [3257 · 11/29 05:56](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3257) |
| 적용 상태 | 실행기·앱 ONNX 반영 **지시**가 확인된다. 11/29 17:03 lead 재측: 앱 시뮬 8830 은 아직 start-m15500 (map_on `df91c2d772c7`) · 교체 시험 중 (약 18:00 반영 예정) · Jetson 은 방전으로 미확인. | [3257 · 11/29 05:56](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3257) · lead 17:03 sha256 |

**축약 계보: c3 m15500 → E2 계열의 중간 학습 → E2b m250 → Gamp3s2 m250 raw.** 첫 저장본에서 마지막 저장본까지 한 번에 이어 배웠다는 뜻은 아니다.

| 계보의 자리 | 식별과 이어짐 | 근거 행 · 시각 |
|---|---|---|
| 기존 정본 c3 | m15500 · `13caeb4ae52d`. E1F m250과 같은 저장본이며, 새 E2의 출발 부모로 기록됐다. | [1464 · 11/20 17:08](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L1464), [3089 · 11/27 01:05](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3089) |
| 지형 학습 뒤 E2b | m250 · raw `aca7962b430b` · EMA `a0d77feee303`. 누적 20,650회로 기록됐다. 두 해시는 서로 다른 저장본이다. | [2726 · 11/24 02:56](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L2726), [2873 · 11/25 18:48](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L2873) |
| 채택 후보 1 | E2b m250을 부모로 하는 Gamp3s2 재실험. 학습 시드 43으로 시작했고, 최종 채택 대상은 m250 raw이다. | [3003 · 11/26 12:34](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3003), [3006 · 11/26 13:01](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3006), [3257 · 11/29 05:56](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3257) |
| 계보 확인 범위 | 위 주요 저장본은 원장으로 식별했다. 생략한 중간 실행들의 모든 직접 부모 해시 연결은 이 초안에서 미확인이다. | [1464 · 11/20 17:08](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L1464), [2726 · 11/24 02:56](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L2726), [3003 · 11/26 12:34](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3003) |

## 왜 골랐나: 다섯 축과 지킬 능력

표의 `s4`는 비교 후보이다. 정답 지도는 GT, 복원 지도는 PRED, 지도 끔은 몸감각만 쓰는 경우이다. `roll rms`는 **몸의 좌우 회전 각속도**의 크기이지 몸이 기운 각도 자체가 아니다. [3106행 · 11/27 11:51](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3106), [3228행 · 11/29 01:0x](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3228)

| 검토 축 | 원장에 적힌 비교 결과 | 채택에 반영할 뜻 | 근거 행 · 시각 |
|---|---|---|---|
| 저속 걸음·몸 흔들림 | E2b → 후보 1의 roll rms: 저속 **0.312 → 0.249**, 옆 **0.382 → 0.312**, 회전 **0.331 → 0.291** | E2b에서 커졌던 흔들림을 줄였다. 다만 최초 목표값은 아직 못 넘었다. | [3039 · 11/26 16:34](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3039) |
| 빠른 걸음·회전 | 후보 1은 전진 1.2와 옆걸음에서 유리했다. 반대로 빠른 제자리 회전 1.5·2.0과 후진 0.5는 s4가 유리했다. | 모든 명령에서 후보 1이 우세한 것은 아니다. | [3100 · 11/27 10:13](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3100), [3109 · 11/27 12:56](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3109) |
| 지형을 걸어 지나가기 | 끊김 없는 걷기 생존 비교에서 **일곱 칸 중 후보 1이 높은 칸 다섯, s4가 높은 칸 하나, 같은 칸 하나**. 후보 1은 평균대 L2·L3·L4와 상자 L4·L5, s4는 상자 L3에서 높았다. | 지형 보행의 다수 칸이 선택 근거다. 상자 L3 약점은 함께 남긴다. | [3135 · 11/27 21:34](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3135), [3139 · 11/27 22:55](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3139) |
| 외부 밀기 버티기 | 등록한 ‘버틴 최대 단’ 판정은 같음. 별도 기록인 3.0단 생존 합은 서기 **612 대 541 /768**, 걷기 **706 대 586 /768**로 후보 1이 높았다. | 센 밀기에서 생존 이점이 있다. 이것을 최대 단 판정의 통과 차이로 바꾸지 않는다. | [3098 · 11/27 09:51](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3098), [3105 · 11/27 10:32](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3105) |
| 명령 전환 | 속도 올림·내림·멈춤은 같음. 출발 반응은 해당 시험으로 판정하지 않았다. | 전환 능력이 더 좋다는 근거로 쓰지 않는다. | [3099 · 11/27 09:53](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3099), [3100 · 11/27 10:13](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3100) |

후보 간 차이는 같은 장치·시드의 짝으로 비교했다. 결과 전 기준은 추종 비 차 **0.03 초과**, roll rms 차 **0.010 초과**, 전환 뒤 roll 최대 차 **1도 초과** 등이며, 두 시드의 방향이 같아야 했다. 지도 끔도 별도로 비교했고, 첫 보행 기준과 유지 기준을 이 비교로 완화하지 않았다. 이는 후보 간 차이를 읽는 기준이며, 모든 능력의 절대 합격선은 아니다. [3098행 · 11/27 09:51](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3098), [3106행 · 11/27 11:51](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3106)

| 따로 지킬 능력 | 확인된 것 | 남는 제한 | 근거 행 · 시각 |
|---|---|---|---|
| 기본 명령 | P1 유지표와 명령 13칸의 GT·PRED가 PASS | 평균대 L5 FAIL까지 통과했다는 뜻은 아니다. | [3024 · 11/26 15:03](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3024), [3039 · 11/26 16:34](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3039) |
| 지형 유지 | 256대 끝 생존 비교에서 후보 1은 14칸 같음, **상자 L3는 두 지도 모두 나빠짐**. E2b → 후보 1: GT **238 → 175**, PRED **244 → 183** | 당시 감소 허용선 −40을 넘는 약점이다. 유지표 전체 PASS라고 쓰지 않는다. | [3092 · 11/27 03:00](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3092) |
| 지도별 차이 | 복원 지도 13칸은 정답 지도 대비 ‘유지’. 지도 끔에서는 후보 1의 일부 전진·옆걸음 이점이 사라졌다. | 지도를 끈 경우까지 같은 성능이라고 일반화하지 않는다. | [3109 · 11/27 12:56](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3109) |
| 뒤의 속도별 대조 | 상자 L4, 명령 0.55에서 후보 1 대 s4 생존: GT **376 대 348 /384**, PRED **366 대 336 /384** | ‘속도를 올릴수록 항상 후보 1이 좋다’는 주장은 철회됐다. 속도 교차점 설명은 PRED에만 해당한다. | [3227 · 11/29 01:0x](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3227), [3244 · 11/29 03:0x](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3244) |

이 비교 뒤 원장의 권고는 후보 1로 돌아왔고, 최종 선택은 팀장의 채택 결정으로 확정됐다. 상자 L3와 평균대 정지의 약점을 지운 자동 합격이 아니다. [3139행 · 11/27 22:55](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3139), [3227행 · 11/29 01:0x](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3227), [3257행 · 11/29 05:56](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3257)

## 알려진 약점

| 약점 | 원장 수치·판정 | 쉬운 풀이와 범위 | 근거 행 · 시각 |
|---|---|---|---|
| 저속 몸 흔들림 | 첫 기준 **0.237**보다 후보 1 **0.249**가 큼 | E2b보다는 줄었지만 되찾으려던 수준에는 못 미쳤다. | [3039 · 11/26 16:34](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3039) |
| 발 들림 부족 | 후보 1의 발 높이 **0.049 · 0.027 · 0.038 · 0.028**. 보완의 목표 띠는 **0.05~0.07** | 발을 충분히 드는 문제는 남았다. 첫 표와 후속 시드 표를 섞지 않는다. 발 이름 대응·단위는 이 수치가 적힌 행만으로 미확인이다. | [3039 · 11/26 16:34](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3039), [3054 · 11/26 18:57](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3054), [3268 · 11/29 11:39](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3268) |
| 느린 옆 +0.1 추종 | PRED·관측 잡음 켬에서 후보 1 추종 비 **0.460**, 잡음 끔에서는 **0.074** | 잡음이 있어도 요구한 속도에 크게 못 미친다. 잡음이 작은 실기에서 더 약해질 가능성은 가설이다. | [3253 · 11/29 04:5x](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3253), [3254 · 11/29 05:12](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3254) |
| 평균대 L5 | 전진 1.0 끝 생존 GT **15/32**, PRED **14/32**, 기준 **30**으로 FAIL. 지도 끔 **6/32**는 기록용 | 같은 평균대라도 다른 속도·시간으로 잰 좋은 결과가 이 실패를 대신하지 않는다. | [3024 · 11/26 15:03](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3024) |
| 좁은 평균대 위 정지 | 평균대 L4 후보 1의 생존: 걷기 **103/128 → 정지만 36/128 → 끊김 규칙 34/128** | 정지 자체가 어려웠다. 규칙 적용 뒤 추가 감소가 작다는 이유로 보호됐다고 읽으면 안 된다. | [3139 · 11/27 22:55](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3139) |
| HiPAN 하위 교체 | 같은 상위·같은 b=0.009·같은 1200과제 짝: 기존 하위 **594/1200, 49.5% → 후보 1 537/1200, 44.8%**. 차이 **−4.75%p**, 구간 **[−6.80, −2.70]** | 하위 보행의 채택이 상위 항법 성적 향상을 보장하지 않았다. 공유한 방과 정답 지도 조건에 한정한다. | [3262 · 11/29 07:10](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3262) |
| HiPAN 실패의 구성 | 기존 → 후보: 시간 초과 **457 → 498**, 정체 **144 → 161**, 넘어짐 **5 → 4** | 이번 감소는 넘어짐 증가보다 느림·정체 쪽에 나타났다. 어느 저속·회전 명령이 원인인지는 이 행만으로 미확인이다. | [3262 · 11/29 07:10](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3262) |
| ONNX 관문 예외 | `r6_turn_left` 관절 **8**의 문자 그대로의 기준 미달이 남았고, 원장은 내보내기 결함은 아니라고 기록했다. | 채택 결정에 포함해 받아들인 예외다. 모든 내보내기 시험이 PASS였다고 쓰지 않는다. | [3257 · 11/29 05:56](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3257) |

## 깊이 끊김: 과거 시험과 현재 결정의 구분

| 구분 | 기록·결정 | 현재 문서에서 읽는 법 | 근거 행 · 시각 |
|---|---|---|---|
| 과거 규칙 시험 | 감속 **1000ms**, 앉기 **2000ms**를 검토·확정했던 기록이 있다. 평지·상자와 좁은 평균대의 결과가 달랐다. | 당시 시험 조건이다. 현재 적용 규칙으로 복사하지 않는다. | [3133 · 11/27 20:01](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3133), [3135 · 11/27 21:34](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3135), [3137 · 11/27 22:13](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3137) |
| 시험을 나눈 이유 | 끊김 규칙의 영향과 서기 자체의 영향을 가르려고 걷기·정지만·규칙 적용을 비교하고, 시작 시점도 나눴다. | 평균대에서는 서기 자체의 손실을 먼저 봐야 한다. 앉으면 문제가 해결되는지는 미확인이다. | [3134 · 11/27 20:01](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3134), [3136 · 11/27 21:55](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3136), [3138 · 11/27 22:35](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3138), [3139 · 11/27 22:55](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3139) |
| **채택 시 현재 결정** | **깊이가 끊기면 서지 않고, 몸감각 `map_off`로 조이스틱·앱 명령에 따라 걷는다.** | 이 문서가 전달할 실행 방향이다. 모든 듬성 지형에서 안전하다는 실측 증명은 아니다. 실제 반영 완료는 미확인이다. | [3257 · 11/29 05:56](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3257) |

## 다음에 할 일과 교체 조건

| 다음 일 | 원장의 순서·조건 | 완료 여부 | 근거 행 · 시각 |
|---|---|---|---|
| **F 보완: 저속·대칭 우선** | 새 후보는 느린 전진·옆걸음·좌우 차이뿐 아니라 지형 유지·새 FAIL·roll·발 들림 기준도 통과해야 한다. 가까운 값만으로 교체하지 않는다. | 후속 B1c3·B1c4까지는 **F 후보 없음·부모 유지**. 정본을 새 판으로 바꿨다는 기록은 아니다. | [3257 · 11/29 05:56](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3257), [3268 · 11/29 11:39](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3268), [3273 · 11/29 14:59](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3273) |
| **T05 검증** | 학습 관측 잡음 **0.5**, 공식 평가는 **1x**. 옆 ±0.1 추종이 둘 다 **0.85 이상**이고 한 칸 이상 대조보다 **0.10 초과** 좋아지는지 본다. | **두 시드 모두 「나빠짐」 · 관측 잡음 0.5 배 가지는 버렸다** (11/29 17:08). 그 뒤 처방 ③ (옆 명령 하한 0.05) 도 두 시드 모두 채택 줄 미달 (21:12 · 22:55) · 두 시드가 다른 쪽으로 가서 ③ 가지를 닫았다. | [3274 · 11/29 17:08](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3274), [3296 · 11/29 21:12](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3296) |
| 지형 보완 | F 다음 우선순위. 쉬운 것부터 가능하며, 틈·징검돌·구덩이·상자 오르기 등을 결과에 따라 고른다. | 구체적인 다음 학습판과 성공 결과는 미확인이다. | [3257 · 11/29 05:56](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3257) |
| HiPAN | 승인된 상위 m2000과 새 하위의 짝 재측정은 끝났다 (−4.75%p). 그 뒤 상위를 새 하위 위에서 200 회 더 배우게 했다 (m2000 → m2200). | **재측정 「나아짐」**: 같은 1,200 과제 짝에서 **537 → 611** (Δ **+6.2%p** · 95% 구간 **[+3.7, +8.7]** · McNemar p 1.9e-6). 나아짐은 복합 방 둘에서 왔고 복도·방은 구간이 0 을 포함한다. 200 회가 수준 1 부터 다시 올라 「하위에 맞춘 효과」 와 「수준 재상승」 이 섞여 있다. | [3262 · 11/29 07:10](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3262), [3298 · 11/29 21:19](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv#L3298), [3301 · 11/29 23:01](https://github.com/foothold-project/foothold-lab/blob/413346614/inbox/jay/20261104-ex41-restart/decisions.tsv#L3301) |

**문서 사용 범위:** 원장에 적힌 채택 이유와 약점을 함께 전달하는 초안이다. 원시 측정자료·코드·배포 상태를 새로 감사한 보고서가 아니다. 원장 시각이 `01:0x`, `03:0x`, `04:5x`인 항목은 그대로 표기했고 정확한 분은 미확인이다. lead 가 11/29 22:39 에 숫자를 원장과 대조하고 사이트에 올렸다.

## 판 이력

- v1.0 (2026-11-29): analyst-lx 초안 (CANON-ADOPTION-1129.md · 121aee668) 을 lead-lx 가 [계보 8] 로 승격. 원장 행 링크를 공개 저장소 고정 판 (e7a74b333) 주소로 바꿨다. 「다음에 할 일」 표의 T05 칸 (17:08 두 시드 「나빠짐」 · 가지 버림 · 처방 ③ 첫 시드 미달) 과 HiPAN 칸 (상위 m2000 → m2200 이어 학습 끝 · 재측정 전) 을 원장 3274 · 3296 · 3298 행대로 갱신했다. HiPAN 칸에는 같은 날 23:01 재측정 판정 (원장 413346614) 을 더했다. 나머지 숫자는 초안 그대로다.
