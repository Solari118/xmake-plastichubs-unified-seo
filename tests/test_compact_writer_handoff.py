import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_compact_writer_handoff import compact  # noqa: E402


class CompactWriterHandoffTests(unittest.TestCase):
    def test_large_metric_evidence_stays_in_bound_bundle(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bundle.json"
            bundle = {
                "run_id": "r", "brand": "PlasticHubs", "content_hash": "bundle-hash",
                "payload": {
                    "references": [{
                        "profile": {"content_hash": "profile-hash", "payload": {
                            "source_key": "https://example.com/a",
                            "metrics": {"token_evidence": "x" * 100_000},
                            "semantic": {"labels": {"search_intent": {"value": "INFORMATIONAL"}},
                                         "style_card": {"rules": []}, "modules": {}}
                        }},
                        "review": {"content_hash": "review-hash"},
                    }],
                    "serp": {"query": "cnc plastic machining"},
                    "CURRENT_SERP_EXPECTATION_MAP": {"reader_tasks": ["select material"]},
                    "synthesis": {"spine": "selection sequence"},
                },
            }
            path.write_text(json.dumps(bundle), encoding="utf-8")
            handoff = compact(path)
            self.assertEqual(handoff["plan_bundle_file_sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertNotIn("token_evidence", json.dumps(handoff))
            self.assertLess(len(json.dumps(handoff)), 10_000)


if __name__ == "__main__":
    unittest.main()
