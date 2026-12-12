"""Fetch and summarize video danmaku."""

from __future__ import annotations

import jieba.analyse
import numpy as np
import pandas as pd
import requests
from bs4 import BeautifulSoup
from utils import STOPWORDS_PATH, get_xml_url


def get_barrage(
    url: str, headers: dict[str, str], type_: str = "Video", cid: int | None = None
) -> pd.DataFrame:
    """Fetch danmaku from a video.

    Args:
        url (str): Bilibili video URL.
        headers (dict[str, str]): HTTP request headers.
        type_ (str): ``Video`` for playback time or ``Real`` for send time.
        cid (int | None): Optional content ID, fetched when omitted.

    Returns:
        pd.DataFrame: Danmaku records with ``time`` and ``content`` columns.
    """
    if type_ not in {"Video", "Real"}:
        raise ValueError("type_ 只能是 Video 或 Real")
    response = requests.get(
        get_xml_url(url, headers, cid=cid), headers=headers, timeout=20
    )
    response.raise_for_status()
    soup = BeautifulSoup(response.content, "xml")
    rows = []
    for comment in soup.find_all(name="d"):
        values = comment.get("p", "").split(",")
        if len(values) < 5:
            continue
        try:
            value = (
                float(values[0])
                if type_ == "Video"
                else pd.to_datetime(values[4], unit="s")
            )
        except (TypeError, ValueError):
            continue
        rows.append({"time": value, "content": comment.get_text()})
    return pd.DataFrame(rows, columns=["time", "content"])


def barrage_num(
    barrage_times: pd.Series, segment: int, duration: float | None = None
) -> pd.DataFrame:
    """Count danmaku in time segments.

    Args:
        barrage_times (pd.Series): Playback times in seconds.
        segment (int): Segment length in seconds.
        duration (float | None): Optional full video duration in seconds.

    Returns:
        pd.DataFrame: Segment labels and danmaku counts.
    """
    if segment <= 0:
        raise ValueError("segment 必须大于 0")
    valid_times = pd.to_numeric(barrage_times, errors="coerce").dropna()
    max_time = float(valid_times.max()) if not valid_times.empty else 0
    num_segment = max(1, int(np.ceil(max(float(duration or 0), max_time) / segment)))
    ranges, counts = [], []
    for index in range(num_segment):
        start, end = index * segment, (index + 1) * segment
        ranges.append(f"{start}-{end}")
        counts.append(int(((valid_times >= start) & (valid_times <= end)).sum()))
    return pd.DataFrame({"segment": ranges, "num": counts})


def top_segment(
    barrage: pd.DataFrame, segment: int, duration: float | None = None
) -> tuple[pd.DataFrame, list[str]]:
    """Select the busiest segment and extract keywords.

    Args:
        barrage (pd.DataFrame): Danmaku records.
        segment (int): Segment length in seconds.
        duration (float | None): Optional full video duration in seconds.

    Returns:
        tuple[pd.DataFrame, list[str]]: Selected records and keywords.
    """
    if barrage.empty:
        return barrage.copy(), []
    segments = barrage_num(barrage["time"], segment, duration)
    start, end = (
        int(value)
        for value in segments.loc[segments["num"].idxmax(), "segment"].split("-")
    )
    selected = barrage[(barrage["time"] >= start) & (barrage["time"] <= end)]
    jieba.analyse.set_stop_words(str(STOPWORDS_PATH))
    keywords = jieba.analyse.textrank(
        "\n".join(selected["content"].astype(str)),
        topK=10,
        withWeight=False,
        allowPOS=("n", "nr", "ns", "nz", "v", "vd", "vn", "a", "q"),
    )
    return selected, keywords


def barrage_keywords(barrage: pd.DataFrame) -> pd.DataFrame:
    """Extract TextRank keywords from danmaku.

    Args:
        barrage (pd.DataFrame): Danmaku records.

    Returns:
        pd.DataFrame: Keywords and their TextRank weights.
    """
    if barrage.empty:
        return pd.DataFrame(columns=["key", "value of textrank"])
    jieba.analyse.set_stop_words(str(STOPWORDS_PATH))
    keywords = jieba.analyse.textrank(
        "\n".join(barrage["content"].astype(str)),
        topK=10,
        withWeight=True,
        allowPOS=("n", "nr", "ns", "nz", "v", "vd", "vn", "a", "q"),
    )
    return pd.DataFrame(keywords, columns=["key", "value of textrank"])
