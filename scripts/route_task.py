"""Deterministic route planner for the unified manufacturing content project."""

from __future__ import annotations

import argparse
from functools import partial
import hashlib
import json
from pathlib import Path
import sys
from topic_opportunity import next_step, persist_run, UPSTREAM
from blog_stage_notices import BlogStageNotices


PRODUCTION = ["plan", "info", "audit", "b2b-image", "wordpress-image-metadata", "final-output"]
FULL = UPSTREAM + PRODUCTION


def route(
    entry: str,
    mode: str,
    detected: str,
    audit_defect: str = "none",
    wechat_reference: bool = False,
    plan_gate: str = "pass",
    opportunity_state: dict | None = None,
    run_dir: Path | None = None,
) -> list[str]:
    def auxiliary(stages: list[str]) -> list[str]:
        if wechat_reference and mode not in {"standalone_image", "performance_review"}:
            return ["wechat-research", *stages]
        return stages

    if mode == "standalone_image":
        return ["b2b-image"]
    if opportunity_state is not None:
        return next_step(opportunity_state, run_dir or Path.cwd())["stages"]
    if mode == "performance_review" or detected == "published_article":
        return ["performance-review"]
    if detected == "none" and mode != "phase_only":
        return auxiliary(["market-data", "TOPIC_RESEARCH_REQUIRED"])
    if detected == "topic" and mode != "phase_only":
        return auxiliary(["topic-opportunity", "TOPIC_RESEARCH_REQUIRED"])
    if detected == "approved_topic" and mode != "phase_only":
        return ["cta-decision", "WAITING_FOR_CTA_APPROVAL"]
    if mode == "phase_only":
        mapping = {"article": "audit", "canonical": "plan"}
        return auxiliary([mapping.get(entry, entry)])

    starts = {
        "none": 0,
        "topic": 0,
        "plan_brief": 1,
        "article": 2,
        "audited_article": 3,
        "article_with_assets": 4,
        "article_with_metadata": 5,
    }
    start = starts[detected]
    stages = PRODUCTION[start:]
    if detected == "article" and audit_defect == "info":
        stages = ["audit", "info", "audit", "b2b-image", "wordpress-image-metadata", "final-output"]
    elif detected == "article" and audit_defect == "plan":
        stages = ["audit", "plan", "info", "audit", "b2b-image", "wordpress-image-metadata", "final-output"]
    elif detected == "article" and audit_defect == "user":
        stages = ["audit", "BLOCKED"]
    if "plan" in stages and plan_gate != "pass":
        plan_index = stages.index("plan")
        terminals = {
            "intent_approval_required": "WAITING_FOR_INTENT_APPROVAL",
            "browser_verification_required": "WAITING_FOR_USER_BROWSER_VERIFICATION",
            "tool_permission_required": "WAITING_FOR_TOOL_PERMISSION",
            "best_effort_approval_required": "WAITING_FOR_USER_BROWSER_VERIFICATION",
        }
        terminal = terminals.get(plan_gate, "BLOCKED")
        stages = [*stages[:plan_index + 1], terminal]
    return auxiliary(stages)


def legacy_writer_step(args, evaluate):
    from contextlib import nullcontext
    from reference_engine.core import atomic, load, require
    from reference_engine.writer_memory import CHECKPOINT, checkpoint_lock

    checkpoint_path = args.run_dir / CHECKPOINT
    if args.persist:
        args.run_dir.mkdir(parents=True, exist_ok=True)
    with checkpoint_lock(args.run_dir) if args.persist else nullcontext():
        if args.persist and checkpoint_path.is_file():
            require('memory' not in load(checkpoint_path),
                    'managed writer checkpoint requires --managed-memory for persisted updates')
        state = load(args.writer_state)
        if args.wechat_reference:
            state['wechat_reference'] = True
            if args.persist:
                atomic(args.writer_state, state)
        result = evaluate(state, args.run_dir)
        if args.persist:
            plan = result.get('detail', {}).get('performance_checkpoint_plan')
            if plan:
                from reference_engine.performance_review import persist_checkpoints
                persist_checkpoints(args.run_dir, plan)
            # Keep the authoritative writer state in its source file.
            atomic(checkpoint_path, {
                'state_path': str(args.writer_state.resolve()),
                'state_sha256': hashlib.sha256(args.writer_state.read_bytes()).hexdigest(),
                'result': result,
            })
    return result


def read_revision_feedback(run_dir, state_path):
    """Return exact local user corrections alongside the ordinary writer result."""
    from reference_engine.editorial_feedback import load_user_revision_feedback
    return load_user_revision_feedback(run_dir, state_path)


def enrolled_route(config, mode):
    enrollment = config['run_enrollment']
    if enrollment is not None and enrollment['mode'] != mode:
        raise ValueError('managed Blog enrollment does not authorize this route')
    return enrollment


def prepare_local_run_context(args, result):
    """Use the same scoped, read-only preparation for all persisted writer entry points."""
    if (not args.persist or result.get("terminal_state") != "PHASE_READY"
            or result.get("current_stage") not in {
                "plan", "reference-profile-audit", "reader-orientation", "info", "audit",
                "b2b-image", "wordpress-image-metadata", "final-output",
            }
            or not args.run_dir.resolve().is_relative_to(Path(__file__).resolve().parents[1] / "runs")):
        return
    from reference_engine.core import atomic
    root = Path(__file__).resolve().parents[1]
    supervision_root = root.parent / "文章规划提示词-Plan/XMAKE-PlasticHubs-SEO-Blueprint"
    sys.path.insert(0, str(supervision_root))
    try:
        from supervision.blog_context_coverage import prepare_current_blog_context
        prepared = prepare_current_blog_context(root, args.run_dir.resolve().name)
        detailed = prepared["candidate_context_preparation"]
        target = args.run_dir / "context/local-context-preparation.json"
        atomic(target, prepared)
        result["shared_context_preparation"] = {
            "status": "PREPARED_READ_ONLY",
            "receipt": str(target.resolve()),
            "coverage_receipt_sha256": detailed["coverage_receipt_sha256"],
            "modules": detailed["modules"],
            "consumption_attested": False,
        }
    except (ImportError, OSError, TypeError, ValueError, KeyError, RuntimeError) as error:
        result["shared_context_preparation"] = {
            "status": "BLOCKED_CONTEXT_PREPARATION",
            "reason": str(error),
            "repair": "Recover the current run's original artifact and task-envelope hashes, then rerun this Router entry.",
        }
        print("[SUPERVISION] 当前上下文未证实。按原任务和产物哈希恢复后重跑本入口。\n"
              "Context remains unverified. Recover the original task and artifact hashes and rerun this entry.",
              file=sys.stderr, flush=True)
    finally:
        sys.path.remove(str(supervision_root))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entry", choices=["canonical", "plan", "info", "audit", "b2b-image", "wordpress-image-metadata", "final-output", "performance-review", "article"], default="canonical")
    parser.add_argument("--mode", choices=["full_pipeline", "discovery_only", "phase_only", "standalone_image", "performance_review"], default="full_pipeline")
    parser.add_argument("--detected", choices=["none", "topic", "approved_topic", "plan_brief", "article", "audited_article", "article_with_assets", "article_with_metadata", "published_article"], default="none")
    parser.add_argument("--state", type=Path, help="Versioned opportunity run state; checks real artifact dependencies")
    parser.add_argument("--writer-state", type=Path, help="v9 writer subroute state; validates v8 upstream first")
    parser.add_argument("--run-dir", type=Path)
    parser.add_argument("--persist", action="store_true")
    parser.add_argument("--managed-memory", action="store_true", help="Use the project's memory integration for a versioned Blog run")
    parser.add_argument("--expected-writer-checkpoint", help="Current writer checkpoint SHA-256 for a managed persisted update")
    parser.add_argument("--resume-writer-memory", action="store_true", help="Resume only the writer checkpoint's pending archive events")
    parser.add_argument("--audit-defect", choices=["none", "info", "plan", "user"], default="none")
    parser.add_argument(
        "--plan-gate",
        choices=[
            "pass", "intent_approval_required", "browser_verification_required",
            "tool_permission_required", "best_effort_approval_required", "blocked",
        ],
        default="pass",
    )
    parser.add_argument("--wechat-reference", action="store_true")
    args = parser.parse_args()
    if args.resume_writer_memory:
        if not (args.run_dir and args.expected_writer_checkpoint) or any(
            (args.state, args.writer_state, args.persist, args.managed_memory, args.wechat_reference)
        ):
            parser.error('--resume-writer-memory requires --run-dir and --expected-writer-checkpoint only')
        from reference_engine.writer_memory import load_config_and_memory, resume_writer_memory
        try:
            config, memory = load_config_and_memory(args.run_dir)
            result = resume_writer_memory(
                memory, args.run_dir, args.expected_writer_checkpoint,
                package_enrollment=enrolled_route(config, 'accepted_package'),
            )
        except (ImportError, OSError, ValueError, KeyError, RuntimeError) as exc:
            result = {'terminal_state': 'BLOCKED_MEMORY_RECOVERY', 'detail': {'error': str(exc)}}
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result['terminal_state'] == 'MEMORY_RESUME_COMPLETED' else 2
    if args.expected_writer_checkpoint and not (args.managed_memory and args.writer_state and args.persist):
        parser.error('--expected-writer-checkpoint requires --managed-memory, --writer-state and --persist')
    if args.managed_memory and not (args.writer_state or args.state):
        parser.error('--managed-memory requires --writer-state or --state')
    if args.managed_memory and args.wechat_reference:
        parser.error('managed routes require the actual WeChat decision in a versioned state')
    if args.writer_state:
        if args.state or not args.run_dir:
            parser.error('--writer-state requires --run-dir and cannot be combined with --state')
        from reference_engine.routing import next_writer_step
        try:
            revision_feedback = read_revision_feedback(args.run_dir, args.writer_state)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print(json.dumps({"terminal_state": "BLOCKED_USER_REVISION_FEEDBACK",
                              "detail": {"error": str(exc)}}, ensure_ascii=False, indent=2))
            return 2
        notices = BlogStageNotices.from_router(args, args.writer_state)
        evaluate = notices.writer(next_writer_step) if notices is not None else next_writer_step
        if args.managed_memory:
            from reference_engine.writer_memory import load_config_and_memory, managed_writer_step
            try:
                config, memory = load_config_and_memory(args.run_dir)
                result = managed_writer_step(
                    memory, args.writer_state, args.run_dir, evaluate, persist=args.persist,
                    expected_checkpoint=args.expected_writer_checkpoint,
                    native_capture=config.get('native_capture_verified') is True,
                    package_enrollment=enrolled_route(config, 'accepted_package'),
                )
            except (ImportError, OSError, ValueError, KeyError, RuntimeError) as exc:
                result = {'terminal_state': 'BLOCKED_MEMORY_PREPARATION', 'detail': {'error': str(exc)}}
            if notices is not None:
                notices.finish(result)
            if revision_feedback is not None:
                result["user_revision_feedback"] = revision_feedback
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if result['terminal_state'] in {'PHASE_READY', 'PHASE_COMPLETED', 'COMPLETED'} else 2
        try:
            result = legacy_writer_step(args, evaluate)
        except (OSError, ValueError) as exc:
            result = {'terminal_state': 'BLOCKED', 'detail': {'error': str(exc)}}
        prepare_local_run_context(args, result)
        if revision_feedback is not None:
            result["user_revision_feedback"] = revision_feedback
        if notices is not None:
            notices.finish(result)
            context = result.get("shared_context_preparation", {})
            if context.get("status") == "PREPARED_READ_ONLY":
                proof = context["coverage_receipt_sha256"]
                notices.event("STEP_COMPLETED", "shared-context-recovery", "LOCAL_CONTEXT_PREPARATION_VERIFIED",
                              revision=proof, evidence="sha256:" + proof)
            elif context.get("status") == "BLOCKED_CONTEXT_PREPARATION":
                notices.event("STEP_OMITTED", "shared-context-recovery", context["status"],
                    revision=hashlib.sha256(args.writer_state.read_bytes()).hexdigest(),
                    requirement="须绑定当前任务、规则和原产物。 / Bind current task, rules and original artifacts.",
                    repair="恢复同一任务的原 Router 检查点后重跑本入口。 / Recover the same task's original checkpoint and rerun this entry.")
        if result.get("shared_context_preparation", {}).get("status") == "BLOCKED_CONTEXT_PREPARATION":
            result["original_terminal_state"] = result["terminal_state"]
            result["terminal_state"] = "BLOCKED_CONTEXT_PREPARATION"
            print(json.dumps(result,ensure_ascii=False,indent=2))
            return 2
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 0 if result['terminal_state'] in {'PHASE_READY','PHASE_COMPLETED','COMPLETED'} else 2
    if args.state:
        if not args.run_dir:
            parser.error("--state requires --run-dir")
        notices = BlogStageNotices.from_router(args, args.state)
        evaluate = notices.opportunity(next_step) if notices is not None else next_step
        if args.managed_memory:
            from reference_engine.writer_memory import load_config_and_memory, managed_opportunity_step
            try:
                config, memory = load_config_and_memory(args.run_dir)
                result = managed_opportunity_step(
                    memory, args.state, args.run_dir, evaluate, partial(persist_run, state_path=args.state), persist=args.persist,
                    native_capture=config.get('native_capture_verified') is True,
                    opportunity_enrollment=enrolled_route(config, 'opportunity_prepare'),
                )
            except (ImportError, OSError, ValueError, KeyError, RuntimeError) as exc:
                result = {'terminal_state': 'BLOCKED_MEMORY_PREPARATION', 'detail': {'error': str(exc)}}
        else:
            state = json.loads(args.state.read_text(encoding="utf-8-sig"))
            result = evaluate(state, args.run_dir)
            if args.persist:
                persist_run(args.run_dir, state, result, state_path=args.state)
        if notices is not None:
            notices.finish(result)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 0 if result["terminal_state"] in {"PHASE_READY","PHASE_COMPLETED"} else 2
    print(json.dumps({"entry": args.entry, "mode": args.mode, "detected": args.detected, "wechat_reference": args.wechat_reference, "plan_gate": args.plan_gate, "stages": route(args.entry, args.mode, args.detected, args.audit_defect, args.wechat_reference, args.plan_gate)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
