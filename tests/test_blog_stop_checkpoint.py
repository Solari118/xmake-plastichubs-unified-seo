"""The stop observer cannot turn a saved stage label into a task conclusion."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from blog_stop_checkpoint import check, ROOT
from reference_engine.core import GateError
from reference_engine.routing import next_writer_step
from topic_opportunity import next_step, persist_run
from test_research_writing_upgrade import adopted_state


class BlogStopCheckpointTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory(dir=ROOT / "runs")
        self.addCleanup(temporary.cleanup)
        self.run = Path(temporary.name)
        self.state = self.run / "current.json"
        self.ledger = self.run / "decision-ledger.json"
        self.writer_checkpoint = self.run / "writer-route-checkpoint.json"

    def raw(self, path, data):
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def route_state(self, **extra):
        return {**adopted_state({}), "run_id": self.run.name, **extra}

    def writer(self, state, result):
        self.raw(self.state, state)
        self.raw(self.writer_checkpoint, {
            "state_path": str(self.state),
            "state_sha256": sha256(self.state.read_bytes()).hexdigest(),
            "result": result,
        })

    def read(self, kind="opportunity", **overrides):
        source = self.ledger if kind == "opportunity" else self.writer_checkpoint
        arguments = dict(kind=kind, run_dir=self.run, run_id=self.run.name,
                         brand="PlasticHubs", state_file=self.state.name,
                         state_sha256=sha256(self.state.read_bytes()).hexdigest(),
                         checkpoint_sha256=sha256(source.read_bytes()).hexdigest())
        return check(**{**arguments, **overrides})

    def test_original_plan_ready_means_continue(self):
        state = self.route_state()
        self.raw(self.state, state)
        persist_run(self.run, state, next_step(state, self.run))
        previous = {item: item.read_bytes() for item in self.run.rglob("*.json")}
        result = self.read()
        self.assertEqual((result["original_stage"], result["original_status"], result["disposition"]),
                         ("plan", "PHASE_READY", "CONTINUE_WORK"))
        self.assertTrue(all(item.read_bytes() == raw for item, raw in previous.items()))
        self.assertFalse(result["stop_authorized"])

    def test_only_original_wait_type_yields_user_dependency_candidate(self):
        state = self.route_state()
        del state["cta_approval"]
        self.raw(self.state, state)
        persist_run(self.run, state, next_step(state, self.run))
        result = self.read()
        self.assertEqual((result["original_status"], result["disposition"]),
                         ("WAITING_FOR_CTA_APPROVAL", "USER_DEPENDENCY_CANDIDATE"))
        self.assertFalse(result["host_authority_verified"])
        self.assertFalse(result["stop_authorized"])

    def test_tampered_ledger_fails_even_when_caller_binds_modified_json(self):
        state = self.route_state()
        self.raw(self.state, state)
        persist_run(self.run, state, next_step(state, self.run))
        ledger = json.loads(self.ledger.read_bytes())
        ledger["current"]["terminal_state"] = "COMPLETED"
        self.raw(self.ledger, ledger)
        with self.assertRaisesRegex(GateError, "ORIGINAL_DECISION_EVENT_UNBOUND"):
            self.read()

    def test_stale_state_checkpoint_and_cross_brand_are_rejected(self):
        state = self.route_state()
        self.raw(self.state, state)
        persist_run(self.run, state, next_step(state, self.run))
        with self.assertRaisesRegex(GateError, "STATE_SCOPE_MISMATCH"):
            self.read(brand="XMAKE")
        with self.assertRaisesRegex(GateError, "EVIDENCE_HASH_MISMATCH"):
            self.read(checkpoint_sha256="0" * 64)
        state["intent_note"] = "latest"
        self.raw(self.state, state)
        with self.assertRaisesRegex(GateError, "ORIGINAL_DECISION_EVENT_UNBOUND"):
            self.read()

    def test_alternative_plan_machine_pass_does_not_authenticate_user_approval(self):
        from blog_stop_checkpoint import _plan_authorities
        draft = {"USER_INTENT_APPROVAL": "approved", "SELECTED_PRIMARY_INTENT": "informational",
                 "DOMINANT_SERP_INTENT": "informational", "SELECTED_CONTENT_FORMAT": "explainer",
                 "DOMINANT_CONTENT_FORMAT": "comparison"}
        self.assertEqual(_plan_authorities(draft, "PASS"), ["CURRENT_EXPLICIT_ALTERNATIVE_PLAN_APPROVAL"])
        self.assertEqual(_plan_authorities(draft, "WAITING_FOR_INTENT_APPROVAL"), [])
        draft["SELECTED_CONTENT_FORMAT"] = draft["DOMINANT_CONTENT_FORMAT"]
        self.assertEqual(_plan_authorities(draft, "PASS"), [])

    def test_saved_writer_completion_must_match_current_original_replay(self):
        state = {"brand": "PlasticHubs", "run_id": self.run.name, "upstream": self.route_state()}
        ready = next_writer_step(state, self.run)
        self.writer(state, ready)
        self.assertEqual(self.read(kind="writer")["disposition"], "CONTINUE_WORK")
        self.writer(state, {"current_stage": "final-output", "terminal_state": "COMPLETED",
                            "stages": ["final-output"], "detail": {"scope": "PACKAGE"}})
        with self.assertRaisesRegex(GateError, "CURRENT_GATE_DIFFERS_FROM_COMMITTED_RESULT"):
            self.read(kind="writer")

    def test_ready_info_does_not_replace_the_standalone_plan_gate(self):
        import test_reference_engine
        from unittest.mock import patch
        from test_research_writing_upgrade import WritingApplicationTests
        fixture = WritingApplicationTests("runTest")
        with patch.object(test_reference_engine.tempfile, "TemporaryDirectory",
                          side_effect=lambda: TemporaryDirectory(dir=ROOT / "runs", prefix="test-")):
            fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.run = fixture.root
        self.state = self.run / "current.json"
        self.writer_checkpoint = self.run / "writer-route-checkpoint.json"
        state = fixture.writer_state(fixture.attach(fixture.fixture.make_bundle()))
        ready = next_writer_step(state, self.run)
        self.assertEqual((ready["current_stage"], ready["terminal_state"]), ("info", "PHASE_READY"))
        self.writer(state, ready)
        with patch("blog_stop_checkpoint._identify", return_value=self.run):
            result = self.read(kind="writer", run_id="test")
        self.assertEqual(result["disposition"], "RECOVER_OR_VERIFY")
        self.assertEqual(result["reason"], "ORIGINAL_PLAN_EVIDENCE_REQUIRED_BEFORE_DOWNSTREAM")

    def test_writer_blocked_research_needs_recovery_not_user_stop(self):
        state = {"brand": "PlasticHubs", "run_id": self.run.name, "upstream": self.route_state(),
                 "wechat_reference": True}
        actual = next_writer_step(state, self.run)
        self.writer(state, actual)
        result = self.read(kind="writer")
        self.assertEqual((result["original_status"], result["disposition"]), ("BLOCKED", "RECOVER_OR_VERIFY"))
        self.assertFalse(result["stop_authorized"])


if __name__ == "__main__":
    unittest.main()
