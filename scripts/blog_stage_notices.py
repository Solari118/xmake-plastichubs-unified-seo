"""Observe persisted Blog transitions without changing the original Router result."""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta
from pathlib import Path
import subprocess
import sys
from uuid import UUID

from reference_engine.core import atomic, child, digest
from reference_engine.writer_memory import route_brand


ROOT = Path(__file__).resolve().parents[1]
REPORTER = ROOT.parent / "文章规划提示词-Plan/XMAKE-PlasticHubs-SEO-Blueprint/supervision/stage_events.py"
ROUTER = "scripts/route_task.py"
READER_FINALIZER = "scripts/finalize_reader_delivery.py"

OPPORTUNITY_PROOFS = {
    "market-data": ("data",),
    "funnel-diagnosis": ("funnel",),
    "funnel-approval": ("funnel", "funnel_approval"),
    "topic-opportunity": ("candidate",),
    "topic-audit": ("candidate", "audit"),
    "topic-approval": ("candidate", "adopted_input", "topic_approval"),
    "cta-decision": ("cta", "cta_approval"),
}

WRITER_MIDDLE_STAGES = {
    "reference-profile-audit", "reader-orientation", "info", "audit", "b2b-image",
    "wordpress-image-metadata", "final-output",
}

REPAIRS = {
    "topic-approval": ("条件批准必须绑定用户原条件及当前查重证据。 / Conditional approval requires the original user condition and current duplicate-check evidence.",
                       "恢复同一候选词的条件和三份原查重凭据，复跑原选题门禁。 / Restore the same candidate's condition and three original duplicate-check receipts, then rerun the original topic gate."),
    "wechat-research": ("补齐已明确要求的微信资料和独立技术核对。 / Complete the approved WeChat evidence and independent technical checks.",
                        "绑定指定来源、采集、分析和处置，复跑 Blog Router。 / Bind the exact source, capture, analysis and disposition, then rerun the Blog Router."),
    "reference-profile-audit": ("选定参考须有当前独立评审及宿主完成记录。 / Each selected reference needs current independent review and host completion.",
                                "附当前参考画像、独立评审和宿主原结果，复跑 Blog Router。 / Attach the current profile, review and raw host result, then rerun the Blog Router."),
    "audit": ("当前稿须有独立审稿、写法应用和规则证据。 / The current article requires independent review, application and rule evidence.",
              "补当前稿绑定的审稿或执行证据，复跑原 Audit。 / Attach the missing article-bound review or execution evidence, then rerun the original Audit."),
    "topic-audit": ("修改 Agent 推荐的主题须有当前候选审计。 / A revised agent-selected topic requires a current audit.",
                    "附所选关键词审计，保留已批准范围，复跑 Blog Router。 / Attach the keyword audit, retain the approvals and rerun the Blog Router."),
    "topic-opportunity": ("申请核心词确认前须核对当前候选的 Semrush 原始数据。 / Exact candidate Semrush evidence is required before keyword confirmation.",
                          "退回选题研究。补齐候选词在同一目标市场的搜索量、难度和来源回执，复跑原 Blog Router。 / Return to topic research, capture volume, difficulty and source proof for the exact candidate in the target market, then rerun the original Blog Router."),
    "reader-package": ("当前交付包须绑定原文件、Word 逐页及 FAQ 证据。 / The package requires the original bound file, Word and FAQ evidence.",
                       "补齐交付文件、回执或页面证据，复跑 finalize_reader_delivery.py。 / Restore the missing package, receipt or page evidence and rerun finalize_reader_delivery.py."),
}


def observer_unavailable():
    print("[SUPERVISION] Blog 监督事件未验证，原 Router 状态保留。\n"
          "Blog supervision event unverified. The original Router state is retained.",
          file=sys.stderr, flush=True)


def emit(event):
    """Use the shared observer process; any reporter failure leaves the gate output alone."""
    try:
        proc = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(REPORTER), "--surface", "blog"],
            input=json.dumps(event, ensure_ascii=True).encode("ascii"), capture_output=True,
            timeout=8, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        report = json.loads(proc.stdout)
        if not isinstance(report, dict) or report.get("authority") != "OBSERVATION_ONLY":
            raise ValueError("unverified observer result")
        if proc.returncode != 0 and report.get("status") != "NOT_VERIFIED":
            raise ValueError("supervision observer failed")
        if report.get("notify"):
            print("[SUPERVISION] " + report["message"], file=sys.stderr, flush=True)
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError):
        observer_unavailable()


def confirmed_omission(step, status, detail):
    if step == "topic-opportunity" and detail.get("error") == "TOPIC_KEYWORD_DATA_REQUIRED_BEFORE_APPROVAL":
        return step
    if step == "topic-approval" and detail.get("conditional_topic_proof") == "UNVERIFIED":
        return step
    if status not in {"BLOCKED", "REVISION_REQUIRED", "TOPIC_RESEARCH_REQUIRED"}:
        return None
    error = detail.get("error", "")
    if not isinstance(error, str):
        return None
    if error in {"BLOG_T0_ENGLISH_BODY_WORD_COUNT_SHORT", "BLOG_T0_ENGLISH_BODY_WORD_COUNT_INVALID"}:
        return step if step == "reader-package" else "info"
    if error.startswith("RESEARCH_") and ("MISSING" in error or "NEEDS_RECONCILIATION" in error):
        return "wechat-research" if "WECHAT" in error else "approved-research"
    if step == "topic-audit" and "requires current candidate audit" in error:
        return step
    if error == "file-backed independent review and rule/keyword evidence required":
        return "audit"
    if any(marker in error for marker in (
        "missing evidence file:", "file evidence path/hash required", "[Errno 2]", "[WinError 2]"
    )):
        return step
    if step == "reader-package" and (
        error.startswith("READER_PACKAGE_REQUIRED:") or "evidence missing" in error
        or "needs current visual evidence" in error or "needs rendered evidence" in error
        or "needs all five current deliverable proofs" in error
    ):
        return step
    return None


def _read_checkpoint(run, name):
    path = child(run, name)
    if not path.is_file() or path.stat().st_size > 32_000_000:
        return None, None
    contents = path.read_bytes()
    return json.loads(contents.decode("utf-8-sig")), digest(contents)


def _active_native_turn(session):
    """Resolve the current root turn from the exact native session transcript."""
    identifier = UUID(session)
    if identifier.version != 7:
        return None
    started = datetime.fromtimestamp((identifier.int >> 80) / 1000)
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "sessions"
    paths = [path for offset in (-1, 0, 1)
             for path in (home / (started + timedelta(days=offset)).strftime("%Y/%m/%d")).glob(f"rollout-*-{session}.jsonl")]
    if len(paths) != 1:
        return None
    with paths[0].open("rb") as stream:
        meta = json.loads(stream.readline(1024 * 1024))
        if meta.get("type") != "session_meta" or meta.get("payload", {}).get("id") != session:
            return None
        size = stream.seek(0, os.SEEK_END)
        offset = max(0, size - 24 * 1024 * 1024)
        stream.seek(offset)
        if offset:
            stream.readline()
        tail = stream.read(24 * 1024 * 1024)
    for line in reversed(tail.splitlines()):
        if b"task_started" not in line and b"task_complete" not in line and b"turn_aborted" not in line:
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        payload = event.get("payload", {})
        turn = payload.get("turn_id")
        if event.get("type") != "event_msg" or not turn or payload.get("root_turn_id") != turn:
            continue
        if payload.get("type") in {"task_started", "task_complete", "turn_aborted"}:
            return turn if payload["type"] == "task_started" and str(UUID(turn)) == turn else None
    return None


def _writer_resume(run, state_path, state, state_sha, args):
    from reference_engine.writer_memory import CHECKPOINT, PROJECT, valid_hash
    checkpoint, checkpoint_sha = _read_checkpoint(run, CHECKPOINT)
    if not isinstance(checkpoint, dict) or Path(checkpoint["state_path"]).resolve() != state_path:
        return None
    saved_state = checkpoint.get("state_sha256")
    if not valid_hash(saved_state):
        return None
    memory = checkpoint.get("memory")
    if args.managed_memory:
        if checkpoint_sha != args.expected_writer_checkpoint or not isinstance(memory, dict):
            return None
        if memory.get("scope") != {"project": PROJECT, "brand": state.get("brand"), "task": state["run_id"]}:
            return None
    elif memory is not None:
        return None
    elif saved_state != state_sha and run.relative_to(ROOT / "runs").parts[0] != state["run_id"]:
        return None
    result = checkpoint["result"]
    stage, status = result.get("current_stage"), result.get("terminal_state")
    if status == "COMPLETED" and saved_state == state_sha:
        return None
    if stage not in WRITER_MIDDLE_STAGES and not _has_accepted_prefix(result):
        if not (stage == "plan" and status == "PHASE_READY"
                and result.get("detail", {}).get("writer_contract_version") == "9.0.0"):
            return None
    return stage, status, checkpoint_sha


def _has_accepted_prefix(result):
    stages = result.get("stages")
    return isinstance(stages, list) and any(stage in OPPORTUNITY_PROOFS for stage in stages[:-1])


def _opportunity_resume(run, run_id):
    from topic_opportunity import digest as event_digest
    ledger, checkpoint_sha = _read_checkpoint(run, "decision-ledger.json")
    if not isinstance(ledger, dict) or ledger.get("run_id") != run_id:
        return None
    result = ledger["current"]
    if not _has_accepted_prefix(result):
        return None
    for event in reversed(ledger["events"]):
        if event.get("run_id") != run_id or event.get("result") != result:
            continue
        claimed = event_digest({k: event[k] for k in ("state_hash", "result", "run_id")})
        if event.get("event_id") != claimed:
            continue
        stored, _ = _read_checkpoint(run, f"decision-events/{claimed}.json")
        if stored == event:
            return result["current_stage"], result["terminal_state"], checkpoint_sha
    return None


class BlogStageNotices:
    def __init__(self, run_id, source, *, brand=None):
        self.run_id = run_id
        self.source = source
        self.brand = brand if brand in ("XMAKE", "PlasticHubs") else None
        self.accepted = {}
        self.state = {}
        self.run = None
        self.checkpoint_name = None
        self.state_path = None

    @classmethod
    def from_router(cls, args, state_path):
        if not args.persist:
            return None
        try:
            run = args.run_dir.resolve()
            if not run.is_relative_to(ROOT / "runs") or not state_path.resolve().is_relative_to(run):
                return None
            state_path = state_path.resolve()
            if state_path.stat().st_size > 32_000_000:
                return None
            raw = state_path.read_bytes()
            state = json.loads(raw.decode("utf-8-sig"))
            run_id = state.get("run_id")
            if not isinstance(run_id, str) or not run_id.strip() or len(run_id) > 160 or not run_id.isprintable():
                return None
            notice = cls(run_id, ROUTER, brand=route_brand(state))
            notice.run = run
            notice.state_path = state_path
            notice.checkpoint_name = "writer-route-checkpoint.json" if args.writer_state is not None else "decision-ledger.json"
        except (OSError, TypeError, AttributeError, ValueError):
            return None
        state_sha = digest(raw)
        try:
            resume = (_writer_resume(run, state_path, state, state_sha, args) if args.writer_state is not None
                      else _opportunity_resume(run, run_id))
        except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError):
            resume = None
        if resume and all(isinstance(part, str) and part for part in resume):
            notice.resume(*resume, state_sha)
        else:
            notice.start()
        return notice

    @classmethod
    def for_reader_package(cls, run_dir, receipt_path):
        try:
            run = run_dir.resolve()
            relative = run.relative_to(ROOT / "runs")
            if not receipt_path.resolve().is_relative_to(run) or not relative.parts:
                return None
            return cls(relative.parts[0], READER_FINALIZER)
        except (OSError, ValueError):
            return None

    def event(self, kind, step, state, **fields):
        if self.brand and kind != "TASK_STARTED":
            fields["brand"] = self.brand
        emit({"run_id": self.run_id, "source": self.source, "kind": kind,
              "step": step, "state": state, **fields})

    def start(self):
        self.event("TASK_STARTED", "task", "ORIGINAL_BLOG_ROUTER_ENTERED")

    def resume(self, step, state, checkpoint_sha, state_sha):
        self.event("TASK_RESUMED", step, state, evidence=f"sha256:{checkpoint_sha}",
                   revision=digest({"checkpoint": checkpoint_sha, "requested_state": state_sha}))

    def __call__(self, step, state, *proof):
        try:
            self.accepted[step] = (state, digest(proof))
        except (ValueError, TypeError):
            observer_unavailable()

    def upstream(self, state, result):
        for step in result.get("stages", ())[:-1]:
            keys = OPPORTUNITY_PROOFS.get(step)
            if keys:
                requirements = (state.get("data") or {}).get("decision_requirements", {})
                label = ("MARKET_DATA_PRELIMINARY_ONLY" if step == "market-data" and
                         requirements.get("production_readiness") is False else "ORIGINAL_UPSTREAM_CHECK_PASSED")
                self(step, label, *(state.get(k) for k in keys))

    def publish_topic_checkpoint(self, result):
        """Expose only the original persisted current result to the native approval guard."""
        session = os.environ.get("CODEX_THREAD_ID")
        local = os.environ.get("LOCALAPPDATA")
        if self.run is None or self.run.name != self.run_id or not session or not local:
            return
        try:
            if str(UUID(session)) != session:
                return
            turn = _active_native_turn(session)
            if not turn:
                return
            checkpoint, checkpoint_sha = _read_checkpoint(self.run, self.checkpoint_name)
            current = (checkpoint or {}).get("result" if self.checkpoint_name == "writer-route-checkpoint.json"
                                             else "current")
            if not isinstance(current, dict) or any(current.get(field) != result.get(field) for field in
                                                    ("current_stage", "terminal_state", "detail")):
                return
            topic = current.get("detail", {}).get("topic_choice_receipt", {})
            directory = Path(local) / "AgentIntegration/blog-topic-approval"
            state_raw = self.state_path.read_bytes()
            if json.loads(state_raw.decode("utf-8-sig")) != self.state:
                return
            atomic(directory / (session + ".json"), {
                "session_id": session, "turn_id": turn, "run_id": self.run_id, "root": str(self.run),
                "checkpoint": {"path": self.checkpoint_name, "sha256": checkpoint_sha},
                "state": {"path": self.state_path.relative_to(self.run).as_posix(), "sha256": digest(state_raw)},
                "terminal_state": current["terminal_state"],
                "approval_subject_sha256": topic.get("subject_hash"),
            })
        except (OSError, ValueError, TypeError, AttributeError, KeyError):
            observer_unavailable()

    def assets(self, root, state):
        try:
            inventory = child(root, state["image_manifest"]).read_bytes()
            metadata = child(root, state["metadata_manifest"]).read_bytes()
        except (OSError, ValueError):
            observer_unavailable()
            return
        self("b2b-image", "IMAGE_INVENTORY_AND_QA_ACCEPTED", digest(inventory))
        self("wordpress-image-metadata", "IMAGE_METADATA_ACCEPTED", digest(inventory), digest(metadata))

    def writer(self, evaluate):
        def check(state, root):
            self.state, self.accepted = state, {}
            return evaluate(state, root, observe=self)
        return check

    def opportunity(self, evaluate):
        def check(state, root):
            self.state, self.accepted = state, {}
            result = evaluate(state, root)
            self.upstream(state, result)
            return result
        return check

    def finish(self, result):
        step, status = result.get("current_stage"), result["terminal_state"]
        if not step:
            # A failure outside the original result cannot substantiate a commit.
            return
        self.publish_topic_checkpoint(result)
        detail = result.get("detail", {})
        try:
            state_revision = digest(self.state)
        except (ValueError, TypeError):
            observer_unavailable()
            return
        for accepted, (state, revision) in self.accepted.items():
            self.event("STEP_COMPLETED", accepted, state, revision=revision)
        if status in {"COMPLETED", "PHASE_COMPLETED"}:
            scope = detail.get("scope")
            label = f"ORIGINAL_ROUTER_COMPLETED_{scope}" if scope in {"PACKAGE", "LIVE"} else status
            self.event("STEP_COMPLETED", step, label, revision=state_revision)
        elif status != "PHASE_READY":
            self.unresolved(step, status, detail, state_revision)

    def unresolved(self, step, status, detail, revision):
        omitted = confirmed_omission(step, status, detail)
        if omitted == "approved-research" and self.state.get("wechat_reference") is True:
            omitted = "wechat-research"
        fields = {}
        if omitted:
            requirement, repair = REPAIRS.get(omitted, (
                "原阶段需要当前文件证据。 / The original stage requires current file-backed inputs.",
                "补齐缺失证据，走既有入口重测本阶段。 / Restore the missing evidence and rerun this stage through the existing route.",
            ))
            count = detail.get("word_count")
            if detail.get("error") == "BLOG_T0_ENGLISH_BODY_WORD_COUNT_SHORT" and isinstance(count, dict):
                actual, minimum = count.get("english_body_words"), count.get("minimum_english_body_words")
                requirement = (f"英文正文实测 {actual} 词，最低 {minimum} 词。 / "
                               f"The English body has {actual} words and requires at least {minimum}.")
                repair = ("退回 Info 补足正文，沿原 Router 重新运行审核。 / "
                          "Expand the body in Info and rerun the original Router before review.")
            fields = {"requirement": requirement, "repair": repair}
        self.event("STEP_OMITTED" if omitted else "STEP_WAITING", omitted or step,
                   status, revision=revision, **fields)

    def reader_package_result(self, result):
        if result["status"] == "PASS":
            self.event("STEP_COMPLETED", "reader-package", "WORD_READER_PACKAGE_ACCEPTED",
                       revision=result["archive_sha256"])
        else:
            self.unresolved("reader-package", result["status"], result, digest(result))
