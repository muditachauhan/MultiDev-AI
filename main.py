"""Command-line entry point for the MultiDev AI Planner Agent."""

import argparse
import sys
from pathlib import Path

from agents.planner import PlannerAgent, PlannerError


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Turn a software requirement into a structured development plan."
    )
    parser.add_argument(
        "requirement",
        nargs="?",
        help="The software requirement, in quotes. If omitted, you will be prompted.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional path where the Markdown plan should be saved.",
    )
    args = parser.parse_args()

    requirement = args.requirement or input("Describe the software you want to build: ")

    try:
        plan = PlannerAgent().run(requirement)
        if args.output:
            args.output.write_text(plan + "\n", encoding="utf-8")
            print(f"Plan saved to {args.output}")
        else:
            print(plan)
        return 0
    except (PlannerError, ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nPlanning cancelled.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
