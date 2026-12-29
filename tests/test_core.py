"""Basic unit tests: python -m pytest tests/ -q  (or unittest)."""
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from yt_auto.analytics_loop import AnalyticsLoop, VideoStats
from yt_auto.config import Config
from yt_auto.media_pipeline import FfmpegComposer, RenderQueue
from yt_auto.models import SlotKind, Topic, VideoPackage
from yt_auto.quality_gates import QualityGates
from yt_auto.scheduler import Scheduler, UploadLimitError
from yt_auto.script_builder import ScriptBuilder
from yt_auto.seo_builder import SeoBuilder
from yt_auto.topic_ranker import TopicRanker


class TestScheduler(unittest.TestCase):
    def test_daily_batch_2_long_6_shorts(self):
        slots = Scheduler(Config()).plan_day(date(2026, 12, 27))
        self.assertEqual(len(slots), 8)
        self.assertEqual(sum(s.kind is SlotKind.LONG for s in slots), 2)
        self.assertEqual(sum(s.kind is SlotKind.SHORT for s in slots), 6)

    def test_limit_guard(self):
        cfg = Config()
        cfg.daily_upload_limit = 4
        with self.assertRaises(UploadLimitError):
            Scheduler(cfg).plan_day(date(2026, 12, 27))

    def test_prime_slot_conversion(self):
        slots = Scheduler(Config()).plan_day(date(2026, 12, 27))
        long23 = [s for s in slots if s.publish_at.hour == 23][0]
        conv = Scheduler.conversions(long23)
        self.assertEqual(conv["DE"], "19:00")   # Germany evening
        self.assertEqual(conv["UK"], "18:00")
        self.assertEqual(conv["US-East"], "13:00")


class TestRanker(unittest.TestCase):
    def test_best_first(self):
        r = TopicRanker()
        r.add(Topic("weak 1", outlier_score=.1, audience_fit=.1, trend_value=.1))
        r.add(Topic("strong 2", outlier_score=.9, audience_fit=.9, trend_value=.9))
        self.assertEqual(r.pop_best().title_seed, "strong 2")


class TestSeoAndGates(unittest.TestCase):
    def setUp(self):
        self.topic = Topic("Britain lost 25% of the world in 30 years", "UK")
        self.seo = SeoBuilder()

    def test_title_and_tags(self):
        title = self.seo.title(self.topic)
        self.assertLessEqual(len(title), 60)
        self.assertLessEqual(sum(len(t) + 2 for t in self.seo.tags(self.topic)), 500)

    def test_description_400_words(self):
        desc = self.seo.description(self.topic, ScriptBuilder(Config()).build(self.topic))
        self.assertGreaterEqual(len(desc.split()), 400)

    def test_gate_pass_and_fail(self):
        script = ScriptBuilder(Config()).build(self.topic)
        pkg = VideoPackage(
            title=self.seo.title(self.topic),
            description=self.seo.description(self.topic, script),
            tags=self.seo.tags(self.topic), file_path="v.mp4",
            thumbnail_text="EMPIRE GONE", script=script, duration_sec=600)
        self.assertTrue(QualityGates().check(pkg).passed)
        pkg.title = "Welcome to my channel history video"
        self.assertFalse(QualityGates().check(pkg).passed)


class TestMediaLightweight(unittest.TestCase):
    def test_ffmpeg_cpu_720p_veryfast(self):
        cmd = FfmpegComposer().build_command(
            [Path("a.mp4"), Path("b.mp4")], Path("n.mp3"), Path("out.mp4"))
        joined = " ".join(cmd)
        self.assertIn("1280:720", joined)
        self.assertIn("veryfast", joined)
        self.assertIn("libx264", joined)
        self.assertNotIn("cuda", joined.lower())
        self.assertNotIn("nvenc", joined.lower())

    def test_shorts_720x1280(self):
        cmd = FfmpegComposer().build_command(
            [Path("a.mp4")], Path("n.mp3"), Path("out.mp4"), vertical=True)
        self.assertIn("720:1280", " ".join(cmd))

    def test_clip_reuse_rejected(self):
        with self.assertRaises(ValueError):
            FfmpegComposer().build_command(
                [Path("a.mp4"), Path("a.mp4")], Path("n.mp3"), Path("o.mp4"))

    def test_render_queue_sequential(self):
        q = RenderQueue()
        q.add([Path("a.mp4")], Path("n.mp3"), Path("o1.mp4"))
        q.add([Path("b.mp4")], Path("n.mp3"), Path("o2.mp4"))
        self.assertEqual(len(q.jobs), 2)  # queued, not parallel-started


class TestAnalytics(unittest.TestCase):
    def test_small_sample_no_decision(self):
        loop = AnalyticsLoop("/tmp/test-weights.json")
        notes = loop.review([VideoStats("v", impressions=50, ctr=0.01, avg_viewed=0.3)])
        self.assertIn("too small", notes[0])

    def test_winner_raises_weight(self):
        loop = AnalyticsLoop("/tmp/test-weights2.json")
        before = loop.weights["outlier"]
        loop.review([VideoStats("v", impressions=5000, ctr=0.08, avg_viewed=0.5)])
        self.assertGreater(loop.weights["outlier"], before)


class TestHardwareDefaults(unittest.TestCase):
    def test_8gb_no_gpu_defaults(self):
        cfg = Config()
        self.assertEqual(cfg.max_parallel_renders, 1)
        self.assertEqual(cfg.render_preset, "veryfast")
        self.assertEqual(cfg.long_resolution, "1280x720")
        self.assertEqual(cfg.short_resolution, "720x1280")
        self.assertLessEqual(cfg.memory_limit_mb, 4096)


if __name__ == "__main__":
    unittest.main()
