"""Validate persistent internal-link state and an optional new-page release receipt."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from urllib.parse import urlparse


PAGE_NODE_HEADERS = {
    "page_id", "brand", "canonical_url", "page_type", "cluster_id", "primary_topic",
    "parent_hub", "owner_queries", "supporting_queries", "indexable", "http_status",
    "canonical_status", "business_priority", "conversion_priority", "crawl_depth",
    "internal_inlinks", "unique_inlink_pages", "contextual_inlinks", "internal_outlinks",
    "last_crawled",
}
EDGE_HEADERS = {
    "source_url", "target_url", "anchor_text", "link_type", "source_section",
    "source_heading", "source_cluster", "target_cluster", "semantic_relevance",
    "query_ownership_fit", "status", "reason", "confidence", "risk",
    "target_http_status", "target_indexable", "target_canonical",
    "approval_required", "last_verified",
}
ACTION_HEADERS = {
    "action_id", "brand", "source_url", "source_section", "source_heading", "target_url",
    "anchor_text", "link_type", "query_cluster", "reason", "evidence",
    "semantic_relevance", "query_ownership_fit", "business_value", "priority",
    "confidence", "risk", "approval_required", "validation_method",
}
OWNERSHIP_HEADERS = {
    "cluster_id", "cluster_name", "brand", "primary_intent", "secondary_intents",
    "primary_owner_url", "supporting_urls", "page_type", "business_value",
    "commercial_relevance", "status", "conflict_class", "confidence",
    "evidence_boundary", "last_reviewed",
}
LINK_TYPES = {"navigation", "breadcrumb", "contextual", "related_content", "card", "CTA", "footer", "template"}
PASS_RELEASE_FIELDS = {
    "query_role_defined": True,
    "owner_supporting_relationship_defined": True,
    "parent_hub_defined": True,
    "inbound_links_exist": True,
    "outbound_links_exist": True,
    "query_ownership_conflict_check": "PASS",
    "canonical_destinations_check": "PASS",
    "rendered_dom_verified": True,
    "affected_pages_recrawled": True,
    "status": "PASS",
}


def is_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        return list(reader.fieldnames or []), list(reader)


def validate(root: Path, release: Path | None = None) -> dict:
    failures: list[str] = []
    warnings: list[str] = []
    state = root / "state" / "seo"
    csv_specs = [
        (state / "internal-links" / "page_nodes.csv", PAGE_NODE_HEADERS),
        (state / "internal-links" / "link_edges.csv", EDGE_HEADERS),
        (state / "internal-links" / "internal_link_actions.csv", ACTION_HEADERS),
        (state / "query-page-ownership" / "query_page_ownership.csv", OWNERSHIP_HEADERS),
    ]
    rows_by_name: dict[str, list[dict[str, str]]] = {}
    for path, required in csv_specs:
        if not path.exists():
            failures.append(f"missing state file: {path.relative_to(root)}")
            continue
        headers, rows = read_csv(path)
        missing = sorted(required - set(headers))
        if missing:
            failures.append(f"{path.relative_to(root)} missing headers: {', '.join(missing)}")
        rows_by_name[path.name] = rows

    for name in ("current_graph.json", "desired_graph.json"):
        path = state / "internal-links" / name
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            failures.append(f"invalid graph {name}: {exc}")
            continue
        if not isinstance(payload.get("nodes"), list) or not isinstance(payload.get("edges"), list):
            failures.append(f"{name} must contain nodes and edges arrays")
        if not payload.get("evidence_boundary"):
            failures.append(f"{name} missing evidence_boundary")

    for row in rows_by_name.get("internal_link_actions.csv", []):
        action_id = row.get("action_id") or "<missing>"
        if not is_url(row.get("source_url", "")) or not is_url(row.get("target_url", "")):
            failures.append(f"action {action_id} has invalid source or target URL")
        if row.get("link_type") not in LINK_TYPES:
            failures.append(f"action {action_id} has unsupported link_type")
        if not row.get("source_section") or not row.get("source_heading") or not row.get("anchor_text"):
            failures.append(f"action {action_id} is not context-specific")

    ownership_rows = rows_by_name.get("query_page_ownership.csv", [])
    active_by_cluster: dict[tuple[str, str], int] = {}
    for row in ownership_rows:
        if row.get("status") == "ACTIVE":
            key = (row.get("brand", ""), row.get("cluster_id", ""))
            active_by_cluster[key] = active_by_cluster.get(key, 0) + 1
        if row.get("primary_owner_url") and not is_url(row["primary_owner_url"]):
            failures.append(f"ownership {row.get('cluster_id')} has invalid primary_owner_url")
    for key, count in active_by_cluster.items():
        if count != 1:
            failures.append(f"ownership cluster {key} has {count} ACTIVE primary owners")

    release_status = "NOT_RUN"
    if release:
        try:
            receipt = json.loads(release.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            failures.append(f"invalid release receipt: {exc}")
        else:
            release_status = "PASS"
            for field, expected in PASS_RELEASE_FIELDS.items():
                if receipt.get(field) != expected:
                    failures.append(f"release receipt failed {field}")
                    release_status = "FAIL"
            for field in ("approval_record", "backup_reference", "rollback_reference"):
                if not receipt.get(field):
                    failures.append(f"release receipt missing {field}")
                    release_status = "FAIL"
    else:
        warnings.append("release receipt not supplied; state-only validation performed")

    return {
        "status": "PASS" if not failures else "FAIL",
        "release_status": release_status,
        "failures": failures,
        "warnings": warnings,
        "counts": {
            "page_nodes": len(rows_by_name.get("page_nodes.csv", [])),
            "link_edges": len(rows_by_name.get("link_edges.csv", [])),
            "actions": len(rows_by_name.get("internal_link_actions.csv", [])),
            "ownership_records": len(ownership_rows),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--release", type=Path)
    args = parser.parse_args()
    result = validate(args.root.resolve(), args.release.resolve() if args.release else None)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
