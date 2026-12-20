"""Run from apps/studio, or use the convenience npm scripts at the root."""

import argparse
import math


def main():
    parser = argparse.ArgumentParser(description="Infinite Floppy Studio")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser(
        "setup", help="Download and check the pinned local models and server"
    )
    costs = sub.add_parser(
        "costs",
        help="List local generation costs including failed or cancelled attempts",
    )
    costs.add_argument("--json", action="store_true", help="Output a JSON array")
    costs.add_argument(
        "--benchmark",
        nargs="*",
        metavar="RUN",
        help="Read benchmark files or directories relative to the repository. No paths selects the published runs.",
    )
    costs.add_argument(
        "--rate", type=float, help="Recalculate GPU estimates at this USD per kWh"
    )
    web = sub.add_parser("serve", help="Launch the loopback disk studio")
    web.add_argument("--port", default=8318, type=int)
    args = parser.parse_args()
    if args.command == "setup":
        from .models import main as setup

        setup()
    if args.command == "costs":
        from .ledger import show

        if args.rate is not None and (not math.isfinite(args.rate) or args.rate < 0):
            costs.error("--rate must be a non-negative, finite amount")
        try:
            show(args.json, args.benchmark, args.rate)
        except (OSError, KeyError, TypeError, ValueError) as error:
            costs.error(f"Cannot read costs: {error}")
    if args.command == "serve":
        import uvicorn

        uvicorn.run(
            "studio.api:create_app",
            factory=True,
            host="127.0.0.1",
            port=args.port,
            access_log=False,
        )


if __name__ == "__main__":
    main()
