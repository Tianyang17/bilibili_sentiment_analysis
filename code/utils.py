"""Shared helpers for the Bilibili analysis script."""

from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any

import requests

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_HEADERS = {"User-Agent": "Mozilla/5.0"}
DEFAULT_FONT_PATH = PROJECT_ROOT / "fonts" / "微软雅黑.ttf"
STOPWORDS_PATH = PROJECT_ROOT / "stopwords.txt"
VIDEO_API = "https://api.bilibili.com/x/web-interface/view"
PAGELIST_API = "https://api.bilibili.com/x/player/pagelist"


def extract_bvid(url: str) -> str:
    """Extract a BV identifier from a Bilibili URL.

    Args:
        url (str): Bilibili video URL.

    Returns:
        str: Extracted BV identifier.
    """
    match = re.search(r"(BV[0-9A-Za-z]{10})", url)
    if not match:
        raise ValueError(f"无法从 URL 中识别 BV 号：{url}")
    return match.group(1)


def _api_json(response: requests.Response) -> dict[str, Any]:
    """Validate and decode a Bilibili API response.

    Args:
        response (requests.Response): HTTP response to decode.

    Returns:
        dict[str, Any]: Decoded API payload.
    """
    response.raise_for_status()
    payload = response.json()
    if payload.get("code") != 0:
        raise RuntimeError(
            f"Bilibili API 请求失败（code={payload.get('code')}）：{payload.get('message')}"
        )
    return payload


def get_video_info(url: str, headers: dict[str, str] | None = None) -> dict[str, Any]:
    """Fetch first-page metadata, including aid, cid and duration.

    Args:
        url (str): Bilibili video URL.
        headers (dict[str, str] | None): Optional HTTP request headers.

    Returns:
        dict[str, Any]: Video metadata returned by Bilibili.
    """
    headers = headers or DEFAULT_HEADERS
    bvid = extract_bvid(url)
    response = requests.get(
        VIDEO_API, params={"bvid": bvid}, headers=headers, timeout=20
    )
    try:
        data = _api_json(response)["data"]
    except (ValueError, KeyError, RuntimeError):
        data = {}
    if not data.get("cid"):
        page_response = requests.get(
            PAGELIST_API, params={"bvid": bvid}, headers=headers, timeout=20
        )
        pages = _api_json(page_response).get("data") or []
        if not pages:
            raise RuntimeError(f"无法获取视频信息：{bvid}")
        page = pages[0]
        data.update(
            {
                "bvid": bvid,
                "cid": page["cid"],
                "duration": page.get("duration", 0),
                "title": page.get("part", ""),
            }
        )
    return data


def get_xml_url(
    url: str, headers: dict[str, str] | None = None, cid: int | None = None
) -> str:
    """Build the legacy XML danmaku URL.

    Args:
        url (str): Bilibili video URL.
        headers (dict[str, str] | None): Optional HTTP request headers.
        cid (int | None): Optional content ID.

    Returns:
        str: XML endpoint URL.
    """
    if cid is None:
        cid = get_video_info(url, headers)["cid"]
    return f"https://comment.bilibili.com/{cid}.xml"


def choose_segment(duration: float | None) -> int:
    """Choose a 5-second-rounded interval yielding about twenty segments.

    Args:
        duration (float | None): Video duration in seconds.

    Returns:
        int: Selected segment length in seconds.
    """
    if not duration or duration <= 0:
        return 15
    return max(10, int(math.ceil(float(duration) / 20 / 5) * 5))


def resolve_result_path(path: str | Path | None) -> Path:
    """Resolve and create the result directory.

    Args:
        path (str | Path | None): Requested output directory.

    Returns:
        Path: Existing output directory path.
    """
    result_path = Path(path) if path else PROJECT_ROOT / "result"
    result_path.mkdir(parents=True, exist_ok=True)
    return result_path


def resolve_font_path(path: str | Path | None) -> Path:
    """Resolve and validate the word cloud font path.

    Args:
        path (str | Path | None): Requested font file path.

    Returns:
        Path: Existing font file path.
    """
    font_path = Path(path) if path else DEFAULT_FONT_PATH
    if not font_path.exists():
        raise FileNotFoundError(f"字体文件不存在：{font_path}")
    return font_path
