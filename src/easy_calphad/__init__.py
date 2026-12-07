"""calphad-ipywidget with a catalog of databases ready to use."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from calphad_ipywidget import CalphadWidget

__all__ = ["CATALOG", "app"]

#: JSON catalog of the bundled databases.
CATALOG = Path(__file__).parent / "databases" / "catalog.json"

#: Extra databases handed over by the command line (JSON list of paths or URLs).
DATABASES_VARIABLE = "EASY_CALPHAD_DATABASES"


def app(*databases: Any, **options: Any) -> CalphadWidget:
    """Returns the widget with the bundled databases available.

    ``databases`` accepts anything ``CalphadWidget`` does (path, URL, JSON catalog...);
    they are listed before the bundled ones, so the first of them is opened.
    ``options`` are passed on to ``CalphadWidget``.
    """
    from_command_line = json.loads(os.environ.get(DATABASES_VARIABLE, "[]"))
    return CalphadWidget([*from_command_line, *databases, CATALOG], **options)
