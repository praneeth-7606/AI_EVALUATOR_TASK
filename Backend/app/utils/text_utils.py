import re
from difflib import SequenceMatcher


def normalize_text(text: str) -> str:
    lowered = text.lower().strip()
    lowered = re.sub(r"\s+", " ", lowered)
    lowered = re.sub(r"[^\w\s]", "", lowered)
    return lowered


def contains_any(text: str, keywords: tuple[str, ...]) -> bool:
    normalized_text = text.lower()
    return any(keyword in normalized_text for keyword in keywords)


def similar_text(text_a: str, text_b: str, threshold: float = 0.9) -> bool:
    ratio = SequenceMatcher(a=normalize_text(text_a), b=normalize_text(text_b)).ratio()
    return ratio >= threshold

