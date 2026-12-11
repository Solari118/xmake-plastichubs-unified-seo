"""Read a Blog run's scoped revision feedback from verified native user events."""

import hashlib
import json
from pathlib import Path

from .core import child, load, require


def verify_user_events(sessions, session, transcript, events):
    archive = child(sessions, transcript)
    require(archive.name.endswith(f"-{session}.jsonl"), "Revision feedback transcript identity changed")
    with archive.open("rb") as source:
        metadata = json.loads(source.readline(256 * 1024))
        require(metadata["type"] == "session_meta" and metadata["payload"]["id"] == session,
                "Revision feedback is bound to a different native chat")
        for event in events:
            require(type(event["offset"]) is int and event["offset"] > 0, "Invalid feedback record offset")
            source.seek(event["offset"])
            raw = source.readline(2 * 1024 * 1024 + 1)
            require(len(raw) <= 2 * 1024 * 1024 and hashlib.sha256(raw).hexdigest() == event["sha256"],
                    "Original feedback evidence changed or is oversized")
            record = json.loads(raw)
            message = record["payload"]
            require(record["type"] == "response_item" and message["type"] == "message" and message["role"] == "user",
                    "Revision feedback must come from the original user")
            visible_text = "\n".join(item.get("text", "") for item in message["content"])
            require(event["quote"] and event["quote"] in visible_text and record["timestamp"] == event["timestamp"],
                    "Revision feedback quote does not match the original user record")


def load_user_revision_feedback(run_dir, state_path):
    run = Path(run_dir).resolve()
    manifest = child(run, "context/user-revision-feedback.json")
    if not manifest.is_file():
        return None
    state_path = Path(state_path).resolve(strict=True)
    require(state_path.is_relative_to(run), "Revision feedback requires an original writer state")
    state = load(state_path)
    raw_manifest = manifest.read_bytes()
    require(len(raw_manifest) <= 64 * 1024, "Revision feedback manifest is oversized")
    feedback = json.loads(raw_manifest)
    require(state["run_id"] == run.name == feedback["run_id"] and state["brand"] == feedback["brand"],
            "Revision feedback belongs to a different task")
    request = feedback["research_request"]
    require(state["research_request"] == request, "Revision feedback belongs to a different article request")
    require(hashlib.sha256(child(run, request["path"]).read_bytes()).hexdigest() == request["sha256"],
            "Original article request changed")
    events = feedback["events"]
    require(isinstance(events, list) and 1 <= len(events) <= 20, "Revision feedback inventory is invalid")
    sessions = Path.home() / ".codex" / "sessions"
    verify_user_events(sessions, feedback["session_id"], feedback["transcript"], events)
    related = feedback.get("related_review")
    if related is not None:
        artifact = child(run, related["delivered_artifact"]["path"])
        require(hashlib.sha256(artifact.read_bytes()).hexdigest() == related["delivered_artifact"]["sha256"],
                "Cross-chat feedback no longer matches its delivered artifact")
        verify_user_events(sessions, related["session_id"], related["transcript"], [related["event"]])
    return {
        "status": "SOURCE_VERIFIED",
        "path": manifest.relative_to(run).as_posix(),
        "sha256": hashlib.sha256(raw_manifest).hexdigest(),
        "source_count": len(events) + int(related is not None),
        "requirements": feedback["requirements"],
        "authority": "CURRENT_RUN_REVISION_FEEDBACK",
    }
