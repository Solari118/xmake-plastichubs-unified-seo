#!/usr/bin/env python3
"""Validate a WordPress image metadata manifest without third-party packages."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


CLASSIFICATIONS = {"informative", "decorative", "functional", "complex", "text", "group"}
MODES = {"manual-package", "live-upload"}
BRANDS = {"XMAKE", "PlasticHubs"}
FILENAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*\.[a-z0-9]{2,5}$")


def _text(value: object) -> str:
    return value if isinstance(value, str) else ""


def validate_manifest(data: object) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(data, dict):
        return ["manifest must be a JSON object"], warnings

    for field in ("run_id", "brand", "mode", "page_type", "page_title", "assets", "qa_status", "terminal_state"):
        if field not in data:
            errors.append(f"missing manifest field: {field}")
    mode = data.get("mode")
    if mode not in MODES:
        errors.append(f"mode must be one of {sorted(MODES)}")
    if data.get("brand") not in BRANDS:
        errors.append(f"brand must be one of {sorted(BRANDS)}")
    assets = data.get("assets")
    if not isinstance(assets, list) or not assets:
        errors.append("assets must be a non-empty array")
        return errors, warnings

    required = (
        "asset_id", "file", "filename", "classification", "purpose", "placement",
        "section_heading", "media_default_alt", "page_instance_alt", "title", "caption",
        "caption_policy", "caption_reason", "description", "wordpress_payload", "upload_receipt",
    )
    seen_ids: set[str] = set()
    seen_alts: dict[str, str] = {}
    for index, asset in enumerate(assets):
        label = f"assets[{index}]"
        if not isinstance(asset, dict):
            errors.append(f"{label} must be an object")
            continue
        for field in required:
            if field not in asset:
                errors.append(f"{label} missing field: {field}")
        asset_id = _text(asset.get("asset_id"))
        if not asset_id:
            errors.append(f"{label}.asset_id must be non-empty")
        elif asset_id in seen_ids:
            errors.append(f"duplicate asset_id: {asset_id}")
        seen_ids.add(asset_id)

        classification = asset.get("classification")
        if classification not in CLASSIFICATIONS:
            errors.append(f"{label}.classification is invalid")
        media_alt = _text(asset.get("media_default_alt")).strip()
        page_alt = _text(asset.get("page_instance_alt")).strip()
        if classification == "decorative":
            if media_alt or page_alt:
                errors.append(f"{label} decorative images require empty media and page alt text")
        elif classification in CLASSIFICATIONS:
            if not media_alt or not page_alt:
                errors.append(f"{label} {classification} images require media and page alt text")
        for alt_name, alt in (("media_default_alt", media_alt), ("page_instance_alt", page_alt)):
            if re.search(r"\b(\w+)\s+\1\b", alt, re.IGNORECASE):
                errors.append(f"{label}.{alt_name} contains a repeated adjacent word")
            if len(alt) > 180:
                warnings.append(f"{label}.{alt_name} is unusually long ({len(alt)} characters); shorten if meaning is preserved")
        normalized_alt = re.sub(r"\s+", " ", page_alt.casefold())
        if normalized_alt:
            if normalized_alt in seen_alts:
                errors.append(f"{label}.page_instance_alt duplicates {seen_alts[normalized_alt]}")
            else:
                seen_alts[normalized_alt] = label

        filename = _text(asset.get("filename"))
        if not FILENAME_RE.fullmatch(filename):
            message = f"{label}.filename should be lowercase descriptive hyphenated text with an extension"
            (warnings if mode == "live-upload" else errors).append(message)
        title = _text(asset.get("title")).strip()
        stem = Path(filename).stem
        if not title:
            errors.append(f"{label}.title must be non-empty")
        elif title.casefold() in {filename.casefold(), stem.casefold(), stem.replace("-", " ").casefold()}:
            errors.append(f"{label}.title must be human-readable, not a filename or raw slug")

        caption = _text(asset.get("caption")).strip()
        caption_policy = asset.get("caption_policy")
        if caption_policy == "visible" and not caption:
            errors.append(f"{label} visible caption policy requires a caption")
        elif caption_policy == "hidden" and caption:
            errors.append(f"{label} hidden caption policy requires an empty caption")
        elif caption_policy not in {"visible", "hidden"}:
            errors.append(f"{label}.caption_policy is invalid")
        if not _text(asset.get("caption_reason")).strip():
            errors.append(f"{label}.caption_reason must be non-empty")
        if classification != "decorative" and not _text(asset.get("description")).strip():
            errors.append(f"{label}.description is required for non-decorative images")

        payload = asset.get("wordpress_payload")
        if not isinstance(payload, dict):
            errors.append(f"{label}.wordpress_payload must be an object")
        else:
            expected = {
                "alt_text": media_alt,
                "title": title,
                "caption": caption,
                "description": _text(asset.get("description")),
            }
            for field, value in expected.items():
                if payload.get(field) != value:
                    errors.append(f"{label}.wordpress_payload.{field} does not match the canonical field")

        receipt = asset.get("upload_receipt")
        if mode == "manual-package":
            if receipt is not None and (not isinstance(receipt, dict) or receipt.get("status") not in {"NOT_RUN", None}):
                errors.append(f"{label}.upload_receipt must be null or NOT_RUN in manual-package mode")
        elif mode == "live-upload":
            if not isinstance(receipt, dict):
                errors.append(f"{label}.upload_receipt is required in live-upload mode")
            else:
                for field in ("media_id", "page_id"):
                    if not isinstance(receipt.get(field), int) or receipt[field] < 1:
                        errors.append(f"{label}.upload_receipt.{field} must be a positive integer")
                if not _text(receipt.get("source_url")).strip():
                    errors.append(f"{label}.upload_receipt.source_url is required")
                for field in ("media_fields_verified", "rendered_src_verified", "rendered_alt_verified", "caption_verified"):
                    if receipt.get(field) is not True:
                        errors.append(f"{label}.upload_receipt.{field} must be true")
                if receipt.get("status") != "PASS":
                    errors.append(f"{label}.upload_receipt.status must be PASS")

    if mode == "live-upload" and data.get("qa_status") == "PASS" and errors:
        errors.append("live-upload qa_status cannot be PASS while verification errors exist")
    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.manifest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print("FAIL")
        print(f"- unable to read valid JSON: {exc}")
        return 1
    errors, warnings = validate_manifest(data)
    for warning in warnings:
        print(f"WARNING: {warning}")
    if errors:
        print("FAIL")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"PASS: wordpress image metadata manifest ({len(data['assets'])} assets, mode={data['mode']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
