import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from reference_engine.core import GateError, atomic, digest, load
from reference_engine.writer_memory import (
    CHECKPOINT, RECOVERY_MODULE, RECOVERY_MODULE_PATHS, file_hash, managed_opportunity_step, managed_writer_step,
    require_pilot_run, resume_writer_memory,
)
from topic_opportunity import persist_run


class RecordingMemory:
    def __init__(self, root):
        self.root = root
        self.prepared = []
        self.attempted = []
        self.before_prepare = lambda: None
        self.override_preparation = {}
        self.service_failed = False
        self.reconciliations = []

    def prepare(self, **kwargs):
        self.prepared.append(kwargs)
        self.before_prepare()
        body = "Read the actual artifact."
        module_paths = sorted(RECOVERY_MODULE_PATHS) if kwargs["stage"] == "start_or_resume" else ["fixture.md"]
        module_id = RECOVERY_MODULE if kwargs["stage"] == "start_or_resume" else "verification"
        receipt = {"status": "PASS", "scope": {key: kwargs[key] for key in ("project", "brand", "task")},
                   "stage": kwargs["stage"], "rule_revision": kwargs["rule_revision"],
                   "input_version": kwargs["input_version"], "inputs": kwargs["artifact_refs"], "sources": [], "notices": [],
                   "modules": [{"id": module_id, "path": path, "text": body,
                                 "sha256": digest(body.encode("utf-8"))} for path in module_paths],
                   **self.override_preparation}
        return {**receipt, "receipt_sha256": digest(receipt)}

    def events(self, **kwargs):
        return [{"event_id": "blog:" + kwargs["accepted_version"], **kwargs}]

    def deliver(self, event):
        record = load(self.root / CHECKPOINT)
        assert record["memory"]["accepted"]["version"] == event["accepted_version"]
        assert record["memory"]["outbox"][0]["status"] == "UNKNOWN"
        self.attempted.append(event)
        if self.service_failed:
            raise OSError("ambiguous simulated service response")
        return {"event_id": event["event_id"], "status": "COMPLETE"}

    def reconcile(self, event):
        self.reconciliations.append(event)
        return {"event_id": event["event_id"], "status": "COMPLETE"}


class WriterMemoryTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.state = self.root / "writer-state.json"
        self.article = self.root / "article.md"
        self.article.write_text("条件和材料决定工艺选择。", encoding="utf-8")
        atomic(self.root / "final.json", {"fixture": True})
        atomic(self.state, {"run_id": "writer-test", "brand": "PlasticHubs",
                            "article": "article.md", "final_release": "final.json"})
        self.checkpoint = self.root / CHECKPOINT
        self.memory = RecordingMemory(self.root)

    def evaluate(self, state, run_dir):
        return {"current_stage": "final-output", "terminal_state": "COMPLETED",
                "stages": ["final-output"]}

    def run_route(self, **kwargs):
        return managed_writer_step(self.memory, self.state, self.root, self.evaluate, **kwargs)

    def test_prepare_returns_module_text_without_persisting(self):
        result = self.run_route()
        self.assertEqual(result["memory_context"]["modules"][0]["text"], "Read the actual artifact.")
        self.assertFalse(self.checkpoint.exists())
        self.assertEqual(self.memory.prepared[0]["stage"], "final-output")

    def test_local_pilot_only_accepts_exact_allowlisted_run(self):
        config = {"pilot_run_roots": [str(self.root)]}
        require_pilot_run(config, self.root)
        nested = self.root / "unregistered"
        nested.mkdir()
        with self.assertRaisesRegex(GateError, "outside its pilot scope"):
            require_pilot_run(config, nested)
        with self.assertRaisesRegex(GateError, "absolute"):
            require_pilot_run({"pilot_run_roots": ["relative"]}, self.root)
        with self.assertRaisesRegex(GateError, "absolute"):
            require_pilot_run({}, self.root)

    def test_accepted_package_rejects_overlapping_enrollment(self):
        enrollment = self.package_enrollment()
        config = {"pilot_run_roots": [], "accepted_package_runs": {str(self.root): enrollment}}
        self.assertEqual(require_pilot_run(config, self.root), {**enrollment, "mode": "accepted_package"})
        config["pilot_run_roots"].append(str(self.root))
        with self.assertRaisesRegex(GateError, "overlapping enrollment"):
            require_pilot_run(config, self.root)

    def package_enrollment(self):
        state = load(self.state)
        atomic(self.state, {**state, "run_id": self.root.name, "delivery_mode": "PACKAGE"})
        return {"run_id": self.root.name, "brand": "PlasticHubs", "mode": "accepted_package",
                "state_sha256": file_hash(self.state), "article_sha256": file_hash(self.article),
                "final_release_sha256": file_hash(self.root / "final.json")}

    def test_accepted_package_requires_current_bytes_and_final_gate_before_recall(self):
        enrollment = self.package_enrollment()
        atomic(self.checkpoint, {"state_sha256": file_hash(self.state), "state_path": str(self.state)})
        first_checkpoint = file_hash(self.checkpoint)
        admitted = self.run_route(package_enrollment=enrollment)
        self.assertEqual(admitted["terminal_state"], "COMPLETED")
        self.assertEqual(set(admitted["memory_context"]["phase_receipts"]), {"start_or_resume", "final-output"})
        self.assertEqual(file_hash(self.checkpoint), first_checkpoint)
        for key in ("brand", "run_id", "state_sha256", "article_sha256", "final_release_sha256"):
            with self.subTest(key=key):
                with self.assertRaisesRegex(GateError, "differs from its enrollment"):
                    self.run_route(package_enrollment={**enrollment, key: "drift"}, persist=True)
        self.evaluate = lambda state, run: {"current_stage": "audit", "terminal_state": "PHASE_READY"}
        with self.assertRaisesRegex(GateError, "did not pass the current final-output gate"):
            self.run_route(package_enrollment=enrollment, persist=True)
        self.assertEqual(file_hash(self.checkpoint), first_checkpoint)
        self.assertEqual(len(self.memory.prepared), 2)

    def test_adopted_opportunity_enrollment_is_metadata_only_and_read_only(self):
        state = {"run_id": self.root.name, "adopted_input": {"brand": "PlasticHubs"}}
        atomic(self.state, state)
        refs = {}
        for kind, key in (("opportunity_checkpoint", "opportunity_state"), ("task_envelope", "opportunity_state_path")):
            path = self.root / f"{kind}.json"
            atomic(path, {"run_id": state["run_id"], key: self.state.name})
            refs[kind] = {"path": path.name, "sha256": file_hash(path)}
        enrollment = {"run_id": self.root.name, "brand": "PlasticHubs", "state_sha256": file_hash(self.state),
                      "recovery_inputs": refs}
        config = {"pilot_run_roots": [], "opportunity_prepare_runs": {str(self.root): enrollment}}
        enrollment = require_pilot_run(config, self.root)
        observed = {"current_stage": "topic-audit", "terminal_state": "TOPIC_RESEARCH_REQUIRED"}

        def run(**kwargs):
            return managed_opportunity_step(self.memory, self.state, self.root, lambda *_: observed,
                                            persist_run, opportunity_enrollment=enrollment, **kwargs)

        self.memory.override_preparation = {"sources": [{"text": "optional private history"}]}
        result = run()
        self.assertEqual(result["terminal_state"], "TOPIC_RESEARCH_REQUIRED")
        prepared = result["memory_context"]
        self.assertEqual(set(prepared["phase_receipts"]), {"start_or_resume", "topic-audit"})
        self.assertEqual({row["kind"] for row in prepared["inputs"]}, {*refs, "route_state"})
        self.assertEqual({row["path"] for row in prepared["modules"] if row["id"] == RECOVERY_MODULE},
                         RECOVERY_MODULE_PATHS)
        self.assertEqual(prepared["sources"], [])
        self.assertEqual(self.memory.prepared[0]["brand"], "PlasticHubs")
        with self.assertRaisesRegex(GateError, "read-only"):
            run(persist=True)
        atomic(self.state, {**state, "article": "article.md"})
        enrollment["state_sha256"] = file_hash(self.state)
        with self.assertRaisesRegex(GateError, "metadata-only"):
            run()
        atomic(self.state, {**state, "brand": "XMAKE"})
        enrollment["state_sha256"] = file_hash(self.state)
        with self.assertRaisesRegex(GateError, "conflicts with the adopted input"):
            run()
        atomic(self.state, state)
        enrollment["state_sha256"] = file_hash(self.state)
        self.memory.override_preparation = {"modules": []}
        with self.assertRaisesRegex(GateError, "Planning with Files recovery is incomplete"):
            run()
        (self.root / refs["opportunity_checkpoint"]["path"]).write_text("stale", encoding="utf-8")
        with self.assertRaisesRegex(GateError, "opportunity_checkpoint differs from its enrollment"):
            run()
        self.assertEqual(len(self.memory.prepared), 3)
        self.assertFalse((self.root / "decision-ledger.json").exists())

    def test_acceptance_and_outbox_publish_before_delivery_with_frozen_article(self):
        result = self.run_route(persist=True)
        self.assertEqual(result["memory_outbox_statuses"], ["COMPLETE"])
        record = load(self.checkpoint)
        accepted = record["memory"]["accepted"]
        self.assertEqual(accepted["state_sha256"], file_hash(self.state))
        frozen = Path(accepted["artifacts"][0]["path"])
        self.assertEqual(frozen.read_bytes(), self.article.read_bytes())
        self.article.write_text("changed", encoding="utf-8")
        self.assertEqual(file_hash(frozen), accepted["artifacts"][0]["sha256"])

    def test_concurrent_candidate_cannot_replace_current_checkpoint(self):
        self.run_route(persist=True)
        first = self.checkpoint.read_bytes()
        with self.assertRaisesRegex(GateError, "checkpoint revision changed"):
            self.run_route(persist=True)
        self.assertEqual(self.checkpoint.read_bytes(), first)
        self.assertEqual(len(self.memory.attempted), 1)

    def test_run_brand_change_is_rejected_before_memory_retrieval(self):
        self.run_route(persist=True)
        atomic(self.state, {**load(self.state), "brand": "XMAKE"})
        with self.assertRaisesRegex(GateError, "another project, brand or task"):
            self.run_route()
        self.assertEqual(len(self.memory.prepared), 1)

    def test_required_preparation_failure_leaves_canonical_checkpoint_unmodified(self):
        atomic(self.checkpoint, {"prior": "canonical evidence"})
        first = self.checkpoint.read_bytes()

        def fail():
            raise GateError("required module missing")

        self.memory.before_prepare = fail
        with self.assertRaisesRegex(GateError, "required module missing"):
            self.run_route(persist=True, expected_checkpoint=file_hash(self.checkpoint))
        self.assertEqual(self.checkpoint.read_bytes(), first)

    def test_hash_valid_stale_preparation_cannot_advance_checkpoint(self):
        for override in ({"stage": "plan"}, {"rule_revision": "old"}, {"input_version": "old"}, {"inputs": []}):
            with self.subTest(override=override):
                self.memory.override_preparation = override
                with self.assertRaisesRegex(GateError, "does not bind the current stage"):
                    self.run_route(persist=True)
                self.assertFalse(self.checkpoint.exists())

    def test_input_change_during_preparation_is_rejected(self):
        self.memory.before_prepare = lambda: self.article.write_text("drift", encoding="utf-8")
        with self.assertRaisesRegex(GateError, "input or rule revision changed"):
            self.run_route(persist=True)
        self.assertFalse(self.checkpoint.exists())

    def test_ambiguous_backend_result_reconciles_without_duplicate_delivery(self):
        self.memory.service_failed = True
        first = self.run_route(persist=True)
        self.assertEqual(first["memory_outbox_statuses"], ["UNKNOWN"])
        self.assertEqual(first["terminal_state"], "COMPLETED")
        self.state.unlink()
        self.article.unlink()
        second = resume_writer_memory(self.memory, self.root, first["checkpoint_sha256"])
        self.assertEqual(second["terminal_state"], "MEMORY_RESUME_COMPLETED")
        self.assertEqual(second["memory_outbox_statuses"], ["COMPLETE"])
        self.assertEqual(len(self.memory.attempted), 1)
        self.assertEqual(len(self.memory.reconciliations), 1)
        self.assertEqual(len(self.memory.prepared), 1)

    def test_ready_blog_stage_does_not_advance_acceptance_or_archive_a_draft(self):
        self.evaluate = lambda state, run: {"current_stage": "audit", "terminal_state": "PHASE_READY"}
        result = self.run_route(persist=True)
        self.assertEqual(result["current_stage"], "audit")
        self.assertIsNone(load(self.checkpoint)["memory"]["accepted"])
        self.assertFalse(self.memory.attempted)

    def test_existing_opportunity_ledger_receives_original_result(self):
        planned = {"current_stage": "market-data", "terminal_state": "PHASE_READY"}
        result = managed_opportunity_step(
            self.memory, self.state, self.root, lambda state, root: planned, persist_run, persist=True,
        )
        self.assertEqual(result["memory_context"]["status"], "PASS")
        self.assertEqual(load(self.root / "decision-ledger.json")["current"], planned)
        self.assertFalse(self.memory.attempted)


if __name__ == "__main__":
    unittest.main()
