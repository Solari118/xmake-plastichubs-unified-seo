"""File-backed post-publication checkpoint handoff and review readiness."""
from datetime import date, datetime, timedelta, timezone
from math import isfinite
from urllib.parse import urlsplit

from cta_policy import DOMAINS

from .core import atomic, digest, load, require, verify
from .execution_integrity import file_proof


DAYS = (30, 60, 90)


def _datetime(value):
    timestamp = datetime.fromisoformat(value)
    require(timestamp.tzinfo is not None, 'timestamp must have a timezone')
    return timestamp


def publication_plan(root, reference, *, run_id, brand=None, article=None, final_gate=None):
    """Read the actual live handoff, then derive stable checkpoint identities."""
    publication = load(file_proof(root, reference))
    require(publication['scope'] == 'LIVE' and publication['terminal_state'] == 'COMPLETED',
            'completed LIVE publication handoff required')
    published = _datetime(publication['timestamp'])
    require(published <= datetime.now(timezone.utc), 'publication time is in the future')
    url = publication['url']
    target = urlsplit(url)
    require(target.scheme == 'https' and target.hostname and target.netloc == target.hostname
            and target.path.rstrip('/') and not target.query and not target.fragment,
            'published canonical HTTPS URL required')
    article_ref = publication['article']
    gate_ref = publication['final_gate']
    file_proof(root, article_ref)
    require(article is None or article_ref['path'] == article, 'publication article path changed')
    require(final_gate is None or gate_ref['path'] == final_gate, 'publication final gate path changed')
    gate = load(file_proof(root, gate_ref))
    require(gate['final_blog_release_gate'] == 'PASS', 'publication final gate failed')
    writer = gate.get('writer_v9_release')
    if writer is not None:
        result = verify(writer, 'WriterReleaseReceipt', brand)
        require(writer['run_id'] == run_id and result['scope'] == 'LIVE'
                and result['status'] == 'PASS' and result['article_hash'] == article_ref['sha256'],
                'publication final gate run, scope or article changed')
        brand = writer['brand']
    else:
        require(publication.get('run_id') == run_id and publication.get('brand') == brand
                and brand in {'PlasticHubs', 'XMAKE'}, 'legacy publication identity required')

    host = DOMAINS.get(brand)
    require(host and target.hostname in (host, 'www.' + host),
            'published URL differs from the publishing owner')

    router = load(file_proof(root, publication['router']))['result']
    require(router['current_stage'] == 'final-output' and router['terminal_state'] == 'COMPLETED'
            and router['detail']['scope'] == 'LIVE', 'publication router is not a completed LIVE route')
    public = load(file_proof(root, publication['public_verification']))
    require(public['status'] == 'PASS' and public['url'] == url
            and type(publication['post_id']) is int and publication['post_id'] > 0
            and public['post_id'] == publication['post_id'] and public['article'] == article_ref
            and _datetime(public['timestamp']) <= published, 'public verification is not for this publication')
    pub_date = published.date()
    identity = {'run_id': run_id, 'brand': brand, 'published_url': url,
                'publication_date': pub_date.isoformat(), 'publication_sha256': reference['sha256']}
    return {**identity, 'publication_ref': reference, 'checkpoint_plan_id': digest(identity),
            'provider_execution_authorized': False,
            'article_sha256': article_ref['sha256'],
            'writer_plan_hash': (writer or {}).get('dependencies', {}).get('WriterPlanBundle'),
            'checkpoints': [
                {'review_day': days, 'checkpoint_id': digest([identity, days]),
                 'due_date': (pub_date + timedelta(days=days)).isoformat(),
                 'data_window': {'start': pub_date.isoformat(),
                                 'end': (pub_date + timedelta(days=days - 1)).isoformat()}}
                for days in DAYS
            ]}


def persist_checkpoints(root, plan):
    """Persist an immutable plan; review outcomes stay in the route event ledger."""
    path = root / 'performance-checkpoints' / (plan['checkpoint_plan_id'] + '.json')
    if path.exists():
        stored = load(path)
        # A second validated locator for the exact publication bytes is a retry.
        require({**stored, 'publication_ref': stored['publication_ref']['sha256']}
                == {**plan, 'publication_ref': plan['publication_ref']['sha256']},
                'stored performance checkpoint plan changed')
    else:
        atomic(path, plan)


def _provider_evidence(root, ref, source, plan, checkpoint):
    evidence = load(file_proof(root, ref))
    require(evidence['source'] == source and evidence['published_url'] == plan['published_url']
            and evidence['data_window'] == checkpoint['data_window'],
            f'{source}: source, published URL or dated measurement window changed')
    timestamp = _datetime(evidence['captured_at'])
    require(date.fromisoformat(checkpoint['due_date']) <= timestamp.date()
            and timestamp <= datetime.now(timezone.utc), f'{source}: unusable capture time')
    if source == 'ga4' and evidence.get('status') == 'UNAVAILABLE':
        require(isinstance(evidence.get('reason'), str) and evidence['reason'].strip(),
                'ga4: explicit evidence gap needs a reason')
        return 'UNAVAILABLE'
    require(evidence['status'] == 'AVAILABLE', f'{source}: usable dated measurement evidence required')
    raw = load(file_proof(root, evidence['raw_response']))
    require(isinstance(raw, dict) and raw['published_url'] == plan['published_url']
            and raw['data_window'] == checkpoint['data_window']
            and raw['source'] == source, f'{source}: raw measurement scope changed')
    rows = raw['rows']
    require(isinstance(rows, list) and isinstance(raw.get('dimensions'), list)
            and set(raw['dimensions']) >= ({'page', 'query'} if source == 'gsc' else {'landing_page'}),
            f'{source}: required measurement grain missing')
    columns = {'clicks', 'impressions', 'ctr', 'position'} if source == 'gsc' else {'sessions', 'conversions'}
    require(isinstance(raw.get('metrics'), list) and set(raw['metrics']) >= columns,
            f'{source}: required measurement columns missing')
    page_dimension = 'page' if source == 'gsc' else 'landing_page'
    for row in rows:
        require(isinstance(row, dict) and all(type(row.get(column)) in (int, float) and
                isfinite(row[column]) and row[column] >= 0 for column in columns),
                f'{source}: invalid measurements')
        require(row.get(page_dimension) == plan['published_url']
                and (source != 'gsc' or isinstance(row.get('query'), str)),
                f'{source}: measurement row is outside the requested page/query scope')
    return 'AVAILABLE' if rows else 'MEASURED_EMPTY'


def review_readiness(root, run_id, request):
    """Enter analysis only with exact dated inputs; no provider calls or diagnosis."""
    detail = {'provider_execution_authorized': False, 'performance_verified': False}
    try:
        plan = publication_plan(root, request['publication_receipt'], run_id=run_id, brand=request.get('brand'))
        detail['performance_checkpoint_plan'] = plan
        day = request['review_day']
        require(type(day) is int and day in DAYS, 'review_day must be 30, 60 or 90')
        checkpoint = next(row for row in plan['checkpoints'] if row['review_day'] == day)
        detail['checkpoint'] = checkpoint
        require(date.fromisoformat(checkpoint['due_date']) <= datetime.now(timezone.utc).date(), 'checkpoint is not due')
        brief = load(file_proof(root, request['plan_brief']))
        require(brief['RUN_ID'] == run_id and brief['BRAND'] == plan['brand']
                and isinstance(brief.get('ARTICLE_ARCHETYPE'), str) and brief['ARTICLE_ARCHETYPE'].strip(),
                'current release Plan metadata required')
        require(brief.get('STRUCTURE_REFERENCE_MODE') in {'single', 'multi-source'},
                'current released structure-reference mode required')
        if plan['writer_plan_hash']:
            verify(brief['WRITER_PLAN_BUNDLE'], 'WriterPlanBundle', plan['brand'])
            require(brief['WRITER_PLAN_BUNDLE']['content_hash'] == plan['writer_plan_hash'],
                    'review Plan differs from the released writer Plan')
        links = load(file_proof(root, request['internal_link_manifest']))
        require(isinstance(links, dict) and links.get('brand') == plan['brand']
                and links.get('run_id', run_id) == run_id
                and (links.get('target_url') or links.get('proposed_new_article_url')) == plan['published_url']
                and links.get('article_sha256', plan['article_sha256']) == plan['article_sha256'],
                'review link manifest differs from the released page or article')
        outcomes = {source: _provider_evidence(root, request[source], source, plan, checkpoint)
                    for source in ('gsc', 'ga4')}
        detail['provider_evidence_status'] = outcomes
        detail['evidence_scope'] = 'LOCAL_FILE_BACKED_SCOPE_CHECK'
    except (ValueError, TypeError, KeyError, AttributeError, OSError) as exc:
        return 'WAITING_FOR_PERFORMANCE_DATA', {**detail, 'reason': str(exc)}
    return 'PHASE_READY', detail
