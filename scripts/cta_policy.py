"""Shared CTA contract; legacy briefs explicitly retain their FULL requirement."""
from __future__ import annotations
from urllib.parse import urlparse
from datetime import datetime, timezone

DOMAINS = {"XMAKE":"xmake.com", "PlasticHubs":"plastichubs.com"}


def resolve(plan: dict | None) -> tuple[str, list[str]]:
    if not plan or "CTA_MODE" not in plan:
        if plan and plan.get("CONTRACT_VERSION") == "8":
            return "INVALID", ["v8 requires explicit CTA_MODE and approval"]
        return "FULL", []  # documented legacy-full migration, never infer NONE
    mode = plan["CTA_MODE"]
    errors = []
    if mode not in {"FULL","LIGHT","NONE"}:
        return "INVALID", ["invalid CTA_MODE"]
    approval = plan.get("CTA_APPROVAL", {})
    try:
        timestamp = datetime.fromisoformat(approval.get("timestamp", "").replace("Z", "+00:00"))
        if timestamp.tzinfo is None or timestamp > datetime.now(timezone.utc):
            errors.append("CTA approval timestamp must be timezone-aware and not future")
    except (TypeError, ValueError):
        errors.append("invalid CTA approval timestamp")
    if (approval.get("actor") != "user" or approval.get("decision") != "APPROVED"
        or approval.get("mode") != mode or not approval.get("user_statement")
        or not approval.get("timestamp") or approval.get("brand") != plan.get("BRAND")
        or approval.get("primary_keyword") != plan.get("PRIMARY_KEYWORD")):
        errors.append("CTA approval must bind user decision, mode, brand and primary keyword")
    cta = plan.get("CTA", {})
    if mode == "NONE":
        if cta.get("destination_url") not in {None,"","NOT_APPLICABLE"}:
            errors.append("NONE cannot include commercial destination")
        if cta.get("heading_or_callout") not in {None,"","NOT_APPLICABLE"}:
            errors.append("NONE cannot include a CTA heading")
    else:
        url = str(cta.get("destination_url", ""))
        host = urlparse(url).hostname or ""
        expected = DOMAINS.get(plan.get("BRAND"))
        if not expected or host not in {expected, "www."+expected} or not url.startswith("https://"):
            errors.append("CTA needs an HTTPS selected-brand destination")
        if cta.get("same_brand_url_status") != "verified":
            errors.append("CTA destination is not verified")
        if mode == "LIGHT" and not cta.get("public_text"):
            errors.append("LIGHT requires approved public_text for inline validation")
    return mode, errors
