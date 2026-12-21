from __future__ import annotations

import re
import unicodedata

# Small, deliberately conservative stopword list. AnnotaLint's lexical checks are
# advisory heuristics, not a substitute for human review or semantic evaluation.
_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "in", "into", "is", "it", "of", "on", "or", "that", "the", "this",
    "to", "with", "without", "about", "when", "where", "which", "who",
    "customer", "text", "message", "review", "request", "user",
}
_TOKEN_RE = re.compile(r"[^\W_]+", flags=re.UNICODE)


def normalize_text(value: str) -> str:
    """Normalize text for exact duplicate detection without removing accents."""
    value = unicodedata.normalize("NFKC", value).casefold()
    return " ".join(_TOKEN_RE.findall(value))


def tokens(value: str) -> set[str]:
    return {
        token for token in _TOKEN_RE.findall(unicodedata.normalize("NFKC", value).casefold())
        if len(token) > 1 and token not in _STOPWORDS
    }


def jaccard_similarity(left: str, right: str) -> float:
    left_tokens = tokens(left)
    right_tokens = tokens(right)
    if not left_tokens or not right_tokens:
        return 0.0
    return len(left_tokens & right_tokens) / len(left_tokens | right_tokens)
