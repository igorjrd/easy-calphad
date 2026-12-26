import pytest

from easy_calphad import usage
from easy_calphad.monitor import SystemMonitor

GB = 1024**3


def write(root, files):
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)


@pytest.fixture
def clock(monkeypatch):
    now = [100.0]
    monkeypatch.setattr(usage.time, "monotonic", lambda: now[0])
    return now


def test_cgroup_v2_limits_and_cpu_between_readings(tmp_path, clock):
    write(
        tmp_path,
        {
            "memory.current": str(GB),
            "memory.max": str(2 * GB),
            "memory.stat": "anon 1\ninactive_file 1000\n",
            "cpu.max": "200000 100000",
            "cpu.stat": "usage_usec 1000000\nuser_usec 1\n",
        },
    )
    sampler = usage.Sampler(tmp_path)
    first = sampler.read()
    assert (first.memory_used, first.memory_total) == (GB - 1000, 2 * GB)
    assert first.container and first.cpu_count == 2 and first.cpu_percent is None
    clock[0] += 3
    write(tmp_path, {"cpu.stat": "usage_usec 4000000\n"})
    assert sampler.read().cpu_percent == pytest.approx(50)  # 3 s of CPU in 3 s on 2 cores


def test_cgroup_v1(tmp_path, clock):
    write(
        tmp_path,
        {
            "memory/memory.usage_in_bytes": str(GB),
            "memory/memory.limit_in_bytes": str(2 * GB),
            "memory/memory.stat": "total_inactive_file 0\n",
            "cpu/cpu.cfs_quota_us": "100000",
            "cpu/cpu.cfs_period_us": "100000",
            "cpuacct/cpuacct.usage": str(10**9),
        },
    )
    sampler = usage.Sampler(tmp_path)
    assert sampler.read().memory_total == 2 * GB
    clock[0] += 4
    write(tmp_path, {"cpuacct/cpuacct.usage": str(2 * 10**9)})
    assert sampler.read().cpu_percent == pytest.approx(25)


@pytest.mark.parametrize("files", [{}, {"memory.current": "1", "memory.max": "max"}])
def test_without_a_limit_reports_the_computer(tmp_path, files):
    write(tmp_path, files)
    reading = usage.Sampler(tmp_path).read()
    assert not reading.container
    assert 0 < reading.memory_used < reading.memory_total


def test_monitor_answers_only_pings(monkeypatch):
    monitor = SystemMonitor()
    sent = []
    monkeypatch.setattr(monitor, "send", sent.append)
    monitor._on_message(monitor, {"type": "other"}, [])
    monitor._on_message(monitor, {"type": "ping"}, [])
    assert [message["type"] for message in sent] == ["pong"]
    assert sent[0]["memory_total"] > 0
