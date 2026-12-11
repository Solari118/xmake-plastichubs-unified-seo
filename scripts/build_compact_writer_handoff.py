"""Build a small, traceable model handoff from a validated v9 Plan bundle.

This is a context view, not a replacement for the full evidence or its gates.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def compact(bundle_path: Path) -> dict:
    def short(value: object, limit: int = 300) -> str:
        rendered = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
        return rendered[:limit] + ("…" if len(rendered) > limit else "")

    raw = bundle_path.read_bytes()
    bundle = json.loads(raw.decode("utf-8-sig"))
    payload = bundle["payload"]
    references = []
    for row in payload["references"]:
        profile = row["profile"]
        semantic = profile["payload"]["semantic"]
        style = semantic.get("style_card", {})
        references.append({
            "source_key": profile["payload"]["source_key"],
            "profile_hash": profile["content_hash"],
            "review_hash": row["review"]["content_hash"],
            "labels": {key: item.get("value") for key, item in semantic.get("labels", {}).items()},
            "style_card": {
                key: style.get(key, "") if key == 'limits' else short(style.get(key, "")) for key in (
                    "answer_timing", "section_functions", "technical_explanation",
                    "evidence_presentation", "reader_relationship", "commercial_intensity", "limits"
                )
            },
            "style_rules": [
                {key: rule.get(key, "") for key in (
                    "reader_function", "best_use", "failure_conditions", "adaptation"
                )} | {key: rule[key] for key in ('source_expression_prohibited',) if key in rule}
                for rule in style.get("rules", [])
            ],
            "modules": {
                key: {"status": item.get("status"), "summary": short(item.get("value"))}
                for key, item in semantic.get("modules", {}).items()
                if item.get("status") in {"OBSERVED", "INFERRED"}
            },
        })
    selection = payload.get("reference_selection", {})
    return {
        "kind": "COMPACT_WRITER_HANDOFF",
        "run_id": bundle["run_id"],
        "brand": bundle["brand"],
        "plan_bundle_path": str(bundle_path.resolve()),
        "plan_bundle_file_sha256": hashlib.sha256(raw).hexdigest(),
        "plan_bundle_content_hash": bundle["content_hash"],
        "serp_query": payload.get("serp", {}).get("query"),
        "reference_selection": {
            "selected_urls": selection.get("selected_urls", []),
            "project_fit_rationale": short(selection.get("project_fit_rationale", "")),
            "selected_reasons": [
                {"url": row.get("url"), "reason": short(row.get("reason", ""))}
                for row in selection.get("candidates", []) if row.get("selected") is True
            ],
        },
        "expectations": payload["CURRENT_SERP_EXPECTATION_MAP"],
        "synthesis": payload["synthesis"],
        "writing_contract": payload.get("writing_contract"),
        "research_request": payload.get("research_request"),
        "research_obligations": payload.get("research_obligations", []),
        "references": references,
        "evidence_boundary": "Full snapshots, word-level metrics, and reviewer evidence stay in the bound Plan bundle and sidecars; validate the full bundle at the gate.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(compact(args.bundle), ensure_ascii=False, indent=2), encoding="utf-8")
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
