"""CLI: python -m yt_auto plan | run-daily | upload-queue | status"""
from __future__ import annotations
import argparse
import json
from datetime import date
from pathlib import Path

from .analytics_loop import AnalyticsLoop
from .config import Config
from .models import SlotKind, VideoPackage
from .quality_gates import QualityGates
from .scheduler import Scheduler
from .script_builder import ScriptBuilder
from .seo_builder import SeoBuilder
from .thumbnail_maker import ThumbnailMaker
from .topic_ranker import STARTER_TOPICS, TopicRanker


def build_packages(cfg: Config, day: date) -> list[tuple]:
    """Plan slots, rank topics, build SEO/script/thumbnail per long slot."""
    slots = Scheduler(cfg).plan_day(day)
    ranker = TopicRanker(AnalyticsLoop(f"{cfg.data_dir}/weights.json").weights)
    ranker.add_many(STARTER_TOPICS)
    seo, scripts, thumbs = SeoBuilder(), ScriptBuilder(cfg), ThumbnailMaker()
    packages = []
    long_topics = []
    for slot in slots:
        if slot.kind is SlotKind.LONG:
            topic = ranker.pop_best()
            long_topics.append(topic)
            slot.topic = topic
            script = scripts.build(topic)
            # thumbnail completes the title, never repeats it
            seed = topic.title_seed.lower()
            thumb_text = ("EMPIRE GONE?" if "lost" in seed else
                          "RUBBLE TO RICHES" if "rebuilt" in seed else
                          "SOLD CHEAP?" if "sold" in seed else
                          "NEVER INVADED" if "never" in seed else
                          "WHAT HAPPENED?")
            thumb_path = f"{cfg.data_dir}/thumbs/{day}-{slot.publish_at:%H%M}.jpg"
            try:
                thumbs.make(thumb_text, thumb_path)
            except Exception:
                thumb_path = ""
            pkg = VideoPackage(
                title=seo.title(topic), description=seo.description(topic, script),
                tags=seo.tags(topic), thumbnail_path=thumb_path,
                thumbnail_text=thumb_text, script=script, duration_sec=600,
                file_path=f"{cfg.data_dir}/videos/{day}-{slot.publish_at:%H%M}.mp4")
        else:
            topic = long_topics[len(packages) % max(1, len(long_topics))] \
                if long_topics else STARTER_TOPICS[0]
            hook = scripts.shorts_hooks(topic)[0]
            pkg = VideoPackage(
                title=hook[:60], description=hook + " #shorts #history",
                tags=seo.tags(topic), script=hook, duration_sec=40,
                is_short=True, related_long_url="https://youtube.com/@yourchannel",
                file_path=f"{cfg.data_dir}/videos/{day}-short-{slot.publish_at:%H%M}.mp4")
        slot.title = pkg.title
        packages.append((slot, pkg))
    return packages


def cmd_plan(cfg: Config, day: date) -> int:
    print(f"Daily batch {day} = 2 long + 6 Shorts = 8 uploads (limit "
          f"{cfg.daily_upload_limit}, inside limit)")
    for slot, pkg in build_packages(cfg, day):
        conv = Scheduler.conversions(slot)
        print(f"{slot.label:28s} UK {conv['UK']} DE {conv['DE']} "
              f"US {conv['US-East']} CA {conv['CA-Toronto']}  {pkg.title}")
    return 0


def cmd_run_daily(cfg: Config, day: date, do_upload: bool) -> int:
    gates = QualityGates()
    queue = []
    for slot, pkg in build_packages(cfg, day):
        result = gates.check(pkg)
        status = "QC PASS" if result.passed else "QC FAIL: " + "; ".join(result.failures)
        print(f"{slot.label:28s} {status}  {pkg.title}")
        if result.passed:
            queue.append({"title": pkg.title, "file": pkg.file_path,
                          "publish_at": slot.publish_at.isoformat(),
                          "is_short": pkg.is_short})
    qfile = Path(cfg.data_dir) / f"queue-{day}.json"
    qfile.parent.mkdir(parents=True, exist_ok=True)
    qfile.write_text(json.dumps(queue, indent=2))
    print(f"Queue saved: {qfile} ({len(queue)} items). "
          "Render video files into data/videos/ then upload-queue.")
    if do_upload:
        return cmd_upload_queue(cfg, day)
    return 0


def cmd_upload_queue(cfg: Config, day: date) -> int:
    from .youtube_uploader import RateLimitStop, YouTubeUploader
    qfile = Path(cfg.data_dir) / f"queue-{day}.json"
    if not qfile.exists():
        print(f"No queue {qfile}. Run run-daily first.")
        return 1
    uploader = YouTubeUploader(cfg)
    print("Channel:", uploader.channel_id())
    for item in json.loads(qfile.read_text()):
        if not Path(item["file"]).exists():
            print(f"SKIP (file missing): {item['file']}")
            continue
        pkg = VideoPackage(title=item["title"], description="",
                           file_path=item["file"], is_short=item["is_short"])
        try:
            from datetime import datetime
            vid = uploader.upload(pkg, datetime.fromisoformat(item["publish_at"]))
            print(f"SCHEDULED https://youtube.com/watch?v={vid}  {item['title']}")
        except RateLimitStop as e:
            print("STOP:", e)
            return 2
    return 0


def cmd_status(cfg: Config) -> int:
    state = Path(cfg.data_dir) / "uploaded-ids.json"
    uploaded = json.loads(state.read_text()) if state.exists() else {}
    print(f"Channel: {cfg.channel_name}")
    print(f"Uploaded (duplicate-guard records): {len(uploaded)}")
    print(f"Daily plan: {len(cfg.long_times)} long + {len(cfg.short_times)} "
          f"Shorts = {len(cfg.long_times) + len(cfg.short_times)} "
          f"(limit {cfg.daily_upload_limit})")
    print(f"LLM: {'API mode' if cfg.llm_api_key else 'template mode (free)'}")
    print(f"OAuth token: {'present' if Path(cfg.token_file).exists() else 'MISSING, README step 3'}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="yt_auto")
    ap.add_argument("command", choices=["plan", "run-daily", "upload-queue", "status"])
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--date", default=None, help="YYYY-MM-DD, default today")
    ap.add_argument("--upload", action="store_true",
                    help="run-daily ke baad upload bhi karo")
    args = ap.parse_args(argv)
    cfg = Config.load(args.config)
    day = date.fromisoformat(args.date) if args.date else date.today()
    if args.command == "plan":
        return cmd_plan(cfg, day)
    if args.command == "run-daily":
        return cmd_run_daily(cfg, day, args.upload)
    if args.command == "upload-queue":
        return cmd_upload_queue(cfg, day)
    return cmd_status(cfg)
