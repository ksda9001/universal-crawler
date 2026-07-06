from __future__ import annotations

import argparse
import asyncio
from pathlib import Path
import sys

from .config import CrawlConfig
from .engine import CrawlerEngine


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="universal-crawler")
    subcommands = parser.add_subparsers(dest="command", required=True)
    crawl = subcommands.add_parser("crawl", help="crawl a website")
    crawl.add_argument("url", help="starting HTTP or HTTPS URL")
    crawl.add_argument("--output", required=True, help="output directory")
    crawl.add_argument("--max-depth", type=int, default=3)
    crawl.add_argument("--max-urls", type=int, default=5000)
    crawl.add_argument("--concurrency", type=int, default=32)
    crawl.add_argument("--per-host", type=int, default=8)
    crawl.add_argument("--timeout", type=float, default=20.0)
    crawl.add_argument("--retries", type=int, default=2)
    crawl.add_argument(
        "--no-third-party-assets",
        action="store_true",
        help="skip third-party static assets",
    )
    return parser


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    return build_parser().parse_args(argv)


def config_from_args(args: argparse.Namespace) -> CrawlConfig:
    return CrawlConfig(
        start_url=args.url,
        output_dir=Path(args.output),
        max_depth=args.max_depth,
        max_urls=args.max_urls,
        concurrency=args.concurrency,
        per_host=args.per_host,
        timeout=args.timeout,
        retries=args.retries,
        include_third_party_assets=not args.no_third_party_assets,
    )


async def run_crawl(config: CrawlConfig) -> dict:
    return await CrawlerEngine(config).run()


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        if args.command == "crawl":
            config = config_from_args(args)
            summary = asyncio.run(run_crawl(config))
            print(
                "Crawl {state}: downloaded={downloaded} failed={failed} skipped={skipped}".format(
                    **summary
                )
            )
            return 0
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
