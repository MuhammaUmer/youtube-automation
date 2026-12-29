"""Core data models (dataclasses, OOP)."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class SlotKind(str, Enum):
    LONG = "long"
    SHORT = "short"


class SlotStatus(str, Enum):
    PLANNED = "planned"
    MADE = "made"
    QC_PASSED = "qc_passed"
    SCHEDULED = "scheduled"
    LIVE = "live"
    FAILED = "failed"


@dataclass
class Topic:
    title_seed: str
    country: str = "UK"               # UK / DE / US / CA focus
    outlier_score: float = 0.5        # 0..1 how proven the angle is
    audience_fit: float = 0.5         # 0..1 UK/DE/US/CA interest
    trend_value: float = 0.5          # 0..1 current search/trend heat
    competition: float = 0.5          # 0..1 higher = more competition (bad)

    def score(self, weights: dict | None = None) -> float:
        w = weights or {"outlier": 0.4, "audience": 0.3, "trend": 0.2, "competition": -0.1}
        return (w["outlier"] * self.outlier_score + w["audience"] * self.audience_fit
                + w["trend"] * self.trend_value + w["competition"] * self.competition)


@dataclass
class Slot:
    kind: SlotKind
    publish_at: datetime              # timezone-aware
    topic: Topic | None = None
    title: str = ""
    status: SlotStatus = SlotStatus.PLANNED
    video_id: str = ""
    file_path: str = ""

    @property
    def label(self) -> str:
        return f"{self.kind.value} {self.publish_at.strftime('%Y-%m-%d %H:%M %Z')}"


@dataclass
class VideoPackage:
    """Everything one upload needs. Quality gates inspect this."""
    title: str
    description: str
    tags: list[str] = field(default_factory=list)
    file_path: str = ""
    thumbnail_path: str = ""
    thumbnail_text: str = ""
    script: str = ""
    duration_sec: int = 0
    is_short: bool = False
    related_long_url: str = ""
