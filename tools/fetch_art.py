#!/usr/bin/env python3
"""Download public-domain artwork listed in <spec>/sources.json into <work>/src/.

- Never upscales a Commons thumbnail: asks for 2600px but the API returns the
  original when it is smaller.
- Re-checks the saved file (size and pixel width) so a broken download cannot
  reach the render.
"""
from __future__ import annotations

import argparse
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

USER_AGENT = "MythologyStudio/2.0 (personal research; clghks86@gmail.com)"
API = "https://commons.wikimedia.org/w/api.php"
MIN_BYTES = 60_000
MIN_WIDTH = 900


def _request(url: str, timeout: float = 60) -> urllib.request.Request:
    return urllib.request.Request(url, headers={"User-Agent": USER_AGENT})


def image_info(title: str, width: int = 2600) -> dict:
    query = urllib.parse.urlencode({
        "action": "query", "format": "json", "titles": title,
        "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": width,
    })
    with urllib.request.urlopen(_request(f"{API}?{query}"), timeout=45) as response:
        data = json.load(response)
    pages = data.get("query", {}).get("pages", {})
    if not pages:
        return {}
    page = list(pages.values())[0]
    if "imageinfo" not in page:
        return {}
    info = page["imageinfo"][0]
    metadata = info.get("extmetadata", {})
    return {
        "source_url": info.get("thumburl") or info.get("url"),
        "original_url": info.get("url"),
        "width": info.get("width"),
        "height": info.get("height"),
        "license": (metadata.get("LicenseShortName") or {}).get("value", ""),
        "artist": re.sub("<[^>]+>", "", (metadata.get("Artist") or {}).get("value", "")).strip(),
    }


def fetch(spec: Path, work: Path, force: bool = False) -> dict:
    sources = json.loads((spec / "sources.json").read_text(encoding="utf-8"))
    scenes = json.loads((spec / "scenes.json").read_text(encoding="utf-8"))["scenes"]
    needed = {Path(scene["image"]).stem for scene in scenes}
    target = work / "src"
    target.mkdir(parents=True, exist_ok=True)
    report: dict[str, dict] = {}
    for slug in sorted(needed):
        entry = sources.get(slug)
        if not entry:
            raise SystemExit(f"sources.json has no entry for scene image '{slug}'")
        destination = target / f"{slug}.jpg"
        if destination.is_file() and destination.stat().st_size >= MIN_BYTES and not force:
            report[slug] = {"path": str(destination), "cached": True, **entry}
            print(f"cached   {slug:32s} {destination.stat().st_size // 1024} KiB")
            continue
        info: dict = {}
        for attempt in range(3):
            try:
                info = image_info(entry["title"])
                break
            except (urllib.error.URLError, TimeoutError) as exc:
                print(f"retry {attempt + 1} {slug}: {exc}")
                time.sleep(3)
        if not info.get("source_url"):
            raise SystemExit(f"cannot resolve Commons file for {slug}: {entry['title']}")
        for attempt in range(3):
            try:
                with urllib.request.urlopen(_request(info["source_url"], 180), timeout=180) as response:
                    payload = response.read()
                if len(payload) < MIN_BYTES:
                    raise ValueError(f"short download ({len(payload)} bytes)")
                destination.write_bytes(payload)
                break
            except Exception as exc:  # noqa: BLE001
                print(f"download retry {attempt + 1} {slug}: {exc}")
                time.sleep(4)
        else:
            raise SystemExit(f"download failed for {slug}")
        if info["width"] and info["width"] < MIN_WIDTH:
            raise SystemExit(f"{slug} is too small ({info['width']}px) for 1080p")
        report[slug] = {"path": str(destination), **info}
        print(f"fetched  {slug:32s} {info['width']}x{info['height']} {destination.stat().st_size // 1024} KiB")
        time.sleep(1.2)
    (work / "fetch-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch episode artwork from Wikimedia Commons")
    parser.add_argument("--spec", required=True, type=Path)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    fetch(args.spec, args.work, args.force)


if __name__ == "__main__":
    main()
