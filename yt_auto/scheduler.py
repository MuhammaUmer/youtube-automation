"""Prime-slot scheduler + daily upload-limit guard.

Long slots 17:00 / 23:00 PKT = Europe afternoon/evening + America
morning/midday. Shorts every 4 hours cover every timezone's day.
Total 2 + 6 = 8 uploads/day, inside a new channel's daily cap.
"""
from __future__ import annotations
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from .config import Config
from .models import Slot, SlotKind


class UploadLimitError(RuntimeError):
    pass


class Scheduler:
    def __init__(self, config: Config):
        self.config = config
        self.tz = ZoneInfo(config.timezone)

    def _at(self, day: date, hhmm: str) -> datetime:
        h, m = (int(x) for x in hhmm.split(":"))
        return datetime.combine(day, time(h, m), tzinfo=self.tz)

    def plan_day(self, day: date) -> list[Slot]:
        slots = [Slot(SlotKind.LONG, self._at(day, t)) for t in self.config.long_times]
        for t in self.config.short_times:
            # 00:00 slot belongs to the END of the day (next midnight)
            d = day + timedelta(days=1) if t == "00:00" else day
            slots.append(Slot(SlotKind.SHORT, self._at(d, t)))
        slots.sort(key=lambda s: s.publish_at)
        self.guard_limit(slots)
        return slots

    def guard_limit(self, slots: list[Slot]) -> None:
        if len(slots) > self.config.daily_upload_limit:
            raise UploadLimitError(
                f"{len(slots)} uploads planned, limit is "
                f"{self.config.daily_upload_limit}/day. Stay inside the limit.")

    @staticmethod
    def conversions(slot: Slot) -> dict[str, str]:
        """Same instant in audience timezones, for the plan printout."""
        zones = {"PKT": "Asia/Karachi", "UK": "Europe/London",
                 "DE": "Europe/Berlin", "US-East": "America/New_York",
                 "CA-Toronto": "America/Toronto"}
        return {k: slot.publish_at.astimezone(ZoneInfo(z)).strftime("%H:%M")
                for k, z in zones.items()}
