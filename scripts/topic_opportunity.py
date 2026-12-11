"""Evidence-backed opportunity arithmetic, audit gates and resumable local routing.

Research and semantic judgments belong to the declared specialist skills. This
module verifies their file-backed artifacts; it never manufactures market data.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "config/topic-opportunity-scoring.json").read_text(encoding="utf-8"))
SOURCES = json.loads((ROOT / "config/seo-market-data.json").read_text(encoding="utf-8"))
PRODUCTION = ["plan", "info", "audit", "b2b-image", "wordpress-image-metadata", "final-output"]
UPSTREAM = ["market-data", "funnel-diagnosis", "funnel-approval", "topic-opportunity", "topic-audit", "topic-approval", "cta-decision"]


def digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def number(value: Any, maximum: float = 100) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and 0 <= value <= maximum


def stamp(value: str) -> datetime:
    date = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if date.tzinfo is None:
        raise ValueError("timestamp requires timezone")
    return date.astimezone(timezone.utc)


def reference_error(ref: dict, root: Path) -> str | None:
    """Evidence paths are relative to the run. No secret/out-of-run file reads."""
    if not isinstance(ref, dict) or not ref.get("path") or not ref.get("sha256"):
        return "missing evidence reference/hash"
    path = (root / ref["path"]).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        return "evidence path missing or outside run"
    if hashlib.sha256(path.read_bytes()).hexdigest() != ref["sha256"]:
        return "evidence hash mismatch"
    return None


def approval_valid(approval: dict | None, kind: str, subject: Any) -> bool:
    try:
        if stamp(approval.get("timestamp", "")) > datetime.now(timezone.utc):
            return False
    except (AttributeError, TypeError, ValueError):
        return False
    return bool(isinstance(approval, dict)
        and approval.get("kind") == kind
        and approval.get("decision") in {"APPROVED", "OVERRIDE"}
        and approval.get("actor") == "user"
        and approval.get("user_statement", "").strip()
        and approval.get("timestamp")
        and approval.get("subject_hash") == digest(subject))


def _conditional_topic_approval(approval: dict | None) -> bool:
    return isinstance(approval, dict) and ("conditional_resolution" in approval or "annotation" in approval)


def _topic_approval_valid(approval: dict | None, subject: dict, root: Path) -> bool:
    if not approval_valid(approval, "topic", subject):
        return False
    if not _conditional_topic_approval(approval):
        return True
    try:
        resolution_ref, annotation_ref = approval["conditional_resolution"], approval["annotation"]
        if any(reference_error(ref, root) for ref in (resolution_ref, annotation_ref)):
            return False
        resolution, annotation = (load(root / ref["path"]) for ref in (resolution_ref, annotation_ref))
        scans = [resolution[key] for key in ("public_article_scan", "local_manuscript_scan", "archived_site_and_planning_check")]
        subject_hash = approval["subject_hash"]
        return (resolution["condition_result"] == "SATISFIED_WITHIN_CHECKED_BRAND_SCOPE"
                and resolution["annotation"] == annotation_ref and resolution["subject_hash"] == subject_hash
                and resolution["run_id"] == annotation["run_id"] == subject["run_id"]
                and annotation["brand"] == subject["brand"]
                and annotation["candidate_subject_hash"] == subject_hash
                and annotation["source_ref"] == approval["source_ref"]
                and annotation["user_statement"] == approval["user_statement"]
                and stamp(annotation["recorded_at"]) <= stamp(resolution["recorded_at"]) == stamp(approval["timestamp"])
                and len({ref["sha256"] for ref in scans}) == len(scans)
                and not any(reference_error(ref, root) for ref in scans))
    except (OSError, AttributeError, KeyError, TypeError, ValueError):
        return False


def weighted(factors: dict, weights: dict) -> dict:
    if sum(weights.values()) != 100:
        raise ValueError("weights must total 100")
    errors, missing = [], []
    low, high = 0.0, 0.0
    for key, weight in weights.items():
        factor = factors.get(key, {})
        value = factor.get("value") if isinstance(factor, dict) else None
        if value is None:
            missing.append(key)
            high += weight
            if not isinstance(factor, dict) or not factor.get("reason"):
                errors.append(f"{key}: unknown needs reason")
        elif not number(value) or value not in CONFIG["anchors"]:
            errors.append(f"{key}: invalid anchored score")
            high += weight
        else:
            if not factor.get("reason") or not factor.get("evidence_ids"):
                errors.append(f"{key}: rating needs reason and evidence")
            low += weight * value / 100
            high += weight * value / 100
    return {"score": round(low, 4) if not missing and not errors else None,
            "range": [round(low, 4), round(high, 4)], "missing": missing, "errors": errors}


def confidence(dimensions: dict) -> dict:
    names = CONFIG["confidence_dimensions"]
    return weighted(dimensions, {key: 100 / len(names) for key in names})


def tier(score: float | None, certainty: float | None) -> str:
    if not number(score) or not number(certainty):
        return "UNCLASSIFIED"
    if score < 70 or certainty < 50:
        return "RED"
    return "GREEN" if score >= 80 and certainty >= 70 else "YELLOW"


def score_candidate(candidate: dict) -> dict:
    profile = candidate.get("funnel")
    if profile not in CONFIG["weights"]:
        raise ValueError("topic requires TOFU/MOFU/BOFU primary profile; MIXED is a portfolio")
    result = weighted(candidate.get("factors", {}), CONFIG["weights"][profile])
    penalty_low, penalty_high = 0.0, 0.0
    for key, maximum in CONFIG["risk_max"].items():
        row = candidate.get("risks", {}).get(key, {})
        value = row.get("value")
        if value is None:
            penalty_high += maximum
            result["missing"].append(key)
            if not row.get("reason"):
                result["errors"].append(f"{key}: unknown risk needs reason")
        elif not number(value, maximum):
            result["errors"].append(f"{key}: invalid risk penalty")
            penalty_high += maximum
        else:
            penalty_low += value
            penalty_high += value
            if not row.get("reason") or not row.get("evidence_ids"):
                result["errors"].append(f"{key}: risk needs reason and evidence")
    certainty = confidence(candidate.get("confidence", {}))
    point = max(0, result["score"] - penalty_low) if result["score"] is not None and not result["missing"] and not result["errors"] else None
    return {"config_version": CONFIG["version"], "base_score": result["score"],
            "risk_range": [penalty_low, penalty_high], "score": point,
            "range": [max(0, result["range"][0] - penalty_high), max(0, result["range"][1] - penalty_low)],
            "confidence": certainty["score"], "tier": tier(point, certainty["score"]),
            "missing": result["missing"] + certainty["missing"],
            "errors": result["errors"] + certainty["errors"]}


def data_gate(packet: dict, root: Path, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    errors, limitations, waits = [], [], []
    rows = packet.get("source_checks", [])
    by_name = {r.get("source"): r for r in rows if isinstance(r, dict)}
    if len(by_name) != len(rows):
        errors.append("duplicate/invalid source check")
    decisions = packet.get("decision_requirements", {})
    if not decisions.get("critical_sources") or not decisions.get("reason"):
        errors.append("decision requires explicit critical sources and adequacy rationale")
    for source in SOURCES["required_sources"]:
        row = by_name.get(source)
        if not row:
            errors.append(f"{source}: required source check missing")
            continue
        if row.get("access") not in {"AVAILABLE", "AUTH_REQUIRED", "UPLOAD_REQUIRED", "UNAVAILABLE"}:
            errors.append(f"{source}: invalid access state")
        if row.get("quality") not in {"CURRENT", "STALE", "SPARSE", "INCOMPLETE", "INVALID", "UNKNOWN"}:
            errors.append(f"{source}: invalid quality state")
        err = reference_error(row.get("receipt", {}), root)
        if err:
            errors.append(f"{source}: {err}")
        try:
            captured = stamp(row["captured_at"])
            age = (now - captured).total_seconds() / 86400
            if age < -0.01:
                errors.append(f"{source}: future capture")
            stale = age > SOURCES["freshness_days"][source] if source != "google_serp" else row.get("run_id") != packet.get("run_id")
        except (ValueError, KeyError, TypeError):
            errors.append(f"{source}: invalid capture timestamp")
            stale = True
        if row.get("access") != "AVAILABLE":
            if row.get("quality") == "SPARSE":
                errors.append(f"{source}: authentication/unavailability cannot mean sparse")
            subject = {"source": source, "access": row.get("access"), "run_id": packet.get("run_id"), "impact": row.get("limitation")}
            source_config = SOURCES.get("sources", {}).get(source, {})
            optional_unconfigured = (
                SOURCES.get("required_check_is_not_required_metric") is True
                and "entry" in source_config and source_config["entry"] is None
                and source not in decisions.get("critical_sources", [])
                and row.get("access") == "UNAVAILABLE"
            )
            if not optional_unconfigured and not approval_valid(row.get("downgrade"), "data_downgrade", subject):
                waits.append({"AUTH_REQUIRED":"WAITING_FOR_DATA_AUTHORIZATION", "UPLOAD_REQUIRED":"WAITING_FOR_DATA_UPLOAD"}.get(row.get("access"), "WAITING_FOR_FRESH_DATA"))
            limitations.append({"source":source, "reason":row.get("limitation", "source unavailable")})
        if row.get("access") == "AVAILABLE":
            if not row.get("available_fields") or not row.get("lineage") or not row.get("site_or_market"):
                errors.append(f"{source}: available source lacks returned fields/lineage/scope")
            if stale or row.get("quality") in {"STALE", "INVALID", "UNKNOWN", "INCOMPLETE"}:
                limitations.append({"source":source, "reason":"stale or invalid evidence"})
                if source in decisions.get("critical_sources", []):
                    waits.append("WAITING_FOR_FRESH_DATA")
    sufficient = decisions.get("first_party_sufficient") is True
    if sufficient and (not decisions.get("reason") or not decisions.get("evidence_ids")):
        errors.append("first-party sufficiency needs decision-specific evidence")
    # First-party sufficiency must cite available, non-stale source records.
    if sufficient:
        relevant = decisions.get("first_party_sources", [])
        if not relevant or any(s not in {"gsc","ga4","seogets"} or by_name.get(s, {}).get("access") != "AVAILABLE" or by_name.get(s, {}).get("quality") != "CURRENT" for s in relevant):
            errors.append("first-party sufficiency lacks current applicable source")
    return {"status":"BLOCKED" if errors else (waits[0] if waits else "PASS"),
            "route":"ROUTE_A_FIRST_PARTY_SUPPORTED" if sufficient else "ROUTE_B_MARKET_LED",
            "errors":errors, "limitations":limitations}


def validate_candidate(candidate: dict, root: Path) -> dict:
    errors = []
    required = ["id","version","producer","run_id","brand","market","topic","primary_keyword","query_cluster_id","why_now",
                "reader_task","answer_limitation","distinct_contribution","evidence_plan","responsibility",
                "claim_boundary","content_action","target_page_type","ownership_analysis","inquiry_reason",
                "lifecycle","keyword_comparison","intent_analysis","site_fit_analysis","technical_preflight"]
    for field in required:
        if not candidate.get(field):
            errors.append(f"missing {field}")
    if candidate.get("brand") not in {"XMAKE","PlasticHubs"}:
        errors.append("invalid brand")
    if candidate.get("content_action") not in {"CREATE_NEW","REFRESH_EXISTING","EXPAND_EXISTING","MERGE","DO_NOT_CREATE"}:
        errors.append("invalid content action")
    if candidate.get("content_action") in {"REFRESH_EXISTING","EXPAND_EXISTING","MERGE"} and not candidate.get("target_url"):
        errors.append("existing-page action needs target URL")
    evidence = candidate.get("evidence", {})
    for eid, ref in evidence.items():
        err = reference_error(ref, root)
        if err:
            errors.append(f"{eid}: {err}")
    used = []
    for collection in ("factors","risks","confidence"):
        for row in candidate.get(collection, {}).values():
            used.extend(row.get("evidence_ids", []))
    if not evidence or any(e not in evidence for e in used):
        errors.append("rating refers to missing evidence")
    serp = candidate.get("serp", {})
    results = serp.get("results", [])
    if len(results) != 10 or {r.get("position") for r in results} != set(range(1,11)):
        errors.append("actual organic Top10 must preserve positions 1-10")
    if any(not r.get("url") or not r.get("page_type") or not r.get("intent") for r in results):
        errors.append("SERP result missing URL/type/intent")
    if not serp.get("query") or not serp.get("captured_at") or not serp.get("evidence_id") in evidence:
        errors.append("SERP provenance missing")
    try:
        age = (datetime.now(timezone.utc) - stamp(serp.get("captured_at", ""))).total_seconds()
        if not 0 <= age <= 86400 or serp.get("query") != candidate.get("primary_keyword"):
            errors.append("SERP must be current and match the primary keyword")
    except (ValueError, TypeError):
        errors.append("invalid SERP timestamp")
    history = candidate.get("momentum", {})
    state = history.get("status")
    points = history.get("points", [])
    if state not in {"RISING","ACCELERATING","STABLE","DECLINING","SEASONAL","UNKNOWN"}:
        errors.append("invalid momentum status")
    if state in {"RISING","DECLINING","STABLE"} and len(points) < 2:
        errors.append("change needs comparable observations")
    if state == "ACCELERATING" and len(points) < 3:
        errors.append("acceleration needs two change intervals")
    if state == "SEASONAL" and not history.get("repeated_cycle_evidence"):
        errors.append("seasonality needs repeated-cycle evidence")
    if state != "UNKNOWN" and (not history.get("comparability") or not history.get("evidence_ids")):
        errors.append("trend needs comparability and evidence")
    try:
        score = score_candidate(candidate)
    except ValueError as exc:
        errors.append(str(exc))
        score = {"errors":[], "tier":"UNCLASSIFIED"}
    errors.extend(score["errors"])
    return {"hard_gate_status":"FAIL" if errors else "PASS", "errors":errors,
            "candidate_hash":digest(candidate), "scoring":score}


def audit_candidate(candidate: dict, audit: dict, root: Path) -> dict:
    result = validate_candidate(candidate, root)
    errors = result["errors"]
    if audit.get("candidate_hash") != digest(candidate):
        errors.append("audit is stale or belongs to another candidate")
    if not audit.get("reviewer") or audit.get("reviewer") == candidate.get("producer"):
        errors.append("independent reviewer required")
    for field in ("evidence_review","counterevidence","keyword_review","contribution_review","action_review"):
        if not audit.get(field):
            errors.append(f"audit missing {field}")
    if audit.get("verdict") not in {"PASS","REVISE","REJECT"}:
        errors.append("audit verdict missing")
    if audit.get("verdict") != "PASS":
        errors.append("independent semantic audit has unresolved findings")
    result["hard_gate_status"] = "FAIL" if errors else "PASS"
    return result


def funnel_report(packet: dict) -> dict:
    results = {name:weighted(packet.get("factors", {}).get(name, {}), CONFIG["funnel_weights"]) for name in ("TOFU","MOFU","BOFU")}
    errors = [e for row in results.values() for e in row["errors"]]
    for field in ("sample_scope","portfolio","supporting_evidence","counterevidence","reason","limitations"):
        if field not in packet or packet[field] is None:
            errors.append(f"funnel missing {field}")
    if packet.get("recommended") not in {"TOFU","MOFU","BOFU","MIXED"}:
        errors.append("invalid recommended funnel")
    if packet.get("recommended") == "MIXED" and (not packet.get("allocation") or sum(packet["allocation"].values()) != 100):
        errors.append("MIXED requires a 100% resource allocation")
    return {"scores":results,"errors":errors,"recommended":packet.get("recommended")}


def shortlist(candidates: list, root: Path) -> dict:
    """Bound deep research and deduplicate the same opportunity, not similar words."""
    if len(candidates) > CONFIG["max_deep_candidates"]:
        return {"errors":["deep-research candidate budget exceeded"], "shortlist":[]}
    seen, rows, errors = set(), [], []
    for candidate in candidates:
        key = tuple(candidate.get(k) for k in ("brand","market","query_cluster_id","content_action"))
        if key in seen:
            errors.append(f"duplicate opportunity: {candidate.get('id')}")
            continue
        seen.add(key)
        result = validate_candidate(candidate,root)
        row = {"id":candidate.get("id"),"candidate_hash":digest(candidate),**result}
        if candidate.get("target_page_type") == "blog":
            row["topic_preview"] = _topic_preview(candidate, include_alternatives=True)
        rows.append(row)
    rows.sort(key=lambda r:(r["hard_gate_status"] != "PASS", -(r["scoring"].get("score") if r["scoring"].get("score") is not None else -1), -(r["scoring"].get("confidence") or 0)))
    return {"errors":errors,"shortlist":rows[:CONFIG["shortlist_limit"]],"total":len(rows),"authorization":"requires independent audit and user topic decision before production"}


def _topic_preview(subject: dict, *, include_alternatives: bool = False) -> dict:
    """Project the working angle and any recorded alternatives for review."""
    ownership = subject.get("ownership_analysis")
    ownership = ownership if isinstance(ownership, dict) else {}
    owner_url = ownership.get("primary_owner_url")
    owner_status = ownership.get("status")
    if not isinstance(owner_status, str) or not owner_status:
        owner_status = "NOT_VERIFIED"
    if not owner_url:
        owner_url = ownership.get("proposed_owner") or subject.get("target_url")
        if owner_status not in {"CONFLICT", "RETIRED"}:
            owner_status = "PROPOSED" if owner_url else "NOT_VERIFIED"
    working_h1 = subject.get("working_h1")
    preview = {
        "primary_keyword": subject.get("primary_keyword"),
        "working_h1": working_h1 or subject.get("topic"),
        "h1_status": "WORKING_TITLE_PENDING_PLAN",
        "h1_source": "WORKING_H1" if working_h1 else "TOPIC_TEXT",
        "reader_background": subject.get("reader_background"),
        "reader_question": subject.get("reader_question") or subject.get("reader_task"),
        "query_owner_url": owner_url,
        "query_owner_status": owner_status,
        "content_action": subject.get("content_action"),
    }
    for field in ("reader", "reader_decision", "keyword_rationale", "working_seo_title", "opening_answer"):
        value = subject.get(field)
        if isinstance(value, str) and value.strip():
            preview[field] = value

    alternatives = subject.get("angle_options")
    if include_alternatives and isinstance(alternatives, list):
        options = [_topic_preview(option) for option in alternatives if isinstance(option, dict) and option]
        if options:
            preview["angle_options"] = options
    return preview


def _topic_choice_receipt(subject: dict, decision: str) -> dict:
    return {
        "subject_hash": digest(subject),
        "topic_decision": decision,
        **_topic_preview(subject, include_alternatives=decision not in {"APPROVED", "OVERRIDE"}),
    }


TOPIC_DATA_ERROR = "TOPIC_KEYWORD_DATA_REQUIRED_BEFORE_APPROVAL"


def _keyword_key(value: str) -> str:
    return " ".join(value.casefold().split())


def _keyword_data_hold(state: dict, candidate: dict, root: Path) -> tuple[str, dict] | None:
    """Keep source screening separate from approval of an exact SEO keyword."""
    packet = state.get("data") or {}
    requirements = packet.get("decision_requirements", {})
    obligations = state.get("research_obligations", [])
    request_ref = state.get("research_request")
    if request_ref and reference_error(request_ref, root) is None:
        request = load(root / request_ref["path"])
        obligations = [*obligations, *request.get("research_obligations", [])]
    explicit = any(row.get("source", "").strip().casefold() == "semrush" for row in obligations)
    selected_by_agent = not state.get("adopted_input") or bool(state.get("keyword_revision")) or (
        state.get("adoption_origin") == "AGENT_RESEARCH")
    if (candidate.get("target_page_type") not in {None, "blog"}
            or state.get("mode") == "discovery_only"
            or not (explicit or selected_by_agent and requirements)):
        return None
    keyword = candidate.get("primary_keyword", "")
    detail = {"error": TOPIC_DATA_ERROR, "source": "semrush", "keyword": keyword,
              "decision_scope": "current candidate keyword"}
    semrush = next((row for row in packet.get("source_checks", ()) if row.get("source") == "semrush"), {})
    access_waits = {"AUTH_REQUIRED": "WAITING_FOR_DATA_AUTHORIZATION", "UPLOAD_REQUIRED": "WAITING_FOR_DATA_UPLOAD"}
    if semrush.get("access") != "AVAILABLE" or semrush.get("quality") != "CURRENT":
        return access_waits.get(semrush.get("access"), "WAITING_FOR_FRESH_DATA"), {
            **detail, "reason": "current candidate Semrush measures are unavailable or incomplete"}
    ref = semrush.get("receipt")
    error = reference_error(ref, root)
    if error:
        return "WAITING_FOR_FRESH_DATA", {**detail, "reason": error}
    try:
        capture = load(root / ref["path"])
        age = (datetime.now(timezone.utc) - stamp(semrush["captured_at"])).total_seconds() / 86400
        raw_ref = capture.get("source_capture")
        raw_error = reference_error(raw_ref, root)
        if raw_error:
            return "WAITING_FOR_FRESH_DATA", {**detail, "reason": "original Semrush capture: " + raw_error}
        raw = load(root / raw_ref["path"])
        rows = capture.get("rows_for_keyword_decision", [])
        matches = [row for row in rows if _keyword_key(row.get("keyword", "")) == _keyword_key(keyword)]
        raw_matches = [row for row in raw.get("rows", ()) if _keyword_key(row.get("keyword", "")) == _keyword_key(keyword)]
    except (ValueError, OSError, KeyError, AttributeError, TypeError):
        return "WAITING_FOR_FRESH_DATA", {**detail, "reason": "invalid current candidate source capture"}
    run = state.get("run_id", packet.get("run_id"))
    if (capture.get("run_id") != run or raw.get("run_id") != run or raw.get("source") != "semrush"
            or capture.get("source") != "semrush" or not 0 <= age <= SOURCES["freshness_days"]["semrush"]
            or len(matches) != 1 or len(raw_matches) != 1 or not number(matches[0].get("volume"), maximum=float("inf"))
            or not number(matches[0].get("kd_percent"))):
        return "WAITING_FOR_FRESH_DATA", {**detail, "reason": "exact keyword volume and KD from the current Semrush scope are required"}
    row, original = matches[0], raw_matches[0]
    original_volume = original.get("volume", original.get("us_estimated_monthly_volume"))
    if (row["volume"] != original_volume or row["kd_percent"] != original.get("kd_percent")
            or row.get("report_url") != original.get("report_url")):
        return "WAITING_FOR_FRESH_DATA", {**detail, "reason": "the normalized keyword values differ from the original capture"}
    database = _keyword_key(str(candidate.get("semrush_database") or capture.get("database") or ""))
    if (not database or _keyword_key(str(raw.get("database") or "")) != database
            or _keyword_key(str(capture.get("database") or "")) != database):
        return "WAITING_FOR_FRESH_DATA", {**detail, "reason": "the Semrush row belongs to a different market"}
    if not any(value in (ref, raw_ref) for value in candidate.get("evidence", {}).values()):
        return "WAITING_FOR_FRESH_DATA", {**detail, "reason": "the candidate and its audit must bind the current Semrush capture"}
    if requirements.get("production_readiness") is False:
        return "WAITING_FOR_FRESH_DATA", {**detail, "reason": "the data packet is explicitly limited to preliminary screening"}
    if explicit:
        from reference_engine.research_consumption import validate_research_consumption
        try:
            validate_research_consumption("topic", state=state, root=root)
        except ValueError as error:
            return "WAITING_FOR_FRESH_DATA", {**detail, "reason": str(error)}
    return None


def _next_step(state: dict, root: Path) -> dict:
    """Fail closed at the first unresolved dependency. No default pass flags."""
    trace = []
    topic_choice = None
    def stop(stage, status, detail=None):
        detail = detail or {}
        if topic_choice is not None:
            detail = {**detail, "topic_choice_receipt": topic_choice}
        return {"stages":trace+[stage],"current_stage":stage,"terminal_state":status,"detail":detail}
    detected = state.get("detected", "none")
    if state.get("mode") == "standalone_image":
        return stop("b2b-image", "PHASE_READY")
    if state.get("mode") == "performance_review" or detected == "published_article":
        from reference_engine.performance_review import review_readiness
        status, detail = review_readiness(root, state.get("run_id"), state.get("performance_review", {}))
        return stop("performance-review", status, detail)
    downstream = {"plan_brief":"info","article":"audit","audited_article":"b2b-image","article_with_assets":"wordpress-image-metadata","article_with_metadata":"final-output"}
    if detected in downstream:
        from reference_engine.research_consumption import validate_research_consumption
        try:
            validate_research_consumption('plan', state=state, root=root)
        except ValueError as exc:
            return stop('market-data', 'BLOCKED', {'error': str(exc), 'repair': 'reconcile and complete the approved research in the existing run state'})
        return stop(downstream[detected], "PHASE_READY")
    adopted = state.get("adopted_input")
    if adopted:
        is_blog = adopted.get("target_page_type") in (None, "blog")
        hold = _keyword_data_hold(state, state.get("candidate") or adopted, root)
        if hold:
            return stop("topic-opportunity", *hold)
        # Delegated keyword matching is not an exemption from candidate review.
        if state.get('keyword_revision') or state.get('adoption_origin') == 'AGENT_RESEARCH':
            candidate, review = state.get('candidate'), state.get('audit')
            if not candidate or not review:
                return stop('topic-audit', 'TOPIC_RESEARCH_REQUIRED', {'error':'revised agent-selected topic requires current candidate audit; retain existing user approvals'})
            if candidate.get('primary_keyword') != adopted.get('primary_keyword'):
                return stop('topic-audit', 'TOPIC_REVISION_REQUIRED', {'error':'candidate does not match adopted keyword'})
            checked = audit_candidate(candidate, review, root)
            if checked['hard_gate_status'] != 'PASS':
                return stop('topic-audit', 'TOPIC_REVISION_REQUIRED', checked)
            if checked['scoring']['tier'] != 'GREEN' and state.get('topic_approval', {}).get('decision') != 'OVERRIDE':
                return stop('topic-audit', 'USER_OVERRIDE_REQUIRED', checked)
            trace.append('topic-audit')
        if not _topic_approval_valid(state.get("topic_approval"), adopted, root):
            if _conditional_topic_approval(state.get("topic_approval")):
                return stop("topic-approval", "TOPIC_REVISION_REQUIRED", {"conditional_topic_proof": "UNVERIFIED"})
            if is_blog:
                topic_choice = _topic_choice_receipt(adopted, "WAITING_FOR_TOPIC_KEYWORD_APPROVAL")
            return stop("topic-approval", "WAITING_FOR_TOPIC_KEYWORD_APPROVAL")
        if is_blog:
            topic_choice = _topic_choice_receipt(adopted, state["topic_approval"]["decision"])
        trace.append("topic-approval")
    else:
        packet = state.get("data")
        if not packet:
            return stop("market-data", "TOPIC_RESEARCH_REQUIRED")
        data = data_gate(packet, root)
        if data["status"] != "PASS":
            return stop("market-data", data["status"], data)
        trace.append("market-data")
        funnel = state.get("funnel")
        if not funnel:
            return stop("funnel-diagnosis", "TOPIC_RESEARCH_REQUIRED")
        if funnel.get("mode") == "USER_SELECTED":
            if not approval_valid(state.get("funnel_approval"), "funnel", funnel):
                return stop("funnel-approval", "WAITING_FOR_FUNNEL_APPROVAL")
        else:
            report = funnel_report(funnel)
            review = funnel.get("independent_review", {})
            subject = {k:v for k,v in funnel.items() if k != "independent_review"}
            if (not funnel.get("producer") or not review.get("reviewer")
                or review.get("reviewer") == funnel.get("producer")
                or review.get("subject_hash") != digest(subject)
                or review.get("verdict") != "PASS" or not review.get("findings")):
                report["errors"].append("AUTO funnel requires an independent review bound to its frozen analysis")
            if report["errors"]:
                return stop("funnel-diagnosis", "TOPIC_REVISION_REQUIRED", report)
            trace.append("funnel-diagnosis")
            if not approval_valid(state.get("funnel_approval"), "funnel", funnel):
                return stop("funnel-approval", "WAITING_FOR_FUNNEL_APPROVAL", report)
        trace.append("funnel-approval")
        candidate = state.get("candidate")
        if not candidate:
            return stop("topic-opportunity", "TOPIC_RESEARCH_REQUIRED", shortlist(state.get("candidates",[]),root))
        selected = funnel.get("selected", funnel.get("recommended"))
        if candidate.get("run_id") != packet.get("run_id") or (selected != "MIXED" and candidate.get("funnel") != selected):
            return stop("topic-opportunity", "TOPIC_REVISION_REQUIRED", {"error":"candidate must match the approved funnel and data run"})
        hold = _keyword_data_hold(state, candidate, root)
        if hold:
            return stop("topic-opportunity", *hold)
        trace.append("topic-opportunity")
        if not state.get("audit"):
            return stop("topic-audit", "TOPIC_RESEARCH_REQUIRED")
        audit = audit_candidate(candidate, state["audit"], root)
        if audit["hard_gate_status"] != "PASS":
            status = "BLOCKED" if state.get("repair_attempts",0) >= CONFIG["max_repairs"] else "TOPIC_REVISION_REQUIRED"
            return stop("topic-audit", status, audit)
        trace.append("topic-audit")
        if state.get("mode") == "discovery_only":
            return stop("decision-ledger", "PHASE_COMPLETED", audit)
        approved = _topic_approval_valid(state.get("topic_approval"), candidate, root)
        if not approved and _conditional_topic_approval(state.get("topic_approval")):
            return stop("topic-approval", "TOPIC_REVISION_REQUIRED", {"conditional_topic_proof": "UNVERIFIED"})
        decision = state["topic_approval"]["decision"] if approved else "WAITING_FOR_TOPIC_KEYWORD_APPROVAL"
        if approved and audit["scoring"]["tier"] != "GREEN" and decision != "OVERRIDE":
            decision = "USER_OVERRIDE_REQUIRED"
        if candidate.get("target_page_type") == "blog":
            topic_choice = _topic_choice_receipt(candidate, decision)
        if decision in {"WAITING_FOR_TOPIC_KEYWORD_APPROVAL", "USER_OVERRIDE_REQUIRED"}:
            return stop("topic-approval", decision, audit)
        trace.append("topic-approval")
        if state.get("mode") == "discovery_only":
            return stop("decision-ledger", "PHASE_COMPLETED", audit)
        if candidate.get("target_page_type") == "service" or candidate.get("content_action") in {"MERGE","DO_NOT_CREATE"}:
            return stop("decision-ledger", "PHASE_COMPLETED", {"handoff":"website-ops proposal", "content_action":candidate["content_action"]})
    cta = state.get("cta")
    if not cta or cta.get("mode") not in {"FULL","LIGHT","NONE"} or not approval_valid(state.get("cta_approval"), "cta", cta):
        return stop("cta-decision", "WAITING_FOR_CTA_APPROVAL")
    topic_subject = adopted or state.get("candidate")
    if cta.get("topic_hash") != digest(topic_subject):
        return stop("cta-decision", "WAITING_FOR_CTA_APPROVAL", {"error":"CTA decision must bind the current topic"})
    trace.append("cta-decision")
    from reference_engine.research_consumption import validate_research_consumption
    try:
        validate_research_consumption('plan', state=state, root=root)
    except ValueError as exc:
        return stop('market-data', 'BLOCKED', {'error': str(exc), 'repair': 'complete the approved source, analysis and disposition; adoption is not a research waiver'})
    return stop("plan", "PHASE_READY", {"production_route":PRODUCTION,"cta":cta,"plan_gate_required":True})


def next_step(state: dict, root: Path) -> dict:
    try:
        return _next_step(state,root)
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        return {"stages":["market-data"],"current_stage":"market-data","terminal_state":"BLOCKED","detail":{"error":"invalid run artifact", "error_type":type(exc).__name__}}


def persist_run(root: Path, state: dict, result: dict, *, state_path: Path | None = None) -> None:
    """Single-writer, hash-addressed events; interrupted writes are retryable."""
    root.mkdir(parents=True, exist_ok=True)
    lock = root / ".opportunity.lock"
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as exc:
        raise ValueError("run claimed; inspect owner before recovering stale lock") from exc
    try:
        os.write(fd, str(os.getpid()).encode())
        state_ref = None
        if state_path is not None:
            original = state_path.resolve(strict=True)
            run = root.resolve(strict=True)
            if original.is_relative_to(run):
                raw = original.read_bytes()
                if json.loads(raw.decode("utf-8-sig")) != state:
                    raise ValueError("Opportunity state changed before commit")
                state_ref = {"path": original.relative_to(run).as_posix(),
                             "sha256": hashlib.sha256(raw).hexdigest()}
        if result.get("current_stage") == "performance-review":
            plan = result["detail"].get("performance_checkpoint_plan")
            if plan:
                from reference_engine.performance_review import persist_checkpoints
                persist_checkpoints(root, plan)
        event = {"state_hash":digest(state),"result":result,"run_id":state.get("run_id")}
        eid = digest(event)
        events = root / "decision-events"
        events.mkdir(exist_ok=True)
        dest = events / f"{eid}.json"
        if not dest.exists():
            event.update(event_id=eid,timestamp=datetime.now(timezone.utc).isoformat())
            dest.write_text(json.dumps(event,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        snapshot = state.get("candidate")
        if snapshot:
            directory = root / "snapshots"
            directory.mkdir(exist_ok=True)
            path = directory / f"{digest(snapshot)}.json"
            if not path.exists():
                path.write_text(json.dumps(snapshot,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        ledger = {"run_id": state.get("run_id"),
                  "events": sorted([load(p) for p in events.glob("*.json")], key=lambda e: (e["timestamp"], e["event_id"])),
                  "current": result, "current_event_id": eid}
        if state_ref is not None:
            ledger["current_state"] = state_ref
        tmp = root / "decision-ledger.tmp"
        tmp.write_text(json.dumps(ledger,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        tmp.replace(root / "decision-ledger.json")
    finally:
        os.close(fd)
        lock.unlink()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state", type=Path)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--persist", action="store_true")
    args = parser.parse_args()
    state = load(args.state)
    result = next_step(state, args.run_dir)
    if args.persist:
        persist_run(args.run_dir, state, result, state_path=args.state)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if result["terminal_state"] in {"PHASE_READY","PHASE_COMPLETED","COMPLETED"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
