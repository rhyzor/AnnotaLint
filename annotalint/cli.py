from __future__ import annotations

import argparse
import sys
from pathlib import Path

from annotalint import __version__
from annotalint.engine import audit
from annotalint.loader import SpecLoadError
from annotalint.render import render_html, render_json, render_text, write_report
from annotalint.validators.dataset import DatasetLoadError


_SAMPLE_SPEC = '''version: 1
name: Customer support intents
task: single-label classification
labels:
  - name: billing
    description: Questions about invoices, charges, payments, and refunds.
    examples:
      - "Why was I charged twice?"
      - "I need a copy of my invoice."
  - name: technical
    description: Problems using the product, including errors, crashes, and bugs.
    examples:
      - "The app crashes when I open settings."
      - "I receive an error when I upload a file."
  - name: account_access
    description: Problems signing in or accessing an existing account.
    examples:
      - "I cannot reset my password."
      - "My account is locked."
guidelines:
  - id: refund-is-billing
    text: Refund requests belong to billing unless the issue is only about account access.
    applies_to: [billing]
    excludes: [technical]
'''


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="annotalint",
        description="Lint annotation guidelines and check labeled datasets.",
    )
    parser.add_argument("--version", action="version", version=f"AnnotaLint {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Create an example AnnotaLint YAML file.")
    init_parser.add_argument("path", nargs="?", default="guidelines.yaml")
    init_parser.add_argument("--force", action="store_true", help="Overwrite an existing file.")

    audit_parser = subparsers.add_parser("audit", help="Audit a spec and optionally a dataset.")
    audit_parser.add_argument("spec", help="Path to a AnnotaLint YAML file.")
    audit_parser.add_argument("--dataset", help="Optional .csv or .jsonl dataset.")
    audit_parser.add_argument("--text-column", default="text", help="Dataset text field (default: text).")
    audit_parser.add_argument("--label-column", default="label", help="Dataset label field; use --no-label-column for unlabeled data.")
    audit_parser.add_argument("--no-label-column", action="store_true", help="Only validate text rows, not label values.")
    audit_parser.add_argument("--format", choices=("text", "json", "html"), default="text")
    audit_parser.add_argument("--output", help="Write the report to this file instead of stdout.")
    audit_parser.add_argument("--fail-on", choices=("error", "warning", "never"), default="error",
                              help="Exit with code 1 at or above this severity (default: error).")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    if args.command == "init":
        path = Path(args.path)
        if path.exists() and not args.force:
            print(f"Refusing to overwrite {path}. Use --force to replace it.", file=sys.stderr)
            return 2
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_SAMPLE_SPEC, encoding="utf-8")
        print(f"Created {path}")
        print(f"Next: annotalint audit {path}")
        return 0

    try:
        report = audit(
            args.spec,
            dataset_path=args.dataset,
            text_column=args.text_column,
            label_column=None if args.no_label_column else args.label_column,
        )
    except (SpecLoadError, DatasetLoadError) as exc:
        print(f"AnnotaLint error: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        content = render_json(report)
    elif args.format == "html":
        content = render_html(report)
    else:
        content = render_text(report)

    if args.output:
        write_report(content, args.output)
        print(f"Report written to {args.output}")
    else:
        print(content)

    if args.fail_on == "error" and report.error_count:
        return 1
    if args.fail_on == "warning" and (report.error_count or report.warning_count):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
