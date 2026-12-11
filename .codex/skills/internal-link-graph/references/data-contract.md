# Internal Link Data Contract

## Evidence order

1. Live rendered DOM crawl.
2. WordPress/Elementor implementation.
3. Canonical inventory.
4. Semrush Site Audit.
5. GSC Links as secondary or historical evidence.

## Persistent state

- `page_nodes.csv`: canonical indexable pages, page/cluster role, priority, search/business evidence, and observed link support.
- `link_edges.csv`: rendered directed edges with anchor, link type, context, ownership fit, target validity, and evidence timestamp.
- `query_page_ownership.csv`: one evidence-backed primary owner plus supporting URLs per important cluster.
- `current_graph.json`: last accepted rendered graph snapshot.
- `desired_graph.json`: proposed graph with evidence and approval status.
- `internal_link_actions.csv`: exact proposed or approved actions.
- `change_log.csv`: executed changes with approval, backup, rollback, and validation references.

## Exact action fields

Every action includes `action_id`, `source_url`, `source_section`, `source_heading`, `target_url`, `anchor_text`, `link_type`, `query_cluster`, `reason`, `evidence`, `semantic_relevance`, `query_ownership_fit`, `business_value`, `priority`, `confidence`, `risk`, `approval_required`, and `validation_method`.

## New-page release receipt

A receipt passes only when query role, owner/supporting relationship, parent hub, inbound links, outbound links, owner-conflict check, canonical destination check, rendered DOM, and affected-page re-crawl all pass.
