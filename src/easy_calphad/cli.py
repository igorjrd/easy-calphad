"""``easy-calphad``: opens the app in the browser.

easy-calphad [start|run] [DATABASE ...]   the app (Voilà); the default command
easy-calphad lab [DATABASE ...]           JupyterLab, to also use Python
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from collections.abc import Sequence
from importlib.metadata import version
from pathlib import Path

from . import DATABASES_VARIABLE

NOTEBOOK = Path(__file__).parent / "app.ipynb"
LAB_COPY = Path("easy-calphad.ipynb")
#: Command used when none is given, so that ``easy-calphad my.tdb`` works.
DEFAULT_COMMAND = "start"


def _database(value: str) -> str:
    if value.lower().startswith(("http://", "https://")):
        return value
    path = Path(value).expanduser().resolve()
    if not path.is_file():
        raise argparse.ArgumentTypeError(f"file not found: {value}")
    # Absolute, because the kernel does not run in the current folder.
    return str(path)


def _add_server_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "databases",
        nargs="*",
        type=_database,
        metavar="DATABASE",
        help="your own .tdb/.dat/.json catalog (path or URL), besides the bundled ones",
    )
    parser.add_argument("--port", type=int, help="port of the local server")
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="easy-calphad",
        description="CALPHAD calculations in the browser. Without a command, runs 'start'.",
    )
    parser.add_argument("--version", action="version", version=version("easy-calphad"))
    commands = parser.add_subparsers(dest="command", metavar="COMMAND")
    start = commands.add_parser(
        "start", aliases=["run"], help="open the app (default)", description="Open the app."
    )
    lab = commands.add_parser(
        "lab",
        help="open JupyterLab, to also use Python",
        description=f"Open JupyterLab with {LAB_COPY} in the current folder.",
    )
    for command in (start, lab):
        _add_server_options(command)
    return parser


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    argv = list(sys.argv[1:] if argv is None else argv)
    known = {"start", "run", "lab", "-h", "--help", "--version"}
    if not argv or argv[0] not in known:
        argv.insert(0, DEFAULT_COMMAND)
    args = build_parser().parse_args(argv)
    if args.command == "run":
        args.command = "start"
    return args


def command(args: argparse.Namespace) -> list[str]:
    options = []
    if args.port is not None:
        options.append(f"--port={args.port}")
    if args.no_browser:
        options.append("--no-browser")
    if args.command == "lab":
        return [sys.executable, "-m", "jupyterlab", str(LAB_COPY), *options]
    return [sys.executable, "-m", "voila", str(NOTEBOOK), *options]


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    if args.command == "lab" and not LAB_COPY.exists():
        shutil.copyfile(NOTEBOOK, LAB_COPY)
    environment = {**os.environ, DATABASES_VARIABLE: json.dumps(args.databases)}
    try:
        return subprocess.call(command(args), env=environment)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
