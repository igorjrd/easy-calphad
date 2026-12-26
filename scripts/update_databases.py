"""Regenerates the bundled MatCalc databases so that pycalphad can read them.

    uv run python scripts/update_databases.py              # downloads from matcalc.at
    uv run python scripts/update_databases.py SOURCE_DIR   # uses already downloaded files

Only MatCalc-specific content is changed; Gibbs energy and magnetic parameters are kept.
The changes are recorded at the top of each file and in ``databases/NOTICE.md``.
"""

from __future__ import annotations

import re
import sys
import urllib.request
from pathlib import Path

from pycalphad import Database

BASE_URL = "https://www.matcalc.at/images/stories/Download/Database/"
FILES = ("mc_fe_v2062.tdb", "mc_ni_v2036.tdb", "mc_al_v2037.tdb")
TARGET = Path(__file__).resolve().parents[1] / "src" / "easy_calphad" / "databases"

HEADER = """\
$ ------------------------------------------------------------------------------
$ Adapted for pycalphad by easy-calphad from {url}
$ - REFERENCE_ELEMENT and ADD_COMPOSITION_SET commands were commented out.
$ - HMVA and SE parameters (not part of the Gibbs energy) were commented out.
$ - The free-text list of references at the end was commented out.
$ - ATTACH_CONTRIBUTION ... ORDER_DISORDER was rewritten as the equivalent
$   TYPE_DEFINITION ... DIS_PART.
{fixes}$ Gibbs energy and magnetic parameters are unchanged. License: see the original header below.
$ ------------------------------------------------------------------------------
"""

# A command starts a line (comments start with "$") and ends at the next "!".
UNSUPPORTED = re.compile(
    r"^[ \t]*(?:REFERENCE_ELEMENT|ADD_COMPOSITION_SET|ATTACH_CONTRIBUTION"
    # Parameter types that do not enter the Gibbs energy and pycalphad does not know.
    r"|PARAM(?:ETER)?[ \t]+(?:HMVA|SE)(?=[ \t(]))[^!]*!",
    re.MULTILINE,
)
# Typos in the published files: (wrong, right). Each one is listed in the file header.
TYPOS = {
    "mc_fe_v2062.tdb": [
        ("G(G_PHASE;FE:CU:SI;0)", "G(G_PHASE,FE:CU:SI;0)"),
        # Missing "!" terminator.
        (
            "L(LAVES_PHASE,MN,TI:NI;0) 273.00 +70000; 6000.00  N",
            "L(LAVES_PHASE,MN,TI:NI;0) 273.00 +70000; 6000.00  N !",
        ),
        # Stray "$": only a line that starts with it is a comment.
        ("6000.00  N$", "6000.00  N"),
    ],
}
# Phases meant for MatCalc's kinetic simulations, which pycalphad would report as part
# of the ordinary equilibrium: Cottrell atmospheres (BCC_DISL) and GP zones that, when
# disordered, are indistinguishable from the FCC matrix (GP_MAT).
REMOVED_PHASES = {"mc_fe_v2062.tdb": ["BCC_DISL"], "mc_al_v2037.tdb": ["GP_MAT"]}
PATTERN_TYPOS = (
    (re.compile(r"6000\.00\.00(?=[ \t]+N)"), "6000.00", "limit 6000.00.00 -> 6000.00"),
    (re.compile(r"(\) 273\.00) 273(?=[ \t]+\+)"), r"\1", "repeated lower limit 273"),
    (re.compile(r"(; 6000\.00[ \t]+N) ; 6000\.00[ \t]+N"), r"\1", "repeated upper limit"),
    (re.compile(r"\bREF:TEST\s+KOZE10\b", re.IGNORECASE), "REF:KOZE10", "two-word reference key"),
    (re.compile(r"\bREF:[ \t]+(?=\w)", re.IGNORECASE), "REF:", "space inside reference key"),
    (re.compile(r"(: MN : B :)  > >> 1 !"), r"\1 !", "stray text after CONSTITUENT MNB4"),
)
ORDER_DISORDER = re.compile(
    r"^[ \t]*ATTACH_CONTRIBUTION\s+(\w+)\s+(\w+)\s+ORDER_DISORDER\s*!", re.MULTILINE
)


def comment_out(match: re.Match) -> str:
    return "\n".join(f"$ {line}" for line in match.group(0).split("\n"))


def comment_references(text: str) -> str:
    """Comments out the free-text reference list at the end of the file."""
    start = re.search(r"^(?:LIST_OF_REFERENCES|A00201-0)\b", text, re.MULTILINE)
    if not start:
        return text
    head, tail = text[: start.start()], text[start.start() :]
    if re.search(r"^[ \t]*(?:PARAMETER|PHASE|FUNCTION|CONSTITUENT)\b", tail, re.MULTILINE):
        raise ValueError("Thermodynamic data found after the reference list")
    return head + "\n".join(f"$ {line}" for line in tail.split("\n"))


def remove_phase(text: str, phase: str) -> str:
    """Comments out the definition and the parameters of a phase."""
    command = re.compile(
        rf"^[ \t]*(?:(?:PHASE|CONST\w*)[ \t]+{phase}(?![\w])|PARAM\w*[ \t]+\w+\({phase},"
        rf"|ATTACH_CONTRIBUTION[ \t]+{phase}(?![\w]))[^!]*!",
        re.MULTILINE,
    )
    text, count = command.subn(comment_out, text)
    if not count:
        raise ValueError(f"Phase {phase} not found")
    return text


def adapt(text: str, removed: tuple[str, ...] | list[str] = ()) -> str:
    text = comment_references(text)
    for phase in removed:
        text = remove_phase(text, phase)
    pairs = ORDER_DISORDER.findall(text)
    attached = len(re.findall(r"^[ \t]*ATTACH_CONTRIBUTION\b", text, re.MULTILINE))
    if attached != len(pairs):
        raise ValueError("Unknown ATTACH_CONTRIBUTION variant")
    text = UNSUPPORTED.sub(comment_out, text)

    used = set(re.findall(r"^[ \t]*TYPE_DEF\w*\s+(\S)", text, re.MULTILINE))
    free = (char for char in "ZXQJKWY" if char not in used)
    for ordered, disordered in pairs:
        char = next(free)
        phase = re.compile(rf"^([ \t]*PHASE[ \t]+{ordered}[ \t]+)(%\S*)", re.MULTILINE)
        text, found = phase.subn(
            lambda m, char=char, ordered=ordered, disordered=disordered: (
                f" TYPE_DEFINITION {char} GES AMEND_PHASE_DESCRIPTION {ordered} "
                f"DIS_PART {disordered} !\n{m[1]}{m[2]}{char}"
            ),
            text,
        )
        if found != 1:
            raise ValueError(f"PHASE {ordered} not found")
    return text


def main() -> None:
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    for name in FILES:
        url = BASE_URL + name
        if source:
            data = (source / name).read_bytes()
        else:
            with urllib.request.urlopen(url, timeout=60) as response:
                data = response.read()
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = data.decode("cp1252", errors="replace")
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        fixes = ""
        for wrong, right in TYPOS.get(name, ()):
            if text.count(wrong) != 1:
                raise ValueError(f"{name}: expected one occurrence of {wrong}")
            text = text.replace(wrong, right)
            fixes += f"$ - Typo fixed: {wrong} -> {right}\n"
        for pattern, right, label in PATTERN_TYPOS:
            text, count = pattern.subn(right, text)
            if count:
                fixes += f"$ - Typo fixed ({count}x): {label}\n"
        removed = REMOVED_PHASES.get(name, [])
        if removed:
            fixes += f"$ - Phases for kinetic simulations commented out: {', '.join(removed)}\n"
        text = HEADER.format(url=url, fixes=fixes) + adapt(text, removed)
        database = Database.from_string(text, fmt="tdb")  # fails before writing
        TARGET.mkdir(parents=True, exist_ok=True)
        (TARGET / name).write_text(text, encoding="utf-8", newline="\n")
        print(f"{name}: {len(database.elements)} elements, {len(database.phases)} phases")


if __name__ == "__main__":
    main()
