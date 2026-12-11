from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate_final_blog_release import validate_release  # noqa: E402
from validate_plan_gate import sample, validate as validate_plan  # noqa: E402


ARTICLE = """# Manufacturing Process Guide

## What the process is and when it fits

This process fits plastic parts that need controlled features without dedicated production tooling.

The section defines the process and states the practical fit boundary for a buyer.

## How the process works

The supplier reviews the model, prepares stock, runs the operation, and inspects the resulting part.

Setup, operation, and inspection appear in production order so the workflow remains easy to follow.

## Questions Buyers Ask Before Choosing This Route

### When is the process a poor fit?

It is a poor fit when geometry, material behavior, or required production evidence conflicts with the process.

### Which inputs affect the quote most?

CAD, drawing, material, quantity, tolerance, and finish data define the manufacturing and inspection work.

### What should be verified before production?

The buyer should verify material, critical dimensions, finish zones, and the agreed inspection method.

## Review Your Plastic Part With PlasticHubs

Send PlasticHubs your CAD file, drawing, material, quantity, tolerance, and finish requirements for a process review.

Use the [PlasticHubs engineering contact](https://plastichubs.com/contact-us/) to receive manufacturability feedback and a clear next step.
"""

# Test-only filler exercises the production count without altering audited excerpts.
ARTICLE_WITH_BODY_LENGTH = ARTICLE.replace(
    "## How the process works",
    ("Tooling inspection confirms the agreed feature tolerances before production. " * 230)
    + "\n\n## How the process works",
)


class BlogReleaseGateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.plan_path = self.root / "plan.json"
        self.article_path = self.root / "article.md"
        self.audit_path = self.root / "section-audit.json"
        self.change_path = self.root / "heading-change.json"
        self.peer_path = self.root / "peer.md"
        self.plan = sample(False)
        self.article_path.write_text(ARTICLE_WITH_BODY_LENGTH, encoding="utf-8")
        self.plan_path.write_text(json.dumps(self.plan), encoding="utf-8")
        self.change_path.write_text(json.dumps({"changes": []}), encoding="utf-8")
        self.peer_path.write_text(
            "# Peer\n\n## Cost drivers\n\nMaterial and setup determine cost.\n\n"
            "## Inspection evidence\n\nAcceptance records close the article.\n",
            encoding="utf-8",
        )
        first_paragraphs = [
            "This process fits plastic parts that need controlled features without dedicated production tooling.",
            "The supplier reviews the model, prepares stock, runs the operation, and inspects the resulting part.",
            "It is a poor fit when geometry, material behavior, or required production evidence conflicts with the process.",
            "Send PlasticHubs your CAD file, drawing, material, quantity, tolerance, and finish requirements for a process review.",
        ]
        section_excerpts = [
            "The section defines the process and states the practical fit boundary for a buyer.",
            "Setup, operation, and inspection appear in production order so the workflow remains easy to follow.",
            "The buyer should verify material, critical dimensions, finish zones, and the agreed inspection method.",
            "Use the [PlasticHubs engineering contact](https://plastichubs.com/contact-us/) to receive manufacturability feedback and a clear next step.",
        ]
        headings = [item["planned_heading"] for item in self.plan["SECTION_REFERENCE_MAP"]]
        audit = {
            "article_path": "article.md",
            "article_sha256": hashlib.sha256(self.article_path.read_bytes()).hexdigest(),
            "reviewer_stage": "Audit",
            "overall_verdict": "PASS",
            "sections": [],
        }
        for heading, first, excerpt in zip(headings, first_paragraphs, section_excerpts):
            audit["sections"].append({
                "heading": heading,
                "reader_question": "What reader question does this section answer directly?",
                "heading_meaning": "The section must fulfill the exact reader-facing heading promise.",
                "first_paragraph_evidence_excerpt": first,
                "section_evidence_excerpt": excerpt,
                "section_summary": "The section provides a direct answer and bounded supporting detail.",
                "reference_sources": ["https://example1.com/guide"],
                "reference_structure_pattern": "Direct answer followed by concise supporting evidence.",
                "verdict": "PASS",
                "defect_origin": "none",
                "required_route": "none",
            })
        self.audit_path.write_text(json.dumps(audit), encoding="utf-8")

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def test_complete_release_gate_passes(self) -> None:
        result = validate_release(
            self.plan_path,
            self.article_path,
            self.audit_path,
            "PlasticHubs",
            [self.peer_path],
            self.change_path,
        )
        self.assertEqual(result["final_blog_release_gate"], "PASS", result)
        self.assertEqual(result["word_count_gate"], "PASS")
        self.assertEqual(result["word_count"]["article_sha256"],
                         hashlib.sha256(self.article_path.read_bytes()).hexdigest())

    def test_final_release_blocks_short_body_even_after_current_audit(self) -> None:
        self.article_path.write_text(ARTICLE, encoding="utf-8")
        audit = json.loads(self.audit_path.read_text(encoding="utf-8"))
        audit["article_sha256"] = hashlib.sha256(self.article_path.read_bytes()).hexdigest()
        self.audit_path.write_text(json.dumps(audit), encoding="utf-8")
        result = validate_release(self.plan_path, self.article_path, self.audit_path, "PlasticHubs",
                                  [self.peer_path], self.change_path)
        self.assertEqual(result["section_alignment_gate"], "PASS", result)
        self.assertEqual(result["final_blog_release_gate"], "FAIL", result)
        self.assertEqual(result["word_count_gate"], "FAIL")
        self.assertEqual(result["word_count"]["error"], "BLOG_T0_ENGLISH_BODY_WORD_COUNT_SHORT")
        self.assertEqual(result["word_count"]["article_sha256"], audit["article_sha256"])

    def test_v9_artifacts_cannot_relabel_as_legacy(self) -> None:
        for declaration in (None, "8"):
            for evidence in ("plan_bundle", "serp_rank", "release_bundle"):
                with self.subTest(declaration=declaration, evidence=evidence):
                    plan = sample(False)
                    if declaration is not None:
                        plan["WRITER_CONTRACT_VERSION"] = declaration
                    if evidence == "plan_bundle":
                        plan["WRITER_PLAN_BUNDLE"] = {"kind": "WriterPlanBundle"}
                    if evidence == "serp_rank":
                        plan["TOP_TEN_SERP_RESULTS"][0]["absolute_serp_rank"] = 1
                    self.plan_path.write_text(json.dumps(plan), encoding="utf-8")
                    bundle = self.root / "release.json" if evidence == "release_bundle" else None
                    result = validate_release(
                        self.plan_path, self.article_path, self.audit_path, "PlasticHubs",
                        [self.peer_path], self.change_path, bundle,
                    )
                    self.assertEqual(result["final_blog_release_gate"], "FAIL", result)
                    self.assertTrue(any("WRITER_CONTRACT_VERSION_CONFLICT" in error
                                        for error in result["errors"]), result)
                    if bundle is None:
                        plan_status, errors = validate_plan(plan)
                        self.assertEqual(plan_status, "BLOCKED", errors)
                        self.assertIn("WRITER_CONTRACT_VERSION_CONFLICT", errors[0])

    def test_registered_v9_run_rejects_fully_stripped_brief(self) -> None:
        registered = self.root / "runs" / "writer-case"
        registered.mkdir(parents=True)
        (registered / "writer-route-checkpoint.json").write_text("{}", encoding="utf-8")
        moved = registered / "attempt.json"
        moved.write_text(json.dumps(self.plan), encoding="utf-8")
        with patch("validate_plan_gate.__file__", str(self.root / "scripts" / "validate_plan_gate.py")):
            status, errors = validate_plan(self.plan, artifact_paths=(moved,))
            self.assertEqual(status, "BLOCKED", errors)
            self.assertIn("registered writer run requires v9", errors[0])
            id_only = {**self.plan, "RUN_ID": "writer-case"}
            self.plan_path.write_text(json.dumps(id_only), encoding="utf-8")
            result = validate_release(
                self.plan_path, self.article_path, self.audit_path, "PlasticHubs",
                [self.peer_path], self.change_path,
            )
            self.assertEqual(result["final_blog_release_gate"], "FAIL", result)
            self.assertTrue(any("registered writer run requires v9" in error for error in result["errors"]))

    def test_missing_cta_section_in_plan_is_blocked(self) -> None:
        broken = sample(False)
        broken["SECTION_REFERENCE_MAP"] = [
            item for item in broken["SECTION_REFERENCE_MAP"] if item["section_kind"] != "cta"
        ]
        status, errors = validate_plan(broken)
        self.assertEqual(status, "BLOCKED")
        self.assertTrue(any("CTA section" in error for error in errors))

    def test_missing_query_owner_blocks_plan_handoff(self) -> None:
        broken = sample(False)
        broken["QUERY_PAGE_OWNERSHIP_STATUS"] = "MISSING_EVIDENCE"
        status, errors = validate_plan(broken)
        self.assertEqual(status, "BLOCKED")
        self.assertTrue(any("QUERY_PAGE_OWNERSHIP_STATUS" in error for error in errors))

    def test_cross_brand_internal_link_action_is_blocked(self) -> None:
        broken = sample(False)
        broken["INTERNAL_LINK_DEPLOYMENT"][0]["target_url"] = "https://xmake.com/3d-printing/"
        status, errors = validate_plan(broken)
        self.assertEqual(status, "BLOCKED")
        self.assertTrue(any("selected brand domain" in error for error in errors))

    def test_forbidden_tone_term_blocks_release(self) -> None:
        changed = ARTICLE.replace("This process fits", "However, this process fits")
        self.article_path.write_text(changed, encoding="utf-8")
        audit = json.loads(self.audit_path.read_text(encoding="utf-8"))
        audit["article_sha256"] = hashlib.sha256(self.article_path.read_bytes()).hexdigest()
        audit["sections"][0]["first_paragraph_evidence_excerpt"] = (
            "However, this process fits plastic parts that need controlled features without dedicated production tooling."
        )
        self.audit_path.write_text(json.dumps(audit), encoding="utf-8")
        result = validate_release(
            self.plan_path, self.article_path, self.audit_path, "PlasticHubs",
            [self.peer_path], self.change_path,
        )
        self.assertEqual(result["narrative_quality_gate"], "FAIL", result)
        self.assertEqual(result["final_blog_release_gate"], "FAIL", result)

    def test_unapproved_core_section_after_faq_blocks_release(self) -> None:
        broken = sample(False)
        moved = broken["SECTION_REFERENCE_MAP"].pop(1)
        broken["SECTION_REFERENCE_MAP"].insert(3, moved)
        for index, section in enumerate(broken["SECTION_REFERENCE_MAP"], start=1):
            section["sequence_index"] = index
        broken["FAQ_PLAN"]["allow_substantive_sections_after_faq"] = False
        broken["FAQ_PLAN"]["substantive_sections_after_faq"] = []
        self.plan_path.write_text(json.dumps(broken), encoding="utf-8")
        result = validate_release(
            self.plan_path, self.article_path, self.audit_path, "PlasticHubs",
            [self.peer_path], self.change_path,
        )
        self.assertEqual(result["narrative_quality_gate"], "FAIL", result)
        self.assertEqual(result["final_blog_release_gate"], "FAIL", result)

    def test_narrow_comparison_heading_over_many_h3_topics_blocks_release(self) -> None:
        changed = ARTICLE.replace(
            "## What the process is and when it fits",
            "## A molded texture is not the same as a coating",
        ).replace(
            "The section defines the process and states the practical fit boundary for a buyer.",
            "The section defines the process and states the practical fit boundary for a buyer.\n\n"
            "### Polishing\n\nPolishing changes gloss.\n\n"
            "### Blasting\n\nBlasting changes texture.\n\n"
            "### Printing\n\nPrinting adds graphics.",
        )
        self.article_path.write_text(changed, encoding="utf-8")
        plan = sample(False)
        plan["SECTION_REFERENCE_MAP"][0]["planned_heading"] = (
            "A molded texture is not the same as a coating"
        )
        plan["SECTION_REFERENCE_MAP"][0]["heading_scope_mode"] = "comparison"
        self.plan_path.write_text(json.dumps(plan), encoding="utf-8")
        audit = json.loads(self.audit_path.read_text(encoding="utf-8"))
        audit["article_sha256"] = hashlib.sha256(self.article_path.read_bytes()).hexdigest()
        audit["sections"][0]["heading"] = "A molded texture is not the same as a coating"
        self.audit_path.write_text(json.dumps(audit), encoding="utf-8")
        result = validate_release(
            self.plan_path, self.article_path, self.audit_path, "PlasticHubs",
            [self.peer_path], self.change_path,
        )
        self.assertEqual(result["narrative_quality_gate"], "FAIL", result)
        self.assertEqual(result["final_blog_release_gate"], "FAIL", result)


if __name__ == "__main__":
    unittest.main()
