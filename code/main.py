"""Run Bilibili danmaku and comment analysis."""

from __future__ import annotations

import argparse
import time
from collections.abc import Sequence
from pathlib import Path

import pandas as pd
import requests
from comments import get_comments
from get_barrage import barrage_keywords, barrage_num, get_barrage, top_segment
from sentiment_analyse import sentiment_analyse, sentiment_trend
from utils import (
    DEFAULT_FONT_PATH,
    DEFAULT_HEADERS,
    PROJECT_ROOT,
    choose_segment,
    get_video_info,
    resolve_font_path,
    resolve_result_path,
)
from visualize import (
    generate_word_cloud,
    visualize_barrage_num,
    visualize_sentiment_trend,
)
from word_frequency import count_word_frequency


def main(
    url: str,
    segment: int | None = None,
    resultpath: str | Path | None = None,
    fontpath: str | Path | None = None,
) -> Path:
    """Analyze one Bilibili video.

    Args:
        url (str): Bilibili video URL containing a BV identifier.
        segment (int | None): Danmaku interval in seconds. Calculated from
            duration when omitted.
        resultpath (str | Path | None): Base directory for generated files.
        fontpath (str | Path | None): Font used for the word cloud.

    Returns:
        Path: The directory containing the generated results.
    """
    started = time.time()
    info = get_video_info(url, DEFAULT_HEADERS)
    cid, duration = info["cid"], info.get("duration", 0)
    segment = segment or choose_segment(duration)
    output = resolve_result_path(resultpath) / str(cid)
    output.mkdir(parents=True, exist_ok=True)
    font = resolve_font_path(fontpath)
    print(
        f"Video: {info.get('title', '') or info.get('bvid', '')} (duration: {duration}s, segment: {segment}s)"
    )

    barrage = get_barrage(url, DEFAULT_HEADERS, "Video", cid=cid)
    barrage.to_csv(output / "barrage.csv", index=False)
    if barrage.empty:
        print("No danmaku found; danmaku charts and word cloud were not generated.")
        pd.DataFrame(columns=["time", "content"]).to_csv(
            output / "real_time_barrage.csv", index=False
        )
    else:
        segments = barrage_num(barrage["time"], segment, duration)
        segments.to_csv(output / "barrage_num.csv", index=False)
        visualize_barrage_num(segments, segment, output / "barrage_num.png")
        top_text, top_keywords = top_segment(barrage, segment, duration)
        top_text.to_csv(output / "top_segment_barrage.csv", index=False)
        (output / "top_segment_keywords.txt").write_text(
            "\n".join(top_keywords), encoding="utf-8"
        )
        get_barrage(url, DEFAULT_HEADERS, "Real", cid=cid).to_csv(
            output / "real_time_barrage.csv", index=False
        )
        sentiment = sentiment_analyse(barrage)
        pd.concat(
            [barrage["content"].reset_index(drop=True), sentiment], axis=1
        ).to_csv(output / "sentiment_trend.csv", index=False)
        trend = sentiment_trend(barrage, segment, duration)
        trend.to_csv(output / "sentiment_by_segment.csv", index=False)
        visualize_sentiment_trend(trend, segment, output / "sentiment_trend.png")
        barrage_keywords(barrage).to_csv(output / "barrage_keywords.csv", index=False)
        word_frequency = count_word_frequency(barrage)
        word_frequency.to_csv(output / "barrage_word_frequency.csv", index=False)
        generate_word_cloud(word_frequency, font, output / "word_cloud.png")
        print(
            "Generated danmaku files: barrage_num.png, sentiment_trend.png, "
            "word_cloud.png, and barrage_word_frequency.csv"
        )

    if info.get("aid"):
        try:
            comments, total = get_comments(info["aid"], DEFAULT_HEADERS)
        except (requests.RequestException, RuntimeError) as error:
            comments, total = pd.DataFrame(), None
            print(f"Failed to fetch comments: {error}")
        comments.to_csv(output / "comments.csv", index=False)
        if comments.empty:
            print(
                "No comments found; the video may have no comments or the comment API may be temporarily unavailable."
            )
        else:
            top_count = int((comments["depth"] == 0).sum())
            reply_count = int((comments["depth"] >= 1).sum())
            max_depth = int(comments["depth"].max())
            comment_word_frequency = count_word_frequency(comments)
            comment_word_frequency.to_csv(
                output / "comments_word_frequency.csv", index=False
            )
            generate_word_cloud(
                comment_word_frequency, font, output / "comments_word_cloud.png"
            )
            print(
                f"Fetched comments: {top_count} top-level comments and {reply_count} replies "
                f"(maximum depth: {max_depth}, API total: {total})"
            )
            print(
                "Generated comment files: comments_word_cloud.png and "
                "comments_word_frequency.csv"
            )
    print(
        f"Analysis complete. Results: {output} (elapsed: {time.time() - started:.1f}s)"
    )
    return output


def _build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser with required and optional groups.

    Returns:
        argparse.ArgumentParser: Configured command-line argument parser.
    """
    parser = argparse.ArgumentParser(
        description="获取并分析 Bilibili 视频的弹幕和评论。",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    required = parser.add_argument_group("必填参数")
    required.add_argument(
        "url",
        metavar="URL",
        help="Bilibili 视频 URL，必须包含 BV 号。",
    )
    optional = parser.add_argument_group("选填参数")
    optional.add_argument(
        "--segment",
        type=int,
        default=None,
        metavar="SECONDS",
        help="弹幕分段长度（秒）；留空时根据视频时长自动计算。",
    )
    optional.add_argument(
        "--resultpath",
        type=Path,
        default=PROJECT_ROOT / "result",
        metavar="DIR",
        help="结果输出目录。",
    )
    optional.add_argument(
        "--fontpath",
        type=Path,
        default=DEFAULT_FONT_PATH,
        metavar="FILE",
        help="词云使用的字体文件。",
    )
    return parser


def _parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments.

    Args:
        argv (Sequence[str] | None): Optional argument sequence; ``None`` reads
            arguments from ``sys.argv``.

    Returns:
        argparse.Namespace: Parsed command-line options.
    """
    return _build_parser().parse_args(argv)


if __name__ == "__main__":
    args = _parse_args()
    main(
        url=args.url,
        segment=args.segment,
        resultpath=args.resultpath,
        fontpath=args.fontpath,
    )
