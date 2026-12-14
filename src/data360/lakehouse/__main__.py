"""CLI: python -m data360.lakehouse run-all"""

from __future__ import annotations

import argparse
import sys

from data360.lakehouse.runner import load_pipeline_definition, run_pipeline


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m data360.lakehouse")
    sub = parser.add_subparsers(dest="cmd", required=True)

    run_p = sub.add_parser("run-all", help="Run bronze → silver → gold")
    run_p.add_argument("--target", default="all", choices=["bronze", "silver", "gold", "all"])
    run_p.add_argument(
        "--force-fixtures",
        action="store_true",
        help="Overwrite fallback fixtures (ignored when WS-A MANIFEST present)",
    )

    sub.add_parser("describe", help="Print declarative pipeline definition")

    args = parser.parse_args(argv)

    if args.cmd == "describe":
        definition = load_pipeline_definition()
        print(definition.model_dump_json(indent=2))
        return 0

    if args.cmd == "run-all":

        def _print(event) -> None:
            bits = [event.event]
            if event.stage:
                bits.append(event.stage)
            if event.table:
                bits.append(event.table)
            if event.message:
                bits.append(event.message)
            if event.rows_out is not None:
                bits.append(f"rows_out={event.rows_out}")
            if event.quarantined is not None:
                bits.append(f"quarantined={event.quarantined}")
            if event.dq_score is not None:
                bits.append(f"dq={event.dq_score}")
            print(" · ".join(bits), flush=True)

        run = run_pipeline(
            args.target,
            emit=_print,
            force_fixtures=bool(args.force_fixtures),
        )
        print(
            f"\nDone: run_id={run.run_id} status={run.status} layers={list(run.layers)}",
            flush=True,
        )
        return 0 if run.status == "succeeded" else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
