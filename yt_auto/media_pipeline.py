"""Media pipeline interfaces + ffmpeg compose command builder.

Stock footage and TTS are interfaces: plug Pexels/Pixabay (free API key
in .env) and any TTS (edge-tts is free) without touching the pipeline.
No cartoon, no static photo animation, no clip reuse: the compose
builder takes a list of distinct full-motion clips.
"""
from __future__ import annotations
import subprocess
from abc import ABC, abstractmethod
from pathlib import Path


class StockProvider(ABC):
    @abstractmethod
    def fetch(self, query: str, count: int, out_dir: Path) -> list[Path]:
        """Return local paths of licensed-free clips. Record source/license."""


class LocalStock(StockProvider):
    """Use clips you already downloaded into a folder (zero API)."""
    def __init__(self, folder: str = "data/stock"):
        self.folder = Path(folder)

    def fetch(self, query: str, count: int, out_dir: Path) -> list[Path]:
        clips = sorted(self.folder.glob("*.mp4"))
        if len(clips) < count:
            raise FileNotFoundError(
                f"need {count} clips in {self.folder}, found {len(clips)}. "
                "Download licensed-free stock (Pexels/Pixabay) there first.")
        return clips[:count]


class TtsProvider(ABC):
    @abstractmethod
    def speak(self, text: str, out_path: Path) -> Path:
        """Synthesize narration to an audio file."""


class EdgeTts(TtsProvider):
    """Free Microsoft Edge TTS via the edge-tts package (pip install edge-tts)."""
    def __init__(self, voice: str = "en-US-ChristopherNeural"):
        self.voice = voice

    def speak(self, text: str, out_path: Path) -> Path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["edge-tts", "--voice", self.voice, "--text", text,
                        "--write-media", str(out_path)], check=True)
        return out_path


class FfmpegComposer:
    """Builds (and optionally runs) the ffmpeg command that joins clips,
    narration and low documentary music into one 1280x720 video.
    Shorts: 720x1280 vertical crop.
    Hardware target: 8GB RAM, NO GPU. CPU-only libx264, preset veryfast,
    threads capped, ONE render at a time (queue, never parallel)."""
    def __init__(self, ffmpeg: str = "ffmpeg", preset: str = "veryfast",
                 threads: int = 2):
        self.ffmpeg = ffmpeg
        self.preset = preset
        self.threads = threads

    def build_command(self, clips: list[Path], narration: Path,
                      out_path: Path, vertical: bool = False) -> list[str]:
        if len(clips) != len(set(clips)):
            raise ValueError("clip reuse detected, every clip must be unique")
        cmd = [self.ffmpeg, "-y"]
        for c in clips:
            cmd += ["-i", str(c)]
        cmd += ["-i", str(narration)]
        size = "720:1280" if vertical else "1280:720"
        streams = "".join(
            f"[{i}:v]scale={size}:force_original_aspect_ratio=increase,"
            f"crop={size},setsar=1[v{i}];" for i in range(len(clips)))
        concat = "".join(f"[v{i}]" for i in range(len(clips)))
        filt = streams + f"{concat}concat=n={len(clips)}:v=1:a=0[vout]"
        cmd += ["-filter_complex", filt, "-map", "[vout]",
                "-map", f"{len(clips)}:a", "-c:v", "libx264",
                "-preset", self.preset, "-threads", str(self.threads),
                "-crf", "23", "-c:a", "aac", "-b:a", "128k",
                "-shortest", str(out_path)]
        return cmd

    def compose(self, clips, narration, out_path, vertical=False) -> Path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(self.build_command(clips, narration, out_path, vertical),
                       check=True)
        return out_path


class RenderQueue:
    """Sequential render queue for 8GB RAM / no GPU laptops.
    Jobs run ONE at a time, in order. Never parallel: two ffmpeg
    renders on 8GB will swap and crawl. No local AI model anywhere:
    script/TTS are cloud API or template, stock is 720p download."""

    def __init__(self, composer: FfmpegComposer | None = None):
        self.composer = composer or FfmpegComposer()
        self.jobs: list[tuple] = []

    def add(self, clips, narration, out_path, vertical=False) -> None:
        self.jobs.append((clips, narration, out_path, vertical))

    def run_all(self) -> list[Path]:
        done = []
        while self.jobs:
            clips, narration, out_path, vertical = self.jobs.pop(0)
            done.append(self.composer.compose(clips, narration, out_path, vertical))
        return done
