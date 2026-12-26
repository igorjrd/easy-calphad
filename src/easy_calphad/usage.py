"""CPU and memory used by the machine, or by the container the kernel runs in.

In a container with limits (as on Binder), ``psutil`` reports the whole host, so the
numbers come from the container's cgroup (version 2 or 1) when it sets a limit.
"""

from __future__ import annotations

import contextlib
import os
import time
from dataclasses import dataclass
from pathlib import Path

import psutil

CGROUP = Path("/sys/fs/cgroup")
# cgroup v1 writes a huge number when there is no limit.
_UNLIMITED = 1 << 60


@dataclass(frozen=True)
class Usage:
    memory_used: int  # bytes
    memory_total: int  # bytes
    cpu_percent: float | None  # of the available cores; None until there are two readings
    cpu_count: float
    container: bool


def _read(path: Path) -> str | None:
    try:
        return path.read_text().strip()
    except OSError:
        return None


def _number(path: Path) -> int | None:
    text = _read(path)
    return int(text) if text and text.lstrip("-").isdigit() else None


def _field(path: Path, name: str) -> int:
    for line in (_read(path) or "").splitlines():
        key, _, value = line.partition(" ")
        if key == name:
            return int(value)
    return 0


def _memory(root: Path) -> tuple[int, int] | None:
    """(used, limit) of the container, or None if it has no memory limit."""
    for current, limit, stat, inactive in (
        ("memory.current", "memory.max", "memory.stat", "inactive_file"),
        (
            "memory/memory.usage_in_bytes",
            "memory/memory.limit_in_bytes",
            "memory/memory.stat",
            "total_inactive_file",
        ),
    ):
        used, total = _number(root / current), _number(root / limit)
        if used is not None and total is not None and total < _UNLIMITED:
            # The file cache that can be dropped does not count, as in ``docker stats``.
            return max(used - _field(root / stat, inactive), 0), total
    return None


def _cpu_seconds(root: Path) -> float | None:
    """CPU time used so far by the container."""
    if microseconds := _field(root / "cpu.stat", "usage_usec"):
        return microseconds / 1e6
    nanoseconds = _number(root / "cpuacct" / "cpuacct.usage")
    return None if nanoseconds is None else nanoseconds / 1e9


def _cpu_limit(root: Path) -> float:
    """Cores available: the cgroup quota, else ``CPU_LIMIT`` (JupyterHub), else all."""
    quota, _, period = (_read(root / "cpu.max") or "").partition(" ")
    if quota.isdigit() and period.isdigit():
        return int(quota) / int(period)
    quota_v1 = _number(root / "cpu" / "cpu.cfs_quota_us")
    period_v1 = _number(root / "cpu" / "cpu.cfs_period_us")
    if quota_v1 and quota_v1 > 0 and period_v1:
        return quota_v1 / period_v1
    with contextlib.suppress(ValueError):
        if (limit := float(os.environ.get("CPU_LIMIT", ""))) > 0:
            return limit
    return float(psutil.cpu_count() or 1)


class Sampler:
    """Reads the usage; the CPU percentage is the average since the previous reading."""

    def __init__(self, root: Path = CGROUP):
        self._root = root
        self._previous: tuple[float, float] | None = None
        psutil.cpu_percent()  # the first call only sets the reference

    def read(self) -> Usage:
        memory = _memory(self._root)
        if memory is None:
            system = psutil.virtual_memory()
            return Usage(
                memory_used=system.total - system.available,
                memory_total=system.total,
                cpu_percent=psutil.cpu_percent(),
                cpu_count=float(psutil.cpu_count() or 1),
                container=False,
            )
        cores = _cpu_limit(self._root)
        return Usage(*memory, self._container_cpu(cores), cores, container=True)

    def _container_cpu(self, cores: float) -> float | None:
        seconds = _cpu_seconds(self._root)
        if seconds is None:
            return None
        previous, self._previous = self._previous, (time.monotonic(), seconds)
        if previous is None:
            return None
        elapsed = self._previous[0] - previous[0]
        if elapsed <= 0:
            return None
        return min(max(100 * (seconds - previous[1]) / elapsed / cores, 0.0), 100.0)
