"""NVIDIA · v2 정책의 높이 입력(187 칸)만 바꾸는 평가 옵션. 환경 · 지형 · 판정은 그대로 둔다.

  flat    모든 칸을 상수 하나로 (평지에서 걸을 때의 값). 정책은 발밑 지형을 못 본다.
  error   정답 스캔에 START 복원 오차(복원 - 정답, m)를 더한다. 오차 원자료는 npz: err (seq, step, 187) · length (seq,) · terrain (seq,).
          env 는 자기 지형 이름의 판 하나를 골라 스텝 순서대로 쓰고, 에피소드가 새로 시작하면 다시 고른다.

높이 입력은 «몸통 높이 - 지면 높이 - 0.5» 라서 지면을 e 만큼 높게 잘못 보면 입력은 e 만큼 작아진다.
"""

import inspect

import numpy as np
import torch

CELLS = 187


def pick_error(err, length, seq, step):
    """err (S,T,C) 에서 env 마다 (판, 스텝) 한 줄. 판이 짧으면 처음부터 되풀이한다."""
    return err[seq, step.long() % length[seq]]


class ErrorBank:
    def __init__(self, path, seed):
        z = np.load(path)
        self.err, self.length = torch.as_tensor(z["err"]), torch.as_tensor(z["length"]).long()
        self.names = [str(n) for n in z["terrain"]]
        if self.err.ndim != 3 or self.err.shape[2] != CELLS or not torch.isfinite(self.err).all() or int(self.length.min()) < 1:
            raise ValueError("복원 오차 원자료의 꼴이 다르다: %r" % (tuple(self.err.shape),))
        self.rng, self.seq = np.random.default_rng(seed), None

    def _choose(self, env, ids):
        order = list(env.cfg.scene.terrain.terrain_generator.sub_terrains)
        types = env.scene.terrain.terrain_types.cpu().numpy()
        for i in ids:
            pool = [k for k, n in enumerate(self.names) if n == order[int(types[i])]]
            if not pool:
                raise RuntimeError("복원 오차 원자료에 지형 %s 이 없다" % order[int(types[i])])
            self.seq[i] = int(self.rng.choice(pool))

    def sample(self, env):
        step = getattr(env, "episode_length_buf", None)
        if step is None:                                              # 관측 관리자가 꼴을 재는 첫 호출
            return torch.zeros(env.num_envs, CELLS, device=env.device)
        if self.seq is None:
            self.err, self.length = self.err.to(env.device).float(), self.length.to(env.device)
            self.seq = torch.zeros(env.num_envs, dtype=torch.long, device=env.device)
            self._choose(env, range(env.num_envs))
        else:
            self._choose(env, (step == 0).nonzero().flatten().tolist())
        return pick_error(self.err, self.length, self.seq, step)


def install(env_cfg, mode, *, value=None, bank=None, seed=42):
    """관측 항의 함수를 감싼다. 돌려주는 값은 기록용 문자열."""
    term = env_cfg.observations.policy.height_scan
    inner = term.func

    if mode == "flat":
        if value is None or not -1.0 <= float(value) <= 1.0:
            raise ValueError("flat 은 -1..1 상수를 줘야 한다: %r" % (value,))

        def scan(env, **params):
            return torch.full_like(inner(env, **params), float(value))

        note = "높이 입력 187 칸을 상수 %.4f 로 바꿈" % float(value)
    elif mode == "error":
        source = ErrorBank(bank, seed)

        def scan(env, **params):
            return inner(env, **params) - source.sample(env)

        note = "높이 입력에 START 복원 오차를 더함: %s" % bank
    else:
        raise ValueError("모르는 scan 방식: %r" % (mode,))

    scan.__signature__ = inspect.signature(inner)          # 관측 관리자가 인자 이름을 설정과 견준다
    term.func = scan
    return note
