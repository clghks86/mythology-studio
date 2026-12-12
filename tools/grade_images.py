#!/usr/bin/env python3
"""Grade episode artwork to one classical, warm palette at exactly 2400x1350 (16:9).

Every source is cover-cropped (no letterbox, no black bars, no gold frame edges),
scaled with lanczos, mildly sharpened for 1080p, then colour-matched:

  * inset crop trims the physical frame/margins of museum photographs
  * anchor picks which horizontal band of a tall painting to keep (top/center/bottom)
  * eq + colorbalance pull every picture toward the same warm, slightly muted varnish
  * a soft vignette keeps the subtitle area calm

Run with --compare to also write before/after samples for a visual check.
"""
from __future__ import annotations

import argparse
import json
import shlex
import subprocess
from pathlib import Path

TARGET_W, TARGET_H = 2400, 1350
GRADE = ",".join([
    "unsharp=5:5:0.55:5:5:0.0",
    "eq=contrast=1.05:brightness=0.005:saturation=0.84:gamma={gamma:.2f}",
    "colorbalance=rs=0.05:gs=0.015:bs=-0.06",
    "vignette=PI/5.2",
])


def build_filter(anchor: str, inset: float, zoom: float = 1.0, gamma: float = 1.03) -> str:
    parts: list[str] = []
    if inset > 0:
        parts.append(
            f"crop=iw*{1 - 2 * inset:.4f}:ih*{1 - 2 * inset:.4f}:iw*{inset:.4f}:ih*{inset:.4f}"
        )
    if zoom > 1.0:
        parts.append(f"crop=iw/{zoom:.3f}:ih/{zoom:.3f}:(iw-iw/{zoom:.3f})/2:(ih-ih/{zoom:.3f})/2")
    parts.append(f"scale={TARGET_W}:{TARGET_H}:force_original_aspect_ratio=increase:flags=lanczos")
    if anchor == "top":
        y = "0"
    elif anchor == "bottom":
        y = f"ih-{TARGET_H}"
    else:
        y = f"(ih-{TARGET_H})/2"
    parts.append(f"crop={TARGET_W}:{TARGET_H}:(iw-{TARGET_W})/2:{y}")
    parts.append(GRADE.format(gamma=gamma))
    return ",".join(parts)


def probe_size(ffprobe: str, path: Path) -> tuple[int, int]:
    result = subprocess.run(
        [ffprobe, "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height", "-of", "csv=s=x:p=0", str(path)],
        capture_output=True, text=True, check=True,
    )
    width, height = result.stdout.strip().split("x")
    return int(width), int(height)


def grade(spec: Path, work: Path, ffmpeg: str, ffprobe: str, force: bool = False,
          compare: Path | None = None) -> dict:
    sources = json.loads((spec / "sources.json").read_text(encoding="utf-8"))
    scenes = json.loads((spec / "scenes.json").read_text(encoding="utf-8"))["scenes"]
    target = work / "graded"
    target.mkdir(parents=True, exist_ok=True)
    report: dict[str, dict] = {}
    seen: set[str] = set()
    for scene in scenes:
        slug = Path(scene["image"]).stem
        if slug in seen:
            continue
        seen.add(slug)
        entry = sources[slug]
        source = work / "src" / f"{slug}.jpg"
        if not source.is_file():
            raise SystemExit(f"missing source image: {source}")
        destination = target / f"{slug}.jpg"
        if destination.is_file() and destination.stat().st_size > 80_000 and not force:
            width, height = probe_size(ffprobe, destination)
            report[slug] = {"path": str(destination), "width": width, "height": height, "cached": True}
            print(f"cached   {slug:32s} {width}x{height}")
            continue
        vf = build_filter(entry.get("anchor", "center"), float(entry.get("inset", 0)),
                          float(entry.get("zoom", 1.0)), float(entry.get("gamma", 1.03)))
        command = [
            ffmpeg, "-y", "-loglevel", "error", "-i", str(source),
            "-vf", vf, "-frames:v", "1", "-q:v", "2", str(destination),
        ]
        subprocess.run(command, check=True, capture_output=True, text=True)
        width, height = probe_size(ffprobe, destination)
        if (width, height) != (TARGET_W, TARGET_H):
            raise SystemExit(f"{slug} graded to {width}x{height}, expected {TARGET_W}x{TARGET_H}")
        report[slug] = {"path": str(destination), "width": width, "height": height,
                        "anchor": entry.get("anchor", "center"), "inset": entry.get("inset", 0)}
        print(f"graded   {slug:32s} {width}x{height}  anchor={entry.get('anchor', 'center')}")
        if compare is not None:
            compare.mkdir(parents=True, exist_ok=True)
            subprocess.run(
                [ffmpeg, "-y", "-loglevel", "error", "-i", str(destination),
                 "-vf", "scale=640:-2", "-frames:v", "1", "-q:v", "3", str(compare / f"{slug}.jpg")],
                check=True, capture_output=True, text=True,
            )
    (work / "grade-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"graded {len(report)} images -> {target}")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Cover-crop and grade episode artwork")
    parser.add_argument("--spec", required=True, type=Path)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--ffmpeg", default="/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg")
    parser.add_argument("--ffprobe", default="/opt/homebrew/opt/ffmpeg-full/bin/ffprobe")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--compare", type=Path, default=None)
    args = parser.parse_args()
    grade(args.spec, args.work, args.ffmpeg, args.ffprobe, args.force, args.compare)


if __name__ == "__main__":
    main()
