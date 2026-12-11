"""Regression tests for the approved v9 corpus boundary."""

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from reference_engine.core import GateError, atomic, digest, seal
from reference_engine.corpus_scope import declared_corpus, run_corpus, verify_final_corpus
from reference_engine.features import parse


class FullCorpusScopeTests(TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.brand = "PlasticHubs"
        self.run = "corpus-test"
        self.article = self.write_article("target.md", "target")
        self.peers = [self.write_article(f"peer{index}.md", f"peer {index}") for index in range(2)]
        self.pins = self.root / "pins.json"
        atomic(self.pins, {})
        pin_patch = patch("reference_engine.corpus_scope._PINS", self.pins)
        pin_patch.start()
        self.addCleanup(pin_patch.stop)
        self.original, self.execution = self.review(self.peers)

    def write_article(self, name, word):
        path = self.root / name
        path.write_text(f"# {word}\n\n## Heading for {word}\n\nA paragraph about {word}.\n", encoding="utf-8")
        return path

    def ref(self, name):
        return {"path": name, "sha256": digest((self.root / name).read_bytes())}

    def review(self, peers):
        snapshots = [parse(path, None, self.brand, self.run) for path in peers]
        original = seal("OriginalityReview", {
            "corpus_snapshots": snapshots, "same_brand_corpus_hashes": [x["payload"]["text_hash"] for x in snapshots],
        }, brand=self.brand, run_id=self.run, producer="seo-geo-content-auditor")
        atomic(self.root / "originality.json", original)
        atomic(self.root / "auditor.json", {"originality": self.ref("originality.json")})
        atomic(self.root / "completion.json", {"raw_result": self.ref("auditor.json")})
        return original, {"independent_review": {"completion_record": self.ref("completion.json")}}

    def freeze(self):
        atomic(self.root / "original-manifest.json", [
            {"original": str(file), "relative_copy": file.name, "sha256": digest(file.read_bytes())}
            for file in self.peers
        ])
        atomic(self.pins, {self.run: {"brand": self.brand, "manifest": self.ref("original-manifest.json")}})

    def read_scope(self):
        return declared_corpus(self.root, self.brand, self.run, self.original, self.execution)

    def test_scope_gate_rejects_subset_order_duplicate_and_replacement(self):
        declared, _ = self.read_scope()
        changed = self.write_article("altered.md", "different")
        for peers in (self.peers[:1], self.peers[::-1], [self.peers[0]] * 2, [self.peers[0], changed],
                      [self.peers[0], self.article]):
            with self.subTest(peers=peers), self.assertRaisesRegex(GateError, "CORPUS_SCOPE"):
                run_corpus(self.root, self.article, peers, declared, self.brand, self.run)

    def test_normalized_text_must_match_frozen_bytes(self):
        declared, _ = self.read_scope()
        changed = [(identity, raw_hash, "0" * 64) for identity, raw_hash, _ in declared]
        with self.assertRaisesRegex(GateError, "normalized snapshot text differs"):
            run_corpus(self.root, self.article, self.peers, changed, self.brand, self.run)

    def test_producer_cannot_replace_independent_source_reference(self):
        different_review = {**self.original, "producer_role": "manufacturing-blog-writer"}
        with self.assertRaisesRegex(GateError, "independent review"):
            declared_corpus(self.root, self.brand, self.run, different_review, self.execution)

    def test_old_pinned_inventory_blocks_rebaselined_audit(self):
        self.freeze()
        self.original, self.execution = self.review(self.peers[:1])
        with self.assertRaisesRegex(GateError, "cannot be replaced or shortened"):
            self.read_scope()

    def test_original_all_pairs_recomputed_and_pass_binding_required(self):
        self.freeze()
        declared, frozen = self.read_scope()
        # Use the canonical scorer in the normal path. This small fixture is
        # deliberately similar, so a forged PASS cannot override its result.
        binding, report = run_corpus(self.root, self.article, frozen, declared, self.brand, self.run)
        self.assertEqual(binding["pair_count"], 3)
        if report["status"] == "FAIL":
            forged = {**binding, "failed_pair_count": 0, "status": "PASS"}
            with self.assertRaisesRegex(GateError, "original all-pairs gate failed"):
                verify_final_corpus(self.root, self.article, {"corpus_scope": forged}, self.brand,
                                    self.run, self.original, self.execution)
        else:
            verify_final_corpus(self.root, self.article, {"corpus_scope": binding}, self.brand,
                                self.run, self.original, self.execution)
        with self.assertRaisesRegex(GateError, "CORPUS_SCOPE"):
            verify_final_corpus(self.root, self.article, {"final_blog_release_gate": "PASS"}, self.brand,
                                self.run, self.original, self.execution)
