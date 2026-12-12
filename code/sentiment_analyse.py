"""Sentiment analysis for an already fetched danmaku DataFrame."""

from __future__ import annotations

import pandas as pd
from get_barrage import barrage_num
from snownlp import SnowNLP


def sentiment_analyse(barrage: pd.DataFrame) -> pd.DataFrame:
    """Classify the sentiment of each danmaku message.

    Args:
        barrage (pd.DataFrame): Danmaku records with a ``content`` column.

    Returns:
        pd.DataFrame: Sentiment score and label for each message.
    """
    rows = []
    for comment in barrage.get("content", pd.Series(dtype=str)).astype(str):
        score = SnowNLP(comment).sentiments
        rows.append(
            {
                "score": round(score, 2),
                "tag": "negative"
                if score < 0.5
                else "positive"
                if score > 0.5
                else "neutral",
            }
        )
    return pd.DataFrame(rows, columns=["score", "tag"])


def sentiment_trend(
    barrage: pd.DataFrame, segment: int, duration: float | None = None
) -> pd.DataFrame:
    """Aggregate sentiment labels by playback segment.

    Args:
        barrage (pd.DataFrame): Danmaku records with a ``time`` column.
        segment (int): Segment length in seconds.
        duration (float | None): Optional full video duration in seconds.

    Returns:
        pd.DataFrame: Positive, neutral, and negative counts by segment.
    """
    columns = ["positive", "neutral", "negative", "segment_range"]
    if barrage.empty:
        return pd.DataFrame(columns=columns)
    sentiment = pd.concat(
        [barrage[["time"]].reset_index(drop=True), sentiment_analyse(barrage)], axis=1
    )
    ranges = barrage_num(sentiment["time"], segment, duration)["segment"]
    rows = []
    for segment_range in ranges:
        start, end = (int(value) for value in segment_range.split("-"))
        counts = sentiment[(sentiment["time"] >= start) & (sentiment["time"] <= end)][
            "tag"
        ].value_counts()
        rows.append(
            {
                "positive": int(counts.get("positive", 0)),
                "neutral": int(counts.get("neutral", 0)),
                "negative": int(counts.get("negative", 0)),
                "segment_range": segment_range,
            }
        )
    return pd.DataFrame(rows, columns=columns)
