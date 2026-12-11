"""Measure the English article body before any Blog review or release."""

from hashlib import sha256
import re


MINIMUM_ENGLISH_BODY_WORDS = 2001
SHORT = "BLOG_T0_ENGLISH_BODY_WORD_COUNT_SHORT"
INVALID = "BLOG_T0_ENGLISH_BODY_WORD_COUNT_INVALID"

_WORD = re.compile(r"[A-Za-z]+(?:['’\-][A-Za-z]+)*")
_HEADING = re.compile(r"^(#{1,6})\s+(.+)")
_NON_BODY_SECTION = re.compile(
    r"\bFAQs?\b|\b(?:frequently asked|common) questions\b"
    r"|^(?:sources|references|bibliography|CTA|call to action)\W*$",
    re.IGNORECASE,
)
_FENCE = re.compile(r"^(`{3,}|~{3,})")
_IMAGE = re.compile(r"!\[[^\]\n]*\](?:\([^\n]*?\)|\[[^\]\n]*\])?")
_LINK = re.compile(r"\[([^\]\n]+)\]\([^\n]*?\)")
_REFERENCE_LINK = re.compile(r"\[([^\]\n]+)\]\[[^\]\n]*\]")
_URL = re.compile(r"(?:https?://|www\.)[^\s<>]+", re.IGNORECASE)
_HTML = re.compile(r"<[^<>\n]+>")
_PLAN_FLOOR = re.compile(
    r"(\d{1,3}(?:,\d{3})+|\d+)\s*(?:\+\s*)?(?:\s+(?:English\s+)?words?)?",
    re.IGNORECASE,
)


def _required_words(plan):
    value = (plan or {}).get("MIN_WORD_COUNT")
    if value is None or (isinstance(value, str) and value.strip().lower() in {"", "not provided", "n/a"}):
        return MINIMUM_ENGLISH_BODY_WORDS
    match = _PLAN_FLOOR.fullmatch(str(value).strip())
    if not match:
        return None
    return max(MINIMUM_ENGLISH_BODY_WORDS, int(match[1].replace(",", "")))


def _visible(text):
    body = _REFERENCE_LINK.sub(r"\1", _LINK.sub(r"\1", _IMAGE.sub("", text)))
    return _HTML.sub("", _URL.sub("", body))


def _body_lines(text, plan):
    def normalized(value):
        return " ".join(_WORD.findall(_visible(value).casefold()))

    sections = plan.get("SECTION_REFERENCE_MAP")
    non_body_headings = {
        normalized(section["planned_heading"])
        for section in sections
        if isinstance(section, dict) and isinstance(section.get("planned_heading"), str)
        and str(section.get("section_kind", "")).casefold() in {"faq", "cta", "references", "sources"}
    } if isinstance(sections, list) else set()
    faq = plan.get("FAQ_PLAN")
    if isinstance(faq, dict) and isinstance(faq.get("heading"), str):
        non_body_headings.add(normalized(faq["heading"]))
    cta = plan.get("CTA")
    cta_copy = ""
    if isinstance(cta, dict) and isinstance(cta.get("public_text"), str):
        cta_copy = normalized(cta["public_text"])

    excluded_level = None
    fence = None
    text = re.sub(r"<!--.*?-->|<(?:script|style)\b[^>]*>.*?</(?:script|style)\s*>",
                  "", text.lstrip("\ufeff"), flags=re.DOTALL | re.IGNORECASE)
    for source_line in text.splitlines():
        line = source_line.strip()
        marker = _FENCE.match(line)
        if marker:
            if fence is None:
                fence = marker[1]
            elif marker[1][0] == fence[0] and len(marker[1]) >= len(fence):
                fence = None
            continue
        if fence is not None or not line:
            continue
        heading = _HEADING.match(line)
        if heading:
            level = len(heading[1])
            if excluded_level is None or level <= excluded_level:
                title = heading[2]
                excluded = normalized(title) in non_body_headings or _NON_BODY_SECTION.search(title)
                excluded_level = level if excluded else None
            continue
        if excluded_level is not None or line.startswith("|") or line.count("|") >= 2:
            continue
        if re.match(r"^\[[^\]]+\]:\s", line):
            continue
        if cta_copy and normalized(line) == cta_copy:
            continue
        yield line


def assess_blog_word_count(text, plan=None):
    """Return a receipt bound to the supplied English Markdown source bytes."""
    minimum = _required_words(plan)
    body = "\n".join(_body_lines(text, plan or {}))
    count = len(_WORD.findall(_visible(body)))
    receipt = {
        "status": "PASS",
        "minimum_english_body_words": minimum or MINIMUM_ENGLISH_BODY_WORDS,
        "english_body_words": count,
        "article_sha256": sha256(text.encode("utf-8")).hexdigest(),
    }
    if minimum is None or count < minimum:
        receipt.update(status="FAIL", error=INVALID if minimum is None else SHORT)
    return receipt
