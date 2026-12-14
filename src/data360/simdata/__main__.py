"""CLI: python -m data360.simdata [--profile smoke|full] [--data-root PATH]."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from data360.simdata.constants import PROFILES
from data360.simdata.pipeline import generate_all


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m data360.simdata",
        description=(
            "Generate deterministic Mashreq simulated source extracts, policy documents, "
            "and hero-scenario ground truth."
        ),
    )
    parser.add_argument(
        "--profile",
        choices=sorted(PROFILES),
        default="smoke",
        help="smoke = small committed fixtures; full = demo-scale history",
    )
    parser.add_argument(
        "--data-root",
        type=Path,
        default=Path("data"),
        help="Output root (default: ./data)",
    )
    parser.add_argument(
        "--sources-only",
        action="store_true",
        help="Skip documents and ground truth",
    )
    parser.add_argument(
        "--docs-only",
        action="store_true",
        help="Skip source extracts and ground truth",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print summary as JSON",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.sources_only and args.docs_only:
        print("Choose at most one of --sources-only / --docs-only", file=sys.stderr)
        return 2

    result = generate_all(
        args.data_root,
        profile=args.profile,
        sources=not args.docs_only,
        documents=not args.sources_only,
        ground_truth=not args.sources_only and not args.docs_only,
    )
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Simdata profile={result['profile']} → {result['data_root']}")
        print(f"  manifest: {result['manifest']}")
        print(f"  systems:  {result['systems']}")
        print(f"  docs:     {result['documents']} files")
        print(f"  ground:   {result['ground_truth']}")
        print(f"  defects:  {result['defect_count']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
