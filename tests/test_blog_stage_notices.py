"""Exercise the persisted original Blog Router and its notices in temporary state."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import blog_stage_notices as notices
from finalize_reader_delivery import main as finalize_package
from route_task import main as route_task
from test_research_writing_upgrade import adopted_state


class BlogStageNoticeTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name).resolve()
        self.run = self.project / "runs/current-blog"
        self.run.mkdir(parents=True)
        self.state = self.run / "state.json"
        self.events = []
        scope = patch.object(notices, "ROOT", self.project)
        self.addCleanup(scope.stop)
        scope.start()
        emit = patch.object(notices, "emit", side_effect=self.events.append)
        self.addCleanup(emit.stop)
        emit.start()

    def invoke(self, stage, state, *extra):
        self.state.write_text(json.dumps(state), encoding="utf-8")
        argv = ["route_task.py", stage, str(self.state), "--run-dir", str(self.run), *extra]
        with patch.object(sys, "argv", argv), redirect_stdout(out := StringIO()):
            exit_code = route_task()
        return exit_code, json.loads(out.getvalue())

    def test_committed_adopted_opportunity_notices_and_preserves_stdout(self):
        state = {**adopted_state({}), "run_id": "current-blog", "brand": "PlasticHubs"}
        original = self.invoke("--state", state)
        self.assertEqual(self.events, [])
        observed = self.invoke("--state", state, "--persist")
        self.assertEqual(observed, original)
        self.assertTrue((self.run / "decision-ledger.json").is_file())
        self.assertEqual(self.events[0]["kind"], "TASK_STARTED")
        self.assertEqual([e["step"] for e in self.events[1:]], ["topic-approval", "cta-decision"])
        self.assertTrue(all(e["kind"] == "STEP_COMPLETED" for e in self.events[1:]))
        self.assertFalse(any(e["step"] == "plan" for e in self.events))

    def test_adopted_topic_completion_identity_survives_explicit_brand_restatement(self):
        state = {**adopted_state({}), "run_id": "current-blog"}
        del state["brand"]
        pending = dict(state)
        del pending["cta"]
        del pending["cta_approval"]
        first = self.invoke("--state", pending, "--persist")
        self.assertEqual(first[1]["terminal_state"], "WAITING_FOR_CTA_APPROVAL")
        last = self.invoke("--state", {**state, "brand": "PlasticHubs"}, "--persist")
        self.assertEqual(last[1]["terminal_state"], "PHASE_READY")
        topic_completions = [event for event in self.events if event["step"] == "topic-approval"
                             and event["kind"] == "STEP_COMPLETED"]
        self.assertEqual(len(topic_completions), 2)
        self.assertEqual(topic_completions[0], topic_completions[1])
        self.assertEqual(topic_completions[0]["brand"], "PlasticHubs")

    def test_explicit_wechat_missing_is_reported_and_original_gate_blocks(self):
        state = {"run_id": "current-blog", "brand": "PlasticHubs", "mode": "write",
                 "wechat_reference": True, "upstream": adopted_state({})}
        original = self.invoke("--writer-state", state)
        result = self.invoke("--writer-state", state, "--persist")
        self.assertEqual(result, original)
        self.assertEqual(result[0], 2)
        self.assertEqual(result[1]["terminal_state"], "BLOCKED")
        self.assertEqual([e["kind"] for e in self.events], ["TASK_STARTED", "STEP_OMITTED"])
        omission = self.events[-1]
        self.assertEqual(omission["step"], "wechat-research")
        self.assertIn("WeChat", omission["requirement"])
        self.assertTrue(omission["repair"])

    def test_waiting_for_topic_approval_is_not_omission_or_completion(self):
        state = {**adopted_state({}), "run_id": "current-blog", "brand": "PlasticHubs"}
        del state["topic_approval"]
        exit_code, result = self.invoke("--state", state, "--persist")
        self.assertEqual((exit_code, result["terminal_state"]), (2, "WAITING_FOR_TOPIC_KEYWORD_APPROVAL"))
        self.assertEqual([e["kind"] for e in self.events], ["TASK_STARTED", "STEP_WAITING"])

    def test_outside_canonical_runs_and_archived_readback_emit_nothing(self):
        self.invoke("--state", {**adopted_state({}), "run_id": "current-blog"})
        self.invoke("--writer-state", {"run_id": "current-blog", "brand": "PlasticHubs"})
        with patch.object(notices, "ROOT", self.project / "elsewhere"):
            self.invoke("--state", {**adopted_state({}), "run_id": "current-blog"}, "--persist")
        self.assertEqual(self.events, [])

    def test_word_finalizer_observes_persisted_original_receipt(self):
        handoff = self.run / "handoff.json"
        handoff.write_text("{}", encoding="utf-8")
        receipt = self.run / "reader-package.json"
        argv = ["finalize_reader_delivery.py", "--run-dir", str(self.run),
                "--handoff", handoff.name, "--receipt", str(receipt)]
        with patch.object(sys, "argv", argv), redirect_stdout(StringIO()):
            self.assertEqual(finalize_package(), 1)
        self.assertEqual(json.loads(receipt.read_text(encoding="utf-8"))["status"], "BLOCKED")
        self.assertEqual(len(self.events), 1)
        notice = self.events[0]
        self.assertEqual((notice["kind"], notice["step"]), ("STEP_OMITTED", "reader-package"))
        self.assertEqual(notice["source"], "scripts/finalize_reader_delivery.py")
        self.assertIn("finalize_reader_delivery.py", notice["repair"])

    def test_opportunity_resumes_from_its_original_verified_ledger(self):
        from hashlib import sha256
        state = {**adopted_state({}), "run_id": "current-blog", "brand": "PlasticHubs"}
        expected = self.invoke("--state", state, "--persist")
        ledger = self.run / "decision-ledger.json"
        digest = sha256(ledger.read_bytes()).hexdigest()
        self.events.clear()
        self.assertEqual(self.invoke("--state", state), expected)
        self.assertEqual(self.events, [])
        self.assertEqual(self.invoke("--state", state, "--persist"), expected)
        resumed = self.events[0]
        self.assertEqual((resumed["kind"], resumed["step"], resumed["state"]),
                         ("TASK_RESUMED", "plan", "PHASE_READY"))
        self.assertEqual(resumed["evidence"], "sha256:" + digest)
        self.assertFalse(any(event["kind"] == "STEP_COMPLETED" and event["step"] == "plan" for event in self.events))

    def test_managed_writer_resumes_at_info_before_preparing_any_stage(self):
        import test_reference_engine
        from reference_engine.writer_memory import CHECKPOINT, file_hash
        from test_managed_writer_memory import RecordingMemory
        from test_research_writing_upgrade import WritingApplicationTests
        fixture = WritingApplicationTests("runTest")
        with patch.object(test_reference_engine.tempfile, "TemporaryDirectory",
                          side_effect=lambda: TemporaryDirectory(dir=self.project / "runs")):
            fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.run = fixture.root
        self.state = self.run / "writer.json"
        state = fixture.writer_state(fixture.attach(fixture.fixture.make_bundle()))
        gate_memory = RecordingMemory(self.run)
        config = {"native_capture_verified": False, "run_enrollment": None}
        args = ("--managed-memory", "--persist")
        with patch("reference_engine.writer_memory.load_config_and_memory",
                   return_value=(config, gate_memory)):
            first = self.invoke("--writer-state", state, *args)
            self.assertEqual((first[0], first[1]["current_stage"], first[1]["terminal_state"]),
                             (0, "info", "PHASE_READY"))
            self.assertEqual(self.events[0]["kind"], "TASK_STARTED")
            checkpoint = self.run / CHECKPOINT
            previous_sha = file_hash(checkpoint)
            self.events.clear()
            self.invoke("--writer-state", state, "--managed-memory")
            self.assertEqual(self.events, [])

            def require_resume_already_visible():
                self.assertEqual((self.events[0]["kind"], self.events[0]["step"]),
                                 ("TASK_RESUMED", "info"))
            gate_memory.before_prepare = require_resume_already_visible
            resumed = self.invoke("--writer-state", state, *args, "--expected-writer-checkpoint", previous_sha)
            self.assertEqual(resumed, first)
            self.assertEqual(self.events[0]["state"], "PHASE_READY")
            self.assertEqual(self.events[0]["evidence"], "sha256:" + previous_sha)

    def test_foreign_or_stale_managed_checkpoint_cannot_emit_resumed(self):
        from reference_engine.core import atomic
        from reference_engine.writer_memory import CHECKPOINT, file_hash
        from test_managed_writer_memory import RecordingMemory
        state = {"run_id": "current-blog", "brand": "PlasticHubs"}
        self.state.write_text(json.dumps(state), encoding="utf-8")
        checkpoint = self.run / CHECKPOINT
        atomic(checkpoint, {"state_path": str(self.state), "state_sha256": file_hash(self.state),
                            "result": {"current_stage": "audit", "terminal_state": "PHASE_READY", "stages": ["audit"]},
                            "memory": {"scope": {"project": "blog", "brand": "XMAKE", "task": "other-blog"}}})
        with patch("reference_engine.writer_memory.load_config_and_memory", return_value=(
            {"native_capture_verified": False, "run_enrollment": None}, RecordingMemory(self.run)
        )):
            result = self.invoke("--writer-state", state, "--managed-memory", "--persist",
                                 "--expected-writer-checkpoint", file_hash(checkpoint))
            self.assertEqual(result[0], 2)
            self.assertFalse(any(event["kind"] == "TASK_RESUMED" for event in self.events))
            self.events.clear()
            saved = json.loads(checkpoint.read_text(encoding="utf-8"))
            saved["memory"]["scope"] = {"project": "blog", "brand": "PlasticHubs", "task": "current-blog"}
            atomic(checkpoint, saved)
            wrong_revision = self.invoke("--writer-state", state, "--managed-memory", "--persist",
                                         "--expected-writer-checkpoint", "0" * 64)
        self.assertEqual(wrong_revision[0], 2)
        self.assertIn("checkpoint revision changed", wrong_revision[1]["detail"]["error"])
        self.assertFalse(any(event["kind"] == "TASK_RESUMED" for event in self.events))

    def test_reporter_failure_is_visible_and_keeps_original_run_result(self):
        state = {"run_id": "current-blog", "brand": "PlasticHubs"}
        original = self.invoke("--state", state)
        with patch.object(notices, "emit", wraps=self._real_emit), patch.object(
            notices.subprocess, "run", side_effect=OSError("reporter offline")
        ), patch.object(sys, "stderr", new_callable=StringIO) as error:
            observed = self.invoke("--state", state, "--persist")
        self.assertEqual(observed, original)
        self.assertIn("supervision event unverified", error.getvalue())

    _real_emit = staticmethod(notices.emit)
