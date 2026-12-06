"""Versioned text heuristics for the evaluation baseline."""

import re

VERSION = "rules-v1"
THRESHOLD = 3
RULES = (
    ("credential_request", 3, r"\b(?:enter|send|share|provide)\s+(?:me\s+)?(?:your\s+)?(?:password|otp|one-time code)\b"),
    ("payment_request", 2, r"\b(?:pay\s+(?:a|the)\s+\w+\s+fee|buy\s+gift cards)\b"),
    ("reward_or_returns", 2, r"\b(?:claim your prize|you won a prize|guaranteed returns)\b"),
    ("urgency_or_threat", 1, r"\b(?:urgent|act now|limited time|account is locked|will be suspended)\b"),
    ("url", 1, r"https?://[^\s]+"),
)


def predict(content: str) -> tuple[str, int, list[str]]:
    matched = [(name, weight) for name, weight, pattern in RULES
               if re.search(pattern, content, flags=re.IGNORECASE)]
    score = sum(weight for _, weight in matched)
    return ("scam" if score >= THRESHOLD else "legitimate"), score, [name for name, _ in matched]
