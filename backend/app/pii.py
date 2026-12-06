"""Remove obvious personal details before text is sent to the AI.

Patients may paste their own real instructions, so this runs on every request. It is a
safety net, not a guarantee: the input page still asks people to leave out names, birth
dates and ID numbers. A stronger option later is Microsoft Presidio
(https://microsoft.github.io/presidio/).

Clinicians' names (for example "See Dr. Lee in 2 weeks") are kept on purpose: they are
not the patient's details, and the patient needs them to follow the instructions.
"""

import re

_DATE = r"(?:\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}|\d{4}-\d{2}-\d{2}|[A-Za-z]{3,9}\.?\s+\d{1,2},?\s+\d{4}|\d{1,2}\s+[A-Za-z]{3,9}\.?\s+\d{4})"
_ID = r"[A-Z0-9][A-Z0-9\-]{3,}"

# Order matters: the more specific patterns run first.
PATTERNS: list[tuple[str, re.Pattern, str]] = [
    # A name never starts with a digit, so "Pt: 78yo M - Dx: ..." (age, not a name) is kept.
    ("name", re.compile(
        r"(?im)^(\s*(?:patient(?:'s)?\s+name|name\s+of\s+patient|patient|name|pt)\s*:\s*)(?!\s*\d)"
        r"(?!\s*\[)([^\n]*?)(?=\s{2,}|\s+(?:DOB|MRN|Date of Birth|Birth ?date)\b|$)"), r"\1[NAME REMOVED]"),
    # Patients are addressed as Mr./Mrs./Ms./Miss/Mx. Doctors ("Dr.") are kept, see above.
    ("name", re.compile(r"\b(Mr|Mrs|Ms|Miss|Mx)\.?\s+[A-Z][a-zA-Z'\-]+(?:\s+[A-Z]\.)?(?:\s+[A-Z][a-zA-Z'\-]+)?"), r"\1. [NAME REMOVED]"),
    ("date of birth", re.compile(rf"(?i)\b(DOB|Date of Birth|D\.O\.B\.|Birth ?date|Born(?: on)?)\s*[:#]?\s*{_DATE}"), r"\1: [REMOVED]"),
    ("record number", re.compile(
        rf"(?i)\b(MRN|Medical Record(?: Number| No\.?)?|Patient ID|Encounter(?: No\.?| Number| #| ID)?|CSN|FIN|"
        rf"Acct(?:ount)?(?: No\.?| Number)?|Rx\s?#)\s*[:#]?\s*{_ID}"), r"\1: [REMOVED]"),
    ("insurance number", re.compile(
        rf"(?i)\b((?:Member|Insurance|Policy|Subscriber|Group|Medicare|Medicaid)\s*(?:ID|No\.?|Number|#))\s*[:#]?\s*{_ID}"),
        r"\1: [REMOVED]"),
    ("social security number", re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[REMOVED]"),
    ("email", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"), "[EMAIL REMOVED]"),
    ("phone number", re.compile(r"(?<!\d)(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}(?!\d)"), "[PHONE REMOVED]"),
    # Street words must be capitalized, so "2 hours before you drive" or "1 tablet each way" is kept.
    ("street address", re.compile(r"\b\d{1,6}\s+(?:[A-Z][a-z]+\s){1,4}(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Lane|Ln|Court|Ct|Way)\b\.?"), "[ADDRESS REMOVED]"),
]


def age_label(age: int | None) -> str | None:
    """Ages over 89 count as identifying under HIPAA, so they are grouped."""
    if age is None:
        return None
    return "90 or older" if age >= 90 else str(age)


def scrub(text: str) -> tuple[str, list[str]]:
    """Return (cleaned text, list of the kinds of details that were removed)."""
    removed: list[str] = []
    for label, pattern, replacement in PATTERNS:
        text, count = pattern.subn(replacement, text)
        if count and label not in removed:
            removed.append(label)
    return text, removed
