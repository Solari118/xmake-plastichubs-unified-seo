"""Run the complete machine gate required before Blog Final Output."""

from __future__ import annotations

import argparse
import json
from hashlib import sha256
from pathlib import Path
from typing import Any

from reference_engine.blog_word_count import assess_blog_word_count
from validate_blog_conversion_modules import validate as validate_conversion
from validate_blog_corpus_similarity import validate as validate_corpus
from validate_blog_narrative_quality import validate as validate_narrative_quality
from validate_heading_content_alignment import parse_h2_sections, validate as validate_alignment
from validate_plan_gate import validate as validate_plan


def nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_heading_contract(
    plan: dict[str, Any],
    article: Path,
    alignment: dict[str, Any],
    heading_change_record: dict[str, Any] | None,
) -> list[str]:
    errors: list[str] = []
    section_map = plan.get("SECTION_REFERENCE_MAP")
    if not isinstance(section_map, list):
        return ["Plan SECTION_REFERENCE_MAP is missing"]
    actual_headings = [heading for heading, _, _ in parse_h2_sections(article.read_text(encoding="utf-8"))]
    planned_headings = [str(section.get("planned_heading", "")).strip() for section in section_map]
    changes = heading_change_record.get("changes", []) if isinstance(heading_change_record, dict) else []
    if not isinstance(changes, list):
        return ["HEADING_CHANGE_RECORD changes must be an array"]
    change_map: dict[str, str] = {}
    for index, change in enumerate(changes, start=1):
        if not isinstance(change, dict):
            errors.append(f"heading change {index} must be an object")
            continue
        for field in ("old_heading", "new_heading", "reason", "reader_question", "body_change"):
            if not nonempty(change.get(field)):
                errors.append(f"heading change {index} missing {field}")
        if change.get("first_paragraph_matches_new_heading") is not True:
            errors.append(f"heading change {index} lacks first-paragraph confirmation")
        old = str(change.get("old_heading", "")).strip()
        new = str(change.get("new_heading", "")).strip()
        if old:
            change_map[old] = new
    expected_headings = [change_map.get(heading, heading) for heading in planned_headings]
    if expected_headings != actual_headings:
        errors.append(
            "article H2 sequence does not match SECTION_REFERENCE_MAP plus approved HEADING_CHANGE_RECORD"
        )
    audit_sections = alignment.get("sections")
    if isinstance(audit_sections, list) and len(audit_sections) == len(section_map):
        for index, (planned, audited) in enumerate(zip(section_map, audit_sections), start=1):
            planned_urls = set(planned.get("reference_urls", [])) if isinstance(planned, dict) else set()
            audited_urls = set(audited.get("reference_sources", [])) if isinstance(audited, dict) else set()
            if not planned_urls.intersection(audited_urls):
                errors.append(f"H2 {index} Audit reference does not match its Plan Top-10 section source")
    else:
        errors.append("Audit section count cannot be reconciled with SECTION_REFERENCE_MAP")
    return errors


def validate_release(
    plan_path: Path,
    article_path: Path,
    alignment_path: Path,
    brand: str,
    corpus_paths: list[Path],
    heading_change_path: Path | None,
    writer_v9_path: Path | None = None,
) -> dict[str, Any]:
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    word_count = assess_blog_word_count(article_path.read_bytes().decode("utf-8"), plan)
    alignment = json.loads(alignment_path.read_text(encoding="utf-8"))
    heading_change = (
        json.loads(heading_change_path.read_text(encoding="utf-8"))
        if heading_change_path else None
    )
    plan_status, plan_errors = validate_plan(
        plan, artifact_paths=(plan_path, article_path), writer_v9_bundle_supplied=writer_v9_path is not None
    )
    writer_v9 = str(plan.get("WRITER_CONTRACT_VERSION", "")).startswith("9")
    alignment_status, alignment_errors = validate_alignment(article_path, alignment)
    conversion = validate_conversion(article_path.read_text(encoding="utf-8"), brand, plan)
    style_quality = None
    if writer_v9_path is not None and writer_v9:
        try:
            style_quality = json.loads(writer_v9_path.read_text(encoding='utf-8-sig')).get('quality')
        except (OSError, ValueError, AttributeError):
            pass  # The normal v9 release branch reports invalid bundle evidence.
    narrative_quality = validate_narrative_quality(article_path, plan, style_quality)
    corpus_articles = [article_path] + [path for path in corpus_paths if path.resolve() != article_path.resolve()]
    corpus = validate_corpus(corpus_articles) if not writer_v9 and len(corpus_articles) >= 2 else {
        "status": "FAIL",
        "failed_pair_count": 0,
        "error": "at least one recent same-brand comparison article is required",
    }
    corpus_scope = None
    heading_errors = validate_heading_contract(
        plan, article_path, alignment, heading_change
    )
    errors = (
        ([f"{word_count['error']} ({word_count['english_body_words']} counted, "
          f"{word_count['minimum_english_body_words']} required)"] if word_count["status"] != "PASS" else [])
        + [f"Plan: {error}" for error in plan_errors]
        + [f"Alignment: {error}" for error in alignment_errors]
        + [f"Heading contract: {error}" for error in heading_errors]
        + [f"Conversion: {error}" for error in conversion.get("errors", [])]
        + [f"Narrative quality: {error}" for error in narrative_quality.get("errors", [])]
    )
    if plan_status != "PASS" and not plan_errors:
        errors.append(f"Plan gate status is {plan_status}, not PASS")
    v9_result = None
    if writer_v9:
        try:
            from reference_engine.core import GateError, load, child
            from reference_engine.gates import release
            if writer_v9_path is None:
                raise GateError('v9 release bundle required')
            w = load(writer_v9_path)
            from reference_engine.execution_integrity import assets as check_assets, execution as check_execution, delivery as check_delivery
            runtime_root = article_path.parent.parent
            runtime = w.get('runtime_evidence', {})
            from reference_engine.research_consumption import enabled, validate_research_consumption
            from reference_engine.execution_integrity import file_proof
            from reference_engine.source_presentation import contract as presentation_contract,checkpoint as presentation_checkpoint
            review_bundle = w['plan_bundle']
            declared_root = Path(review_bundle['payload']['run_directory']).resolve()
            review_scope = presentation_contract(declared_root, review_bundle, review_bundle)
            if review_scope:
                if not article_path.resolve().is_relative_to(declared_root) or not plan_path.resolve().is_relative_to(declared_root):
                    raise GateError('source review: article or Plan outside the original run')
                runtime_root = declared_root
            current_state = None
            if (
                review_scope or 'writer_state' in runtime
                or enabled(bundle=w['plan_bundle'])
                or w['plan_bundle']['payload'].get('writing_contract') is not None
            ):
                current_state = load(file_proof(runtime_root, runtime.get('writer_state', {})))
                current_bundle = load(child(runtime_root, current_state['plan_bundle']))
                if current_bundle != w['plan_bundle']:
                    raise GateError('current writer state Plan differs from release Plan')
                if review_scope:
                    if child(runtime_root,current_state['article']) != article_path.resolve():
                        raise GateError('source review: presented article differs from release article')
                    for phase in ('selection','paragraphs'):
                        _, pending = presentation_checkpoint(runtime_root,current_state,current_bundle,phase)
                        if pending:
                            raise GateError('source review: '+str(pending))
                validate_research_consumption('final', state=current_state, bundle=w['plan_bundle'],
                    article=article_path.read_text(encoding='utf-8'), root=runtime_root,
                    application=w['application']['payload'])
            check_assets(runtime_root, runtime['image_manifest'], runtime['metadata_manifest'])
            from reference_engine.core import child
            execution = load(child(runtime_root, runtime['execution_evidence']))
            check_execution(runtime_root, execution, article_path.read_text(encoding='utf-8'), plan, w['quality'], w['plan_bundle'], w['application'], current_state)
            check_delivery(runtime_root, load(child(runtime_root, runtime['delivery_files'])), [runtime['image_manifest'],runtime['metadata_manifest'],str(article_path.relative_to(runtime_root)).replace('\\','/')],plan)
            if w['plan_bundle'] != plan.get('WRITER_PLAN_BUNDLE'):
                raise GateError('release Plan bundle differs from accepted brief')
            from reference_engine.corpus_scope import declared_corpus, run_corpus
            runtime_peers = [child(runtime_root, relative) for relative in runtime['corpus']]
            if runtime_peers != [path.resolve() for path in corpus_paths]:
                raise GateError('CORPUS_SCOPE: requested corpus differs from the runtime input')
            declared, pinned = declared_corpus(runtime_root, brand, plan.get('RUN_ID'), w['originality'], execution)
            if pinned is not None and runtime_peers != pinned:
                raise GateError('CORPUS_SCOPE: requested corpus differs from the pinned full inventory')
            corpus_scope, corpus = run_corpus(runtime_root, article_path, runtime_peers, declared, brand, plan.get('RUN_ID'))
            v9_result = release(w['plan_bundle'],w['quality'],w['application'],w['originality'],article_path.read_text(encoding='utf-8'),brand,plan.get('RUN_ID'),w.get('content_approval'),mode=w.get('mode','PACKAGE'),assets=w.get('delivery'),override=w.get('soft_override'),reader_orientation=w.get('reader_orientation'),reader_review=w.get('reader_comprehension_review'))
        except (ValueError,TypeError,KeyError,OSError,AttributeError) as exc:
            errors.append('Writer v9: '+str(exc))
    if sha256(article_path.read_bytes()).hexdigest() != word_count["article_sha256"]:
        errors.append("English article changed during final release validation")
    if corpus.get("status") != "PASS":
        errors.append("Corpus similarity gate did not pass")
    status = "PASS" if (
        plan_status == "PASS"
        and word_count["status"] == "PASS"
        and alignment_status == "PASS"
        and conversion.get("status") == "PASS"
        and narrative_quality.get("status") == "PASS"
        and corpus.get("status") == "PASS"
        and not heading_errors
        and not errors
    ) else "FAIL"
    return {
        "final_blog_release_gate": status,
        "plan_gate": plan_status,
        "word_count_gate": word_count["status"],
        "word_count": word_count,
        "section_alignment_gate": alignment_status,
        "heading_contract_gate": "PASS" if not heading_errors else "FAIL",
        "conversion_gate": conversion.get("status"),
        "narrative_quality_gate": narrative_quality.get("status"),
        "corpus_gate": corpus.get("status"),
        "corpus_failed_pair_count": corpus.get("failed_pair_count"),
        **({"corpus_scope": corpus_scope} if writer_v9 else {}),
        "writer_v9_release": v9_result,
        "errors": errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("article", type=Path)
    parser.add_argument("section_audit", type=Path)
    parser.add_argument("--brand", required=True, choices=["XMAKE", "PlasticHubs"])
    parser.add_argument("--corpus", nargs="+", required=True, type=Path)
    parser.add_argument("--heading-change-record", type=Path)
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--writer-v9-bundle", type=Path)
    args = parser.parse_args()
    result = validate_release(
        args.plan,
        args.article,
        args.section_audit,
        args.brand,
        args.corpus,
        args.heading_change_record,
        args.writer_v9_bundle,
    )
    if args.receipt:
        args.receipt.parent.mkdir(parents=True, exist_ok=True)
        args.receipt.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["final_blog_release_gate"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
