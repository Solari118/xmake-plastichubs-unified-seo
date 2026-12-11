"""Shared marketing policy bindings; owner approval is a valid evidence source.

Checks structure, scope and exact text bindings, not certificate authenticity or
semantic truth. Semantic decisions remain the independent reviewer's job.
"""
from pathlib import Path
import re
from .core import approve, child, digest, load, require
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]


def policy_binding():
    policy = load(ROOT / 'config/group-marketing-policy.json')
    return {'version': policy['version'], 'registry_hash': digest(policy),
            'policy_hash': digest((ROOT / 'policies/group-marketing-policy.md').read_bytes())}


def revision_scope(scope, root, brand):
    """Authorized existing-page edits do not invent new-topic approval."""
    require(scope.get('kind') == 'EXISTING_ARTICLE_REVISION' and scope.get('preserve_strategy') is True,
            'scoped revision must preserve existing topic/intent/ownership')
    host = {'PlasticHubs':'plastichubs.com', 'XMAKE':'xmake.com'}[brand]
    require(urlparse(scope.get('target_url', '')).hostname in {host, 'www.'+host}, 'revision target belongs to another publishing owner')
    source = scope.get('user_instruction', {})
    require(source.get('origin') == 'HOST_USER_MESSAGE' and source.get('source_ref') and source.get('statement'),
            'existing-page revision needs the actual user request')
    path = child(root,scope['baseline_path'])
    require(digest(path.read_bytes()) == scope.get('baseline_sha256'), 'revision baseline file changed')
    urls = scope.get('reference_urls', [])
    target = scope.get('style_target', {})
    require(scope.get('primary_keyword') and isinstance(urls, list) and len(set(urls)) == len(urls) and
            (urls or all(isinstance(target.get(k), str) and target[k].strip() for k in ('reader', 'tone', 'form', 'basis'))),
            'revision needs existing keyword and supplied URLs or an explicit text-only style target')
    strategy = scope.get('baseline_strategy', {})
    require(isinstance(strategy, dict) and strategy.get('baseline_sha256') == scope['baseline_sha256'] and
            all(strategy.get(key) for key in ('primary_keyword', 'intent', 'article_type',
                                             'selected_primary_intent', 'selected_content_format')),
            'independently diagnosed baseline strategy required')
    from .profiles import ONTOLOGY
    require(strategy['intent'] in ONTOLOGY['search_intent'], 'baseline retrieval intent invalid')
    from .execution_integrity import file_proof
    event = load(file_proof(root, scope.get('baseline_strategy_review', {})))
    require(event.get('origin') == 'HOST_TASK_RESULT' and event.get('status') == 'COMPLETED' and
            event.get('task_id') and event.get('writer_task_id') and event['task_id'] != event['writer_task_id'],
            'actual independent baseline strategy diagnosis required')
    require(event.get('input_scope') == 'BASELINE_ARTICLE_ONLY' and
            event.get('baseline_sha256') == scope['baseline_sha256'] and event.get('strategy_hash') == digest(strategy),
            'baseline strategy diagnosis stale or bound to another baseline')
    file_proof(root, event['raw_result'])
    require(scope['primary_keyword'] == strategy['primary_keyword'],
            'revision changed baseline primary keyword; return to upstream topic review')
    for key in ('intent', 'article_type', 'selected_primary_intent', 'selected_content_format'):
        if key in scope:
            require(scope[key] == strategy[key], 'revision changed baseline '+key+'; return to upstream topic review')
    return digest(path.read_text(encoding='utf-8-sig').encode())


def validate_review(review, text, brand, run_id):
    require(isinstance(review, dict), 'current marketing review required')
    require(review.get('policy_binding') == policy_binding(), 'marketing policy/registry changed; re-review affected claims')
    require(review.get('article_hash') == digest(text.encode()), 'marketing review article changed')
    require(review.get('relationship_decision') in {'RELEVANT_MENTION', 'NO_RELEVANT_MENTION'}, 'group relationship relevance decision missing')
    require(review.get('relationship_reason'), 'group relationship decision needs a reason')
    registry = load(ROOT / 'config/group-marketing-policy.json')
    ids = {row['id'] for row in registry['capabilities']}
    seen = set()
    for row in review.get('claims', []):
        require(row.get('claim_id') not in seen, 'duplicate capability decision')
        seen.add(row.get('claim_id'))
        require(row.get('quote') and row['quote'] in text and row.get('reason'), 'capability claim needs grounded quote/reason')
        require(row.get('source_type') in registry['capability_source_types'], 'invalid capability source type')
        require(row.get('claim_id') in ids or row.get('source_ref'), 'new capability needs owner/company/group source record')
        inherited_group_credential = brand == 'PlasticHubs' and row.get('claim_id') in {'iso_quality_systems', 'xmake_iso_credentials'}
        if not inherited_group_credential:
            require(row.get('scope_verdict') == 'PASS', 'capability value or page-task conflict unresolved')
    normalized = re.sub(r'\s+', '', text).casefold()
    for row in registry['capabilities']:
        if row['id'] in {'cnc_milling_tolerance', 'cnc_turning_tolerance'}:
            if re.sub(r'\s+', '', row['value']).casefold() in normalized:
                require(row['id'] in seen, 'registered numerical capability has no source/scope decision: '+row['id'])
    for row in review.get('capability_changes', []):
        require(row.get('before_quote') and row.get('reason'), 'capability change original/reason missing')
        require(row.get('action') in {'RETAIN', 'REWORD', 'REMOVE', 'OUT_OF_SCOPE'}, 'invalid capability change action')
        technical = r'±\s*\d+(?:\.\d+)?|ISO\s*\d+|\d+(?:\.\d+)?\s*days?'
        tokens = lambda value: {re.sub(r'\s+', '', x).casefold() for x in re.findall(technical, value, re.IGNORECASE)}
        reduced_numbers = tokens(row['before_quote']) - tokens(row.get('after_quote', ''))
        if row['action'] != 'OUT_OF_SCOPE' and (row['action'] == 'REMOVE' or row.get('weakens_capability') or reduced_numbers):
            subject = digest({k: v for k, v in row.items() if k != 'approval'})
            approve(row.get('approval'), 'capability_change', subject, brand, run_id=run_id)
        if row['action'] in {'RETAIN', 'REWORD'}:
            require(row.get('after_quote') and row['after_quote'] in text, 'retained/reworded capability quote absent')
            if row['action'] == 'RETAIN':
                require(row['before_quote'] == row['after_quote'], 'RETAIN must preserve the actual original quote')
    require(review.get('revision_kind') in {'NEW_ARTICLE', 'EXISTING_ARTICLE'}, 'revision kind missing')
    if review['revision_kind'] == 'EXISTING_ARTICLE':
        baseline = review.get('baseline_text')
        require(isinstance(baseline, str) and review.get('baseline_hash') == digest(baseline.encode()), 'revision baseline text/hash required')
        protected = review.get('baseline_capabilities', [])
        require(len({r.get('quote') for r in protected}) == len(protected), 'duplicate baseline capability quote')
        inventory = review.get('baseline_inventory_review', {})
        require(inventory.get('verdict') == 'PASS' and inventory.get('reason') and inventory.get('evidence_ref'),
                'independent baseline capability inventory review required')
        changes = {r.get('before_quote') for r in review.get('capability_changes', [])}
        for row in protected:
            require(row.get('quote') and row['quote'] in baseline, 'baseline capability quote absent')
            require(row['quote'] in changes, 'existing capability has no preservation/change decision')
    return review
