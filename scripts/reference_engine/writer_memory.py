"""Managed memory at the existing Blog route and writer checkpoint."""

from contextlib import contextmanager
from hashlib import sha256
from importlib.util import find_spec
from pathlib import Path
import json
import os
import sys
from tempfile import NamedTemporaryFile

from .core import BRANDS, GateError, atomic, child, digest, load, require


ROOT = Path(__file__).resolve().parents[2]
PROJECT = "blog"
RULE_FILES = (
    "AGENTS.md",
    "workflows/writer-v9.md",
    "workflows/execution-integrity.md",
    "workflows/handoff-contract.md",
    "workflows/blog-reader-orientation.md",
    "workflows/blog-research-writing-contract.md",
    "policies/context-isolation.md",
    "policies/group-marketing-policy.md",
    "config/writer-quality-rubric.json",
    "config/blog-corpus-pins.json",
    "scripts/reference_engine/blog_word_count.py",
    "scripts/reference_engine/routing.py",
    "scripts/reference_engine/corpus_scope.py",
    "scripts/validate_blog_corpus_similarity.py",
    "scripts/validate_final_blog_release.py",
    "scripts/topic_opportunity.py",
    "scripts/blog_stage_notices.py",
    "scripts/reference_engine/research_consumption.py",
    "scripts/reference_engine/source_presentation.py",
    "config/blog-source-presentation.json",
    "skills/manufacturing-content-pipeline/SKILL.md",
)
INPUT_KEYS = (
    "plan_bundle", "plan_brief", "article", "quality", "application", "originality",
    "execution_evidence", "content_approval", "image_manifest", "metadata_manifest",
    "delivery_files", "final_release",
)
CHECKPOINT = "writer-route-checkpoint.json"
PREPARATION_STATUSES = {"PASS", "DEGRADED"}
RECOVERY_MODULE = "planning-with-files:recovery"
RECOVERY_MODULE_PATHS = {
    "adaptations/planning-with-files/recovery.md",
    "upstream/planning-with-files/templates/task_plan.md",
    "upstream/planning-with-files/templates/findings.md",
    "upstream/planning-with-files/templates/progress.md",
}
OPPORTUNITY_REFS = {"opportunity_checkpoint", "task_envelope", "topic_approval", "prior_delivery_receipt"}


def file_hash(path):
    with path.open("rb") as source:
        return sha256(source.read()).hexdigest()


def valid_hash(value):
    return isinstance(value, str) and len(value) == 64 and all(char in "0123456789abcdef" for char in value)


def rule_revision(project_root, state, run_dir):
    authority = {name: file_hash(child(project_root, name)) for name in RULE_FILES}
    owner = state.get("upstream", state)
    request = owner.get("research_request")
    if request:
        from .execution_integrity import file_proof
        authority["host_user_request"] = file_hash(file_proof(run_dir, request))
    return digest(authority)


def route_inputs(state, run_dir):
    refs = []
    for key in INPUT_KEYS:
        if state.get(key):
            path = child(run_dir, state[key])
            refs.append({"kind": key, "path": str(path), "sha256": file_hash(path)})
    typed = state.get("source_presentations")
    review_inputs = [("paragraph_source_map", state.get("paragraph_source_map"))]
    if isinstance(typed,dict):
        review_inputs.extend(("source_presentation_"+phase, typed.get(phase)) for phase in ("selection","paragraphs"))
    for name, item in review_inputs:
        if isinstance(item, dict) and item.get("path"):
            from .execution_integrity import file_proof
            try:
                path = file_proof(run_dir, item)
            except (GateError, OSError, TypeError):
                # The Router returns the exact recoverable presentation action for missing or stale proofs.
                continue
            refs.append({"kind": name, "path": str(path), "sha256": file_hash(path)})
    return refs


def route_brand(state):
    brand = state.get("brand")
    adopted = state.get("adopted_input")
    if isinstance(adopted, dict) and adopted.get("brand") is not None:
        require(brand is None or brand == adopted["brand"], "managed Blog brand conflicts with the adopted input")
        return adopted["brand"]
    return brand


def checked_preparation(memory, inputs, input_hash, refs):
    prepared = memory.prepare(**inputs, input_version=input_hash, artifact_refs=refs)
    require(isinstance(prepared, dict) and prepared.get("status") in PREPARATION_STATUSES,
            "managed Blog preparation is not dispatchable")
    require(prepared.get("stage") == inputs["stage"] and prepared.get("rule_revision") == inputs["rule_revision"]
            and prepared.get("input_version") == input_hash and prepared.get("inputs") == refs,
            "managed Blog preparation does not bind the current stage, rules and inputs")
    receipt = prepared.get("receipt_sha256")
    require(receipt == digest({key: value for key, value in prepared.items() if key != "receipt_sha256"}),
            "managed Blog preparation receipt binding invalid")
    require(isinstance(prepared.get("modules"), list) and all(
        isinstance(module, dict) and module.get("id") and module.get("path")
        and isinstance(module.get("text"), str) and module["text"]
        and module.get("sha256") == digest(module["text"].encode("utf-8"))
        for module in prepared["modules"]), "managed Blog module text missing or changed")
    supplied_scope = prepared.get("scope")
    require(isinstance(supplied_scope, dict) and all(supplied_scope.get(key) == inputs[key]
            for key in ("project", "brand", "task")) and isinstance(prepared.get("sources"), list),
            "managed Blog preparation scope or sources invalid")
    return prepared


def prepare(memory, state, run_dir, project_root, result, input_hash, *, native_capture, refs,
            recovery_refs, metadata_only):
    brand, task, stage = route_brand(state), state.get("run_id"), result["current_stage"]
    require(brand in BRANDS and isinstance(task, str) and task.strip(), "managed Blog identity missing")
    inputs = {
        "project": PROJECT, "brand": brand, "task": task, "stage": stage,
        "rule_revision": rule_revision(project_root, state, run_dir), "native_capture": native_capture,
    }
    context_refs = [*recovery_refs, *refs]
    if not recovery_refs:
        return checked_preparation(memory, inputs, input_hash, context_refs), inputs

    startup = checked_preparation(memory, {**inputs, "stage": "start_or_resume"}, input_hash, context_refs)
    recovery_modules = {row["path"] for row in startup["modules"] if row["id"] == RECOVERY_MODULE}
    require(RECOVERY_MODULE_PATHS <= recovery_modules, "managed Blog Planning with Files recovery is incomplete")
    current = checked_preparation(memory, inputs, input_hash, context_refs)
    notices = {digest(note): note for result in (startup, current) for note in result["notices"]}
    phases = {result["stage"]: result["receipt_sha256"] for result in (startup, current)}
    modules = {(row["id"], row["path"]): row for result in (startup, current) for row in result["modules"]}
    if metadata_only and current["sources"]:
        note = {"backend": "history", "status": "OPTIONAL_RESULTS_OMITTED"}
        notices[digest(note)] = note
    context = {**current, "status": "DEGRADED" if notices else current["status"],
               "modules": list(modules.values()), "notices": list(notices.values()),
               "sources": [] if metadata_only else current["sources"], "phase_receipts": phases}
    context.pop("receipt_sha256")
    return {**context, "receipt_sha256": digest(context)}, inputs


@contextmanager
def checkpoint_lock(run_dir):
    # The kernel releases the lock on process exit. Keep the file identity stable.
    with (run_dir / ".writer-route.lock").open("a+b") as lock:
        lock.seek(0, os.SEEK_END)
        if lock.tell() == 0:
            lock.write(b"0")
            lock.flush()
        lock.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise GateError("managed Blog checkpoint is in use") from exc
        yield


def resume_memory(memory, path, record):
    """Handle each event independently in the existing atomic checkpoint."""
    for item in record["memory"]["outbox"]:
        if item["status"] == "COMPLETE":
            continue
        operation = memory.deliver
        if item["status"] == "UNKNOWN":
            operation = getattr(memory, "reconcile", None)
            if operation is None:
                continue
        item["status"] = "UNKNOWN"
        atomic(path, record)
        try:
            receipt = operation(item["event"])
            require(isinstance(receipt, dict) and receipt.get("status") in {"PENDING", "UNKNOWN", "COMPLETE"}
                    and receipt.get("event_id") == item["event"]["event_id"],
                    "managed Blog memory delivery receipt invalid")
        except Exception as exc:
            item["receipt"] = {"status": "UNKNOWN", "reason": type(exc).__name__,
                               "event_id": item["event"]["event_id"]}
        else:
            item["status"] = receipt["status"]
            item["receipt"] = receipt
        atomic(path, record)


def freeze_ref(ref, run_dir):
    """Preserve exact bytes at a stable reference before publishing acceptance."""
    source = Path(ref["path"])
    data = source.read_bytes()
    require(sha256(data).hexdigest() == ref["sha256"], "managed Blog source changed before snapshot")
    path = child(run_dir, ".writer-memory-sources/" + ref["sha256"] + source.suffix)
    path.parent.mkdir(exist_ok=True)
    if not path.exists():
        with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            try:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            except Exception:
                stream.close()
                temporary.unlink(missing_ok=True)
                raise
        try:
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)
    require(file_hash(path) == ref["sha256"], "managed Blog source snapshot changed")
    return {"path": str(path), "sha256": ref["sha256"], "kind": ref["kind"]}


def accept(memory, checkpoint, state_path, state_hash, result, preparation, inputs, refs, run_dir):
    scope = {key: inputs[key] for key in ("project", "brand", "task")}
    record = {
        "state_path": str(state_path),
        "state_sha256": state_hash,
        "result": result,
        "memory": checkpoint.get("memory", {"scope": scope, "accepted": None, "outbox": []}),
    }
    require(record["memory"]["scope"] == scope, "managed Blog checkpoint belongs to another project, brand or task")
    record["memory"]["last_preparation_sha256"] = preparation["receipt_sha256"]
    # A ready stage or rejected revision only changes the route checkpoint.
    if (result["current_stage"], result["terminal_state"]) != ("final-output", "COMPLETED"):
        return record
    archive_refs = [ref for ref in refs if ref["kind"] == "article"]
    final_proofs = [ref for ref in refs if ref["kind"] == "final_release"]
    require(len(archive_refs) == 1 and len(final_proofs) == 1, "managed Blog final artifact proof missing")
    version = digest({"state": state_hash, "rule": inputs["rule_revision"], "artifacts": refs})
    accepted = record["memory"]["accepted"]
    if accepted and accepted["version"] == version:
        return record
    state_snapshot = freeze_ref({"path": str(state_path), "sha256": state_hash, "kind": "writer_state"}, run_dir)
    snapshots = [freeze_ref(ref, run_dir) for ref in archive_refs]
    events = memory.events(**inputs, accepted_version=version, artifact_refs=snapshots)
    require(isinstance(events, list) and all(isinstance(event, dict) and
            isinstance(event.get("event_id"), str) and event["event_id"] for event in events),
            "managed Blog memory events invalid")
    record["memory"]["accepted"] = {
        "version": version,
        "state_path": str(state_path),
        "state_sha256": state_hash,
        "state_snapshot": state_snapshot,
        "rule_revision": inputs["rule_revision"],
        "artifacts": snapshots,
        "final_release": final_proofs[0],
        "preparation_sha256": preparation["receipt_sha256"],
    }
    recorded = {item["event"]["event_id"]: item["event"] for item in record["memory"]["outbox"]}
    for event in events:
        identity = event["event_id"]
        require(identity not in recorded or recorded[identity] == event, "managed Blog memory event identity collision")
        if identity not in recorded:
            record["memory"]["outbox"].append({"event": event, "status": "PENDING"})
            recorded[identity] = event
    return record


def require_enrolled_identity(enrollment, state, state_hash):
    require(state.get("run_id") == enrollment["run_id"] and route_brand(state) == enrollment["brand"]
            and state_hash == enrollment["state_sha256"], "managed Blog identity or state differs from its enrollment")


def require_enrolled_package(enrollment, state, refs):
    require(state.get("delivery_mode", "PACKAGE") == "PACKAGE", "managed Blog enrollment requires PACKAGE scope")
    for kind in ("article", "final_release"):
        require([ref["sha256"] for ref in refs if ref["kind"] == kind] == [enrollment[f"{kind}_sha256"]],
                f"managed Blog package {kind} differs from its enrollment")


def enrolled_recovery_refs(run_dir, state_path, state_hash, enrollment):
    refs = [{"kind": "route_state", "path": str(state_path), "sha256": state_hash}]
    if enrollment["mode"] == "accepted_package":
        checkpoint = child(run_dir, CHECKPOINT)
        checkpoint_hash = file_hash(checkpoint)
        existing = load(checkpoint)
        retained = existing.get("memory", {}).get("accepted") or {}
        source_paths = {existing.get("state_path"), retained.get("state_snapshot", {}).get("path")}
        require(existing.get("state_sha256") == state_hash and str(state_path) in source_paths,
                "managed Blog writer checkpoint does not bind the enrolled state")
        refs.append({"kind": "accepted_writer_checkpoint", "path": str(checkpoint), "sha256": checkpoint_hash})
    else:
        for kind, source in enrollment["recovery_inputs"].items():
            path = child(run_dir, source["path"])
            require(file_hash(path) == source["sha256"], f"managed Blog recovery {kind} differs from its enrollment")
            key = {"task_envelope": "opportunity_state_path", "opportunity_checkpoint": "opportunity_state"}.get(kind)
            if key is not None:
                original = load(path)
                require(original.get("run_id") == enrollment["run_id"] and child(run_dir, original[key]) == state_path,
                        f"managed Blog recovery {kind} does not bind the enrolled state")
            refs.append({"kind": kind, "path": str(path), "sha256": source["sha256"]})
    return refs


def prepare_current_route(memory, state_path, run_dir, evaluate, project_root, native_capture,
                          checkpoint_path=None, package_enrollment=None, opportunity_enrollment=None):
    require(state_path.is_relative_to(run_dir), "managed Blog state must be inside its run")
    require(state_path != run_dir / CHECKPOINT, "writer state cannot be its route checkpoint")
    raw = state_path.read_bytes()
    state_hash = sha256(raw).hexdigest()
    state = json.loads(raw.decode("utf-8-sig"))
    require(isinstance(state, dict), "managed Blog state must be an object")
    if checkpoint_path and checkpoint_path.is_file():
        metadata = load(checkpoint_path).get("memory")
        if metadata:
            require(metadata.get("scope") == {
                "project": PROJECT, "brand": state.get("brand"), "task": state.get("run_id"),
            }, "managed Blog checkpoint belongs to another project, brand or task")
    enrollment = package_enrollment or opportunity_enrollment
    if enrollment is not None:
        require_enrolled_identity(enrollment, state, state_hash)
    if opportunity_enrollment is not None:
        require(not any(state.get(key) for key in INPUT_KEYS),
                "managed Blog opportunity enrollment supports metadata-only preparation")
    refs = route_inputs(state, run_dir)
    if package_enrollment is not None:
        require_enrolled_package(package_enrollment, state, refs)
    result = evaluate(state, run_dir)
    if package_enrollment is not None:
        require((result.get("current_stage"), result.get("terminal_state")) == ("final-output", "COMPLETED"),
                "managed Blog package did not pass the current final-output gate")
    recovery_refs = enrolled_recovery_refs(run_dir, state_path, state_hash, enrollment) if enrollment is not None else []
    prepared, inputs = prepare(
        memory, state, run_dir, project_root, result, state_hash, native_capture=native_capture, refs=refs,
        recovery_refs=recovery_refs, metadata_only=opportunity_enrollment is not None,
    )
    return state, state_hash, result, prepared, inputs, refs


def require_current_inputs(state_path, state, state_hash, run_dir, project_root, inputs, refs, prepared):
    require(file_hash(state_path) == state_hash and route_inputs(state, run_dir) == refs
            and rule_revision(project_root, state, run_dir) == inputs["rule_revision"]
            and all(file_hash(Path(ref["path"])) == ref["sha256"] for ref in prepared["inputs"]),
            "managed Blog input or rule revision changed")


def managed_opportunity_step(memory, state_path, run_dir, evaluate, persist_result, *,
                             project_root=ROOT, persist=False, native_capture=False, opportunity_enrollment=None):
    require(opportunity_enrollment is None or not persist, "managed Blog opportunity enrollment is read-only")
    run_dir = run_dir.resolve(strict=True)
    state_path = state_path.resolve(strict=True)
    state, state_hash, result, prepared, inputs, refs = prepare_current_route(
        memory, state_path, run_dir, evaluate, project_root, native_capture,
        opportunity_enrollment=opportunity_enrollment,
    )
    require_current_inputs(state_path, state, state_hash, run_dir, project_root, inputs, refs, prepared)
    if persist:
        persist_result(run_dir, state, result)
    return {**result, "memory_context": prepared}


def managed_writer_step(memory, state_path, run_dir, evaluate, *, project_root=ROOT,
                        persist=False, expected_checkpoint=None, native_capture=False, package_enrollment=None):
    run_dir = run_dir.resolve(strict=True)
    state_path = state_path.resolve(strict=True)
    path = run_dir / CHECKPOINT
    state, state_hash, result, prepared, inputs, refs = prepare_current_route(
        memory, state_path, run_dir, evaluate, project_root, native_capture,
        checkpoint_path=path, package_enrollment=package_enrollment,
    )
    if not persist:
        require_current_inputs(state_path, state, state_hash, run_dir, project_root, inputs, refs, prepared)
        return {**result, "memory_context": prepared,
                "checkpoint_sha256": file_hash(path) if path.exists() else None}
    with checkpoint_lock(run_dir):
        current_hash = file_hash(path) if path.exists() else None
        require(current_hash == expected_checkpoint, "managed Blog checkpoint revision changed")
        require_current_inputs(state_path, state, state_hash, run_dir, project_root, inputs, refs, prepared)
        require(evaluate(state, run_dir) == result, "managed Blog route changed before checkpoint")
        checkpoint = load(path) if path.exists() else {}
        record = accept(memory, checkpoint, state_path, state_hash, result, prepared, inputs, refs, run_dir)
        atomic(path, record)
        resume_memory(memory, path, record)
        memory_status = {item["status"] for item in record["memory"]["outbox"]}
        return {**result, "memory_context": prepared, "memory_outbox_statuses": sorted(memory_status),
                "checkpoint_sha256": file_hash(path)}


def resume_writer_memory(memory, run_dir, expected_checkpoint, *, package_enrollment=None):
    run_dir = run_dir.resolve(strict=True)
    path = run_dir / CHECKPOINT
    with checkpoint_lock(run_dir):
        require(file_hash(path) == expected_checkpoint, "managed Blog checkpoint revision changed")
        record = load(path)
        require(isinstance(record.get("memory"), dict), "managed Blog checkpoint required for recovery")
        accepted = record["memory"]["accepted"]
        if package_enrollment is not None:
            require(isinstance(accepted, dict), "managed Blog enrolled package requires an accepted checkpoint")
        if accepted:
            source = accepted["state_snapshot"]
            snapshot = Path(source["path"]).resolve()
            require(snapshot.is_relative_to(run_dir) and file_hash(snapshot) == source["sha256"],
                    "managed Blog accepted state snapshot changed")
            state = load(snapshot)
            require(record["memory"]["scope"] == {
                "project": PROJECT, "brand": state.get("brand"), "task": state.get("run_id"),
            }, "managed Blog recovery scope mismatch")
            if package_enrollment is not None:
                require_enrolled_identity(package_enrollment, state, source["sha256"])
                require_enrolled_package(package_enrollment, state, [*accepted["artifacts"], accepted["final_release"]])
                article_hash = package_enrollment["article_sha256"]
                for item in record["memory"]["outbox"]:
                    event = item["event"]
                    require(event.get("scope") == record["memory"]["scope"]
                            and event.get("accepted_version") == accepted["version"]
                            and ((event.get("backend") == "claude-mem" and event.get("source_hashes") == [article_hash])
                                 or (event.get("backend") == "mempalace" and event.get("source_sha256") == article_hash)),
                            "managed Blog package outbox differs from its accepted enrollment")
        resume_memory(memory, path, record)
        statuses = {item["status"] for item in record["memory"]["outbox"]}
        return {
            "terminal_state": "MEMORY_RESUME_COMPLETED" if statuses <= {"COMPLETE"} else "MEMORY_RECONCILIATION_PENDING",
            "memory_outbox_statuses": sorted(statuses),
            "checkpoint_sha256": file_hash(path),
        }


def require_pilot_run(config, run_dir):
    roots = config.get("pilot_run_roots")
    require(isinstance(roots, list) and all(isinstance(root, str) and Path(root).is_absolute()
            for root in roots), "managed Blog pilot roots must be absolute paths")
    allowed = {Path(root).resolve() for root in roots}
    current = run_dir.resolve(strict=True)
    matched = []
    for key, mode in (("accepted_package_runs", "accepted_package"), ("opportunity_prepare_runs", "opportunity_prepare")):
        enrolled = config.get(key, {})
        require(isinstance(enrolled, dict) and all(isinstance(root, str) and Path(root).is_absolute()
                for root in enrolled), "managed Blog enrollment roots must be absolute paths")
        matched.extend((mode, entry) for root, entry in enrolled.items() if Path(root).resolve() == current)
    if not matched:
        require(current in allowed, "managed Blog run is outside its pilot scope")
        return None
    require(len(matched) == 1 and current not in allowed, "managed Blog run has overlapping enrollment")
    mode, entry = matched[0]
    hash_keys = ("state_sha256",)
    if mode == "accepted_package":
        hash_keys += ("article_sha256", "final_release_sha256")
    require(isinstance(entry, dict) and entry.get("run_id") == current.name and entry.get("brand") in BRANDS
            and all(valid_hash(entry.get(key)) for key in hash_keys),
            "managed Blog enrollment is invalid")
    if mode == "opportunity_prepare":
        refs = entry.get("recovery_inputs")
        require(isinstance(refs, dict) and {"task_envelope", "opportunity_checkpoint"} <= refs.keys() <= OPPORTUNITY_REFS
                and all(isinstance(ref, dict) and isinstance(ref.get("path"), str)
                        and not Path(ref["path"]).is_absolute() and valid_hash(ref.get("sha256"))
                        for ref in refs.values()), "managed Blog opportunity recovery inputs are invalid")
    return {**entry, "mode": mode}


def load_config_and_memory(run_dir):
    config = load(ROOT / "config" / "writer-memory.json")
    require(config.get("enabled") is True, "managed Blog memory is disabled by project configuration")
    config["run_enrollment"] = require_pilot_run(config, run_dir)
    shared_root = Path(config["shared_python_root"])
    require(shared_root.is_absolute(), "managed Blog memory package location must be absolute")
    shared_root = shared_root.resolve(strict=True)
    settings = config.get("shared_memory_config")
    if settings is not None:
        settings = Path(settings)
        require(settings.is_absolute(), "managed Blog memory configuration location must be absolute")
        settings = settings.resolve(strict=True)
    sys.path.insert(0, str(shared_root))
    try:
        spec = find_spec("agent_memory")
        require(spec is not None and spec.origin and Path(spec.origin).resolve().is_relative_to(shared_root),
                "managed Blog adapter must resolve inside its configured directory")
        from agent_memory import load_memory
        return config, load_memory(settings) if settings is not None else load_memory()
    finally:
        sys.path.remove(str(shared_root))
