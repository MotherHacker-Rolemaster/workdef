"""workdef - command-line interface for the WorkDef toolkit.

Subcommands:
    workdef validate <path>
    workdef check-bindings <path> --map <file>

Exit codes: 0 no errors, 1 validation or binding errors, 2 usage error.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from workdef import __version__, bindings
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


def cmd_check_bindings(args: argparse.Namespace) -> int:
    try:
        report = bindings.check(args.path, args.map)
    except bindings.UsageError as error:
        print(_printable(f"ERROR: {error}", sys.stderr.encoding or "utf-8"), file=sys.stderr)
        return 2
    for line in report.lines():
        print(_printable(line, sys.stdout.encoding or "utf-8"))
    return 0 if report.valid else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="workdef", description="Tooling for WorkDef packages.")
    parser.add_argument("--version", action="version", version=f"workdef {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_validate = sub.add_parser("validate", help="Validate a campaign or mission directory.")
    p_validate.add_argument("path", help="Directory of the campaign or mission.")
    p_validate.set_defaults(func=cmd_validate)

    p_bindings = sub.add_parser(
        "check-bindings", help="Check that the agentdef: bindings of a campaign or mission resolve."
    )
    p_bindings.add_argument("path", help="Directory of the campaign or mission.")
    p_bindings.add_argument("--map", required=True, help="YAML file from agent name to directory.")
    p_bindings.set_defaults(func=cmd_check_bindings)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
