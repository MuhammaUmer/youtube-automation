"""Analytics feedback loop: CTR + retention re-weight topic scoring.

Simple gradient-style update (AI algorithms, no heavy ML dependency):
topics whose videos beat the CTR/retention targets gain weight on the
features that predicted them; weak ones lose weight. Impressions under
100 = no decision (sample too small).
"""
from __future__ import annotations
import json
from dataclasses import dataclass
from pathlib import Path

from .topic_ranker import DEFAULT_WEIGHTS


@dataclass
class VideoStats:
    title: str
    impressions: int
    ctr: float            # 0..1, healthy 0.02..0.10
    avg_viewed: float     # 0..1, healthy 0.45..0.55 for 10-min video
    views: int = 0


class AnalyticsLoop:
    def __init__(self, weights_file: str = "data/weights.json", lr: float = 0.05):
        self.path = Path(weights_file)
        self.lr = lr
        self.weights = dict(DEFAULT_WEIGHTS)
        if self.path.exists():
            self.weights.update(json.loads(self.path.read_text()))

    def review(self, stats: list[VideoStats]) -> list[str]:
        notes = []
        for s in stats:
            if s.impressions < 100:
                notes.append(f"{s.title}: {s.impressions} impressions, "
                             "too small to judge, no change.")
                continue
            if s.ctr < 0.02:
                notes.append(f"{s.title}: CTR {s.ctr:.1%} low, "
                             "change title/thumbnail packaging.")
                self.weights["outlier"] -= self.lr
            elif s.ctr >= 0.05 and s.avg_viewed >= 0.45:
                notes.append(f"{s.title}: CTR {s.ctr:.1%}, retention "
                             f"{s.avg_viewed:.0%}, winner, more like this.")
                self.weights["outlier"] += self.lr
                self.weights["audience"] += self.lr / 2
            if s.avg_viewed < 0.35:
                notes.append(f"{s.title}: retention {s.avg_viewed:.0%} weak, "
                             "hook/payoff problem, not packaging.")
        self._save()
        return notes

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.weights, indent=2))
