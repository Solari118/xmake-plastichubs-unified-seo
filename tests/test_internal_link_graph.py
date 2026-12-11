from __future__ import annotations

import csv
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("link_validator", ROOT / "scripts" / "validate_internal_link_graph.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(MODULE)


class InternalLinkGraphTests(unittest.TestCase):
    def test_empty_canonical_state_passes_structural_validation(self):
        result = MODULE.validate(ROOT)
        self.assertEqual("PASS", result["status"])
        self.assertEqual("NOT_RUN", result["release_status"])

    def test_release_requires_rendered_dom_and_recrawl(self):
        with tempfile.TemporaryDirectory() as tmp:
            receipt = Path(tmp) / "release.json"
            payload = dict(MODULE.PASS_RELEASE_FIELDS)
            payload.update({
                "approval_record": "approved",
                "backup_reference": "backup-1",
                "rollback_reference": "revision-1",
                "rendered_dom_verified": False,
            })
            receipt.write_text(json.dumps(payload), encoding="utf-8")
            result = MODULE.validate(ROOT, receipt)
            self.assertEqual("FAIL", result["status"])
            self.assertIn("release receipt failed rendered_dom_verified", result["failures"])

    def test_release_passes_only_with_all_required_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            receipt = Path(tmp) / "release.json"
            payload = dict(MODULE.PASS_RELEASE_FIELDS)
            payload.update({
                "approval_record": "approval-1",
                "backup_reference": "backup-1",
                "rollback_reference": "revision-1",
            })
            receipt.write_text(json.dumps(payload), encoding="utf-8")
            result = MODULE.validate(ROOT, receipt)
            self.assertEqual("PASS", result["status"])
            self.assertEqual("PASS", result["release_status"])


if __name__ == "__main__":
    unittest.main()
