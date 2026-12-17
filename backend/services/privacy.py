"""Regex-based PII scrubbing service applied before embedding or storage."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class ScrubResult:
    """Result of PII scrubbing with metadata for UI privacy badges."""

    scrubbed_text: str
    redacted_types: list[str]
    redaction_counts: dict[str, int]
    pii_detected: bool

    def to_dict(self) -> dict[str, object]:
        """Serialize scrub result for API responses."""
        return asdict(self)


_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")

# Match UPI handles (e.g. name@ybl, 9876543210@okaxis) after emails are already redacted.
_UPI_ID_RE = re.compile(r"(?<![\w.])([A-Za-z0-9][A-Za-z0-9._-]{1,63}@[A-Za-z0-9]{2,32})(?![\w.])")

# Labeled bank account numbers (9-18 digits, or masked like XX8912)
_LABELED_BANK_RE = re.compile(
    r"(?i)(\b(?:a/c|acct|account|khata|खाता|खाते|ఖాతా|கணக்கு)\s*(?:no\.?|number|num|#|:|-)*\s*(?:ending|is)?\s*)([X*\d][\dX*\s-]{3,20}\d|\d{9,18})(?!\d)"
)

# Indian PAN numbers (e.g. ABCDE1234F)
_PAN_RE = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")

# 12-digit ID numbers (e.g. Aadhaar / VID), supporting spaces or hyphens in groups of 4
_ID_12_RE = re.compile(r"(?<!\d)\d{4}[\s-]?\d{4}[\s-]?\d{4}(?!\d)")

# Unlabeled bank accounts (9, 11, or 13-18 digits; avoids 10-digit phones & 12-digit IDs)
_UNLABELED_BANK_RE = re.compile(r"(?<!\d)(?:\d{9}|\d{11}|\d{13,18})(?!\d)")

# 10-digit Indian mobile numbers with optional +91 / 91 / 0 prefix and space/hyphen
_INDIAN_PHONE_RE = re.compile(r"(?<!\d)(?:\+?91[\s-]?|0)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")

# 4-6 digit OTPs / PINs / CVVs in explicit verification context
_OTP_AFTER_LABEL_RE = re.compile(
    r"(?i)(\b(?:otp|one[- ]time[- ]password|verification\s+code|security\s+code|passcode|m?pin|cvv)\s*(?:is|hai|:|-|=|code|no\.?|number)?\s*)(\d{4,6})(?!\d)"
)
_OTP_AFTER_INDIC_LABEL_RE = re.compile(
    r"((?:ओटीपी|पिन|ஓடிபி|ఓటీపీ|ওটিপি)\s*(?:नंबर|संख्या|कोड|है|:|-|=)?\s*)(\d{4,6})(?!\d)"
)
_OTP_BEFORE_LABEL_RE = re.compile(
    r"(?i)(?<!\d)(\d{4,6})(\s+(?:is\s+(?:your|ur|the)\s+)?(?:otp|verification\s+code|mpin|pin|ओटीपी|पिन)\b)"
)


def scrub_pii(text: str) -> ScrubResult:
    """Scrub Indian PII from user-submitted messages before embedding or database storage."""
    working = text
    counts: dict[str, int] = {}

    def _record(label: str, n: int) -> None:
        if n > 0:
            counts[label] = counts.get(label, 0) + n

    working, n = _EMAIL_RE.subn("[EMAIL]", working)
    _record("EMAIL", n)

    working, n = _UPI_ID_RE.subn("[UPI_ID]", working)
    _record("UPI_ID", n)

    working, n = _LABELED_BANK_RE.subn(r"\1[BANK_ACCOUNT]", working)
    _record("BANK_ACCOUNT", n)

    working, n = _PAN_RE.subn("[PAN_NUMBER]", working)
    _record("PAN_NUMBER", n)

    working, n = _ID_12_RE.subn("[ID_NUMBER]", working)
    _record("ID_NUMBER", n)

    working, n = _UNLABELED_BANK_RE.subn("[BANK_ACCOUNT]", working)
    _record("BANK_ACCOUNT", n)

    working, n = _INDIAN_PHONE_RE.subn("[PHONE]", working)
    _record("PHONE", n)

    working, n = _OTP_AFTER_LABEL_RE.subn(r"\1[OTP]", working)
    _record("OTP", n)

    working, n = _OTP_AFTER_INDIC_LABEL_RE.subn(r"\1[OTP]", working)
    _record("OTP", n)

    working, n = _OTP_BEFORE_LABEL_RE.subn(r"[OTP]\2", working)
    _record("OTP", n)

    redacted_types = list(counts.keys())
    return ScrubResult(
        scrubbed_text=working,
        redacted_types=redacted_types,
        redaction_counts=counts,
        pii_detected=bool(redacted_types),
    )
