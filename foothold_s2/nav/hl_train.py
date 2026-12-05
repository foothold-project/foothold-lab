"""HiPAN 모드 2 teacher PPO 학습 루프 (설계 §3 N3). Kit 없이 CPU 에서 시험할 수 있게 환경 꼴만 요구한다.

환경 꼴 (`TeacherVecEnv` 또는 같은 메서드의 가짜): `n` · `reset() -> obs (n, D)` · `step(action (n, 3)) -> obs, reward (n,), done (n,), timeout (n,), info`.
`TeacherVecEnv` = `NavEnv` (N1) + `NavTask` (N2): 상위 틱마다 하위 5 스텝 -> 보상 · 부목표 -> 끝난 env 는 실제 몸 위치로 `reset_envs` -> 관측.
저장: 50 회마다 `model_<회>.pt` (덮어쓰지 않음) · 이어 받기는 같은 PPO 설정일 때만 (다르면 거절). 첫 호출이 환경을 기동하는 일은 이 파일이 하지 않는다.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

import numpy as np

CKPT_FORMAT = "foothold-hipan-teacher-ckpt/1"


class TeacherVecEnv:
    def __init__(self, nav_env, task, device="cpu"):
        import torch

        if int(nav_env.n) != int(task.n):
            raise ValueError(f"NavEnv has {nav_env.n} envs, NavTask has {task.n}")
        self.nav, self.task, self.n = nav_env, task, int(nav_env.n)
        self.device, self._torch = device, torch
        try:                                                  # 상위 틱 한 번의 초 (회차 통계의 에피소드 길이 · 초)
            self.task.tick_s = float(nav_env.hold) * float(nav_env.raw.step_dt)
        except (AttributeError, TypeError, ValueError):
            pass

    def heading_selfcheck(self):
        """학습 첫 회차 전: 하위만 몸 +x 로 1 초 걸어 월드 변위 방향 = 해석 yaw 인지 확인 (어긋나면 RuntimeError). 가짜 env 면 건너뜀."""
        from foothold_s2.nav import heading_check

        return heading_check.run(self.nav)

    def take_nav_stats(self) -> dict:
        take = getattr(self.task, "take_stats", None)
        return take() if take is not None else {}

    def _pos_room(self, state, ids):
        from foothold_s2.nav import teacher_obs

        org = None if self.task.origin_xy is None else np.asarray(self.task.origin_xy)[ids]
        return teacher_obs.to_room_frame(state.pos_local[ids], org)[:, :2]

    def _obs(self, state):
        return self._torch.as_tensor(self.task.observation(state)["flat"], device=self.device)

    def reset(self):
        state = self.state = self.nav.reset()
        ids = np.arange(self.n)
        self.task.reset_envs(ids, start_xy=self._pos_room(state, ids))
        self._set_episode_limits(ids)
        return self._obs(state)

    def _set_episode_limits(self, ids):
        """과제마다 에피소드 최대 길이 (경로 길이 / 0.3 + 10 초) 를 하위 env 의 시간 초과 항에 넘긴다. 못 하면 (가짜 env) 건너뜀."""
        if hasattr(self.nav, "set_episode_seconds") and hasattr(self.task, "episode_seconds"):
            self.nav.set_episode_seconds(ids, self.task.episode_seconds(ids))

    def step(self, action):
        t = self._torch
        state = self.state = self.nav.step(action.detach().cpu().numpy())
        out = self.task.step(state)
        done = np.asarray(state.done, bool)
        self.task_reached = np.asarray(out["task_reached"], bool).copy()      # reset_envs 가 PGCL 을 되돌리기 전 값 (평가가 읽음)
        reached = np.asarray(out["task_reached"], bool)
        can_force = hasattr(self.nav, "request_reset")
        if can_force and (reached & ~done).any():
            # 과제 성공 종료 (논문 IV-C2 의 「수준마다 한 번」): 몸을 시작 자리로 되돌리도록 Isaac 에 요청. 되돌려진 틱에 done 으로 돌아오면 아래에서 한 번 끝낸다 (task_reached 는 에피소드당 한 번).
            self.nav.request_reset(np.flatnonzero(reached & ~done))
            ids = np.flatnonzero(done)
        else:
            ids = np.flatnonzero(done | reached)
        # 끝난 env: Isaac 이 이미 새 에피소드로 되돌렸으므로 지금 몸 위치가 새 시작 (G1). 과제를 끝낸 env 는 PGCL 이 새 과제를 요청한다.
        if len(ids):
            self.task.reset_envs(ids, start_xy=self._pos_room(state, ids))
            self._set_episode_limits(ids)
        r = t.as_tensor(np.asarray(out["reward"], np.float32), device=self.device)
        d = t.as_tensor(done, device=self.device)
        to = t.as_tensor(np.asarray(state.timed_out, bool), device=self.device)
        info = {"task_reached": int(out["task_reached"].sum()), "fell": int((done & ~np.asarray(state.timed_out, bool)).sum()),
                "task_fallback": int(getattr(self.task, "task_fallbacks", 0)) - getattr(self, "_fb0", 0),
                "task_new": int(getattr(self.task, "task_new", 0)) - getattr(self, "_new0", 0), "task_winding": int(getattr(self.task, "task_winding", 0)) - getattr(self, "_wind0", 0)}
        for k, v in (getattr(self.nav, "term_counts", None) or {}).items():       # 종료 까닭별 env 수 (몸 닿음 · 기울기 · 시간 ...)
            info["term_" + k] = int(v)
        col = getattr(state, "collision", None)
        info["fell_with_collision"] = 0 if col is None else int((done & ~np.asarray(state.timed_out, bool) & np.asarray(col, bool)).sum())
        info["task_redraw"] = int(getattr(self.task, "task_redraw_on_reset", 0)) - getattr(self, "_rd0", 0)
        info["table_miss"] = int(getattr(self.task, "task_table_miss", 0)) - getattr(self, "_tm0", 0)
        self._rd0, self._tm0 = int(getattr(self.task, "task_redraw_on_reset", 0)), int(getattr(self.task, "task_table_miss", 0))
        self._fb0 = int(getattr(self.task, "task_fallbacks", 0))
        self._new0, self._wind0 = int(getattr(self.task, "task_new", 0)), int(getattr(self.task, "task_winding", 0))
        return self._obs(state), r, d, to, info


def _policy_parts(ppo):
    import torch
    from torch import nn
    from foothold_s2.nav import hl_ppo_cfg as cfg

    actor, critic = cfg.build_actor_critic(ppo)
    log_std = nn.Parameter(torch.full((cfg.ACTION_DIM,), float(np.log(ppo.init_noise_std))))
    return actor, critic, log_std


RESUME_LEVELS_CKPT = "checkpoint"


def parse_resume_levels(spec, n: int, seed: int = 0):
    """`--resume-levels` 글 -> env 마다 PGCL 수준 목록 (길이 n) 또는 "checkpoint" (저장본 안의 상태를 씀).
    분포 글: "1:0.4,2:0.1,3:0.5" (수준:비율, 비율 합 1, 수준 >= 1, 중복 없음). env 수 n 에 비율대로 나눠 (큰 나머지 순) 섞는다 (같은 seed 면 같은 배치)."""
    text = str(spec).strip()
    if text == RESUME_LEVELS_CKPT:
        return RESUME_LEVELS_CKPT
    pairs = []
    for part in text.split(","):
        lv, sep, frac = part.partition(":")
        if not sep:
            raise ValueError(f"resume-levels must be '{RESUME_LEVELS_CKPT}' or level:fraction pairs such as 1:0.4,3:0.6, got {spec!r}")
        pairs.append((int(lv), float(frac)))
    levels = [lv for lv, _ in pairs]
    if any(lv < 1 for lv in levels) or len(set(levels)) != len(levels) or any(not 0.0 <= f <= 1.0 for _, f in pairs) or abs(sum(f for _, f in pairs) - 1.0) > 1e-6:
        raise ValueError(f"resume-levels needs distinct levels >= 1 and fractions in [0, 1] that sum to 1, got {spec!r}")
    quota = [int(np.floor(n * f)) for _, f in pairs]
    for k in sorted(range(len(pairs)), key=lambda k: (-(n * pairs[k][1] - quota[k]), k))[: n - sum(quota)]:
        quota[k] += 1
    out = np.array([lv for (lv, _), q in zip(pairs, quota) for _ in range(q)], dtype=int)
    return [int(v) for v in np.random.default_rng(seed).permutation(out)]


def pgcl_state(task) -> dict:
    """체크포인트에 덧붙이는 PGCL 상태: env 마다 수준 · 마지막 수준 연속 성공 횟수."""
    return {"level": [int(p.level) for p in task.pgcl], "streak": [int(p.streak) for p in task.pgcl]}


def apply_resume_levels(task, levels, streak=None) -> dict:
    """task.pgcl 의 수준 (과 연속 성공 횟수) 을 정한다. env.reset 이 새 과제를 이 수준으로 뽑는다. 돌려주는 값: 수준 -> env 수."""
    if len(levels) != len(task.pgcl):
        raise ValueError(f"resume levels has {len(levels)} envs, task has {len(task.pgcl)}")
    for i, p in enumerate(task.pgcl):
        p.level, p.streak = int(levels[i]), int(streak[i]) if streak is not None else 0
    hist: dict = {}
    for lv in levels:
        hist[int(lv)] = hist.get(int(lv), 0) + 1
    return dict(sorted(hist.items()))


def dump_tasks(env, out, it: int, log=print) -> None:
    """저장 때 (그리고 학습 끝에) env 별 과제 jsonl (tasks_<회>.jsonl) 과 처방 A 가 자른 과제 목록 (task_cuts.jsonl 에 이어 씀). 학습에 영향 없음 · 기본 켜짐 (환경 변수 HIPAN_TASK_DUMP=0 이면 끔) · 실패해도 학습은 계속."""
    task = getattr(env, "task", None)
    if task is None or not hasattr(task, "task_rows") or os.environ.get("HIPAN_TASK_DUMP", "1") == "0":
        return
    try:
        path = Path(out) / f"tasks_{it}.jsonl"
        if not path.exists():
            path.write_text("".join(json.dumps({"iteration": it, **r}, ensure_ascii=False) + "\n" for r in task.task_rows()), encoding="utf-8")
        cuts = task.take_cut_log()
        if cuts:
            with (Path(out) / "task_cuts.jsonl").open("a", encoding="utf-8") as f:
                f.write("".join(json.dumps({"iteration": it, **r}, ensure_ascii=False) + "\n" for r in cuts))
    except Exception as exc:                          # noqa: BLE001 (기록 실패로 학습을 죽이지 않는다)
        log(f"TASK_DUMP_FAILED it={it} {type(exc).__name__}: {exc}")


def train(env, ppo, *, out_dir, iterations, receipt: dict, resume=None, device="cpu", seed=0, log=print, noise_std_min=None, resume_levels=None,
          resume_receipt_sha256=None):
    """`iterations` = 이 호출에서 돌 회 수. 돌려주는 값: 마지막 회 번호 · 저장 경로 목록."""
    import torch

    torch.manual_seed(seed)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    actor, critic, log_std = _policy_parts(ppo)
    actor.to(device), critic.to(device)
    log_std.data = log_std.data.to(device)
    log_floor = None
    if noise_std_min is not None:      # 탐색 잡음 하한 (손잡이 · 기본 꺼짐): policy std 가 이 값 아래로 내려가지 않게 매 optimizer 걸음 뒤 log_std 를 자른다
        if not 0.0 < float(noise_std_min) <= float(ppo.init_noise_std):
            raise ValueError(f"noise_std_min must be in (0, init_noise_std={ppo.init_noise_std}], got {noise_std_min}")
        log_floor = float(np.log(float(noise_std_min)))
        log_std.data.clamp_(min=log_floor)
        log(f"NOISE_STD_MIN {float(noise_std_min)} (policy std floor on)")
    params = list(actor.parameters()) + list(critic.parameters()) + [log_std]
    opt = torch.optim.Adam(params, lr=ppo.learning_rate)
    it0, lr = 0, ppo.learning_rate
    if resume_levels is not None and not resume:
        raise ValueError("resume_levels needs a resume checkpoint")
    if resume_levels is not None and getattr(getattr(env, "task", None), "pgcl", None) is None:
        raise ValueError("resume_levels needs a NavTask with PGCL on env.task")
    if resume:
        ck = torch.load(resume, map_location=device, weights_only=False)
        if ck.get("format") != CKPT_FORMAT:
            raise ValueError("resume file is not a teacher checkpoint")
        if ck["ppo"] != ppo.as_dict():
            raise ValueError("resume checkpoint was trained with a different PPO configuration")
        # 하위 교체 이어 학습 (lead 2026-11-29 21:02 · 기본 꺼짐): resume_receipt_sha256 은 진입점이 「옛 영수증과 lower 칸만 다름」 을 확인한 뒤에만 넘긴다
        want = receipt["receipt_sha256"] if resume_receipt_sha256 is None else resume_receipt_sha256
        if ck["receipt_sha256"] != want:
            raise ValueError("resume checkpoint belongs to a different start receipt (lower policy, rooms or plan differ)")
        from foothold_s2.nav import teacher_obs as _to, vdes_obs as _vd   # [12/05 갈래 V] 옛 2,401 칸 저장본 -> 0 열 끼워 이어 받기
        _lay = _to.TeacherObsLayout()
        if _vd.widen_checkpoint(ck, actor, critic, _lay.o_p + _lay.c_prev + _lay.x_m + _lay.subgoal):
            log(f"VDES_WARMSTART zero column at {_lay.o_p + _lay.c_prev + _lay.x_m + _lay.subgoal} (obs {_lay.total})")
        actor.load_state_dict(ck["actor"]); critic.load_state_dict(ck["critic"]); log_std.data.copy_(ck["log_std"]); opt.load_state_dict(ck["optimizer"])
        it0, lr = int(ck["iteration"]), float(ck["lr"])
        if resume_levels is not None:        # 기본 꺼짐: 켜면 PGCL 수준 분포 (저장본 안의 것 또는 글로 준 분포) 를 이어 받는다. 끄면 옛 동작 (수준 1 부터)
            levels = parse_resume_levels(resume_levels, env.n, seed)
            streak = None
            if levels == RESUME_LEVELS_CKPT:
                if "pgcl" not in ck:
                    raise ValueError("resume checkpoint has no pgcl state (saved before this knob): give a level:fraction distribution instead of 'checkpoint'")
                levels, streak = ck["pgcl"]["level"], ck["pgcl"]["streak"]
            hist = apply_resume_levels(env.task, levels, streak)
            log(f"RESUME_LEVELS mode={'checkpoint' if streak is not None else 'distribution'} spec={resume_levels} envs_by_level={json.dumps(hist)}")
    n, T = env.n, ppo.num_steps_per_env
    obs = env.reset()
    saved = []
    for it in range(it0 + 1, it0 + iterations + 1):
        t0 = time.time()
        O, A, LP, V, R, D = [], [], [], [], [], []
        kl_max = 0.0
        stats = {"task_reached": 0, "fell": 0, "task_fallback": 0, "task_new": 0, "task_winding": 0}
        with torch.no_grad():
            for _ in range(T):
                std = log_std.exp()
                mu = actor(obs)
                dist = torch.distributions.Normal(mu, std)
                a = dist.sample()
                v = critic(obs).squeeze(-1)
                nobs, r, d, to, info = env.step(a)
                # 시간 초과는 끝이 아니다: 다음 가치로 이어 받는다 (부트스트랩)
                r = r + ppo.gamma * v * to.float()
                O.append(obs), A.append(a), LP.append(dist.log_prob(a).sum(-1)), V.append(v), R.append(r), D.append(d.float())
                for k, v in info.items():
                    if k in stats or k.startswith(("term_", "fell_", "task_redraw", "table_")):
                        stats[k] = stats.get(k, 0) + v
                obs = nobs
            last_v = critic(obs).squeeze(-1)
        adv, gae = torch.zeros(T, n, device=device), torch.zeros(n, device=device)
        for t in reversed(range(T)):
            nv = last_v if t == T - 1 else V[t + 1]
            delta = R[t] + ppo.gamma * nv * (1 - D[t]) - V[t]
            gae = delta + ppo.gamma * ppo.lam * (1 - D[t]) * gae
            adv[t] = gae
        ret = adv + torch.stack(V)
        bO, bA, bLP = torch.stack(O).flatten(0, 1), torch.stack(A).flatten(0, 1), torch.stack(LP).flatten()
        bAdv, bRet = adv.flatten(), ret.flatten()
        bAdv = (bAdv - bAdv.mean()) / (bAdv.std() + 1e-8)
        total = bO.shape[0]
        mb = total // ppo.num_mini_batches
        for _ in range(ppo.num_learning_epochs):
            perm = torch.randperm(total, device=device)
            for k in range(ppo.num_mini_batches):
                idx = perm[k * mb:(k + 1) * mb]
                std = log_std.exp()
                dist = torch.distributions.Normal(actor(bO[idx]), std)
                lp = dist.log_prob(bA[idx]).sum(-1)
                ratio = (lp - bLP[idx]).exp()
                pg = -torch.min(ratio * bAdv[idx], ratio.clamp(1 - ppo.clip_param, 1 + ppo.clip_param) * bAdv[idx]).mean()
                vf = (critic(bO[idx]).squeeze(-1) - bRet[idx]).pow(2).mean()
                loss = pg + 0.5 * vf - ppo.entropy_coef * dist.entropy().sum(-1).mean()
                opt.zero_grad(); loss.backward()
                torch.nn.utils.clip_grad_norm_(params, ppo.max_grad_norm)
                opt.step()
                if log_floor is not None:
                    log_std.data.clamp_(min=log_floor)
            with torch.no_grad():       # 적응형 학습률: KL 이 목표의 두 배 넘으면 줄이고 절반 미만이면 키운다 (rsl-rl 방식)
                full = torch.distributions.Normal(actor(bO), log_std.exp())
                kl = (bLP - full.log_prob(bA).sum(-1)).mean().item()
            kl_max = max(kl_max, kl)
            lr = max(ppo.lr_min, lr / 1.5) if kl > ppo.desired_kl * 2 else min(ppo.lr_max, lr * 1.5) if 0 < kl < ppo.desired_kl / 2 else lr
            for g in opt.param_groups:
                g["lr"] = lr
        stats.update(getattr(env, "take_nav_stats", lambda: {})())
        row = {"iteration": it, "reward_mean": float(torch.stack(R).mean()), "value_loss": float(vf), "kl": kl, "kl_max": kl_max, "lr": lr,
               "noise_std": float(log_std.exp().mean()), "seconds": round(time.time() - t0, 2), **stats}
        log(json.dumps(row))
        if kl_max > ppo.kl_warn:
            log(f"KL_WARN it={it} kl_max={kl_max:.4f} kl_warn={ppo.kl_warn} lr={lr:.2e}")
        if it % ppo.save_interval == 0:
            path = out / f"model_{it}.pt"
            if path.exists():
                raise FileExistsError(f"{path} exists (never overwritten)")
            torch.save({"format": CKPT_FORMAT, "iteration": it, "ppo": ppo.as_dict(), "receipt_sha256": receipt["receipt_sha256"], "lr": lr,
                        "actor": actor.state_dict(), "critic": critic.state_dict(), "log_std": log_std.data, "optimizer": opt.state_dict(),
                        **({"pgcl": pgcl_state(env.task)} if getattr(getattr(env, "task", None), "pgcl", None) is not None else {})}, path)
            saved.append(str(path))
            dump_tasks(env, out, it, log)
    if iterations and it % ppo.save_interval != 0:        # 학습 끝이 저장 회차가 아니면 끝에서도 한 번
        dump_tasks(env, out, it, log)
    return it0 + iterations, saved
