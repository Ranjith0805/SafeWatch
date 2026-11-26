"""Unit tests for the alarm rule (run: pytest)."""
from app.alarm import AlarmLogic


def test_normal_stays_normal():
    a = AlarmLogic()
    assert [a.update(0.1) for _ in range(5)] == ["NORMAL"] * 5


def test_one_spike_is_only_a_warning():
    a = AlarmLogic()
    assert a.update(0.95) == "WARNING"
    assert a.update(0.2) == "NORMAL"


def test_three_high_windows_ring_the_alarm():
    a = AlarmLogic()
    assert [a.update(0.9) for _ in range(3)] == ["WARNING", "WARNING", "ALARM"]


def test_video_plus_audio_alarms_faster():
    a = AlarmLogic()
    assert [a.update(0.65, 0.5) for _ in range(2)] == ["WARNING", "ALARM"]
