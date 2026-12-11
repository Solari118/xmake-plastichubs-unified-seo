"""Check source resolution, embedded image identity, and body-image width in Word."""

from __future__ import annotations

import hashlib
import io

from docx import Document
from docx.oxml.ns import qn
from PIL import Image


MIN_SOURCE_WIDTH_PX = 1200
MIN_COLUMN_RATIO = 0.90
MAX_COLUMN_RATIO = 0.98


def validate_article_image_layout(
    article: bytes,
    images: list[tuple[str, bytes]],
    *,
    allow_narrow_existing: bool = False,
) -> dict:
    document = Document(io.BytesIO(article))
    if len(document.sections) != 1:
        raise ValueError("Illustrated article must use one declared text-column width")
    section = document.sections[0]
    column_width = section.page_width - section.left_margin - section.right_margin
    if column_width <= 0 or len(document.inline_shapes) != len(images):
        raise ValueError("Article embedded-image count or text-column width is wrong")

    details = []
    narrow = []
    for shape, (filename, source) in zip(document.inline_shapes, images):
        blips = shape._inline.xpath(".//a:blip")
        relationship_id = blips[0].get(qn("r:embed")) if len(blips) == 1 else None
        part = document.part.related_parts.get(relationship_id)
        if part is None or hashlib.sha256(part.blob).digest() != hashlib.sha256(source).digest():
            raise ValueError(f"Article embedded image differs from delivered source: {filename}")
        with Image.open(io.BytesIO(source)) as image:
            pixel_width, pixel_height = image.size
        if pixel_width < MIN_SOURCE_WIDTH_PX:
            raise ValueError(f"Article body image is below {MIN_SOURCE_WIDTH_PX}px wide: {filename}")
        ratio = shape.width / column_width
        aspect_error = abs((shape.width / shape.height) / (pixel_width / pixel_height) - 1)
        if aspect_error > 0.01:
            raise ValueError(f"Article body image aspect ratio was distorted: {filename}")
        if ratio < MIN_COLUMN_RATIO or ratio > MAX_COLUMN_RATIO:
            narrow.append(filename)
        details.append(
            {
                "filename": filename,
                "source_pixels": [pixel_width, pixel_height],
                "display_width_in": round(shape.width / 914400, 3),
                "column_ratio": round(ratio, 4),
            }
        )
    if narrow and not allow_narrow_existing:
        raise ValueError("Article body image width is outside 90–98% of the text column: " + ", ".join(narrow))
    return {
        "status": "KNOWN_NARROW_EXCEPTION" if narrow else "PASS",
        "column_width_in": round(column_width / 914400, 3),
        "images": details,
        "narrow_images": narrow,
    }
