"""Run from apps/studio, or use the convenience npm scripts at the root."""

import argparse


def main():
    parser = argparse.ArgumentParser(description="Infinite Floppy Studio")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser(
        "setup", help="Download and check the pinned local models and server"
    )
    web = sub.add_parser("serve", help="Launch the loopback disk studio")
    web.add_argument("--port", default=8318, type=int)
    args = parser.parse_args()
    if args.command == "setup":
        from .models import main as setup

        setup()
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
