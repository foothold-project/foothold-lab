<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/foothold-project/foothold-brand/main/assets/logo/v1/foothold-lockup-primary-dark.svg">
    <img src="https://raw.githubusercontent.com/foothold-project/foothold-brand/main/assets/logo/v1/foothold-lockup-primary-light.svg" width="300" alt="FOOTHOLD">
  </picture>
</p>

<h2 align="center">FOOTHOLD Lab · where the terrain-walking policies were trained, chosen and recorded</h2>

<p align="center">Training, evaluation and decision records behind the FOOTHOLD Go2 locomotion policies, from an NVIDIA rsl_rl baseline to START- and AME-2-style perceptive policies in Isaac Lab.</p>

<p align="center"><a href="README.md">한국어</a> · <b>English</b></p>

<p align="center">
  <a href="https://foothold-project.vercel.app"><img src="https://img.shields.io/badge/research%20log-foothold--project.vercel.app-161c26" alt="Research log"></a>
  <a href="https://app.foothold-project.dev"><img src="https://img.shields.io/badge/live%20app-app.foothold--project.dev-0e7a6e" alt="Live app"></a>
  <a href="https://github.com/foothold-project/foothold-go2/releases/tag/policies-1210"><img src="https://img.shields.io/badge/policies-policies--1210-4a5566" alt="Policies"></a>
  <img src="https://img.shields.io/badge/Isaac%20Lab-v2.3.2-76b900" alt="Isaac Lab">
  <img src="https://img.shields.io/badge/rsl__rl-3.1.2-4a5566" alt="rsl_rl">
</p>

<p align="center">
  <a href="#results">Results</a> ·
  <a href="#lineage">Lineage</a> ·
  <a href="#key-decisions">Key decisions</a> ·
  <a href="#what-we-did-not-finish">Not finished</a> ·
  <a href="#reproduce">Reproduce</a> ·
  <a href="#where-the-records-are">Records</a>
</p>

<p align="center">
  <img src="docs/media/lab-hero.gif" width="860" alt="Eight tiles. Top row, four falls during training: early AME-2 dropping into a gap, early AME-2 tumbling down stairs, the START release policy falling on box L3 with the map off, a later START branch falling on high stepping stones. Bottom row, the same terrain types crossed: AME-2 teacher over a gap, AME-2 student down stairs, START release spinning in place on box L3, START release walking over consecutive steps L3">
</p>
<p align="center"><sub>Top row: runs that fell during training. Bottom row: the same terrain types crossed. Left to right: gap, stairs, boxes, steps. The third top tile is the release policy START m20900 walking forward at 1.0 m/s on box L3 with the map off and falling: a cell it loses (see key decision 5). All Isaac Lab simulation at 1x.</sub></p>

&nbsp;

This is the training and experiment repository of FOOTHOLD. We trained locomotion policies with PPO in Isaac Lab so that a Unitree Go2 can walk over terrain it has not seen, and the experiment cards, evaluation harness and decision records live here. The release policies chosen here are packed into an ONNX contract by [foothold-go2](https://github.com/foothold-project/foothold-go2) and run on the real Go2 X; the simulated robots in the [foothold-app](https://github.com/foothold-project/foothold-app) control app walk on the same files.

| | |
|---|---|
| Program | AI Academy cohort 7, demonstration team 02, FOOTHOLD. Excellence Award (President of NIPA) at the final presentation on 2026-12-10 |
| Timeline | 2026-08-07 repository start · 08-20 kickoff · 09-30 MVP review · 12-01 deliverables · 12-10 final presentation |
| Stack | Isaac Sim 5.1.0 · Isaac Lab v2.3.2 · rsl_rl 3.1.2 PPO · PyTorch 2.7.0+cu128 |
| Compute | Workstation with 2 × RTX 5080 (both GPUs together from EX-42 E0 on 11/11, 3,072 envs each, 6,144 total). AME-2 on Runpod RTX 4090 with 4,096 envs |

## Results

| Policy | Release | Simulation | Known weak spots | Real robot |
|---|---|---|---|---|
| START · follow velocity commands | **START m20900** (source run Gamp3s2 m250 raw · 20,900 cumulative PPO iterations) | 13 base commands × 3 map modes (ground truth, reconstructed, off): the worst cell still has 63 of 64 robots standing at the end | Box L3 survival dropped versus the parent (GT 238 → 175 / 256); balance beam L5 is below the bar (GT 15 / 32) | Walking verified on the Go2 X |
| AME-2 · see the terrain, reach the goal | **teacher m30001** (30,001 cumulative iterations) | 12 terrains × 10 levels, 48,000 episodes: 90.00 % goal reach | Stepping stones 54.6 % · beam 78.6 % | The teacher is simulation-only. The distilled student m20000 and mapper were installed on the Jetson (12/03); no real-robot walking test |
| HiPAN · high-level navigation | **E m5750** (on top of START m20900) | 1,200 tasks, 3-seed reach 0.584 (previous release 0.540) | Velocity command error 0.253 (bar 0.15), hesitation in front of the goal | No real-robot test on record |

A release here is the checkpoint we compare against and improve from. It does not mean every target was met, so the cells it loses are listed next to the ones it wins.

## Lineage

<p align="center">
  <img src="docs/media/lab-lineage.en.png" width="900" alt="Four-lane lineage diagram. The MVP rsl_rl lane (MVP v1 · v2) drops down to scratch training in the START lane: back to scratch (EX-34 ~ 39), EX-40 · EX-41, EX-42, then the START m20900 release. START m20900 becomes the low-level gait under HiPAN E m5750. The AME-2 lane runs from the v1 ~ v14 own build to the ported teacher m30001, then student · mapper">
</p>

| Stage | What changed | Outcome | Record (Korean) |
|---|---|---|---|
| Baseline (Aug) | NVIDIA Isaac Lab rsl_rl Go2 rough policy | 43.9 % on eight terrains it never trained on | [v2 report](docs/research/20260928-v2-mvp-report.md) |
| MVP v2 (9/28) | Reward (feet_air_time 0.01 → 0.1) · commands · training terrains | 88.5 % on the same eight, stepping stones only 8.0 % | same · [direction changes](docs/research/20260928-rl-lineage.md) |
| From scratch (Oct) | Dropped fine-tuning on the NVIDIA checkpoint and started at m0. EX-34 ~ 39 added commands by chaining parent checkpoints | By EX-39, every one of 13 commands had 63+ of 64 robots standing | [lineage 0](docs/research/20261108-lineage-0-why-ex40.md) |
| EX-40 (10/31 ~ 11/01) | Rebuilt the chain from m0 as one process with one config. DR 0 → 0.5 | m6000: all 26 cells (13 commands, flat and low terrain) at 60+ of 64 | [lineage 1](docs/research/20261108-lineage-1-ex40.md) |
| EX-41 (11/04 ~ 11/06) | DR 1.0, terrain promoted by score up to L5 | release m12000 | [lineage 2](docs/research/20261103-ex40-ex41-curriculum-lineage-v1.md) · [m12000](docs/research/20261107-ex41-canon-m12000.md) |
| EX-42 stage 0 · E0 · E1 · E1F (11/08 ~ 11/17) | Reconstructed-map training, two GPUs, slow-walk fixes | release 3, m15500 | [lineage 4](docs/research/20261108-lineage-4-ex42-stage0.md) · [5](docs/research/20261119-lineage-5-ex42-m12000-to-m15500.md) · [6](docs/research/20261119-lineage-6-canon3-m15500.md) |
| EX-42 terrain · Gamp3s2 (11/17 ~ 11/29) | Terrain regrouped by behavior (E2 → E2b), then 250 iterations with an AMP gait-style reward | **START m20900** | [lineage 7](docs/research/20261119-lineage-7-ex42-terrain-1119.md) · [lineage 8](docs/research/20261129-lineage-8-canon-gamp3s2-m250.md) |
| AME-2 (9/24 ~ 12/03) | Own build v1 ~ v14 → port of the authors' public teacher to Go2 → student · mapper distillation | **teacher m30001** · student m20000 | [AME-2 Go2 v1 ~ v6](docs/research/20261007-ame2-go2-v1-v6.md) · [m30001 contract](inbox/lim/20261103-policy-handoff/ame2-m30001/CONTRACT.md) |
| HiPAN (Nov ~ 12/06) | High-level navigation on top of START. Action reward and a penalty for back-and-forth near the goal | **E m5750** | [lineage 9](docs/research/20261206-lineage-9-hipan-canon-e5750.md) |

<p align="center">
  <img src="docs/media/start-curriculum.png" width="820" alt="START curriculum stages on an axis of cumulative iterations: EX-40 m6000, EX-41 release m12000, EX-42 stage 0 m13000, E0 · E1 · E1F release 3 m15500, E2 terrain E2b 20,650, Gamp3s2 release m20900">
</p>
<p align="center"><sub>START stages by training volume. Unlike the lineage diagram above, the horizontal axis here is cumulative iterations. Labels are in Korean.</sub></p>

## How we evaluated

- **13 base commands × 3 map modes × 64 robots.** Forward 0.5 · 1.0, spin ± 1.2, backward 0.5 · 1.0, lateral ± 0.5, four diagonals, stand. Map modes are the ground-truth map (GT), the map reconstructed from depth (PRED) and no map. Each cell counts how many of 64 robots are still standing at the end ([`foothold_s2/eval/map_mode_cells.py`](foothold_s2/eval/map_mode_cells.py)).
- **256 robots per terrain cell.** When choosing the release, terrain retention was counted as end-of-episode survival out of 256 per cell.
- **Pass bars written before the results.** Experiment cards and the ledger hold the criteria first; we did not move a bar after seeing the number.
- **One change at a time.** From the same parent checkpoint, one prescription changed per run, compared against a reference curve.
- **Base-gait probes during terrain training.** Slow forward walking was measured every 50 iterations so we would see a working gait collapse while new terrain was being learned.

## Key decisions

Each decision is written as problem · what we looked at · decision · result · what it meant. The "technical journey" in foothold-go2 summarizes the same decisions; this page adds the alternatives we compared and the cells we lost.

### 1. After the MVP: stop tuning rewards and commands, add perception

- Problem: MVP v2 scored 99.7 % or more on seven of the eight unseen terrains, but 8.0 % on stepping stones.
- Evidence: 1,182 rows of measurements in the v2 report (100 episodes per terrain per speed). Every variant that changed rewards or commands stalled on the same cell.
- Decision: proprioception alone cannot pick footholds, so the next stage would observe the terrain through a height map. The late-September [direction document](docs/research/20260929-locomotion-direction.md) compared AME-2, MARG and START.
- Meaning: the MVP ended with its limit named as a single cell. Source: [v2 report](docs/research/20260928-v2-mvp-report.md)

<p align="center">
  <img src="docs/media/mvp-unseen.en.png" width="860" alt="Mean success of the NVIDIA public policy, v1 and v2 in four groups. All 48 cells 41.2 · 88.9 · 94.2; six terrains all three trained on 50.8 · 99.3 · 100.0; eight terrains none trained on 43.9 · 86.7 · 88.5; the seven without stepping stones 50.1 · 99.1 · 100.0">
</p>
<p align="center"><sub>Difficulty 0.5 · 100 episodes per terrain per speed · values are success %. Source: v2 report figure 2 (docs/assets/visual/v2-generalization-summary.svg)</sub></p>

### 2. Drop fine-tuning on NVIDIA, train from scratch

- Problem: the first MVP release, foothold-v1, was fine-tuned for 1,501 iterations from the NVIDIA checkpoint and knew one command: forward 0.5 ~ 1.5 m/s. Lateral and yaw command ranges were zero.
- Decision: on 9/27 ~ 9/28 we stopped fine-tuning and trained from m0, learning a wide command set from the start instead of widening it later.
- Result: in October EX-34 ~ 39 added commands one by one until all 13 had 63+ of 64 robots standing. But each run had a different parent checkpoint and arguments, so the result could not be rebuilt as one run.
- Meaning: learning wide commands from the start was right; reproducibility was the open problem. Source: [lineage 0](docs/research/20261108-lineage-0-why-ex40.md)

### 3. Rebuild the chain as one EX-40 run

- Problem: EX-34 ~ 39 scores only existed at the end of a chain of resumed runs.
- Decision: replay the same command order from m0 as one process with one config (forward → walk-and-turn · backward · lateral → diagonals → slow turn · slow forward 0.1), with standing and DR from the start.
- Result: at m6000 all 26 flat and low-terrain cells had 60+ of 64 robots standing, and standing was 64/64 in all three map modes. EX-41 added DR 1.0 and L5 terrain on top and produced release m12000.
- Meaning: from here on every START run can be rebuilt from one experiment card and the parent checkpoint sha. Source: [lineage 1](docs/research/20261108-lineage-1-ex40.md) · [lineage 2](docs/research/20261103-ex40-ex41-curriculum-lineage-v1.md)

### 4. Six days on a 0.1 m/s slow walk

- Problem: m13250, the checkpoint right before terrain training, moved at 0.11 of the commanded speed when asked to walk forward at 0.1 m/s.
- Decision: on 11/13 slow forward walking became a must-have. From the same start we changed one prescription at a time: foot-slip penalty −0.25 → −0.15, slow-command share 0.2 → 0.5, a slow-progress reward, a small-noise environment, and judging on a 0.5 s window average instead of instantaneous speed.
- Result: tracking rose and collapsed again and again; 44 E1 run folders piled up between 11/11 and 11/16. With the perception learning rate fixed at 2.5e-4 for the whole stage (v29c), the tracking ratio reached 0.920 (GT) and 0.916 (PRED), and m15500, after 3,500 more iterations, became release 3.
- Meaning: it did not converge while settings kept changing in response to results; it converged once they were fixed. Source: [lineage 5](docs/research/20261119-lineage-5-ex42-m12000-to-m15500.md) · [lineage 6](docs/research/20261119-lineage-6-canon3-m15500.md)

### 5. Regroup terrain by behavior, choose the release on five axes

- Problem: once terrain training started from release 3, runs that included stepping-stone rows saw slow walking break around iteration 300, and holding slow walking kept stepping-stone survival flat.
- Decision: on 11/18 terrain was regrouped by behavior instead of by type (E2 gaps · wide beams · balance beams → E3 → E4 → E5). E2b (20,650 cumulative) learned terrain but swayed more at low speed, so we added an AMP gait-style reward (weight 0.4, reference: stock Go2 gait recorded on the real robot on 11/23) for 250 iterations. The result, Gamp3s2, was compared against an alternative, s4, with matched hardware and seeds on five axes: low-speed sway, fast gait, terrain, pushes and command switching.
- Result: wide beams went from 0 to 32 of 32 (L2). Gamp3s2 m250 cut low-speed roll-rate RMS from 0.312 to 0.249, beat s4 on five of seven terrain cells, and survived the 3.0-step push in walking 706 vs 586 times out of 768. It also lost cells: box L3 (GT 238 → 175 / 256), fast spins at 1.5 and 2.0, balance beam L5 (GT 15 / 32), and slow lateral +0.1 with a tracking ratio of 0.460. Under HiPAN, reach dropped from 49.5 % to 44.8 %. It was adopted on 11/29 as START m20900.
- Meaning: the release did not win everywhere. It was chosen on gait style, push recovery and terrain walking, and the lost cells are the next to-do list. Source: [lineage 7](docs/research/20261119-lineage-7-ex42-terrain-1119.md) · [lineage 8](docs/research/20261129-lineage-8-canon-gamp3s2-m250.md)

<p align="center">
  <img src="docs/media/start-release-choice.en.png" width="820" alt="Why the release was chosen, and the cell it lost. Low-speed roll-rate RMS from E2b to the adopted run: slow forward 0.312 → 0.249, slow lateral 0.382 → 0.312, slow turn 0.331 → 0.291. Survival of the 3.0-step push (of 768) from s4 to the adopted run: standing 541 → 612, walking 586 → 706. Box L3 end survival (of 256) from E2b to the adopted run: GT 238 → 175, PRED 244 → 183, a loss">
</p>
<p align="center"><sub>The comparison run differs per panel (E2b for low speed and box, s4 for pushes). Source: lineage 8, tables in sections 2 and 3. Figure source: docs/media/src/release_choice_fig.py</sub></p>

### 6. Take AME-2 off the main line, rebuild it from public code

- Problem: the AME-2 paper reports about 60 RTX 4090-days of training for ANYmal-D and 30 for TRON1. On our hardware that is roughly 43 and 21 days, so the same iteration count was out of reach before the deadline. Our own build, v1 ~ v14 (9/24 ~ 10/7), produced a four-leg hopping gait when asked to learn 12 rough terrains from scratch, and after retreating to flat ground reached 85.10 % goal reach.
- Decision: on 10/18 the main line became START (gait) → HiPAN (navigation), and AME-2 continued as a separate track. The paper's experiments use the quadruped ANYmal-D and the biped LimX TRON1; the teacher in the authors' public code (ame2_minimal) is the G1 humanoid (biped). We ported that teacher to Go2 (Kp 25 · Kd 0.5 · 50 Hz · 29 × 13 map), retrained it on 12 terrains, and split training so a student imitates the teacher from a map estimated by its own sensors.
- Result: teacher m30001 reached 90.00 % goal reach over 12 terrains × 10 levels. The student m20000 and the mapper were exported to ONNX and installed on the Jetson on 12/03, with depth processing and core allocation running. The mapper's PyTorch-vs-ONNX height difference on stairs was 0.167 mm, above the 0.1 mm bar.
- Meaning: real-robot walking was verified with START only. AME-2 reached a simulated teacher and on-Jetson depth processing; the switch from START to AME-2 is still to be wired. Source: [AME-2 Go2 v1 ~ v6](docs/research/20261007-ame2-go2-v1-v6.md) · [direction document](docs/research/20260929-locomotion-direction.md)

### 7. Replacing the HiPAN release

- Problem: the previous navigation release, m3200, reached 0.540 over three seeds and dithered back and forth in front of the goal.
- Decision: pass bars J1 ~ J8 were written before the results, and run E (action reward · back-and-forth penalty 1.0 near the goal · spin penalty 0.2) was measured on the same 1,200 tasks.
- Result: reach 0.584 (bar 0.573), A* waypoint use 0.662 and time 0.93 × passed; velocity command error 0.253 (bar 0.15), back-and-forth before the goal 1,445 (bar 782) and start heading 2.0 s (bar 1.6 s) failed. E m5750 became the release on 12/06 and m3200 was kept for rollback.
- Meaning: three passes and three misses went into the same table before the switch. Source: [lineage 9](docs/research/20261206-lineage-9-hipan-canon-e5750.md)

## What we did not finish

| Not finished | What the failure taught us | Next |
|---|---|---|
| Low-speed gait fixes. m20900's low-speed roll rate of 0.249 did not get under the first target of 0.237, and slow lateral +0.1 tracks at 0.460 | Five-axis evaluation showed, run by run, that terrain training shakes the low-speed gait | A separate stage that guards low-speed commands during terrain training |
| A run that fuses the stock Classic and Sports gaits into better scores. Gamp3s2 used the 11/23 stock-gait recordings as AMP reference but only improved gait style | Real-robot gait recordings can be fed into training as a discriminator reference | Re-run with a mixed reference, splitting weight and duration |
| Multiple terrains at L5 and above. Balance beam L5 is GT 15 / 32, box L3 got worse than the parent, and two 12/04 branches with more terrain (2,000 iterations) were worse than the release on the hole cells and were not adopted | Widening terrain can break cells that already worked, so every comparison has to use the release's cells | Make the release's cells a gate whenever terrain is widened |
| AME-2 walking on the real robot. Student and mapper ran on the Jetson, but the START → AME-2 switch and a real walking test remain | The teacher/student split was confirmed in simulation up to 90.00 % | Wire the switch in the mode manager, start with a suspended-robot test |
| On real stairs going down, m20900 stepped down more heavily than the earlier m15500 (observation by team lead Oh Heungjae, no measurement on record) | A run that scores better in simulation can be worse at one specific real-world motion | Add the stair-descent posture to the simulation evaluation |

Repeated operational mistakes and the guards against them (fake-input tests that passed while the first real Isaac launch crashed, recording on the display GPU slowing training, and more) are collected in the [failure log](inbox/jay/20261019-design/FAILURE-LOG.md) (Korean) under R and M numbers.

## Reproduce

The commands below were re-run from a fresh clone on 2026-12-21 while writing this page (Ubuntu 24.04 · Python 3.12 · CPU). Results are listed under each command; GPU training was not re-run and is marked so.

### 1. Clone

```bash
git clone https://github.com/foothold-project/foothold-lab
cd foothold-lab
git lfs install
git lfs pull          # checkpoints (.pt) and videos (.mp4), 680 files in LFS
```

Result: clone took 221 s; the working copy is 4.5 GB, 1.8 GB of it LFS. With git-lfs installed, the clone already fetches LFS objects and `git lfs pull` returns immediately.

### 2. Evaluation-harness tests (no GPU, no Isaac)

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install Pillow fonttools
python .github/scripts/run_sim_tests.py sim/eval/tests
```

Result: 479 found, 417 ran, 0 failures, 0 errors, 1.4 s. The 62 skipped tests need torch, PyAV or pyarrow, or training logs that are not on this machine (the script counts the reasons). `foothold_s2/tests` needs Isaac Sim and torch; without them 213 files stop at import, so no result is reported here.

### 3. Download the release policy and run it once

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

Result: all three sha256 checks OK, both ONNX files return 12 joint targets (`action (1, 12)`), 2.6 s including the download (onnxruntime 1.32.0). Inputs are all zeros, so this checks loading and shapes, not gait quality. The test-vector comparison is in [foothold-go2](https://github.com/foothold-project/foothold-go2/blob/main/README.en.md#reproduce). The `m20500` in file names is a legacy artifact ID; the policy is START m20900 (see "Get the policies" in foothold-go2).

### 4. Training and evaluation (GPU, not re-run for this page)

| Item | Version |
|---|---|
| Isaac Sim | 5.1.0.0 (pip) |
| Isaac Lab | tag v2.3.2 (`37ddf62`) |
| Python · PyTorch | 3.11 · 2.7.0+cu128 |
| rsl_rl | 3.1.2 |

- MVP policy: `models/foothold-v2.pt` (iter3000, sha256 in [`models/foothold-v2.json`](models/foothold-v2.json)); the original training configs are `foothold-v2.env.yaml` and `foothold-v2.agent.yaml` in the same folder. The NVIDIA baseline can be viewed from an Isaac Lab checkout with `./isaaclab.sh -p scripts/reinforcement_learning/rsl_rl/play.py --task Isaac-Velocity-Rough-Unitree-Go2-Play-v0 --use_pretrained_checkpoint --headless --video --video_length 200`. Generalization evaluation (16 terrains outside training) is in [`sim/eval/`](sim/eval/).
- START: the runner [`foothold_s2/runners/start_runner.py`](foothold_s2/runners/start_runner.py) extends rsl_rl's `OnPolicyRunner` and trains perception (depth → height map) inside the same iteration; curriculum in [`foothold_s2/curriculum/`](foothold_s2/curriculum/), evaluation in [`foothold_s2/eval/`](foothold_s2/eval/). The experiment card [`experiments/EX-42.yaml`](experiments/EX-42.yaml) fixes the stages, parent checkpoint sha and gate files. Cards and launch scripts use our workstation's paths, so change the path and device fields on other machines (examples in [`machines/`](machines/)).
- Throughput reference: during the MVP, one RTX 5080 with 4,096 envs ran 21,248 ~ 21,385 steps/s, 4.4 ~ 4.6 s per iteration (measured 2026-08-05).

## Where the records are

| Record | What (documents are in Korean) |
|---|---|
| [`docs/research/`](docs/research/) lineage documents 0 ~ 9 | What blocked each stage, what changed, measurements and lost cells. The lineage table above links to each |
| [Experiment ledger `decisions.tsv`](https://github.com/foothold-project/foothold-lab/blob/e7a74b333db083885f5b14964cd8701b7efbd28a/inbox/jay/20261104-ex41-restart/decisions.tsv) | One line per decision or measurement, timestamped (3,299 lines). Lineage documents cite its line numbers |
| [Issue #555](https://github.com/foothold-project/foothold-lab/issues/555) | Stage 2 (paper-faithful START and AME-2) log, 1,285 comments |
| [`experiments/`](experiments/) | Experiment cards (EX-41 · EX-42 · template) |
| [Failure log](inbox/jay/20261019-design/FAILURE-LOG.md) | Repeated mistakes and their guards |
| [Final report (RL experiment report, PDF)](https://foothold-project.vercel.app/assets/deliverables/final-07-rl-experiment-report.pdf) | Submitted 12/01 |
| [Final deck (12/10)](https://foothold-project.vercel.app/assets/final-deck-1210/deck.html) · [all deliverables](https://foothold-project.vercel.app/deliverables.html) | Presentation and submitted documents |
| [MVP report PDF](https://foothold-project.vercel.app/assets/deliverables/mvp-submission.pdf) · [MVP deck](https://foothold-project.vercel.app/assets/mvp-deck/index.html) | 9/30 midterm review (rsl_rl) |
| [Research log site](https://foothold-project.vercel.app) | Built here, published through [foothold-site](https://github.com/foothold-project/foothold-site) |

## Folder map

| Folder | What |
|---|---|
| `foothold_s2/` | START and EX-40 ~ 42 runners · curriculum · rewards · evaluation · run chains |
| `sim/` | MVP training configs (`policy/`) · terrains (`terrain/`) · generalization eval (`eval/`) · digital twin (`twin/`) |
| `experiments/` | Experiment cards |
| `models/` | MVP release policies v1 · v2 and model cards |
| `nav/` | Navigation and perception |
| `docs/research/` | Research records (lineage 0 ~ 9 · reports · diagnostics) |
| `docs/` | Collaboration rules · decision records · meeting notes · weekly digests |
| `deliverables/` | Official submissions (plan · midterm · final) |
| `inbox/` | Per-member work logs and ledgers |
| `gallery/` · `machines/` · `tools/` · `web/` | Evaluation videos · machine configs · document and site tooling |

The checkpoints in `deliverables/FOOTHOLD_UnitreeGo2_RL_Data_Deliverable/` (`model_15500.pt` · `model_27000.pt`) are the November submission. The final releases are START m20900 and AME-2 teacher m30001. The README figures are generated by [`docs/media/src/readme_figs.py`](docs/media/src/readme_figs.py).

## Team

| Name | Position | Role |
|---|---|---|
| Oh Heungjae (오흥재), team lead | Physical AI Robotics Lead | Team lead · START gait policy training · real Go2 X integration |
| Lim Seokheon (임석헌) | Robot Learning Engineer | AME-2 port to the quadruped · rough-terrain policy training |
| Oh Hyeonmin (오현민) | Robot Operations Engineer | Robot control · connectivity · app and simulation integration |
| Lee Minwoo (이민우) | Autonomous Navigation Engineer | LiDAR-based autonomy (Point-LIO · SLAM · Nav2 · A*) |

Roles follow the [team document](deliverables/final/team-roles.md) (Korean).

| Repository | Purpose |
|---|---|
| [foothold-go2](https://github.com/foothold-project/foothold-go2) | Real-robot transfer contract and policy bundles (start here) |
| **foothold-lab** (here) | Training · experiments · research records |
| [foothold-app](https://github.com/foothold-project/foothold-app) | Control web app · control server · Jetson agent |
| [foothold-site](https://github.com/foothold-project/foothold-site) | Public research log site |

## Acknowledgments

- [Isaac Lab](https://github.com/isaac-sim/IsaacLab) · [rsl_rl](https://github.com/leggedrobotics/rsl_rl): training framework and baseline policy
- The authors of START, AME-2 and HiPAN, and the [ame2_minimal](https://github.com/leggedrobotics/ame2_minimal) public code
- [Unitree Robotics](https://github.com/unitreerobotics): Go2 model and SDK
- The AI Academy cohort 7 staff and mentors
