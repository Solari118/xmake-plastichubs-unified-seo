"""Validate a human-facing Blog ZIP against its per-run format contract.

The JSON contract and this receipt are internal. They do not belong in the ZIP.
This gate verifies delivery shape, not editorial approval or publication.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import posixpath
import re
import zipfile
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree as ET

from docx import Document

from validate_article_image_layout import validate_article_image_layout


W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
P = "{http://schemas.openxmlformats.org/package/2006/relationships}"
DEFAULT_ENTRIES = {
    "05_Publishing_Guide.docx",
    "01_Illustrated_Article_EN.docx",
    "02_Chinese_Review_Draft.docx",
    "03_FAQ_Accordion_EN.docx",
    "04_Image_Fields_EN.docx",
}
DEFAULT_ALLOWED_SUFFIXES = {".docx", ".txt", ".png", ".webp", ".pdf", ".xlsx", ".pptx"}
INTERNAL_SUFFIXES = {".json", ".md", ".html", ".htm", ".log", ".csv"}
LEGACY_PUBLIC_ALT_LABELS = {"Media Library Alt", "Article Alt"}
FAQ_BEGIN = "===BEGIN FAQ HTML==="
FAQ_END = "===END FAQ HTML==="


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _text(element: ET.Element) -> str:
    return "".join(node.text or "" for node in element.iter(W + "t"))


def _docx_text(data: bytes) -> str:
    with zipfile.ZipFile(_bytes_file(data)) as document:
        root = ET.fromstring(document.read("word/document.xml"))
    return "\n".join(_text(paragraph) for paragraph in root.iter(W + "p"))


def extract_article_markdown(data: bytes) -> str:
    """Expose Word prose and section levels to the shared English body counter."""
    with zipfile.ZipFile(_bytes_file(data)) as document:
        body = ET.fromstring(document.read("word/document.xml")).find(W + "body")
    if body is None:
        raise ValueError("English article Word document has no body")
    lines = []
    for paragraph in body.findall(W + "p"):
        style = paragraph.find(f"{W}pPr/{W}pStyle")
        style_id = style.get(W + "val", "") if style is not None else ""
        if style_id in {"Title", "Subtitle", "Caption"} or style_id.startswith("TOC"):
            continue
        text = _text(paragraph).strip()
        heading = re.fullmatch(r"Heading([1-9])", style_id, re.IGNORECASE)
        if heading and text:
            text = "#" * min(int(heading[1]), 6) + " " + text
        lines.append(text)
    return "\n".join(lines)


def _bytes_file(data: bytes):
    from io import BytesIO

    return BytesIO(data)


def extract_faq_html(data: bytes) -> str:
    """Recover the literal Word code payload without prose or whitespace changes."""
    with zipfile.ZipFile(_bytes_file(data)) as document:
        root = ET.fromstring(document.read("word/document.xml"))
    paragraphs = []
    for paragraph in root.iter(W + "p"):
        fragments = []
        for node in paragraph.iter():
            if node.tag == W + "t":
                fragments.append(node.text or "")
            elif node.tag in {W + "br", W + "cr"}:
                fragments.append("\n")
            elif node.tag == W + "tab":
                fragments.append("\t")
        paragraphs.append("".join(fragments))
    text = "\n".join(paragraphs)
    if text.count(FAQ_BEGIN) != 1 or text.count(FAQ_END) != 1:
        raise ValueError("FAQ Word requires one exact BEGIN/END HTML marker pair")
    match = re.search(r"(?:^|\n)" + re.escape(FAQ_BEGIN) + r"\n(.*?)\n" +
                      re.escape(FAQ_END) + r"(?:\n|$)", text, re.S)
    if not match or not match.group(1):
        raise ValueError("FAQ HTML markers must be separate lines around the literal code")
    return match.group(1)


def _guide_sections(guide: bytes, images: list[dict], archive: zipfile.ZipFile) -> None:
    with zipfile.ZipFile(_bytes_file(guide)) as document:
        body = ET.fromstring(document.read("word/document.xml")).find(W + "body")
        if body is None:
            raise ValueError("Image guide has no document body")
        children = list(body)
        relationships = ET.fromstring(document.read("word/_rels/document.xml.rels"))
        media_by_id = {}
        for rel in relationships.findall(P + "Relationship"):
            target = rel.get("Target", "")
            if target.startswith("media/"):
                media_by_id[rel.get("Id")] = posixpath.normpath("word/" + target)

        positions = []
        for index, image in enumerate(images, 1):
            header = f"Image {index}: {image['filename']}"
            matches = [i for i, node in enumerate(children) if node.tag == W + "p" and _text(node).strip() == header]
            if len(matches) != 1:
                raise ValueError(f"Image guide heading missing or repeated: {header}")
            positions.append(matches[0])
        if positions != sorted(positions):
            raise ValueError("Image guide image order differs from contract")

        used_media = []
        for index, image in enumerate(images):
            start = positions[index]
            end = positions[index + 1] if index + 1 < len(positions) else len(children)
            section = children[start + 1 : end]
            drawing_items = [(i, node) for i, node in enumerate(section) if node.find(".//" + W + "drawing") is not None]
            tables = [(i, node) for i, node in enumerate(section) if node.tag == W + "tbl"]
            if len(drawing_items) != 1 or len(tables) != 1 or drawing_items[0][0] >= tables[0][0]:
                raise ValueError(f"Image and matching table must follow {image['filename']} in that order")
            blip = drawing_items[0][1].find(".//" + A + "blip")
            rel_id = None if blip is None else blip.get(R + "embed")
            media_path = media_by_id.get(rel_id)
            if not media_path:
                raise ValueError(f"Embedded image relationship missing: {image['filename']}")
            used_media.append(media_path)
            actual_image = document.read(media_path)
            packaged_image = archive.read(image["entry"])
            if digest(actual_image) != digest(packaged_image):
                raise ValueError(f"Embedded image does not match packaged image: {image['filename']}")

            rows = {}
            for row in tables[0][1].findall(W + "tr"):
                cells = row.findall(W + "tc")
                if len(cells) >= 2:
                    rows[_text(cells[0]).strip()] = _text(cells[1]).strip()
            if "Alt text" not in rows or any(label in rows for label in LEGACY_PUBLIC_ALT_LABELS):
                raise ValueError(f"Image guide must show one publishable Alt text field: {image['filename']}")
            for field, expected in image["fields"].items():
                if rows.get(field) != expected:
                    raise ValueError(f"Image guide field mismatch: {image['filename']} / {field}")

        embedded = [name for name in document.namelist() if name.startswith("word/media/") and not name.endswith("/")]
        if len(embedded) != len(images) or set(embedded) != set(used_media):
            raise ValueError("Image guide embedded-image count or mapping is wrong")


def validate(archive_path: Path, contract: dict) -> dict:
    profile = contract.get("profile")
    if profile not in {"manual_blog_review", "declared_reader_package"}:
        raise ValueError("Unsupported delivery profile")
    manual_blog = profile == "manual_blog_review"
    if not isinstance(contract.get("private_knowledge_included"), bool):
        raise ValueError("Confidential-knowledge inclusion decision is missing")
    entries = contract.get("entries")
    images = contract.get("images", [])
    if not isinstance(entries, dict) or not entries or not isinstance(images, list):
        raise ValueError("Contract needs declared entries and an image list")
    if manual_blog and len(images) < 3:
        baseline = contract.get("retained_image_baseline")
        if contract.get("article_scope") != "EXISTING_ARTICLE_REVISION" or not isinstance(baseline, dict):
            raise ValueError("New manual Blog package needs at least three standalone images")
        baseline_path = archive_path.parent / baseline.get("path", "")
        if (Path(baseline.get("path", "")).is_absolute() or
                baseline_path.suffix.lower() != ".docx" or
                not baseline_path.resolve().is_relative_to(archive_path.parent.resolve()) or
                not baseline_path.is_file() or digest(baseline_path.read_bytes()) != baseline.get("sha256")):
            raise ValueError("Retained-image exception needs a bound local baseline Word file")
        with zipfile.ZipFile(baseline_path) as baseline_doc:
            if "word/document.xml" not in baseline_doc.namelist():
                raise ValueError("Retained-image baseline is not a Word document")
            original_images = {digest(baseline_doc.read(name)) for name in baseline_doc.namelist() if name.startswith("word/media/") and not name.endswith("/")}
        declared_images = {entries.get(image.get("entry"), {}).get("sha256") for image in images}
        if not original_images or original_images != declared_images:
            raise ValueError("Retained-image inventory differs from actual baseline Word")
    overrides = contract.get("format_overrides", [])
    if not isinstance(overrides, list):
        raise ValueError("format_overrides must be a list")
    if manual_blog and not DEFAULT_ENTRIES.issubset(entries):
        raise ValueError("Default manual Blog files are missing from the contract")
    if len({image.get("entry") for image in images}) != len(images):
        raise ValueError("Image entries must be unique")
    if manual_blog and len({entries.get(image.get("entry"), {}).get("sha256") for image in images}) != len(images):
        raise ValueError("Standalone Blog images must have distinct file content")
    for image in images:
        if image.get("entry") not in entries or image.get("entry") != f"images/{image.get('filename')}":
            raise ValueError("Image-to-package mapping is missing")
        if not isinstance(image.get("fields"), dict) or not image["fields"]:
            raise ValueError("Per-image Word fields are missing")
        if "Alt text" not in image["fields"] or any(label in image["fields"] for label in LEGACY_PUBLIC_ALT_LABELS):
            raise ValueError("Reader-facing image fields must contain one Alt text value")
        fields = image["fields"]
        required_labels = (
            ("Filename", "File name"), ("Purpose",), ("Placement", "Use it here"),
            ("Alt text",), ("Title",), ("Caption policy", "Caption setting"), ("Description",),
        )
        if any(not any(isinstance(fields.get(label), str) and fields[label].strip() for label in aliases)
               for aliases in required_labels) or "Caption" not in fields:
            raise ValueError("Complete per-image fields required: filename, purpose, placement, Alt text, title, caption policy, caption, description")
        if (fields.get("Filename") or fields.get("File name")) != image["filename"]:
            raise ValueError("Image field filename differs from packaged file")
    if len([entry for entry in entries if entry.startswith("images/")]) != len(images):
        raise ValueError("Actual image count differs from contract")

    override_entries = set()
    for item in overrides:
        if not isinstance(item, dict) or not all(item.get(key) for key in ("entry", "extension", "reason")):
            raise ValueError("Format override needs entry, extension, and reason")
        if item.get("user_authorized") is not True:
            raise ValueError("Format override lacks explicit user authorization")
        if PurePosixPath(item["entry"]).suffix.lower() != item["extension"].lower():
            raise ValueError("Format override extension does not match entry")
        override_entries.add(item["entry"])
    expected_extra = set(entries) - DEFAULT_ENTRIES - {image["entry"] for image in images}
    if manual_blog and expected_extra != override_entries:
        raise ValueError("Extra reader files require exact authorized format overrides")
    confidential_entries = set(contract.get("confidential_entries", []))
    if confidential_entries != {name for name in entries if name.startswith("confidential/")}:
        raise ValueError("Confidential-file list does not match archive entries")
    if bool(confidential_entries) != contract["private_knowledge_included"]:
        raise ValueError("Confidential-knowledge decision does not match included files")

    allowed = DEFAULT_ALLOWED_SUFFIXES | {item["extension"].lower() for item in overrides}
    for name, info in entries.items():
        path = PurePosixPath(name)
        if path.is_absolute() or ".." in path.parts or "\\" in name or not isinstance(info, dict):
            raise ValueError(f"Unsafe archive entry: {name}")
        extension = path.suffix.lower()
        if manual_blog and extension in {".txt", ".html", ".htm", ".md", ".json"}:
            raise ValueError(f"Default Word-only Blog package cannot include loose technical/text files: {name}")
        if extension not in allowed or (extension in INTERNAL_SUFFIXES and extension not in allowed - DEFAULT_ALLOWED_SUFFIXES):
            raise ValueError(f"Unapproved delivery format: {name}")
        if info.get("format") != extension or not info.get("purpose") or info.get("required") is not True:
            raise ValueError(f"Missing or inconsistent file role/format: {name}")
        if not isinstance(info.get("sha256"), str) or len(info["sha256"]) != 64:
            raise ValueError(f"Missing SHA-256 for {name}")

    if not archive_path.is_file():
        raise ValueError("Reader archive does not exist")
    image_layout = None
    with zipfile.ZipFile(archive_path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)) or set(names) != set(entries):
            raise ValueError("ZIP membership differs from delivery contract")
        for name, info in entries.items():
            data = archive.read(name)
            if digest(data) != info["sha256"]:
                raise ValueError(f"ZIP hash mismatch: {name}")
            if name.endswith(".docx") and not zipfile.is_zipfile(_bytes_file(data)):
                raise ValueError(f"Invalid Word document: {name}")
            if name.endswith(".docx"):
                try:
                    if not _docx_text(data).strip():
                        raise ValueError(f"Word document is empty: {name}")
                except (KeyError, ET.ParseError) as exc:
                    raise ValueError(f"Word document content is unreadable: {name}") from exc
                try:
                    Document(_bytes_file(data))
                except Exception as exc:
                    # Parsing is the boundary: ZIP/XML alone does not establish an OPC Word package.
                    raise ValueError(f"Word document cannot be opened as a valid DOCX package: {name}") from exc

        if manual_blog:
            guide_entry = contract.get("image_guide_entry")
            article_entry = contract.get("article_entry")
            faq_entry = contract.get("faq_entry")
            if guide_entry not in entries or article_entry not in entries or faq_entry not in entries:
                raise ValueError("Guide, article, or FAQ role is missing")
            if not guide_entry.endswith(".docx") or not article_entry.endswith(".docx") or not faq_entry.endswith(".docx"):
                raise ValueError("Guide, article, or FAQ has the wrong format")
            if faq_entry != "03_FAQ_Accordion_EN.docx":
                raise ValueError("FAQ role must use the fixed Word deliverable")
            faq = extract_faq_html(archive.read(faq_entry))
            if digest(faq.encode("utf-8")) != contract.get("faq_html_sha256"):
                raise ValueError("FAQ Word code differs from its bound exact HTML source")
            if "<details" not in faq or "<summary" not in faq:
                raise ValueError("FAQ file is not accordion code")
            required_style = ("<style>", "border:", "padding:", "focus-visible", "@media", "</style>")
            style_rules = (
                r"content\s*:\s*['\"]\+['\"]",
                r"\[open\]",
                r"content\s*:\s*['\"](?:−|-)['\"]",
                r"summary::(?:-webkit-details-marker|marker)",
            )
            if any(marker not in faq for marker in required_style) or any(not re.search(rule, faq) for rule in style_rules):
                raise ValueError("FAQ is missing the approved self-contained card and plus/minus style")
            item_count = len(re.findall(r"<details\b", faq))
            if item_count < 3 or item_count != len(re.findall(r"<summary\b", faq)) or item_count != faq.count("</details>"):
                raise ValueError("FAQ card, question, and answer counts do not match")
            if contract.get("brand") == "PlasticHubs" or str(contract.get("run_id", "")).lower().startswith("plastichubs"):
                approved_class_count = len(re.findall(r'<details\s+class="ph-article-faq__item"', faq))
                if approved_class_count != item_count or item_count != faq.count('class="ph-article-faq__answer"') or ".ph-article-faq__icon::before" not in faq:
                    raise ValueError("PlasticHubs FAQ does not match its approved boxed-card template")
            article = _docx_text(archive.read(article_entry))
            if "<details" in article or "<summary" in article:
                raise ValueError("FAQ accordion code is mixed into article Word")
            for marker in contract.get("faq_question_markers", []):
                if marker not in faq:
                    raise ValueError(f"FAQ marker missing from FAQ file: {marker}")
                if marker in article:
                    raise ValueError(f"FAQ question mixed into article Word: {marker}")
            _guide_sections(archive.read(guide_entry), images, archive)
            exception = contract.get("image_layout_exception")
            if exception is not None and (
                not isinstance(exception, dict)
                or exception.get("user_authorized") is not True
                or exception.get("scope") != "preserve_existing_article_images"
                or not exception.get("reason")
            ):
                raise ValueError("Article image-layout exception is not user-authorized and scoped")
            image_layout = validate_article_image_layout(
                archive.read(article_entry),
                [(image["filename"], archive.read(image["entry"])) for image in images],
                allow_narrow_existing=exception is not None,
            )

    return {
        "status": "PASS_WITH_KNOWN_IMAGE_LAYOUT_ISSUE" if image_layout and image_layout["status"] != "PASS" else "PASS",
        "profile": contract["profile"],
        "archive": str(archive_path),
        "archive_sha256": digest(archive_path.read_bytes()),
        "entry_count": len(entries),
        "image_count": len(images),
        "image_layout": image_layout,
        "private_knowledge_included": contract["private_knowledge_included"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", dest="archive", type=Path, required=True)
    parser.add_argument("--contract", type=Path, required=True)
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args()
    contract = json.loads(args.contract.read_text(encoding="utf-8"))
    receipt = validate(args.archive, contract)
    if args.receipt:
        args.receipt.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
