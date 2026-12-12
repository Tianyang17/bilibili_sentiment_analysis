import jieba
import pandas as pd
from utils import STOPWORDS_PATH


def count_word_frequency(barrage: pd.DataFrame) -> pd.DataFrame:
    """Count words in a text DataFrame.

    Args:
        barrage (pd.DataFrame): Records with a ``content`` column.

    Returns:
        pd.DataFrame: Word and frequency columns.
    """
    stopwords = set(STOPWORDS_PATH.read_text(encoding="utf-8").splitlines())
    words: dict[str, int] = {}
    for content in barrage.get("content", pd.Series(dtype=str)).astype(str):
        for word in jieba.cut(content):
            word = word.strip()
            if word and word not in stopwords and not word.isdigit():
                words[word] = words.get(word, 0) + 1
    return pd.DataFrame(words.items(), columns=["word", "frequency"])
