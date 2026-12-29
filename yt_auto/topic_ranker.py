"""Topic ranking engine: priority queue (heap) over scored topics.

DSA in action: heapq gives O(log n) push/pop, so a 14-day topic bank
of hundreds stays instant. Weights are learned by analytics_loop.
"""
from __future__ import annotations
import heapq
import itertools

from .models import Topic

DEFAULT_WEIGHTS = {"outlier": 0.4, "audience": 0.3, "trend": 0.2, "competition": -0.1}


class TopicRanker:
    def __init__(self, weights: dict | None = None):
        self.weights = dict(weights or DEFAULT_WEIGHTS)
        self._heap: list = []
        self._counter = itertools.count()

    def add(self, topic: Topic) -> None:
        # heapq is a min-heap; negate score for max-first pop
        heapq.heappush(self._heap,
                       (-topic.score(self.weights), next(self._counter), topic))

    def add_many(self, topics: list[Topic]) -> None:
        for t in topics:
            self.add(t)

    def pop_best(self) -> Topic | None:
        if not self._heap:
            return None
        return heapq.heappop(self._heap)[2]

    def pop_n(self, n: int) -> list[Topic]:
        out = []
        while len(out) < n and self._heap:
            out.append(self.pop_best())
        return out

    def __len__(self) -> int:
        return len(self._heap)


# Starter bank: UK / Germany / US / Canada interest, outlier style.
# Replace/extend freely; scores are starting estimates, analytics re-weights.
STARTER_TOPICS = [
    Topic("Britain lost 25% of the world in 30 years", "UK", .9, .95, .6, .5),
    Topic("Germany rebuilt from rubble in 10 years", "DE", .85, .95, .6, .4),
    Topic("America became a superpower in 50 years", "US", .8, .9, .7, .7),
    Topic("Canada burned the White House in 1814", "CA", .9, .85, .5, .3),
    Topic("Berlin was split by a wall for 28 years", "DE", .8, .9, .6, .5),
    Topic("The dollar took over the world in 1944", "US", .75, .85, .8, .6),
    Topic("Britain went bankrupt winning WWII", "UK", .85, .9, .5, .4),
    Topic("Alaska sold for 2 cents an acre", "US", .9, .8, .5, .3),
    Topic("Switzerland was never invaded, here is why", "DE", .8, .8, .6, .4),
    Topic("Japan woke the giant at Pearl Harbor", "US", .75, .85, .6, .6),
    Topic("The Panama Canal cost 27,000 lives", "US", .8, .75, .5, .3),
    Topic("Africa was divided on one map in 1884", "UK", .85, .8, .6, .4),
    Topic("Churchill lost the election after winning the war", "UK", .8, .85, .4, .3),
    Topic("Two Germanys, one football match 1974", "DE", .7, .85, .5, .3),
]
