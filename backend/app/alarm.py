"""Alarm rule: fuse video + audio over time so one noisy window can't trigger a false alarm.

NORMAL  : visual < 0.50
WARNING : visual >= 0.50
ALARM   : visual >= 0.80 for 3 windows in a row (~3 s)
          OR visual >= 0.60 AND audio danger >= 0.30 for 2 windows in a row
"""
from . import config as C


class AlarmLogic:
    def __init__(self, persist=C.PERSIST, persist_av=C.PERSIST_AV):
        self.hi = 0
        self.av = 0
        self.persist = persist
        self.persist_av = persist_av

    def update(self, visual: float, audio: float = 0.0) -> str:
        self.hi = self.hi + 1 if visual >= C.V_HI else 0
        self.av = self.av + 1 if (visual >= C.V_MID and audio >= C.A_HI) else 0
        if self.hi >= self.persist or self.av >= self.persist_av:
            return "ALARM"
        if visual >= C.WARN:
            return "WARNING"
        return "NORMAL"
