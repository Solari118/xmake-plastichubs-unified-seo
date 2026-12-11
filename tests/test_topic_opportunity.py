"""Synthetic contract tests, not live SEO integration evidence."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from topic_opportunity import _topic_approval_valid, approval_valid, digest, next_step, persist_run, reference_error, tier, weighted, validate_candidate
from cta_policy import resolve
from topic_opportunity import data_gate, SOURCES
from validate_blog_conversion_modules import validate as conversion
from import_seo_evidence import ingest
from datetime import datetime, timezone
from topic_opportunity import CONFIG, audit_candidate
from validate_plan_gate import sample, validate as plan_validate


def approve(kind, subject):
    return {"kind":kind, "subject_hash":digest(subject), "actor":"user", "decision":"APPROVED", "user_statement":"SYNTHETIC TEST APPROVAL", "timestamp":"2026-01-01T00:00:00Z"}


class OpportunityTests(unittest.TestCase):
    def test_preliminary_or_adjacent_semrush_never_reaches_keyword_approval(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            capture = root / "semrush.json"
            funnel = {"mode": "USER_SELECTED", "selected": "TOFU"}
            candidate = {"run_id": "test", "funnel": "TOFU", "target_page_type": "blog",
                         "primary_keyword": "sink marks in injection molding", "topic": "Sink marks",
                         "semrush_database": "US"}
            row = {"source": "semrush", "access": "AVAILABLE", "quality": "CURRENT",
                   "captured_at": datetime.now(timezone.utc).isoformat()}
            state = {"run_id": "test", "data": {"run_id": "test", "source_checks": [row],
                     "decision_requirements": {"critical_sources": ["google_serp"], "production_readiness": True}},
                     "funnel": funnel, "funnel_approval": approve("funnel", funnel),
                     "candidate": candidate, "audit": {}}
            audit = {"hard_gate_status": "PASS", "scoring": {"tier": "GREEN"}}
            current = {"keyword": candidate["primary_keyword"], "volume": 50, "kd_percent": 21, "database": "US"}
            with patch("topic_opportunity.data_gate", return_value={"status": "PASS"}), \
                 patch("topic_opportunity.audit_candidate", return_value=audit):
                for point, preliminary, expected in (
                    ({**current, "keyword": "vacuum casting"}, False, "WAITING_FOR_FRESH_DATA"),
                    ({**current, "kd_percent": None}, False, "WAITING_FOR_FRESH_DATA"),
                    ({**current, "database": "GB"}, False, "WAITING_FOR_FRESH_DATA"),
                    (current, True, "WAITING_FOR_FRESH_DATA"),
                    (current, False, "WAITING_FOR_TOPIC_KEYWORD_APPROVAL"),
                ):
                    raw = root / "original-semrush.json"
                    raw.write_text(json.dumps({"run_id": "test", "source": "semrush", "database": point["database"],
                                               "rows": [point]}), encoding="utf-8")
                    raw_ref = {"path": raw.name, "sha256": hashlib.sha256(raw.read_bytes()).hexdigest()}
                    capture.write_text(json.dumps({"run_id": "test", "source": "semrush", "database": point["database"],
                                                   "source_capture": raw_ref, "rows_for_keyword_decision": [point]}), encoding="utf-8")
                    row["receipt"] = {"path": capture.name, "sha256": hashlib.sha256(capture.read_bytes()).hexdigest()}
                    candidate["evidence"] = {"semrush": row["receipt"]}
                    state["data"]["decision_requirements"]["production_readiness"] = not preliminary
                    state["audit"] = {"verdict": "PASS"}
                    self.assertEqual(next_step(state, root)["terminal_state"], expected)
                candidate["evidence"] = {}
                self.assertEqual(next_step(state, root)["terminal_state"], "WAITING_FOR_FRESH_DATA")

    def test_none_plan_keeps_ownership_gate(self):
        plan=sample(False)
        plan.update(CONTRACT_VERSION="8",CTA_MODE="NONE",CTA={},PRIMARY_KEYWORD="fixture")
        plan["CTA_APPROVAL"]={"actor":"user","decision":"APPROVED","mode":"NONE","brand":plan["BRAND"],"primary_keyword":plan["PRIMARY_KEYWORD"],"user_statement":"fixture","timestamp":"2026-01-01T00:00:00Z"}
        plan["MANDATORY_MODULES"]=["FAQ"]
        plan["SECTION_REFERENCE_MAP"]=[r for r in plan["SECTION_REFERENCE_MAP"] if r["section_kind"]!="cta"]
        status,errors=plan_validate(plan)
        self.assertEqual(status,"PASS",errors)
        plan["QUERY_PAGE_OWNERSHIP_STATUS"]="FAIL"
        self.assertNotEqual(plan_validate(plan)[0],"PASS")

    def test_candidate_audit_is_invalidated_by_keyword_change(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"receipt").write_bytes(b"synthetic data, not a live SERP")
            ref={"path":"receipt","sha256":hashlib.sha256((root/"receipt").read_bytes()).hexdigest()}
            fields="id version producer run_id market topic primary_keyword query_cluster_id why_now reader_task answer_limitation distinct_contribution evidence_plan responsibility claim_boundary ownership_analysis inquiry_reason lifecycle keyword_comparison intent_analysis site_fit_analysis technical_preflight".split()
            c={f:"fixture" for f in fields}
            c.update(brand="PlasticHubs",funnel="TOFU",content_action="CREATE_NEW",target_page_type="blog",evidence={"e":ref},momentum={"status":"UNKNOWN"})
            c["factors"]={f:{"value":100,"reason":"fixture","evidence_ids":["e"]} for f in CONFIG["weights"]["TOFU"]}
            c["confidence"]={f:{"value":100,"reason":"fixture","evidence_ids":["e"]} for f in CONFIG["confidence_dimensions"]}
            c["risks"]={f:{"value":0,"reason":"fixture","evidence_ids":["e"]} for f in CONFIG["risk_max"]}
            c["serp"]={"query":"fixture","captured_at":datetime.now(timezone.utc).isoformat(),"evidence_id":"e","results":[{"position":i,"url":f"https://example.com/{i}","page_type":"blog","intent":"informational"} for i in range(1,11)]}
            audit={f:"fixture reviewed" for f in ["evidence_review","counterevidence","keyword_review","contribution_review","action_review"]}
            audit.update(candidate_hash=digest(c),reviewer="other fixture reviewer",verdict="PASS")
            self.assertEqual(audit_candidate(c,audit,root)["hard_gate_status"],"PASS")
            c["primary_keyword"]="different fixture"
            self.assertEqual(audit_candidate(c,audit,root)["hard_gate_status"],"FAIL")

    def test_all_source_checks_and_auth_are_not_sparse(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"receipt").write_bytes(b"synthetic receipt")
            receipt={"path":"receipt","sha256":hashlib.sha256(b"synthetic receipt").hexdigest()}
            packet={"run_id":"fixture","decision_requirements":{"critical_sources":["google_serp"],"reason":"fixture market decision"},"source_checks":[]}
            for source in SOURCES["required_sources"]:
                packet["source_checks"].append({"source":source,"access":"AVAILABLE","quality":"CURRENT","captured_at":datetime.now(timezone.utc).isoformat(),"run_id":"fixture","receipt":receipt,"available_fields":["fixture"],"lineage":source,"site_or_market":"fixture US"})
            self.assertEqual(data_gate(packet,root)["status"],"PASS")
            row=next(r for r in packet["source_checks"] if r["source"]=="gsc")
            row.update(access="AUTH_REQUIRED",quality="UNKNOWN")
            self.assertEqual(data_gate(packet,root)["status"],"WAITING_FOR_DATA_AUTHORIZATION")
            row["quality"]="SPARSE"
            self.assertEqual(data_gate(packet,root)["status"],"BLOCKED")
            packet["source_checks"].pop()
            self.assertEqual(data_gate(packet,root)["status"],"BLOCKED")

    def test_import_time_does_not_prove_freshness(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            source=root/"fixture.csv"
            source.write_text("query,clicks\nfixture,0\n",encoding="utf-8")
            result=ingest(source,root/"run","gsc","fixture","gsc")
            self.assertEqual(result["quality"],"UNKNOWN")
            self.assertEqual(result["row_count"],1)
            self.assertIsNone(reference_error(result["receipt"],root/"run"))

    def test_none_still_requires_faq_and_forbids_commercial_link(self):
        plan={"BRAND":"PlasticHubs","PRIMARY_KEYWORD":"test","CTA_MODE":"NONE","CTA":{},"CTA_APPROVAL":{"actor":"user","decision":"APPROVED","mode":"NONE","brand":"PlasticHubs","primary_keyword":"test","user_statement":"fixture","timestamp":"2026-01-01T00:00:00Z"}}
        article="# Fixture\n\n## Frequently Asked Questions\n"+"".join(f"\n### Question {n}?\n\nThis answer explains a useful manufacturing condition and gives the reader a specific next decision to consider.\n" for n in range(3))
        self.assertEqual(conversion(article,"PlasticHubs",plan)["status"],"PASS")
        self.assertEqual(conversion(article+"\n[Contact](https://plastichubs.com/contact/)","PlasticHubs",plan)["status"],"FAIL")
        self.assertEqual(conversion("# Missing FAQ","PlasticHubs",plan)["status"],"FAIL")

    def test_unknown_is_not_zero(self):
        result = weighted({"demand":{"value":None,"reason":"missing export"}}, {"demand":100})
        self.assertIsNone(result["score"])
        self.assertEqual(result["range"], [0,100])
        self.assertEqual(tier(None,90), "UNCLASSIFIED")

    def test_approval_expires_on_subject_change(self):
        subject = {"topic":"plastic machining"}
        decision = approve("topic", subject)
        self.assertTrue(approval_valid(decision,"topic",subject))
        self.assertFalse(approval_valid(decision,"topic",{"topic":"metal machining"}))
        decision["timestamp"] = "not-a-date"
        self.assertFalse(approval_valid(decision,"topic",subject))

    def test_no_evidence_stops_at_market(self):
        self.assertEqual(next_step({},Path.cwd())["terminal_state"],"TOPIC_RESEARCH_REQUIRED")

    def test_topic_approval_does_not_approve_cta(self):
        subject={"topic":"test", "primary_keyword":"test"}
        state={"adopted_input":subject,"topic_approval":approve("topic",subject)}
        self.assertEqual(next_step(state,Path.cwd())["terminal_state"],"WAITING_FOR_CTA_APPROVAL")
        state["cta"]={"mode":"NONE", "topic_hash":digest(subject)}
        state["cta_approval"]=approve("cta",state["cta"])
        self.assertEqual(next_step(state,Path.cwd())["current_stage"],"plan")

    def test_topic_choice_receipt_follows_the_current_adopted_subject(self):
        subject = {
            "topic": "First-batch tooling",
            "primary_keyword": "soft tooling",
            "reader": "A buyer planning a first batch",
            "reader_background": "Knows the part requirements",
            "reader_task": "Which tools can make the first batch?",
            "reader_decision": "Choose which process to discuss with the supplier",
            "keyword_rationale": "The proposed guide answers the broad first-batch tooling question",
            "working_h1": "When Does Soft Tooling Fit a First Batch?",
            "working_seo_title": "Soft Tooling for Your First Batch",
            "opening_answer": "Consider soft tooling if you need an initial batch and the design may change.",
            "target_url": "https://plastichubs.com/blog/soft-tooling/",
        }
        state = {"adopted_input": subject, "candidate": {"reader_task": "Unrelated draft"}}
        result = next_step(state, Path.cwd())
        receipt = result["detail"]["topic_choice_receipt"]
        self.assertEqual(receipt["topic_decision"], "WAITING_FOR_TOPIC_KEYWORD_APPROVAL")
        self.assertEqual(receipt["subject_hash"], digest(subject))
        self.assertEqual(receipt["working_h1"], subject["working_h1"])
        self.assertEqual(receipt["primary_keyword"], subject["primary_keyword"])
        self.assertEqual(receipt["reader_background"], subject["reader_background"])
        self.assertEqual(receipt["reader_question"], subject["reader_task"])
        for field in ("reader", "reader_decision", "keyword_rationale", "working_seo_title", "opening_answer"):
            self.assertEqual(receipt[field], subject[field])
        self.assertEqual(receipt["query_owner_url"], subject["target_url"])
        self.assertEqual(receipt["query_owner_status"], "PROPOSED")

        state["topic_approval"] = approve("topic", subject)
        result = next_step(state, Path.cwd())
        receipt = result["detail"]["topic_choice_receipt"]
        self.assertEqual(result["terminal_state"], "WAITING_FOR_CTA_APPROVAL")
        self.assertEqual(receipt["topic_decision"], "APPROVED")
        self.assertEqual(receipt["h1_status"], "WORKING_TITLE_PENDING_PLAN")
        self.assertEqual(receipt["query_owner_status"], "PROPOSED")

    def test_same_opportunity_previews_alternate_angles_before_approval(self):
        funnel = {"mode": "USER_SELECTED", "selected": "MOFU"}
        alternative = {
            "reader": "An engineer encountering the term for the first time",
            "reader_decision": "Decide which process to investigate",
            "primary_keyword": "soft tooling",
            "keyword_rationale": "The topic gives the reader a definition before they compare options",
            "working_h1": "What Is Soft Tooling?",
            "working_seo_title": "What Is Soft Tooling for Plastic Parts?",
            "opening_answer": "Soft tooling is an option for samples or short runs.",
        }
        candidate = {
            "id": "tooling", "run_id": "test", "funnel": "MOFU", "target_page_type": "blog",
            "topic": "First-batch tooling", "primary_keyword": "soft tooling",
            "reader": "A buyer preparing a first batch", "reader_task": "Decide when soft tooling fits",
            "query_cluster_id": "soft-tooling", "content_action": "CREATE_NEW",
            "angle_options": [alternative],
        }
        state = {
            "data": {"run_id": "test"}, "funnel": funnel, "funnel_approval": approve("funnel", funnel),
            "candidates": [candidate],
        }
        checked = {"hard_gate_status": "PASS", "scoring": {"tier": "GREEN"}}
        with patch("topic_opportunity.data_gate", return_value={"status": "PASS"}), \
             patch("topic_opportunity.validate_candidate", return_value=checked), \
             patch("topic_opportunity.audit_candidate", return_value=checked):
            shortlist = next_step(state, Path.cwd())
            self.assertEqual(shortlist["current_stage"], "topic-opportunity")
            self.assertEqual(shortlist["detail"]["total"], 1)
            preview = shortlist["detail"]["shortlist"][0]["topic_preview"]
            self.assertEqual(preview["reader"], candidate["reader"])
            self.assertEqual(len(preview["angle_options"]), 1)
            for field, value in alternative.items():
                self.assertEqual(preview["angle_options"][0][field], value)

            state.update(candidate=candidate, audit={"verdict": "PASS"})
            pending = next_step(state, Path.cwd())
            receipt = pending["detail"]["topic_choice_receipt"]
            self.assertEqual(pending["terminal_state"], "WAITING_FOR_TOPIC_KEYWORD_APPROVAL")
            self.assertEqual(receipt["angle_options"], preview["angle_options"])
            self.assertEqual(receipt["subject_hash"], digest(candidate))

            state["topic_approval"] = approve("topic", candidate)
            approved = next_step(state, Path.cwd())
            receipt = approved["detail"]["topic_choice_receipt"]
            self.assertEqual(approved["terminal_state"], "WAITING_FOR_CTA_APPROVAL")
            self.assertEqual(receipt["subject_hash"], digest(candidate))
            self.assertNotIn("angle_options", receipt)

    def test_audited_topic_receipt_preserves_override_and_missing_evidence(self):
        funnel = {"mode": "USER_SELECTED", "selected": "MOFU"}
        candidate = {"run_id": "test", "funnel": "MOFU", "target_page_type": "blog",
                     "topic": "First-batch tooling", "primary_keyword": "soft tooling", "reader_task": "Pick a tool"}
        state = {"data": {"run_id": "test"}, "funnel": funnel, "funnel_approval": approve("funnel", funnel),
                 "candidate": candidate, "audit": {"verdict": "PASS"}}
        audit = {"hard_gate_status": "PASS", "scoring": {"tier": "UNCLASSIFIED"}}
        with patch("topic_opportunity.data_gate", return_value={"status": "PASS"}), \
             patch("topic_opportunity.audit_candidate", return_value=audit):
            for approval, expected in ((None, "WAITING_FOR_TOPIC_KEYWORD_APPROVAL"),
                    (approve("topic", candidate), "USER_OVERRIDE_REQUIRED"),
                    ({**approve("topic", candidate), "decision": "OVERRIDE"}, "WAITING_FOR_CTA_APPROVAL")):
                state["topic_approval"] = approval
                result = next_step(state, Path.cwd())
                receipt = result["detail"]["topic_choice_receipt"]
                self.assertEqual(result["terminal_state"], expected)
                self.assertEqual(receipt["h1_source"], "TOPIC_TEXT")
                self.assertIsNone(receipt["reader_background"])
                self.assertNotIn("working_seo_title", receipt)
                self.assertNotIn("opening_answer", receipt)
                self.assertEqual(receipt["query_owner_status"], "NOT_VERIFIED")
                self.assertEqual(receipt["topic_decision"], "OVERRIDE" if approval and approval["decision"] == "OVERRIDE" else expected)

    def test_writer_entry_keeps_receipt_at_existing_plan_handoff(self):
        from reference_engine.routing import next_writer_step

        subject = {"topic": "First-batch tooling", "primary_keyword": "soft tooling",
                   "working_seo_title": "Soft Tooling for Your First Batch",
                   "opening_answer": "Consider soft tooling when the design may still change."}
        cta = {"mode": "NONE", "topic_hash": digest(subject)}
        upstream = {"adopted_input": subject, "topic_approval": approve("topic", subject),
                    "cta": cta, "cta_approval": approve("cta", cta)}
        writer = {"brand": "PlasticHubs", "run_id": "test", "mode": "write", "upstream": upstream}
        result = next_writer_step(writer, Path.cwd())
        self.assertEqual(result["current_stage"], "plan")
        self.assertEqual(result["terminal_state"], "PHASE_READY")
        receipt = result["detail"]["topic_choice_receipt"]
        self.assertEqual(receipt["subject_hash"], digest(subject))
        self.assertEqual(receipt["working_seo_title"], subject["working_seo_title"])
        self.assertEqual(receipt["opening_answer"], subject["opening_answer"])

    def test_hash_and_traversal_guard(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"receipt.txt").write_text("fixture")
            ref={"path":"receipt.txt","sha256":hashlib.sha256(b"fixture").hexdigest()}
            self.assertIsNone(reference_error(ref,root))
            (root/"receipt.txt").write_text("changed")
            self.assertIn("mismatch",reference_error(ref,root))
            ref["path"]="../outside.txt"
            self.assertIsNotNone(reference_error(ref,root))

    def test_retry_ledger_is_idempotent_and_wait_is_recorded(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            state={"run_id":"test"}
            result=next_step(state,root)
            state_path = root / "state.json"
            raw = json.dumps(state).encode()
            state_path.write_bytes(raw)
            persist_run(root, state, result, state_path=state_path)
            persist_run(root, state, result, state_path=state_path)
            ledger=json.loads((root/"decision-ledger.json").read_text())
            self.assertEqual(len(ledger["events"]),1)
            self.assertEqual(ledger["current"]["terminal_state"],"TOPIC_RESEARCH_REQUIRED")
            self.assertEqual(ledger["current_event_id"], ledger["events"][0]["event_id"])
            self.assertEqual(ledger["current_state"], {"path": "state.json", "sha256": hashlib.sha256(raw).hexdigest()})
            state_path.write_text("{}")
            with self.assertRaisesRegex(ValueError, "changed before commit"):
                persist_run(root, state, result, state_path=state_path)
            self.assertEqual(json.loads((root / "decision-ledger.json").read_bytes()), ledger)

    def test_conditional_topic_approval_checks_exact_original_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)

            def ref(name, value):
                raw = json.dumps(value).encode()
                (root / name).write_bytes(raw)
                return {"path": name, "sha256": hashlib.sha256(raw).hexdigest()}

            subject = {"run_id": "current-run", "brand": "PlasticHubs", "primary_keyword": "mold"}
            approval = {**approve("topic", subject), "source_ref": "original-user-event"}
            annotation = ref("annotation.json", {"run_id": subject["run_id"], "brand": subject["brand"],
                "candidate_subject_hash": approval["subject_hash"], "source_ref": approval["source_ref"],
                "user_statement": approval["user_statement"], "recorded_at": approval["timestamp"]})
            resolution = {"run_id": subject["run_id"], "subject_hash": approval["subject_hash"],
                "recorded_at": approval["timestamp"], "annotation": annotation,
                "condition_result": "SATISFIED_WITHIN_CHECKED_BRAND_SCOPE",
                "public_article_scan": ref("public.json", {"scope": "public"}),
                "local_manuscript_scan": ref("local.json", {"scope": "local"}),
                "archived_site_and_planning_check": ref("archive.json", {"scope": "archive"})}
            approval.update(annotation=annotation, conditional_resolution=ref("resolution.json", resolution))
            self.assertTrue(_topic_approval_valid(approval, subject, root))
            self.assertFalse(_topic_approval_valid({**approval, "conditional_resolution": None}, subject, root))
            (root / "local.json").write_text("changed")
            self.assertFalse(_topic_approval_valid(approval, subject, root))

    def test_malformed_candidate_fails_closed(self):
        self.assertEqual(validate_candidate({},Path.cwd())["hard_gate_status"],"FAIL")

    def test_legacy_full_and_explicit_none(self):
        self.assertEqual(resolve({})[0],"FULL")
        plan={"BRAND":"PlasticHubs","PRIMARY_KEYWORD":"test","CTA_MODE":"NONE","CTA":{},"CTA_APPROVAL":{"actor":"user","decision":"APPROVED","mode":"NONE","brand":"PlasticHubs","primary_keyword":"test","user_statement":"fixture","timestamp":"2026-01-01T00:00:00Z"}}
        self.assertEqual(resolve(plan),("NONE",[]))
        plan["CTA"]["destination_url"]="https://plastichubs.com/contact/"
        self.assertTrue(resolve(plan)[1])

    def test_cross_brand_light_is_rejected(self):
        plan={"BRAND":"PlasticHubs","PRIMARY_KEYWORD":"test","CTA_MODE":"LIGHT","CTA":{"destination_url":"https://xmake.com/contact/","same_brand_url_status":"verified","public_text":"fixture"},"CTA_APPROVAL":{}}
        self.assertTrue(any("selected-brand" in e for e in resolve(plan)[1]))


if __name__ == "__main__":
    unittest.main()
