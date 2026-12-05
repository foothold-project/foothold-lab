"""Training terms aligned to the fixed exit-search benchmark behavior thresholds."""
import numpy as np

from foothold_s2.nav import grade_map

REVERSE = -0.35
DWELL = -0.05
TURN = 0.15

class BehaviorReward:
    def __init__(self, n, tick_s, guided_scan=False, reverse_weight=REVERSE):
        if not np.isclose(tick_s, 0.1):
            raise ValueError(f"Behavior reward expects 0.1 s control ticks, got {tick_s}")
        self.tick = 0
        self.guided_scan = guided_scan
        self.reverse_weight = float(reverse_weight)
        self.scan_paid = np.zeros(n)
        self.xy = np.empty((81, n, 2))
        self.episode = np.zeros(n, dtype=int)
        self.run_sign = np.zeros(n, dtype=np.int8)
        self.run_length = np.zeros(n, dtype=int)
        self.previous_sign = np.zeros(n, dtype=np.int8)
        self.previous_yaw = np.zeros(n)
        self.previous_start = np.full(n, -1000)
        self.flips = np.full((n, 3), -1000)
        self.flip_origins = self.flips.copy()
        self.local_start = np.zeros(n, dtype=int)
        self.low = np.full((n, 2), np.inf)
        self.high = np.full((n, 2), -np.inf)
        self.turn_direction = np.zeros(n, dtype=np.int8)
        self.turn_run = np.zeros(n, dtype=int)
        self.turn_paid = np.zeros(n, dtype=int)

    def reset(self, ids):
        self.episode[ids] = self.tick
        self.run_sign[ids] = self.run_length[ids] = self.previous_sign[ids] = 0
        self.previous_start[ids] = -1000
        self.flips[ids] = self.flip_origins[ids] = -1000
        self.local_start[ids] = self.tick
        self.low[ids], self.high[ids] = np.inf, -np.inf
        self.turn_direction[ids] = self.turn_run[ids] = self.turn_paid[ids] = 0
        self.scan_paid[ids] = 0

    @staticmethod
    def line_blocked(xy, goal, grade):
        direction = goal - xy
        distance = np.linalg.norm(direction)
        if distance <= .6:
            return False
        offsets = np.arange(.35, min(1.36, distance), grade.res / 2)
        cells = np.floor((xy + offsets[:, None] * direction / distance) / grade.res).astype(int)
        shape = np.asarray(grade.grade.shape)
        if not ((cells >= 0) & (cells < shape)).all():
            return False
        return bool(np.any(grade.grade[cells[:, 0], cells[:, 1]] == grade_map.BLOCKED))

    @staticmethod
    def clearance(xy, bearing, grade):
        direction = np.array([np.cos(bearing), np.sin(bearing)])
        offsets = np.arange(.35, 1.66, grade.res)
        cells = np.floor((xy + offsets[:, None] * direction) / grade.res).astype(int)
        shape = np.asarray(grade.grade.shape)
        valid = ((cells >= 0) & (cells < shape)).all(axis=1)
        passable = np.zeros(len(offsets), dtype=bool)
        passable[valid] = grade.grade[cells[valid, 0], cells[valid, 1]] != grade_map.BLOCKED
        obstacle = np.flatnonzero(~passable)
        return offsets[obstacle[0]] if len(obstacle) else 1.66

    def scan_guidance(self, xy, yaw, commands, active, local_ticks, goal, grades, rooms):
        speed = np.linalg.norm(commands[:, :2], axis=1)
        spin = commands[:, 2]
        shaped = np.zeros(len(xy))
        promising = active & (local_ticks >= 20) & (speed < .30) & (np.abs(spin) >= .10) & (self.scan_paid < 1.5)
        for i in np.flatnonzero(promising):
            grade = grades[int(rooms[i])]
            if not self.line_blocked(xy[i], goal[i], grade):
                continue
            dx, dy = goal[i] - xy[i]
            center = np.arctan2(dy, dx)
            sides = (center + 1.05, center - 1.05)
            offset = [float(np.arctan2(np.sin(q - yaw[i]), np.cos(q - yaw[i]))) for q in sides]
            side = max(range(2), key=lambda j: (self.clearance(xy[i], sides[j], grade), -abs(offset[j])))
            if abs(offset[side]) < .18:
                continue
            aligned = float(np.clip(np.sign(offset[side]) * spin[i] / .75, 0.0, 1.0))
            proposed = TURN * aligned * (1.0 - speed[i] / .30)
            shaped[i] = min(proposed, 1.5 - self.scan_paid[i])
        self.scan_paid += shaped
        return shaped

    def step(self, xy, yaw, cmd_vx, speed, yaw_rate, done, goal, grades, rooms, commands=None):
        t = self.tick
        self.xy[t % len(self.xy)] = xy
        active = ~done
        signs = np.where(active & (np.abs(cmd_vx) >= .10), np.sign(cmd_vx), 0).astype(np.int8)
        self.run_length[:] = np.where(signs == self.run_sign, self.run_length + 1, 1)
        self.run_sign[:] = signs
        stable = (signs != 0) & (self.run_length >= 3)
        reverse = ((self.run_length == 3) & stable & (self.previous_sign == -signs)
                   & (np.cos(yaw - self.previous_yaw) > 0))
        ids = np.flatnonzero(reverse)
        self.flips[ids, :2] = self.flips[ids, 1:]
        self.flip_origins[ids, :2] = self.flip_origins[ids, 1:]
        self.flips[ids, 2] = t
        self.flip_origins[ids, 2] = self.previous_start[ids]
        penalized = np.zeros(len(xy), dtype=bool)
        for i in ids:
            start = int(self.flip_origins[i, 0])
            if start >= self.episode[i] and t - start < 80:
                positions = self.xy[np.arange(start, t + 1) % len(self.xy), i]
                penalized[i] = np.linalg.norm(np.ptp(positions, axis=0)) <= .90
        self.previous_sign[stable], self.previous_yaw[stable] = signs[stable], yaw[stable]
        self.previous_start[stable] = t - 2

        np.minimum(self.low, xy, out=self.low)
        np.maximum(self.high, xy, out=self.high)
        moved = np.linalg.norm(self.high - self.low, axis=1) > .65
        self.low[moved], self.high[moved] = xy[moved], xy[moved]
        self.local_start[moved] = t
        local_ticks = t - self.local_start + 1

        if self.guided_scan:
            if commands is None:
                raise ValueError("Guided scan requires applied velocity commands")
            scan_value = self.scan_guidance(xy, yaw, commands, active, local_ticks, goal, grades, rooms)
        else:
            eligible = active & (local_ticks >= 20) & (speed <= .12) & (np.abs(yaw_rate) >= .35)
            turn = np.where(eligible, np.sign(yaw_rate), 0).astype(np.int8)
            self.turn_run[:] = np.where(turn == self.turn_direction, self.turn_run + 1, 1)
            self.turn_direction[:] = turn
            scan = np.zeros(len(xy), dtype=bool)
            for i in np.flatnonzero(eligible & (self.turn_run >= 4) & (self.turn_paid < 10)):
                scan[i] = self.line_blocked(xy[i], goal[i], grades[int(rooms[i])])
            self.turn_paid[scan] += 1
            scan_value = TURN * scan
        self.tick += 1
        return {"r_local_reverse": self.reverse_weight * penalized,
                "r_local_dwell": DWELL * (active & (local_ticks >= 120)),
                "r_blocked_scan": scan_value}
