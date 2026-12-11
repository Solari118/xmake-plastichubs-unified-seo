"""Shared Blog research-consumption seam; no acquisition, approvals or new ledger.

The existing run state owns obligations; a Plan freezes that state. File hashes
bind the supplied user event and analysis inputs, not host identity, completeness
of the host's latest request, source authenticity or semantic/business quality.
"""
from urllib.parse import parse_qs, urlsplit

from .core import digest, load, require

REQUEST_FIELDS = ('obligation_id', 'source', 'operation', 'scope', 'period', 'purpose', 'revision')
HOST_LIMIT = 'File bindings only; host user-event authenticity/latest-request completeness and source/analysis semantics are NOT_VERIFIED.'
WECHAT_SOURCES = {
    'wechat', 'weixin', 'wechat-official-account', 'wechat-official-accounts',
    'wechat-manufacturing-research', 'mp.weixin.qq.com', 'weixin.qq.com',
    '微信公众号', '微信公众平台', '公众号',
}
WECHAT_HOSTS = {'mp.weixin.qq.com', 'weixin.qq.com'}
WECHAT_MIN_ARTICLES = 3  # See the WeChat research skill's thin-evidence threshold.


def obligation_spec(row):
    require(isinstance(row, dict), 'RESEARCH_OBLIGATION_INVALID')
    require(all(row.get(key) for key in REQUEST_FIELDS), 'RESEARCH_OBLIGATION_SCOPE_INCOMPLETE')
    return {key: row[key] for key in REQUEST_FIELDS}


def _owner(state):
    state = state or {}
    return state.get('upstream', state)


def _research_contexts(state, bundle):
    body = (bundle or {}).get('payload', bundle or {})
    return (state or {}, _owner(state), body, body.get('upstream_state') or {},
            body.get('revision_scope') or {})


def enabled(state=None, bundle=None):
    return any(any(key in owner for key in ('research_request', 'research_obligations')) or
               owner.get('research_requested') or owner.get('wechat_reference')
               for owner in _research_contexts(state, bundle))


def _wechat_article_id(locator):
    if not isinstance(locator, str):
        return None
    try:
        url = urlsplit(locator.strip())
        if (url.scheme not in {'http', 'https'} or url.hostname not in WECHAT_HOSTS
                or url.username is not None or url.password is not None
                or url.port not in {None, 80 if url.scheme == 'http' else 443}):
            return None
    except ValueError:
        return None
    path = url.path.rstrip('/')
    if path.startswith('/s/') and path.count('/') == 2:
        return ('slug', path[3:])
    query = parse_qs(url.query)
    ids = [query.get(name, []) for name in ('__biz', 'mid', 'idx')]
    if path == '/s' and all(len(values) == 1 for values in ids):
        return ('query', *(values[0] for values in ids))
    return None


def _wechat_source(source):
    return isinstance(source, str) and (
        source.strip().casefold().replace('_', '-').replace(' ', '-') in WECHAT_SOURCES
        or _wechat_article_id(source) is not None
    )


def validate_research_consumption(stage, state=None, bundle=None, article=None, *, root=None, application=None):
    """Raise the existing GateError on an unresolved, changed or foreign input.

    Plan validates acquisition/analysis/disposition/Plan mapping, never future
    article text. Execution/final additionally bind ADOPT to current application
    components. EXCLUDE/NO_IMPACT still need sufficient acquired/analysed data.
    """
    require(stage in {'topic', 'plan', 'execution', 'final'}, 'RESEARCH_STAGE_INVALID')
    body = (bundle or {}).get('payload', bundle or {})
    owner = _owner(state) if state is not None else body.get('revision_scope', body.get('upstream_state', body))
    if state is None and body.get('research_request') and not owner.get('research_request'):
        owner = body
    if not enabled(state, bundle):
        return {'status': 'LEGACY_UNDECLARED', 'obligations_checked': 0, 'limitations': [HOST_LIMIT]}
    from .execution_integrity import file_proof
    request_ref = owner.get('research_request')
    require(root is not None and request_ref, 'RESEARCH_NEEDS_RECONCILIATION: current user request reference missing')
    request = load(file_proof(root, request_ref))
    require(request.get('origin') == 'HOST_USER_MESSAGE' and request.get('source_ref') and
            request.get('statement') and request.get('revision'), 'RESEARCH_APPROVAL_SOURCE_INVALID')
    for key in ('brand', 'run_id'):
        expected = (bundle or {}).get(key) or owner.get(key)
        if expected:
            require(request.get(key) == expected, 'RESEARCH_APPROVAL_SCOPE_CHANGED:' + key)
    declared = request.get('research_obligations')
    rows = owner.get('research_obligations')
    require(isinstance(declared, list) and isinstance(rows, list), 'RESEARCH_NEEDS_RECONCILIATION: obligation inventory missing')
    specs = [obligation_spec(row) for row in declared]
    require(len({row['obligation_id'] for row in specs}) == len(specs), 'RESEARCH_OBLIGATION_DUPLICATE')
    actual_specs = [obligation_spec(row) for row in rows]
    require(actual_specs == specs, 'RESEARCH_REQUIRED_SOURCE_MISSING_OR_CHANGED')
    if stage == 'topic':
        rows = [row for row in rows if str(row['source']).strip().casefold() == 'semrush']
    require(all(row['revision'] == request['revision'] for row in rows), 'RESEARCH_REQUEST_REVISION_CHANGED')
    wechat_requested = request.get('wechat_reference') is True or any(
        context.get('wechat_reference') is True for context in _research_contexts(state, bundle)
    )
    require(not wechat_requested or any(_wechat_source(spec['source']) for spec in specs),
            'RESEARCH_REQUIRED_WECHAT_SOURCE_MISSING')
    if bundle is not None:
        require(body.get('research_request') == request_ref and body.get('research_obligations') == rows,
                'RESEARCH_PLAN_DEPENDENCIES_CHANGED')
    components = {c['component_id'] for c in body.get('synthesis', {}).get('components', [])}
    applications = {r.get('component_id'): r for r in (application or {}).get('components', [])}
    if stage in {'execution', 'final'} and any(row.get('disposition', {}).get('decision') == 'ADOPT' for row in rows):
        require(isinstance(article, str) and application is not None and
                application.get('article_hash') == digest(article.encode('utf-8')),
                'RESEARCH_ARTICLE_APPLICATION_CHANGED: article hash')
        if (bundle or {}).get('content_hash'):
            require(application.get('plan_bundle_hash') == bundle['content_hash'], 'RESEARCH_ARTICLE_APPLICATION_CHANGED: Plan hash')
    dispositions = []
    for row in rows:
        spec = obligation_spec(row)
        identity = spec['obligation_id']
        require(row.get('approval_ref') == request_ref, 'RESEARCH_APPROVAL_REFERENCE_CHANGED:' + identity)
        waiver = row.get('waiver')
        if waiver is not None:
            require(waiver in request.get('research_waivers', []) and waiver.get('obligation_id') == identity and
                    waiver.get('obligation_hash') == digest(spec) and waiver.get('reason') and
                    waiver.get('revision') == request['revision'], 'RESEARCH_WAIVER_NOT_APPROVED:' + identity)
            dispositions.append({'obligation_id': identity, 'disposition': 'USER_WAIVED'})
            continue
        inputs = row.get('accepted_inputs')
        require(isinstance(inputs, list) and inputs, 'RESEARCH_REQUIRED_SOURCE_MISSING:' + identity)
        ids, input_hashes, texts = set(), [], {}
        wechat_ids, wechat_capture_hashes = set(), set()
        is_wechat = _wechat_source(spec['source'])
        for item in inputs:
            require(isinstance(item, dict) and item.get('dataset_id') and item['dataset_id'] not in ids,
                    'RESEARCH_ACCEPTED_INPUT_DUPLICATE_OR_INVALID:' + identity)
            ids.add(item['dataset_id'])
            require(all(item.get(key) == spec[key] for key in ('source', 'operation', 'scope', 'period')) and
                    item.get('source_locator'), 'RESEARCH_ACCEPTED_SOURCE_SCOPE_CHANGED:' + identity)
            captured = file_proof(root, item)
            require(item.get('capture_status') == 'CAPTURED', 'RESEARCH_ACQUISITION_INCOMPLETE:' + identity)
            require(type(item.get('row_count')) is int and item['row_count'] > 0 and
                    item.get('sufficiency') == 'SUFFICIENT', 'RESEARCH_INSUFFICIENT_DATA:' + identity)
            if is_wechat:
                article_id = _wechat_article_id(item['source_locator'])
                require(article_id is not None, 'RESEARCH_WECHAT_SOURCE_LOCATOR_INVALID:' + identity)
                wechat_ids.add(article_id)
                wechat_capture_hashes.add(item['sha256'])
            texts[item['dataset_id']] = captured.read_text(encoding='utf-8-sig')
            input_hashes.append(digest(item))
        # An approved exact URL is a bounded read, with no claim of broad research coverage.
        specified_article = _wechat_article_id(spec['source']) if is_wechat else None
        if specified_article is not None:
            require(specified_article in wechat_ids, 'RESEARCH_WECHAT_REQUESTED_ARTICLE_MISSING:' + identity)
        elif is_wechat:
            require(min(len(wechat_ids), len(wechat_capture_hashes)) >= WECHAT_MIN_ARTICLES,
                    'RESEARCH_WECHAT_THIN_EVIDENCE:' + identity)
        require(row.get('analysis_ref'), 'RESEARCH_ANALYSIS_MISSING:' + identity)
        analysis_path = file_proof(root, row['analysis_ref'])
        analysis = load(analysis_path)
        require(analysis.get('obligation_hash') == digest(spec) and
                analysis.get('request_sha256') == request_ref['sha256'] and
                analysis.get('input_hashes') == input_hashes, 'RESEARCH_ANALYSIS_INPUT_CHANGED:' + identity)
        require(isinstance(analysis.get('analysis'), str) and analysis['analysis'].strip() and
                analysis.get('findings'), 'RESEARCH_ANALYSIS_MISSING:' + identity)
        for finding in analysis['findings']:
            require(finding.get('dataset_id') in texts and finding.get('quote') and
                    finding['quote'] in texts[finding['dataset_id']] and finding.get('reason'),
                    'RESEARCH_ANALYSIS_LOCATOR_INVALID:' + identity)
        decision = row.get('disposition', {})
        require(decision.get('decision') in {'ADOPT', 'EXCLUDE', 'NO_IMPACT'} and decision.get('reason') and
                decision.get('decision_ref'), 'RESEARCH_DISPOSITION_MISSING:' + identity)
        require(decision.get('input_hashes') == input_hashes and
                decision.get('analysis_sha256') == row['analysis_ref']['sha256'] and
                decision.get('obligation_hash') == digest(spec), 'RESEARCH_DECISION_INPUT_CHANGED:' + identity)
        mapped = decision.get('component_ids', [])
        require(isinstance(mapped, list) and len(mapped) == len(set(mapped)), 'RESEARCH_COMPONENT_MAP_INVALID:' + identity)
        if decision['decision'] == 'ADOPT':
            require(mapped, 'RESEARCH_ADOPTED_COMPONENT_MISSING:' + identity)
        if bundle is not None:
            require(set(mapped) <= components, 'RESEARCH_PLAN_COMPONENT_MISSING:' + identity)
        if stage in {'execution', 'final'} and decision['decision'] == 'ADOPT':
            require(isinstance(article, str) and application is not None, 'RESEARCH_ARTICLE_APPLICATION_MISSING:' + identity)
            for component_id in mapped:
                applied = applications.get(component_id, {})
                start, end = applied.get('start'), applied.get('end')
                require(applied.get('verdict') == 'PASS' and applied.get('reason') and applied.get('quote') and
                        type(start) is int and type(end) is int and 0 <= start < end <= len(article) and
                        article[start:end] == applied['quote'], 'RESEARCH_ARTICLE_APPLICATION_CHANGED:' + identity)
        dispositions.append({'obligation_id': identity, 'disposition': decision['decision']})
    return {'status': 'PASS', 'verification_scope': 'LOCAL_FILE_BINDINGS', 'stage': stage,
            'obligations_checked': len(rows), 'request_sha256': request_ref['sha256'],
            'dispositions': dispositions, 'limitations': [HOST_LIMIT], 'business_effect_verified': False}
