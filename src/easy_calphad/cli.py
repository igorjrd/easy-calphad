"""``easy-calphad``: opens the app in the browser."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

from . import DATABASES_VARIABLE

NOTEBOOK = Path(__file__).parent / "app.ipynb"
LAB_COPY = Path("easy-calphad.ipynb")


def _database(value: str) -> str:
    if value.lower().startswith(("http://", "https://")):
        return value
    path = Path(value).expanduser().resolve()
    if not path.is_file():
        raise argparse.ArgumentTypeError(f"file not found: {value}")
    # Absolute, because the kernel does not run in the current folder.
    return str(path)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="easy-calphad", description="CALPHAD calculations in the browser."
    )
    parser.add_argument(
        "databases",
        nargs="*",
        type=_database,
        metavar="DATABASE",
        help="your own .tdb/.dat/.json catalog (path or URL), besides the bundled ones",
    )
    parser.add_argument(
        "--lab",
        action="store_true",
        help=f"open JupyterLab with {LAB_COPY} in the current folder, to also use Python",
    )
    parser.add_argument("--port", type=int, help="port of the local server")
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")
    return parser


def command(args: argparse.Namespace) -> list[str]:
    options = []
    if args.port is not None:
        options.append(f"--port={args.port}")
    if args.no_browser:
        options.append("--no-browser")
    if args.lab:
        return [sys.executable, "-m", "jupyterlab", str(LAB_COPY), *options]
    return [sys.executable, "-m", "voila", str(NOTEBOOK), *options]


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.lab and not LAB_COPY.exists():
        shutil.copyfile(NOTEBOOK, LAB_COPY)
    environment = {**os.environ, DATABASES_VARIABLE: json.dumps(args.databases)}
    try:
        return subprocess.call(command(args), env=environment)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
