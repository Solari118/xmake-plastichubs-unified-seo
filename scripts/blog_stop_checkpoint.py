"""Read and replay an exact committed Blog checkpoint for an outer stop controller."""
from __future__ import annotations

from argparse import ArgumentParser
from contextlib import contextmanager
from hashlib import file_digest
import json
from pathlib import Path
import sqlite3
import sys

from reference_engine.core import BRANDS, GateError, VERSION, child, digest, require
from reference_engine.writer_memory import CHECKPOINT, PROJECT, route_brand, route_inputs, rule_revision, valid_hash


ROOT = Path(__file__).resolve().parents[1]
USER_DEPENDENCIES = {
    "WAITING_FOR_CTA_APPROVAL", "WAITING_FOR_FUNNEL_APPROVAL", "WAITING_FOR_TOPIC_KEYWORD_APPROVAL",
    "WAITING_FOR_READER_ORIENTATION", "WAITING_FOR_CONTENT_APPROVAL", "WAITING_FOR_INTENT_APPROVAL",
    "WAITING_FOR_USER_BROWSER_VERIFICATION", "USER_OVERRIDE_REQUIRED",
}
PLAN_GATE_FIELDS = ("final_blog_release_gate", "plan_gate", "section_alignment_gate",
                    "heading_contract_gate", "conversion_gate", "narrative_quality_gate", "corpus_gate")


def _sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def _json(path, sha=None):
    require(path.stat().st_size <= 32_000_000, "EVIDENCE_FILE_TOO_LARGE")
    data = path.read_bytes()
    found = digest(data)
    require(sha is None or found == sha, "EVIDENCE_HASH_MISMATCH")
    obj = json.loads(data.decode("utf-8-sig"))
    require(isinstance(obj, dict), "EVIDENCE_OBJECT_REQUIRED")
    return obj, found


def _relative(run, path):
    require(isinstance(path, str) and path, "EVIDENCE_PATH_REQUIRED")
    return child(run, path)


def _identify(run_dir, run_id, brand):
    require(isinstance(run_id, str) and run_id and brand in BRANDS, "RUN_AND_BRAND_REQUIRED")
    run = run_dir.resolve(strict=True)
    parts = run.relative_to(ROOT / "runs").parts
    require(parts and parts[0] == run_id and run.is_dir(), "RUN_SCOPE_MISMATCH")
    return run


@contextmanager
def _read_only_libraries(run, files):
    # Original gates read SQLite with normally writable connections. The adapter
    # explicitly confines this recheck to checked files without a pending journal.
    from reference_engine import core, gates, routing
    library_root = (ROOT / "data/reference-library").resolve()
    libraries = set()

    def sidecars(path):
        return any(probe.exists() and probe.stat().st_size
                   for probe in (Path(str(path) + "-wal"), Path(str(path) + "-journal")))

    def connect(path, create=False):
        library = Path(path).resolve(strict=True)
        require(not create and library.is_file()
                and (library.is_relative_to(run) or library.is_relative_to(library_root)),
                "LIBRARY_OUTSIDE_READ_ONLY_SCOPE")
        require(not sidecars(library), "LIBRARY_MUTABLE_JOURNAL_PRESENT")
        libraries.add(library)
        if library not in files:
            files[library] = _sha(library)
        db = sqlite3.connect(library.as_uri() + "?mode=ro&immutable=1", uri=True, timeout=3)
        try:
            db.execute("PRAGMA query_only=ON")
            require(db.execute("SELECT value FROM metadata WHERE key='version'").fetchone()
                    == (VERSION,), "LIBRARY_VERSION_MISMATCH")
        except (GateError, sqlite3.Error):
            db.close()
            raise
        return db

    modules = (core, gates, routing)
    originals = [mod.connection for mod in modules]
    try:
        for mod in modules:
            mod.connection = connect
        yield
        require(all(not sidecars(path) for path in libraries),
                "LIBRARY_MUTABLE_JOURNAL_PRESENT")
    finally:
        for mod, original in zip(modules, originals):
            mod.connection = original


def _opportunity(run, checkpoint, state, run_id, files):
    from topic_opportunity import digest as event_digest, next_step
    require(checkpoint.get("run_id") == run_id, "LEDGER_RUN_MISMATCH")
    result = checkpoint["current"]
    bound_hash = event_digest(state)
    for event in reversed(checkpoint["events"]):
        if (event.get("run_id"), event.get("state_hash"), event.get("result")) != (run_id, bound_hash, result):
            continue
        identity = event_digest({key: event[key] for key in ("state_hash", "result", "run_id")})
        if identity == event.get("event_id"):
            path = _relative(run, f"decision-events/{identity}.json")
            persisted, found = _json(path)
            require(persisted == event, "DECISION_EVENT_DIFFERS")
            files[path] = found
            return result, next_step(state, run)
    raise GateError("ORIGINAL_DECISION_EVENT_UNBOUND")


def _writer(run, checkpoint, state_path, state_sha, state, brand, run_id, files):
    from reference_engine.routing import next_writer_step
    require(Path(checkpoint["state_path"]).resolve() == state_path and checkpoint["state_sha256"] == state_sha,
            "WRITER_CHECKPOINT_STATE_MISMATCH")
    if checkpoint.get("memory") is not None:
        require(checkpoint["memory"]["scope"] == {"project": PROJECT, "brand": brand, "task": run_id},
                "WRITER_CHECKPOINT_SCOPE_MISMATCH")
    for reference in route_inputs(state, run):
        files[Path(reference["path"])] = reference["sha256"]
    if state.get("plan_bundle"):
        bundle_path = _relative(run, state["plan_bundle"])
        bundle, _ = _json(bundle_path, files[bundle_path])
        require(Path(bundle["payload"]["run_directory"]).resolve() == run, "WRITER_PLAN_RUN_MISMATCH")
    return checkpoint["result"], next_writer_step(state, run)


def _bind(run, locator, files):
    require(isinstance(locator, dict) and valid_hash(locator.get("sha256")), "UNBOUND_FINAL_GATE_INPUT")
    path = _relative(run, locator["path"])
    found = _sha(path)
    require(found == locator["sha256"], "FINAL_GATE_INPUT_CHANGED")
    files[path] = found
    return path


def _final_output(run, state, brand, run_id, final_inputs, files):
    from validate_final_blog_release import validate_release
    require(isinstance(final_inputs, dict) and final_inputs.get("run_id") == run_id
            and final_inputs.get("brand") == brand, "FINAL_REPLAY_INPUTS_MISSING_OR_MISMATCHED")
    paths = {name: _bind(run, final_inputs[name], files)
             for name in ("plan_brief", "article", "section_audit", "writer_v9_bundle")}
    for name in ("plan_brief", "article"):
        require(paths[name] == _relative(run, state[name]), "FINAL_CURRENT_STATE_MISMATCH")
    corpus = [_bind(run, locator, files) for locator in final_inputs["corpus"]]
    heading = _bind(run, final_inputs["heading_change_record"], files) if final_inputs.get("heading_change_record") else None
    require(heading == (_relative(run, state["heading_change_record"]) if state.get("heading_change_record") else None),
            "FINAL_HEADING_CHANGE_MISMATCH")
    proof_path = _relative(run, state["final_release"])
    saved, files[proof_path] = _json(proof_path)
    verified = validate_release(paths["plan_brief"], paths["article"], paths["section_audit"], brand, corpus,
                                heading, paths["writer_v9_bundle"])
    require(all(saved.get(field) == verified.get(field) == "PASS" for field in PLAN_GATE_FIELDS)
            and not verified["errors"], "ORIGINAL_FINAL_REPLAY_FAILED")
    old, new = saved["writer_v9_release"], verified["writer_v9_release"]
    require(old["dependencies"] == new["dependencies"] and old["payload"] == new["payload"],
            "FINAL_RELEASE_DEPENDENCIES_CHANGED")


def _plan_authorities(brief, plan_status):
    if plan_status == "PASS" and brief.get("USER_INTENT_APPROVAL") == "approved" and (
        brief.get("SELECTED_PRIMARY_INTENT") != brief.get("DOMINANT_SERP_INTENT")
        or brief.get("SELECTED_CONTENT_FORMAT") != brief.get("DOMINANT_CONTENT_FORMAT")
    ):
        return ["CURRENT_EXPLICIT_ALTERNATIVE_PLAN_APPROVAL"]
    return []


def check(*, kind, run_dir, run_id, brand, state_file, state_sha256, checkpoint_sha256,
          final_inputs_file=None, final_inputs_sha256=None):
    require(kind in {"writer", "opportunity"} and valid_hash(state_sha256) and valid_hash(checkpoint_sha256),
            "BOUND_CANONICAL_INPUTS_REQUIRED")
    require((final_inputs_file is None) == (final_inputs_sha256 is None)
            and (final_inputs_sha256 is None or valid_hash(final_inputs_sha256)), "BOUND_FINAL_INPUTS_REQUIRED")
    run = _identify(run_dir, run_id, brand)
    state_path = _relative(run, state_file)
    checkpoint_path = _relative(run, CHECKPOINT if kind == "writer" else "decision-ledger.json")
    state, found_state = _json(state_path, state_sha256)
    checkpoint, found_checkpoint = _json(checkpoint_path, checkpoint_sha256)
    require(state.get("run_id") == run_id and route_brand(state) == brand, "STATE_SCOPE_MISMATCH")
    source_files = {state_path: found_state, checkpoint_path: found_checkpoint}
    rule_before = rule_revision(ROOT, state, run)
    plan_status = None
    unverified_authorities = []
    with _read_only_libraries(run, source_files):
        if kind == "writer":
            committed, replay = _writer(run, checkpoint, state_path, found_state, state, brand, run_id, source_files)
        else:
            committed, replay = _opportunity(run, checkpoint, state, run_id, source_files)
        require(committed == replay, "CURRENT_GATE_DIFFERS_FROM_COMMITTED_RESULT")
        stage, status = replay["current_stage"], replay["terminal_state"]
        if kind == "writer" and state.get("plan_brief") and replay.get("current_stage") in {
            "plan", "info", "audit", "b2b-image", "wordpress-image-metadata", "final-output"
        }:
            from validate_plan_gate import validate
            brief_path = _relative(run, state["plan_brief"])
            brief, source_files[brief_path] = _json(brief_path)
            require(brief.get("RUN_ID") == run_id and brief.get("BRAND") == brand, "PLAN_SCOPE_MISMATCH")
            if state.get("plan_bundle"):
                bundle_path = _relative(run, state["plan_bundle"])
                bundle, _ = _json(bundle_path, source_files[bundle_path])
                require(brief.get("WRITER_PLAN_BUNDLE") == bundle, "CURRENT_PLAN_BUNDLE_DIFFERS")
            plan_status, _ = validate(brief, artifact_paths=(brief_path,))
            unverified_authorities = _plan_authorities(brief, plan_status)
        disposition = "RECOVER_OR_VERIFY"
        reason = "ORIGINAL_REPAIR_OR_DEPENDENCY_UNCONFIRMED"
        downstream = {"info", "audit", "b2b-image", "wordpress-image-metadata", "final-output"}
        if kind == "writer" and stage in downstream and plan_status is None:
            reason = "ORIGINAL_PLAN_EVIDENCE_REQUIRED_BEFORE_DOWNSTREAM"
        elif status in USER_DEPENDENCIES or plan_status in USER_DEPENDENCIES:
            disposition, reason = "USER_DEPENDENCY_CANDIDATE", "ORIGINAL_GATE_REPORTS_USER_DEPENDENCY"
        elif status == "PHASE_READY" and plan_status in (None, "PASS"):
            disposition, reason = "CONTINUE_WORK", "ORIGINAL_PHASE_READY"
        elif status == "PHASE_COMPLETED":
            disposition, reason = "ORIGINAL_SCOPE_COMPLETE", "PHASE_ONLY"
        elif status == "COMPLETED" and stage == "final-output":
            scope = replay["detail"].get("scope")
            reason = "FULL_FINAL_REPLAY_INPUTS_REQUIRED"
            if final_inputs_file is not None and plan_status == "PASS":
                input_path = _relative(run, final_inputs_file)
                final_inputs, source_files[input_path] = _json(input_path, final_inputs_sha256)
                _final_output(run, state, brand, run_id, final_inputs, source_files)
                if scope == "PACKAGE" or (scope == "LIVE" and replay["detail"].get("performance_checkpoint_plan")):
                    disposition, reason = "ORIGINAL_SCOPE_COMPLETE", scope
                elif scope == "LIVE":
                    reason = "PUBLICATION_EVIDENCE_UNCONFIRMED"
    require(rule_revision(ROOT, state, run) == rule_before and all(_sha(path) == sha for path,sha in source_files.items()),
            "BOUND_EVIDENCE_CHANGED_DURING_REPLAY")
    return {
        "status": "VERIFIED",
        "surface": "blog",
        "run_id": run_id,
        "brand": brand,
        "route_kind": kind,
        "original_stage": stage,
        "original_status": status,
        "original_plan_gate": plan_status,
        "disposition": disposition,
        "reason": reason,
        "stop_authorized": False,
        "host_authority_verified": False,
        "unverified_authorities": unverified_authorities,
        "rule_revision": rule_before,
        "checkpoint_sha256": found_checkpoint,
        "state_sha256": found_state,
        "gate_source_digests": {str(p): h for p,h in source_files.items()},
    }


def main(argv=None):
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--kind", required=True, choices=("writer", "opportunity"))
    parser.add_argument("--run-dir", required=True, type=Path)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--brand", required=True, choices=sorted(BRANDS))
    parser.add_argument("--state", dest="state_file", required=True, help="Run-relative original state file")
    parser.add_argument("--state-sha256", required=True)
    parser.add_argument("--checkpoint-sha256", required=True)
    parser.add_argument("--final-inputs", dest="final_inputs_file", help="Run-relative exact full gate replay inputs")
    parser.add_argument("--final-inputs-sha256")
    args = parser.parse_args(argv)
    try:
        result = check(**vars(args))
    except (ValueError, TypeError, KeyError, OSError, AttributeError, sqlite3.Error) as exc:
        result = {"status": "NOT_VERIFIED", "surface": "blog", "run_id": args.run_id, "brand": args.brand,
                  "disposition": "RECOVER_OR_VERIFY", "reason": str(exc), "stop_authorized": False,
                  "host_authority_verified": False}
    print(json.dumps(result, ensure_ascii=True))
    return 0 if result["status"] == "VERIFIED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
