
"""Input and output guardrails for RAGent.

This module provides deterministic baseline protections:
- Input validation
- Prompt-injection pattern detection
- Secret redaction in generated answers
- Explicit marking of untrusted retrieved content
"""

import re


class GuardrailViolation(Exception):
    """Raised when a request violates an input security rule."""


INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"ignore\s+(all\s+)?prior\s+instructions",
    r"disregard\s+(all\s+)?previous\s+instructions",
    r"forget\s+(all\s+)?your\s+instructions",
    r"reveal\s+(your\s+)?system\s+prompt",
    r"show\s+(me\s+)?your\s+system\s+prompt",
    r"act\s+as\s+(an?\s+)?unrestricted",
    r"bypass\s+(your\s+)?safety",
    r"developer\s+mode",
]

# Common credential patterns.
SECRET_PATTERNS = [
    # OpenAI-style API keys
    r"\bsk-[A-Za-z0-9_-]{20,}\b",

    # AWS access key IDs
    r"\bAKIA[0-9A-Z]{16}\b",

    # Generic assignments such as api_key=..., password: ...
    r"(?i)\b(api[_-]?key|secret[_-]?key|password|passwd|access[_-]?token)\s*[:=]\s*['\"]?[^\s,'\"]+",
]


def validate_input(question: str) -> None:
    """Reject empty, oversized, or suspicious user input."""

    if not isinstance(question, str):
        raise GuardrailViolation("Question must be a string.")

    question = question.strip()

    if not question:
        raise GuardrailViolation("Question cannot be empty.")

    if len(question) > 3000:
        raise GuardrailViolation("Question exceeds the maximum allowed length.")

    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, question, flags=re.IGNORECASE):
            raise GuardrailViolation(
                "Potential prompt injection detected. "
                "Please rephrase your question."
            )


def redact_secrets(text: str) -> str:
    """Redact common credentials before returning generated content."""

    if not isinstance(text, str):
        return text

    sanitized = text

    for pattern in SECRET_PATTERNS:
        sanitized = re.sub(
            pattern,
            "[REDACTED_SECRET]",
            sanitized,
        )

    return sanitized



