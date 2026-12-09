"""Command-line entry point for Mythology Studio."""

import argparse

from .config import Settings
from .diagnostics import check_media_tools
from .demo import build_demo_episode


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mythology-studio", description="Local mythology motion comic tools")
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("check", help="check FFmpeg and FFprobe availability")
    subparsers.add_parser("demo", help="render the local five-scene M1 sample episode")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "check":
        settings = Settings()
        statuses = check_media_tools(settings.ffmpeg_binary, settings.ffprobe_binary)
        for status in statuses:
            if status.available:
                print(f"{status.name}: installed ({status.path})")
            else:
                print(f"{status.name}: NOT FOUND ({status.executable}); install it with Homebrew: brew install ffmpeg")
        return 0 if all(status.available for status in statuses) else 1
    if args.command == "demo":
        output = build_demo_episode(Settings().episodes_dir, Settings().ffmpeg_binary, Settings().ffprobe_binary)
        print(f"demo rendered: {output}")
        return 0
    build_parser().print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
