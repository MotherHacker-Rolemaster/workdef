"""workdef - command-line interface for the WorkDef toolkit.

Subcommands:
    workdef validate <path>

Exit codes: 0 no errors, 1 validation errors, 2 usage error.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from workdef import __version__
from workdef.validator import validate


def _printable(text: str, encoding: str) -> str:
    """`text` with backslash escapes for what `encoding` cannot write, such as a lone surrogate."""
    return text.encode(encoding, "backslashreplace").decode(encoding)


def cmd_validate(args: argparse.Namespace) -> int:
    if not Path(args.path).is_dir():
        print(f"ERROR: not a directory: {args.path}", file=sys.stderr)
        return 2
    result = validate(args.path)
    print(_printable(result.summary(), sys.stdout.encoding or "utf-8"))
    return 0 if result.valid else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="workdef", description="Tooling for WorkDef packages.")
    parser.add_argument("--version", action="version", version=f"workdef {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_validate = sub.add_parser("validate", help="Validate a campaign or mission directory.")
    p_validate.add_argument("path", help="Directory of the campaign or mission.")
    p_validate.set_defaults(func=cmd_validate)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
