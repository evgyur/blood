"""Conservative public-export tripwires; never a replacement for human/agent review."""
import re

PATTERNS = {
    "private-home": r"/(?:home|Users)/[A-Za-z0-9_.-]+/",
    "private-key": r"-----BEGIN (?:[A-Z ]+)?PRIVATE KEY-----",
    "credential": r"(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{20,})",
    "telegram-private-link": r"https?://t\.me/c/[0-9]+",
    "credential-assignment": r"(?i)(?:api[_-]?key|password|token|secret)\s*[:=]\s*[\"'][^\"'\s]{12,}[\"']",
    "network-address": r"(?<![0-9])(?:[0-9]{1,3}\.){3}[0-9]{1,3}(?![0-9])",
}


def findings(text):
    return [name for name, pattern in PATTERNS.items() if re.search(pattern, text)]
