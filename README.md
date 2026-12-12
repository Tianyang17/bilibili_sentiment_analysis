<h1 align="center">Bilibili Sentiment Analysis</h1>
<p align="center">获取 B 站视频弹幕和评论，并进行基础统计、情感分析和关键词提取。</p>

## 快速开始

推荐使用 [uv](https://docs.astral.sh/uv/) 管理环境和依赖：

```bash
git clone https://github.com/Tianyang17/bilibili_sentiment_analysis.git
cd bilibili_sentiment_analysis
uv sync
uv run python code/main.py "https://www.bilibili.com/video/BV1MOCK00001/"
```

视频 URL 是必填参数，程序不内置默认视频。URL 中需要包含 Bilibili 的 BV 号。

传统的 pip 安装方式仍然可用：

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python code/main.py "https://www.bilibili.com/video/BV1MOCK00001/"
```

## 命令行参数

查看完整帮助：

```bash
uv run python code/main.py --help
```

必填参数：

- `URL`：Bilibili 视频 URL。

选填参数：

- `--segment SECONDS`：弹幕分段长度，单位为秒。默认根据视频时长自动计算，使图表约包含 20 个分段。
- `--resultpath DIR`：结果输出目录，默认是项目根目录下的 `result/`。
- `--fontpath FILE`：词云字体文件，默认是 `fonts/微软雅黑.ttf`。

例如：

```bash
uv run python code/main.py \
  "https://www.bilibili.com/video/BV1MOCK00001/" \
  --segment 30 \
  --resultpath ./my-result \
  --fontpath ./fonts/微软雅黑.ttf
```

也可以在 Python 中调用 `main()`：

```python
import sys

sys.path.insert(0, "code")
from main import main

main(
    url="https://www.bilibili.com/video/BV1MOCK00001/",
    segment=30,
    resultpath="./my-result",
    fontpath="./fonts/微软雅黑.ttf",
)
```

## 输出内容

结果会写入 `<resultpath>/<cid>/`。有弹幕时会生成：

- `barrage_num.png`：弹幕分段数量图
- `sentiment_trend.png`：弹幕情感趋势图
- `word_cloud.png`：弹幕词云图
- `barrage_word_frequency.csv`：弹幕词频统计
- `barrage_keywords.csv`：弹幕关键词
- `barrage_num.csv`：弹幕分段统计
- `sentiment_by_segment.csv`：分段情感统计

有评论时会生成：

- `comments.csv`：评论和回复数据
- `comments_word_cloud.png`：评论词云图
- `comments_word_frequency.csv`：评论词频统计

评论 CSV 同时包含顶层评论和子评论：

- `depth=0`：顶层评论
- `depth=1`：直接回复
- 更大的 `depth`：更深的回复层级
- `root` 和 `parent`：用于还原评论关系

弹幕和评论是两套独立数据：弹幕来自视频播放过程，评论来自视频下方评论区。视频没有弹幕时，程序会提示并跳过弹幕分析，因此不会生成弹幕图表或词云，但仍会继续请求评论并保存评论结果。

## 依赖文件

`pyproject.toml` 和 `uv.lock` 用于 uv。`requirements.txt` 保留给 pip 用户，三者包含项目运行所需的依赖。项目支持 Python 3.10–3.12。
