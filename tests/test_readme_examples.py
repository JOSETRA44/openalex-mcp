"""Every `openalex ...` command shown in the README must parse.

The README once showed `-f "publication_year:>2021"` as a filter, but `-f` is
`--format`, so the documented command failed with a usage error. Parsing every
example against the real parser keeps the docs honest without touching the
network.
"""

from __future__ import annotations

import re
import shlex
from pathlib import Path

import pytest

from openalex_mcp.cli.parser import parse_args

README = Path(__file__).resolve().parents[1] / "README.md"


def _cli_examples() -> list[str]:
    text = README.read_text(encoding="utf-8")
    blocks = re.findall(r"```(?:bash|sh)\n(.*?)```", text, re.DOTALL)
    commands = []
    for block in blocks:
        for line in block.splitlines():
            if not line.startswith("openalex "):
                continue
            # Drop a trailing comment, then anything after a pipe or redirect.
            line = line.split(" #", 1)[0]
            line = re.split(r"\s[|>]\s", line, maxsplit=1)[0]
            commands.append(line.strip())
    return commands


EXAMPLES = _cli_examples()


def test_the_readme_has_cli_examples() -> None:
    assert len(EXAMPLES) >= 10, EXAMPLES


@pytest.mark.parametrize("command", EXAMPLES)
def test_readme_cli_example_parses(command: str) -> None:
    argv = shlex.split(command)[1:]
    try:
        parse_args(argv)
    except SystemExit as exc:  # argparse reports usage errors this way
        if exc.code == 0:  # --version / --help exit successfully
            return
        pytest.fail(f"README example does not parse (exit {exc.code}): {command}")
