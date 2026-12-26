"""Indicator of the kernel's availability, with the CPU and memory it has.

The browser asks and the kernel answers: a kernel that is gone cannot warn anyone, so
it is the missing answer that tells. See ``static/monitor.js``.
"""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any

import anywidget

from .usage import Sampler

__all__ = ["SystemMonitor"]

_STATIC = Path(__file__).parent / "static"


class SystemMonitor(anywidget.AnyWidget):
    """A status line: kernel connected or not, CPU and memory."""

    _esm = _STATIC / "monitor.js"
    _css = _STATIC / "monitor.css"

    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)
        self._sampler = Sampler()
        self.on_msg(self._on_message)

    def _on_message(self, _widget, content, _buffers) -> None:
        if isinstance(content, dict) and content.get("type") == "ping":
            self.send({"type": "pong", **asdict(self._sampler.read())})
