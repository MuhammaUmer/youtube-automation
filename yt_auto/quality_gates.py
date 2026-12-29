"""Quality gates: fail = no upload. Blind work is banned."""
from __future__ import annotations
import re
from dataclasses import dataclass

from .models import VideoPackage


@dataclass
class GateResult:
    passed: bool
    failures: list[str]


class QualityGates:
    def check(self, pkg: VideoPackage) -> GateResult:
        f: list[str] = []
        if not (20 <= len(pkg.title) <= 70):
            f.append(f"title length {len(pkg.title)} not in 20..70")
        if not re.search(r"\d", pkg.title[:40]):
            f.append("no number/stakes in first 40 chars of title")
        if len(pkg.description.split()) < 400 and not pkg.is_short:
            f.append("description under 400 words")
        if sum(len(t) + 2 for t in pkg.tags) > 500:
            f.append("tags over quoted 500-char limit")
        words = pkg.thumbnail_text.split()
        if not pkg.is_short and not (2 <= len(words) <= 5):
            f.append("thumbnail text must be 2-5 words")
        if pkg.thumbnail_text and pkg.thumbnail_text.lower() in pkg.title.lower():
            f.append("thumbnail repeats title instead of completing it")
        if not pkg.file_path:
            f.append("no video file")
        if pkg.is_short:
            if pkg.duration_sec and pkg.duration_sec > 60:
                f.append("short over 60 seconds")
            if not pkg.related_long_url:
                f.append("short missing related long-video link")
        else:
            if pkg.duration_sec and pkg.duration_sec < 480:
                f.append("long video under 8 minutes")
        if "welcome" in pkg.script[:80].lower():
            f.append("welcome intro in hook (banned)")
        return GateResult(passed=not f, failures=f)
