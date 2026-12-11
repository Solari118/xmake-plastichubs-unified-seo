import json
import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from route_task import route  # noqa: E402


class RoutingTests(unittest.TestCase):
    def test_topic_runs_full_order(self):
        self.assertEqual(route("canonical", "full_pipeline", "topic"), ["topic-opportunity", "TOPIC_RESEARCH_REQUIRED"])

    def test_supplied_article_enters_at_audit(self):
        self.assertEqual(route("article", "full_pipeline", "article"), ["audit", "b2b-image", "wordpress-image-metadata", "final-output"])

    def test_info_defect_rolls_back_and_reaudits(self):
        self.assertEqual(route("article", "full_pipeline", "article", "info"), ["audit", "info", "audit", "b2b-image", "wordpress-image-metadata", "final-output"])

    def test_plan_defect_replays_info_and_audit(self):
        self.assertEqual(route("article", "full_pipeline", "article", "plan"), ["audit", "plan", "info", "audit", "b2b-image", "wordpress-image-metadata", "final-output"])

    def test_assets_without_metadata_enter_metadata_stage(self):
        self.assertEqual(route("canonical", "full_pipeline", "article_with_assets"), ["wordpress-image-metadata", "final-output"])

    def test_passing_metadata_enters_final_output(self):
        self.assertEqual(route("canonical", "full_pipeline", "article_with_metadata"), ["final-output"])

    def test_unapproved_intent_change_stops_after_plan(self):
        self.assertEqual(
            route("article", "full_pipeline", "article", "plan", plan_gate="intent_approval_required"),
            ["audit", "plan", "WAITING_FOR_INTENT_APPROVAL"],
        )

    def test_incomplete_plan_gate_blocks_after_plan(self):
        self.assertEqual(
            route("article", "full_pipeline", "article", "plan", plan_gate="blocked"),
            ["audit", "plan", "BLOCKED"],
        )

    def test_standalone_image_is_isolated(self):
        self.assertEqual(route("b2b-image", "standalone_image", "none"), ["b2b-image"])

    def test_published_article_enters_performance_review(self):
        self.assertEqual(route("performance-review", "performance_review", "published_article"), ["performance-review"])

    def test_declared_eval_cases(self):
        cases = json.loads((ROOT / "skills" / "manufacturing-content-pipeline" / "evals" / "route-cases.json").read_text(encoding="utf-8"))
        for case in cases:
            detected = case.get("detected", "article" if case["entry"] == "article" else "none")
            actual = route(case["entry"], case["mode"], detected, case.get("audit_defect", "none"))
            self.assertEqual(actual, case["expected"], case["id"])

    def test_writer_checkpoint_references_state_without_copying_it(self):
        with tempfile.TemporaryDirectory() as directory:
            run_dir = Path(directory)
            state_file = run_dir / "writer-state.json"
            state_file.write_text(json.dumps({"brand": "PlasticHubs", "run_id": "test"}), encoding="utf-8")
            subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "route_task.py"),
                 "--writer-state", str(state_file), "--run-dir", str(run_dir), "--persist"],
                capture_output=True, text=True, check=False,
            )
            checkpoint = json.loads((run_dir / "writer-route-checkpoint.json").read_text(encoding="utf-8"))
            self.assertNotIn("state", checkpoint)
            self.assertEqual(checkpoint["state_sha256"], hashlib.sha256(state_file.read_bytes()).hexdigest())
            self.assertEqual(checkpoint["state_path"], str(state_file.resolve()))


if __name__ == "__main__":
    unittest.main()
