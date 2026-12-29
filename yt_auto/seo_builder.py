"""SEO packaging: title 45-60 chars, number/stakes in first 40,
description 400+ words, tags inside YouTube's quoted 500-char limit."""
from __future__ import annotations
import re

from .models import Topic


class SeoBuilder:
    def title(self, topic: Topic) -> str:
        t = topic.title_seed.strip().rstrip(".")
        t = t[0].upper() + t[1:]
        if len(t) > 60:
            t = t[:57].rsplit(" ", 1)[0] + "..."
        return t

    def description(self, topic: Topic, script: str, related_url: str = "") -> str:
        hook = topic.title_seed.strip().rstrip(".") + "."
        body = (
            f"{hook} In this history documentary we break down what really "
            f"happened, why it mattered for {topic.country}, and how it still "
            "shapes the world today. We look at the key decisions, the people "
            "behind them, the numbers that changed everything, and the turning "
            "points most history books skip. From empires and wars to diplomacy "
            "and economics, this is the full story told with maps, charts and "
            "verified facts. If you enjoy deep history, geopolitics and "
            "superpower stories, subscribe for two new documentaries and six "
            "Shorts every day. Chapters are in the pinned comment. "
        )
        # pad with the script's opening so description stays 400+ words
        words = (body + " " + script).split()
        while len(words) < 410:
            words += body.split()
        text = " ".join(words[:450])
        tags_line = "\n\n#history #documentary #geopolitics #worldhistory"
        link = f"\n\nWatch the full story: {related_url}" if related_url else ""
        return (text + link + tags_line)[:4900]

    def tags(self, topic: Topic) -> list[str]:
        base = ["history documentary", "world history", "geopolitics",
                "empires that fell", f"{topic.country.lower()} history",
                "superpower history", "history explained"]
        words = re.findall(r"[a-zA-Z]{4,}", topic.title_seed.lower())
        base += [" ".join(words[i:i + 2]) for i in range(0, len(words) - 1, 2)]
        out, total = [], 0
        for tag in base:
            cost = len(tag) + 2  # quotes + comma in YouTube's counting
            if total + cost > 480:
                break
            out.append(tag)
            total += cost
        return out
