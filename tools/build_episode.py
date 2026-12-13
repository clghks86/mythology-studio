#!/usr/bin/env python3
"""Render one episode from a spec directory using the mythology-studio renderer.

    python tools/build_episode.py --spec episodes/prometheus-002 --work ~/mythology-samples/prometheus-v2

Free pipeline only: Edge TTS narration, public-domain artwork, public-domain music.
The script is resumable: existing per-scene audio is reused, and --skip-render
recomputes the timeline (subtitles, metadata, description) without touching FFmpeg.
Narration voice comes from the spec (voice/rate/pitch); use a fresh work directory or
--force-tts when changing it so cached audio from another voice is not reused.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(os.environ.get("MYTHOLOGY_REPO", Path.home() / "mythology-studio"))
FFMPEG = os.environ.get("MYTHOLOGY_FFMPEG", "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg")
FFPROBE = os.environ.get("MYTHOLOGY_FFPROBE", "/opt/homebrew/opt/ffmpeg-full/bin/ffprobe")
sys.path.insert(0, str(REPO / "src"))

from mythology_studio.infrastructure.storage import EpisodeStorage  # noqa: E402
from mythology_studio.rendering import FFmpegRenderer, RenderScene  # noqa: E402
from mythology_studio.rendering.ffmpeg import SubtitleCue, Transition, write_srt  # noqa: E402

MOTIONS = {"zoom_in": "zoom_in", "zoom_out": "zoom_out", "pan_right": "pan", "pan_left": "pan"}


def run(command: list[str], timeout: float = 1800) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"{command[0]} failed: {(result.stderr or result.stdout)[-2000:]}")
    return result


def probe_duration(path: Path) -> float:
    result = run([FFPROBE, "-v", "error", "-show_entries", "format=duration",
                  "-of", "default=nw=1:nk=1", str(path)])
    return float(result.stdout.strip())


def synthesize(text: str, voice: str, rate: str, destination: Path, pitch: str | None = None) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    command = ["edge-tts", "--voice", voice, "--rate", rate]
    if pitch:
        command += ["--pitch", pitch]
    command += ["--text", text, "--write-media", str(destination)]
    run(command, timeout=300)


def pad_audio(source: Path, destination: Path, padding: float) -> None:
    run([FFMPEG, "-y", "-loglevel", "error", "-i", str(source),
         "-af", f"apad=pad_dur={padding}", "-c:a", "aac", "-b:a", "192k", str(destination)])


def scene_lines(scene: dict) -> str:
    return " ".join(scene["lines"])


def prepare_audio(spec: dict, episode_dir: Path, force: bool = False) -> list[float]:
    padding = float(spec.get("padding_seconds", 0.8))
    durations: list[float] = []
    for index, scene in enumerate(spec["scenes"], start=1):
        raw = episode_dir / "audio" / f"scene-{index:02d}.mp3"
        padded = episode_dir / "audio" / f"scene-{index:02d}.m4a"
        text = scene_lines(scene)
        if force or not raw.is_file() or raw.stat().st_size < 1000:
            synthesize(text, spec["voice"], spec["rate"], raw, spec.get("pitch"))
            print(f"tts  [{index:02d}] {scene['title']}  {len(text)}자  {spec['voice']} {spec['rate']} {spec.get('pitch', '')}", flush=True)
            time.sleep(0.4)
        pad_audio(raw, padded, padding)
        durations.append(round(probe_duration(padded), 3))
    return durations


def write_timeline(spec: dict, episode_dir: Path, durations: list[float]) -> dict:
    clock = 0.0
    timeline, cues, chapters = [], [], []
    for index, (scene, duration) in enumerate(zip(spec["scenes"], durations), start=1):
        lines = scene["lines"]
        cues.append(SubtitleCue(round(clock + 0.3, 3), round(clock + duration - 0.3, 3), "\n".join(lines)))
        timeline.append({
            "scene": index,
            "title": scene["title"],
            "image": scene["image"],
            "motion": scene["motion"],
            "transition": scene["transition"],
            "start": round(clock, 3),
            "seconds": round(duration, 3),
        })
        chapters.append((round(clock, 3), scene["title"]))
        clock += duration
    total = round(clock, 3)
    srt = write_srt(cues, episode_dir / "subtitles" / f"{spec['episode']['id']}.srt", total)
    return {"total": total, "timeline": timeline, "cues": cues, "srt": srt, "chapters": chapters}


def stamp(seconds: float) -> str:
    minutes, secs = divmod(int(round(seconds)), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes:02d}:{secs:02d}"


def write_description(spec: dict, episode_dir: Path, timeline: dict, sources: dict) -> Path:
    episode = spec["episode"]
    used: list[str] = []
    for scene in timeline["timeline"]:
        slug = Path(scene["image"]).stem
        if slug not in used:
            used.append(slug)
    chapters = "\n".join(f"{stamp(start)} {title}" for start, title in timeline["chapters"])
    credits = "\n".join(f"· {sources[slug].get('credit', sources[slug]['artist'])}"
                        for slug in used if slug in sources)
    body = f"""{episode['synopsis']}

{chapters}

―
삽화 (Wikimedia Commons, 퍼블릭 도메인)
{credits}

음악 Erik Satie — Gymnopédie No.1 (퍼블릭 도메인 음원, Wikimedia Commons)
내레이션 AI 음성(Edge TTS)
원전 참고 헤시오도스 《신통기》, 아이스킬로스 《결박된 프로메테우스》 — 대본은 자체 창작

#그리스신화 #로마신화 #프로메테우스 #신화 #서사극장
"""
    destination = episode_dir / "metadata" / "youtube-description.txt"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(body, encoding="utf-8")
    return destination


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", required=True, type=Path)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--skip-render", action="store_true")
    parser.add_argument("--force-tts", action="store_true")
    args = parser.parse_args()

    spec_dir = args.spec.resolve()
    work = args.work.resolve()
    spec = json.loads((spec_dir / "scenes.json").read_text(encoding="utf-8"))
    sources = json.loads((spec_dir / "sources.json").read_text(encoding="utf-8"))
    episode = spec["episode"]
    storage = EpisodeStorage(work / "episodes")
    episode_dir = storage.create_episode(episode["id"])

    for slug, source in sources.items():
        graded = work / "graded" / f"{slug}.jpg"
        if not graded.is_file():
            raise SystemExit(f"missing graded image, run grade_images.py first: {graded}")

    durations = prepare_audio(spec, episode_dir, args.force_tts)
    timeline = write_timeline(spec, episode_dir, durations)
    total = timeline["total"]
    speech = sum(durations)
    print(f"scenes={len(durations)} total={total:.1f}s ({total / 60:.2f} min)", flush=True)
    print(f"avg scene {total / len(durations):.1f}s  min {min(durations):.1f}s  max {max(durations):.1f}s", flush=True)

    (episode_dir / "storyboard").mkdir(parents=True, exist_ok=True)
    (episode_dir / "storyboard" / "scenes.json").write_text(
        json.dumps({"episode": episode, "total_seconds": total, "scenes": timeline["timeline"]},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    script = "# " + episode["title"] + "\n\n" + "\n\n".join(
        f"## {scene['no']:02d}. {scene['title']}\n\n" + "\n".join(scene["lines"]) for scene in spec["scenes"]
    ) + "\n"
    (episode_dir / "script").mkdir(parents=True, exist_ok=True)
    (episode_dir / "script" / "script.md").write_text(script, encoding="utf-8")
    description = write_description(spec, episode_dir, timeline, sources)

    if args.skip_render:
        print(json.dumps({"ok": True, "skip_render": True, "total_seconds": total,
                          "description": str(description)}, ensure_ascii=False))
        return 0

    renderer = FFmpegRenderer(ffmpeg=FFMPEG, ffprobe=FFPROBE, timeout=3600)
    scenes: list[RenderScene] = []
    for index, (scene, duration) in enumerate(zip(spec["scenes"], durations), start=1):
        scenes.append(RenderScene(
            image=work / "graded" / f"{Path(scene['image']).stem}.jpg",
            audio=episode_dir / "audio" / f"scene-{index:02d}.m4a",
            duration=duration,
            motion=MOTIONS[scene["motion"]],
            seed=index * 7 % 11,
            direction="right" if scene["motion"] == "pan_right" else "left",
            transition=Transition.FADE if scene["transition"] == "fade" else Transition.CUT,
        ))
    final = renderer.render(
        scenes, episode_dir / "render" / "final.mp4",
        subtitles=timeline["cues"],
        background_music=work / spec["music"],
        music_volume=spec["music_volume"],
        ducking=True,
        font_path=work / spec["font"],
        fade_duration=1.2,
    )
    measured = probe_duration(final)
    print(f"render -> {final}  {final.stat().st_size / 1e6:.1f} MB  {measured:.1f}s", flush=True)

    metadata = {
        "episode": episode, "scenes": len(scenes), "total_seconds": total,
        "measured_seconds": round(measured, 3),
        "scene_seconds": {"min": min(durations), "max": max(durations), "avg": round(total / len(durations), 2)},
        "voice": spec["voice"], "rate": spec["rate"], "pitch": spec.get("pitch"), "music": spec["music"], "music_volume": spec["music_volume"],
        "font": spec["font"], "padding_seconds": spec.get("padding_seconds", 0.8),
        "renderer": {"ffmpeg": FFMPEG, "resolution": "1920x1080", "fps": 30, "codec": "h264/aac"},
        "artwork": sorted({Path(scene["image"]).stem for scene in spec["scenes"]}),
        "timeline": timeline["timeline"],
        "description": str(description),
    }
    (episode_dir / "metadata").mkdir(parents=True, exist_ok=True)
    (episode_dir / "metadata" / "production.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=1), encoding="utf-8")

    registered = []
    for path in [final, timeline["srt"], episode_dir / "storyboard" / "scenes.json",
                 episode_dir / "script" / "script.md", description]:
        registered.append(storage.register_file(episode["id"], path.relative_to(episode_dir)))
    print(json.dumps({
        "ok": True, "final": str(final), "total_seconds": total, "measured_seconds": round(measured, 3),
        "scenes": len(scenes), "manifest": str(episode_dir / "manifest.json"),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
