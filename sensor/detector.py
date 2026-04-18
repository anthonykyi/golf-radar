import time


class ShotDetector:
    def __init__(self, speed_threshold_kmh=30.0, cooldown_s=2.0):
        self.speed_threshold = speed_threshold_kmh
        self.cooldown_s = cooldown_s

        self._in_shot = False
        self._peak = None
        self._last_detection_time = 0.0

    def update(self, target):
        now = time.time()

        if target is None:
            return self._check_shot_end(now)

        speed = abs(target["speed_kmh"])

        if speed >= self.speed_threshold:
            self._in_shot = True
            self._last_detection_time = now

            if self._peak is None or speed > abs(self._peak["speed_kmh"]):
                self._peak = target.copy()

        elif self._in_shot:
            return self._check_shot_end(now)

        return None

    def _check_shot_end(self, now):
        if not self._in_shot:
            return None

        elapsed = now - self._last_detection_time
        if elapsed >= self.cooldown_s:
            shot = self._peak.copy()
            shot["peak_speed_kmh"] = abs(shot["speed_kmh"])
            self._reset()
            return shot

        return None

    def _reset(self):
        self._in_shot = False
        self._peak = None
        self._last_detection_time = 0.0
