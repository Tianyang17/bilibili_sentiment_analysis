"""Fetch top-level Bilibili comments and all replies in each thread."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd
import requests

COMMENT_API = "https://api.bilibili.com/x/v2/reply/main"
REPLY_API = "https://api.bilibili.com/x/v2/reply/reply"
COMMENT_COLUMNS = [
    "rpid",
    "mid",
    "uname",
    "content",
    "like",
    "ctime",
    "root",
    "parent",
    "depth",
    "reply_count",
]


def _comment_row(reply: dict[str, Any], depth: int) -> dict[str, Any]:
    """Convert one API reply to the CSV schema.

    Args:
        reply (dict[str, Any]): Raw reply object returned by the Bilibili API.
        depth (int): Nesting level, where zero is a top-level comment.

    Returns:
        dict[str, Any]: A normalized comment record.
    """
    member = reply.get("member") or {}
    content = reply.get("content") or {}
    timestamp = reply.get("ctime")
    return {
        "rpid": reply.get("rpid"),
        "mid": reply.get("mid"),
        "uname": member.get("uname", ""),
        "content": content.get("message", ""),
        "like": reply.get("like", 0),
        "ctime": datetime.fromtimestamp(timestamp).isoformat() if timestamp else "",
        "root": reply.get("root", 0),
        "parent": reply.get("parent", 0),
        "depth": depth,
        "reply_count": reply.get("rcount", 0),
    }


def _get_json(
    url: str, params: dict[str, int], headers: dict[str, str]
) -> dict[str, Any]:
    """Request and validate a Bilibili JSON API response."""
    response = requests.get(url, params=params, headers=headers, timeout=20)
    response.raise_for_status()
    payload = response.json()
    if payload.get("code") != 0:
        raise RuntimeError(f"评论接口请求失败：{payload.get('message')}")
    return payload


def _get_replies(
    aid: int, root: int, headers: dict[str, str], page_size: int
) -> list[dict[str, Any]]:
    """Fetch all replies in one top-level comment thread.

    Args:
        aid (int): Numeric video ID returned by the video information API.
        root (int): Top-level comment ID.
        headers (dict[str, str]): HTTP request headers.
        page_size (int): Number of records requested per API page.

    Returns:
        list[dict[str, Any]]: Raw replies in the comment thread.
    """
    replies: list[dict[str, Any]] = []
    page = 1
    while True:
        data = (
            _get_json(
                REPLY_API,
                {"type": 1, "oid": aid, "root": root, "pn": page, "ps": page_size},
                headers,
            ).get("data")
            or {}
        )
        page_replies = data.get("replies") or []
        replies.extend(page_replies)
        page_info = data.get("page") or {}
        total = int(page_info.get("count") or len(replies))
        if not page_replies or len(replies) >= total:
            return replies
        page += 1


def _reply_depth(
    reply_id: int,
    root: int,
    replies_by_id: dict[int, dict[str, Any]],
    memo: dict[int, int],
    visiting: set[int],
) -> int:
    """Calculate a reply's depth from its parent chain.

    Args:
        reply_id (int): ID of the reply whose depth is being calculated.
        root (int): ID of the top-level comment containing the reply.
        replies_by_id (dict[int, dict[str, Any]]): Replies in the current
            top-level comment thread.
        memo (dict[int, int]): Previously calculated depths.
        visiting (set[int]): IDs currently being visited, used to guard against
            cycles.

    Returns:
        int: The nesting depth, where a direct reply to ``root`` has depth one.
    """
    if reply_id in memo:
        return memo[reply_id]
    if reply_id in visiting:
        return 1
    visiting.add(reply_id)
    parent = int(replies_by_id[reply_id].get("parent") or 0)
    if parent in (0, root) or parent not in replies_by_id:
        depth = 1
    else:
        depth = 1 + _reply_depth(parent, root, replies_by_id, memo, visiting)
    visiting.remove(reply_id)
    memo[reply_id] = depth
    return depth


def get_comments(
    aid: int, headers: dict[str, str], page_size: int = 20
) -> tuple[pd.DataFrame, int | None]:
    """Fetch top-level comments and their direct replies.

    Args:
        aid (int): Numeric video ID returned by the video information API.
        headers (dict[str, str]): HTTP request headers.
        page_size (int): Number of records requested per API page.

    Returns:
        tuple[pd.DataFrame, int | None]: A tuple containing the normalized
        comments and the API-reported total.
        ``depth=0`` identifies top-level comments; deeper values are calculated
        from each reply's ``parent`` chain.
    """
    if page_size <= 0:
        raise ValueError("page_size 必须大于 0")
    data = (
        _get_json(
            COMMENT_API,
            {"type": 1, "oid": aid, "next": 0, "mode": 3, "ps": page_size},
            headers,
        ).get("data")
        or {}
    )
    cursor = data.get("cursor") or {}
    rows: list[dict[str, Any]] = []
    for top_level in data.get("replies") or []:
        root = int(top_level.get("rpid", 0))
        rows.append(_comment_row(top_level, depth=0))
        child_replies = _get_replies(aid, root, headers, page_size)
        replies_by_id = {int(child["rpid"]): child for child in child_replies}
        depth_memo: dict[int, int] = {}
        for child in child_replies:
            child_id = int(child["rpid"])
            depth = _reply_depth(child_id, root, replies_by_id, depth_memo, set())
            rows.append(_comment_row(child, depth=depth))
    return pd.DataFrame(rows, columns=COMMENT_COLUMNS), cursor.get("all_count")
