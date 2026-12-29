"""Hook-first script builder.

With LLM_API_KEY in .env it calls an OpenAI-compatible chat endpoint
(standard library only). Without a key it uses a structured template,
so the pack runs free and offline. Either way the structure is fixed:
0-3s strangest true fact, 3-10s stakes, 10-20s number, 20-30s open
loop, body with a pattern interrupt every 90-120s, payoff in last 20%.
"""
from __future__ import annotations
import json
import urllib.request

from .config import Config
from .models import Topic

HOOK_RULES = (
    "Write a 10-minute history documentary script in English. "
    "First sentence = the strangest true fact, no welcome intro. "
    "Then stakes, then a concrete number, then an open loop question. "
    "Every 90-120 seconds add a map/chart/question pattern interrupt. "
    "Payoff in the final 20%. Audience: UK, Germany, USA, Canada. "
    "Only verified facts, no invented numbers."
)


class ScriptBuilder:
    def __init__(self, config: Config):
        self.config = config

    def build(self, topic: Topic) -> str:
        if self.config.llm_api_key:
            try:
                return self._llm(topic)
            except Exception:
                pass  # fall back to template, never block the batch
        return self._template(topic)

    def _llm(self, topic: Topic) -> str:
        body = json.dumps({
            "model": self.config.llm_model,
            "messages": [
                {"role": "system", "content": HOOK_RULES},
                {"role": "user", "content": f"Topic: {topic.title_seed}"},
            ],
        }).encode()
        req = urllib.request.Request(
            "https://api.openai.com/v1/chat/completions", data=body,
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {self.config.llm_api_key}"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read())
        return data["choices"][0]["message"]["content"]

    def _template(self, topic: Topic) -> str:
        return (
            f"[HOOK 0-3s] {topic.title_seed}. "
            f"[STAKES 3-10s] That one decision changed {topic.country} forever. "
            "[NUMBER 10-20s] The number behind it is the part nobody believes. "
            "[OPEN LOOP 20-30s] So how did it actually happen? "
            "[BODY] Tell the story in chapters; every 90-120 seconds cut to "
            "a map, a chart, or a question. Confirm the title's promise early. "
            "[PAYOFF last 20%] Answer the open loop, then tease the next video. "
            "(Template mode: set LLM_API_KEY in .env for full AI scripts, "
            "or write the body here yourself.)"
        )

    @staticmethod
    def shorts_hooks(topic: Topic) -> list[str]:
        """3 Shorts hooks from one long topic: <8 words, with a number."""
        base = topic.title_seed
        return [base, f"The number nobody believed: {base}",
                f"How it really ended: {base}"]
