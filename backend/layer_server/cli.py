"""``layer-server`` command line."""

from __future__ import annotations

import argparse
import logging


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="layer-server")
    sub = parser.add_subparsers(dest="command", required=True)
    serve = sub.add_parser("serve", help="Run the layer server")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument("--reload", action="store_true", help="Reload on code changes")
    sub.add_parser(
        "prepare-data",
        help="Create the databases and load the seed sources, then exit "
        "(bakes a ready catalog into an image so startup needs no network)",
    )
    args = parser.parse_args(argv)

    if args.command == "serve":
        import uvicorn

        logging.basicConfig(level=logging.INFO)
        uvicorn.run(
            "layer_server.app:create_app",
            factory=True,
            host=args.host,
            port=args.port,
            reload=args.reload,
        )
    elif args.command == "prepare-data":
        import asyncio

        logging.basicConfig(level=logging.INFO)
        asyncio.run(prepare_data())


async def prepare_data() -> None:
    """Run the server's startup (databases, Terracotta sync, seeds) once, without serving."""
    from .app import create_app

    app = create_app()
    async with app.router.lifespan_context(app):
        pass


if __name__ == "__main__":
    main()
