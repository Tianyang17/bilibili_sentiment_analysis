from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from utils import STOPWORDS_PATH
from wordcloud import WordCloud


def visualize_barrage_num(data: pd.DataFrame, segment: int, savepath: Path) -> None:
    """Save a danmaku count chart.

    Args:
        data (pd.DataFrame): Segment count data.
        segment (int): Segment length in seconds.
        savepath (Path): Output image path.
    """
    if data.empty:
        return
    plt.figure(figsize=(12, 6))
    plt.plot(data["segment"], data["num"], marker="o")
    plt.xticks(np.arange(len(data)), np.arange(1, len(data) + 1))
    plt.xlabel(f"Segments (one segment = {segment}s)")
    plt.ylabel("Number")
    plt.title("Number of each segment")
    plt.tight_layout()
    plt.savefig(savepath, dpi=200)
    plt.close()


def visualize_sentiment_trend(data: pd.DataFrame, segment: int, savepath: Path) -> None:
    """Save a sentiment trend chart.

    Args:
        data (pd.DataFrame): Sentiment counts by segment.
        segment (int): Segment length in seconds.
        savepath (Path): Output image path.
    """
    if data.empty:
        return
    plt.figure(figsize=(12, 6))
    for tag in ("positive", "neutral", "negative"):
        plt.plot(data["segment_range"], data[tag], label=tag)
    plt.xticks(np.arange(len(data)), np.arange(1, len(data) + 1))
    plt.xlabel(f"Segments (one segment = {segment}s)")
    plt.ylabel("Number")
    plt.title("Sentiment Trend Chart")
    plt.legend()
    plt.tight_layout()
    plt.savefig(savepath, dpi=200)
    plt.close()


def generate_word_cloud(data: pd.DataFrame, fontpath: Path, savepath: Path) -> None:
    """Save a word cloud image.

    Args:
        data (pd.DataFrame): Word frequency data.
        fontpath (Path): Font file used to render words.
        savepath (Path): Output image path.
    """
    if data.empty:
        return
    wordcloud = WordCloud(
        background_color="white",
        max_words=2000,
        stopwords=set(STOPWORDS_PATH.read_text(encoding="utf-8").splitlines()),
        font_path=str(fontpath),
        width=1000,
        height=600,
    )
    wordcloud.generate_from_frequencies(
        data.set_index("word")["frequency"].to_dict()
    ).to_file(str(savepath))
