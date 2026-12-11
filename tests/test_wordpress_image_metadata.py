from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "wordpress-image-metadata" / "scripts" / "validate_image_metadata.py"
SPEC = importlib.util.spec_from_file_location("validate_image_metadata", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def asset(**changes):
    base = {
        "asset_id": "img-01",
        "file": "assets/sls-depowdering.png",
        "filename": "plastic-3d-printing-sls-depowdering.png",
        "classification": "informative",
        "purpose": "Show SLS post-processing",
        "placement": "After the post-processing introduction",
        "section_heading": "SLS Depowdering and Finishing",
        "media_default_alt": "Technician removing powder from SLS plastic parts in an enclosed depowdering station",
        "page_instance_alt": "Technician removing residual powder from SLS 3D-printed parts before inspection",
        "title": "SLS 3D Printing Depowdering",
        "caption": "",
        "caption_policy": "hidden",
        "caption_reason": "Nearby copy already explains the process.",
        "description": "SLS depowdering production image for the PlasticHubs service page post-processing section.",
        "wordpress_payload": {
            "alt_text": "Technician removing powder from SLS plastic parts in an enclosed depowdering station",
            "title": "SLS 3D Printing Depowdering",
            "caption": "",
            "description": "SLS depowdering production image for the PlasticHubs service page post-processing section."
        },
        "upload_receipt": None,
    }
    base.update(changes)
    return base


def manifest(mode="manual-package", item=None):
    return {
        "run_id": "test-run",
        "brand": "PlasticHubs",
        "mode": mode,
        "page_type": "service-page",
        "page_title": "Plastic 3D Printing",
        "page_url": None,
        "assets": [item or asset()],
        "qa_status": "PASS",
        "terminal_state": "PHASE_COMPLETED" if mode == "manual-package" else "COMPLETED",
    }


class ImageMetadataValidatorTests(unittest.TestCase):
    def test_valid_manual_package(self):
        errors, warnings = MODULE.validate_manifest(manifest())
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_decorative_alt_must_be_empty(self):
        errors, _ = MODULE.validate_manifest(manifest(item=asset(classification="decorative")))
        self.assertTrue(any("decorative images require empty" in error for error in errors))

    def test_hidden_caption_must_be_empty(self):
        item = asset(caption="Visible text")
        item["wordpress_payload"]["caption"] = "Visible text"
        errors, _ = MODULE.validate_manifest(manifest(item=item))
        self.assertTrue(any("hidden caption policy" in error for error in errors))

    def test_live_upload_requires_rendered_receipt(self):
        errors, _ = MODULE.validate_manifest(manifest(mode="live-upload"))
        self.assertTrue(any("upload_receipt is required" in error for error in errors))

    def test_valid_live_upload(self):
        item = asset(upload_receipt={
            "media_id": 101,
            "page_id": 202,
            "source_url": "https://example.com/wp-content/uploads/image.png",
            "media_fields_verified": True,
            "rendered_src_verified": True,
            "rendered_alt_verified": True,
            "caption_verified": True,
            "status": "PASS",
        })
        errors, _ = MODULE.validate_manifest(manifest(mode="live-upload", item=item))
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
