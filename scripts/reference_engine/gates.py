"""Writer v9 gates. Semantic judgments remain independent, evidence-bound inputs.

Hashes detect stale artifacts, not whether a model or a human told the truth.
The host owns role isolation and approval-event authenticity.
"""
import json
from .core import GateError,approve,canonical,connection,digest,require,seal,verify
from .profiles import audit_profile

COMPONENTS={'opening_answer','problem_frame','definition','mechanism','process','comparison','decision_rule','condition_boundary','failure_mode','diagnostic','case','worked_example','evidence_unit','table','checklist','transition','faq','cta','ending'}
SCORE_DIMENSIONS={'intent':3,'depth':4,'seo':2,'citation':2,'brand':3,'trust':3,'structure':2,'readiness':1}
HARD_CHECKS={'brand','factual_accuracy','originality','approved_intent','faq_cta','query_ownership','reference_application'}
ORIGINALITY_LAYERS={'exact_ngram','semantic','structure','source_concentration','internal_query_overlap'}
EDITORIAL_PAGE_TYPES={'blog','editorial-blog','article','technical-article','knowledge-guide','guide'}


def article_hash(text):return digest(text.encode('utf-8'))


def writing_contract(body, brand, run_id):
    """Validate only selected strategy obligations, using the existing Plan."""
    contract = body.get('writing_contract')
    if contract is None:
        require(not body.get('research_request'), 'WRITING_CONTRACT_MISSING: reconciled new requests need a writing contract')
        return None
    require(isinstance(contract, dict), 'WRITING_CONTRACT_INVALID')
    from .execution_integrity import file_proof
    event = json.loads(file_proof(body['run_directory'], contract.get('approval_ref', {})).read_text(encoding='utf-8-sig'))
    approved = {k: v for k, v in contract.items() if k != 'approval_ref'}
    require(event.get('origin') == 'HOST_USER_MESSAGE' and event.get('source_ref') and event.get('statement') and
            event.get('brand') == brand and event.get('run_id') == run_id and
            event.get('writing_contract') == approved, 'WRITING_TARGET_NOT_APPROVED_OR_CHANGED')
    if event.get('research_obligations'):
        require(body.get('research_request') == contract.get('approval_ref'),
                'WRITING_APPROVED_RESEARCH_NOT_COMPILED')
    target = contract.get('style_target', {})
    require(all(isinstance(target.get(k), str) and target[k].strip() for k in ('reader', 'tone', 'form', 'basis')),
            'WRITING_STYLE_TARGET_INCOMPLETE')
    components = {c['component_id']: c for c in body.get('synthesis', {}).get('components', [])}
    affected = contract.get('affected_components')
    require(isinstance(affected, list) and affected and len(affected) == len(set(affected)) and
            set(affected) <= set(components), 'WRITING_AFFECTED_COMPONENT_INVALID')
    for name in ('hard_constraints', 'preserve_items', 'selected_rules'):
        require(isinstance(contract.get(name), list), 'WRITING_CONTRACT_MISSING:' + name)
    require(all(isinstance(item, str) and item.strip() for item in contract['hard_constraints']), 'WRITING_HARD_CONSTRAINT_INVALID')
    seen = set()
    source_hashes = {r['profile']['content_hash'] for r in body.get('references', [])}
    for rule in contract['selected_rules']:
        require(rule.get('rule_id') and rule['rule_id'] not in seen and rule.get('reason') and
                rule.get('decision') in {'ADAPT', 'EXCLUDE'}, 'WRITING_RULE_DECISION_INVALID')
        seen.add(rule['rule_id'])
        require(rule.get('profile_hash') in source_hashes or rule.get('source_ref') == event['source_ref'],
                'WRITING_RULE_SOURCE_NOT_APPROVED')
        if rule.get('profile_hash') in source_hashes:
            source = next(r for r in body['references'] if r['profile']['content_hash'] == rule['profile_hash'])
            rules = source['profile']['payload']['semantic']['style_card'].get('rules', [])
            index = rule.get('profile_rule_index')
            require(type(index) is int and 0 <= index < len(rules) and rule.get('rule_hash') == digest(rules[index]),
                    'WRITING_PROFILE_RULE_CHANGED')
        if rule['decision'] == 'ADAPT':
            require(rule.get('component_ids') and set(rule['component_ids']) <= set(affected), 'WRITING_RULE_COMPONENT_MISSING')
    required_components = set(affected)
    for obligation in body.get('research_obligations', []):
        if obligation.get('disposition', {}).get('decision') == 'ADOPT':
            required_components.update(obligation['disposition'].get('component_ids', []))
    require(required_components <= set(components), 'WRITING_RESEARCH_COMPONENT_MISSING')
    for identity in required_components:
        component = components[identity]
        checks = component.get('acceptance_check')
        checks = [checks] if isinstance(checks, str) else checks
        require(component.get('section_id') and isinstance(checks, list) and checks and
                all(isinstance(check, str) and check.strip() for check in checks) and len(checks) == len(set(checks)),
                'WRITING_COMPONENT_SECTION_OR_ACCEPTANCE_MISSING:' + identity)
    revision = body.get('revision_scope')
    if revision is not None:
        require(contract.get('revision_scope_hash') == digest(revision), 'WRITING_REVISION_SCOPE_CHANGED')
        if revision.get('style_target') is not None:
            require(contract['style_target'] == revision['style_target'], 'WRITING_REVISION_TARGET_CHANGED')
    require(len({item.get('item_id') for item in contract['preserve_items']}) == len(contract['preserve_items']),
            'WRITING_PRESERVE_ITEM_DUPLICATE')
    for item in contract['preserve_items']:
        baseline = file_proof(body['run_directory'], item.get('baseline_ref', {})).read_text(encoding='utf-8-sig')
        require(item.get('item_id') and item.get('fact_ref') and item.get('meaning') and
                item.get('baseline_quote') and item['baseline_quote'] in baseline,
                'WRITING_PRESERVE_BASELINE_MISSING')
    return contract


def _component_application(item, component, text):
    from validate_heading_content_alignment import h2_section_spans
    section_id = component['section_id']
    ranges = h2_section_spans(text)
    if section_id == 'opening':
        bounds = [(0, h2_section_spans(text, include_heading=True)[0][1] if ranges else len(text))]
    else:
        bounds = [(start, end) for heading, start, end in ranges if heading == section_id]
    require(len(bounds) == 1 and item.get('section_id') == section_id, 'APPLICATION_TARGET_SECTION_CHANGED')
    left, right = bounds[0]
    require(left <= item['start'] < item['end'] <= right, 'APPLICATION_QUOTE_OUTSIDE_TARGET_SECTION')
    expected = component['acceptance_check']
    expected = [expected] if isinstance(expected, str) else expected
    checks = item.get('acceptance_checks', [])
    require(isinstance(checks, list) and len(checks) == len(expected) and
            [check.get('acceptance_check') for check in checks] == expected, 'APPLICATION_ACCEPTANCE_CHECK_MISSING_OR_CHANGED')
    for check in checks:
        start, end = check.get('start'), check.get('end')
        require(check.get('verdict') == 'PASS' and check.get('reason') and check.get('quote') and
                type(start) is int and type(end) is int and left <= start < end <= right and
                text[start:end] == check['quote'], 'APPLICATION_ACCEPTANCE_NOT_SATISFIED')


def serp(pack,brand,run_id):
    """Natural ranks and eligible benchmark indices are distinct, never relabeled."""
    require(pack.get('access_status')=='EXACT_VERIFIED','SERP access unresolved; sparse is not an access exception')
    require(pack.get('run_id')==run_id and pack.get('query') and pack.get('captured_at') and pack.get('source_ref'),'SERP provenance missing')
    rows=pack.get('scanned_results',[])
    require(10<=len(rows)<=50,'scan must include natural Top10 and stop by rank50')
    require([r.get('absolute_serp_rank') for r in rows]==list(range(1,len(rows)+1)),'scan ranks must be contiguous natural positions')
    require(len({r.get('url') for r in rows})==len(rows),'duplicate SERP URL')
    for row in rows:
        require(str(row.get('url','')).startswith(('https://','http://')) and row.get('source_ref') and row.get('page_type'),'missing SERP evidence')
        require(type(row.get('eligible')) is bool,'eligible classification required')
        if row['eligible']:
            require(str(row['page_type']).strip().lower() in EDITORIAL_PAGE_TYPES,'non-Blog page cannot enter eligible Blog benchmark')
        if not row['eligible']:require(row.get('exclusion_reason'),'missing exclusion reason')
    eligible=[r for r in rows if r['eligible']][:10]
    raw=pack.get('RAW_SERP_TOP10')
    require(raw==rows[:10],'RAW_SERP_TOP10 must preserve the first ten actual results, all types')
    require(all(r.get('primary_intent') for r in raw),'natural Top10 intent classification missing')
    chosen=pack.get('eligible_blog_results',[])
    require(len(chosen)==len(eligible),'eligible inventory mismatch')
    for i,(chosen_row,observed) in enumerate(zip(chosen,eligible),1):
        require(chosen_row.get('benchmark_index')==i and chosen_row.get('absolute_serp_rank')==observed['absolute_serp_rank'] and chosen_row.get('url')==observed['url'],'eligible ordering or rank changed')
    if len(eligible)<10:
        require(len(rows)==50 or pack.get('results_exhausted_evidence'),'sparse result requires exhausted scan evidence')
        subject=digest({k:v for k,v in pack.items() if k!='sparse_approval'})
        approval=pack.get('sparse_approval')
        approve(approval,'sparse_benchmark',subject,brand,run_id=run_id)
        require(approval['scope']==('SPARSE_5_TO_9' if len(eligible)>=5 else 'SPARSE_BELOW_5'),'sparse approval tier mismatch')
    return eligible


def plan_bundle(bundle,brand,run_id):
    b=verify(bundle,'WriterPlanBundle',brand)
    from .marketing import policy_binding, revision_scope
    require(b.get('marketing_policy_binding') == policy_binding(), 'Plan marketing policy changed or missing; replay affected dependencies')
    require(bundle['run_id']==run_id,'run mismatch')
    from pathlib import Path
    from topic_opportunity import next_step,digest as upstream_digest
    revision=b.get('revision_scope')
    if revision is not None:
        require(b.get('run_directory') and b.get('reference_selection_mode') in {'USER_SUPPLIED', 'USER_STYLE_INSTRUCTION'}, 'revision reference provenance missing')
        revision_scope(revision, Path(b['run_directory']), brand)
        if not revision.get('reference_urls'):
            require(b.get('reference_selection_mode') == 'USER_STYLE_INSTRUCTION' and b.get('writing_contract'),
                    'text-only revision needs the approved writing contract')
        require(not b.get('serp'), 'supplied references must not masquerade as ranked SERP evidence')
        eligible=[{'url':url} for url in revision.get('reference_urls', [])]
    else:
        upstream=b.get('upstream_state')
        require(isinstance(upstream,dict) and b.get('run_directory'),'actual v8 upstream state and run directory required')
        checked=next_step(upstream,Path(b['run_directory']))
        require(checked.get('current_stage')=='plan' and checked.get('terminal_state')=='PHASE_READY','v8 upstream topic/CTA gate not passed')
        require(b.get('upstream_cta_hash')==upstream_digest(upstream['cta']) and b.get('upstream_topic_hash')==upstream['cta']['topic_hash'],'upstream topic/CTA hash mismatch')
        eligible=serp(b.get('serp',{}),brand,run_id)
    require(b.get('reference_mode')=='COMPOSITE_REFERENCE','v9 composite reference mode required')
    expectations=b.get('CURRENT_SERP_EXPECTATION_MAP',{})
    require(isinstance(expectations,dict) and expectations.get('reader_tasks') and expectations.get('required_coverage') and expectations.get('differentiation_opportunities') and expectations.get('limits'),'structured current SERP expectation map required')
    if revision is None:require(b.get('upstream_topic_hash') and b.get('upstream_cta_hash'),'approved upstream handoff required')
    sources=b.get('references',[])
    if revision is None:
        selection=b.get('reference_selection',{})
        require(isinstance(selection,dict),'reference selection record missing')
        records=selection.get('candidates',[])
        require(selection.get('contract')=='BEST_FIVE_FROM_ELIGIBLE_TEN_V1' and
                len(records)==len(eligible),'all eligible Blog candidates need project-fit selection records')
        selected=[]
        for index,(candidate,observed) in enumerate(zip(records,eligible),1):
            require(candidate.get('url')==observed['url'] and
                    candidate.get('benchmark_index')==index and
                    candidate.get('absolute_serp_rank')==observed['absolute_serp_rank'],
                    'reference selection changed eligible inventory order or rank')
            require(type(candidate.get('selected')) is bool and
                    all(isinstance(candidate.get(key),str) and candidate[key].strip() for key in
                        ('intent_fit','structure_value','evidence_value','style_value','transfer_limits','reason')),
                    'reference selection needs an evidence-based decision for every candidate')
            if candidate['selected']:selected.append(candidate['url'])
        require(len(selected)==min(5,len(eligible)),'select five best-fit Blog references from the eligible inventory')
        require(selection.get('selected_urls')==selected,'selected reference order must match candidate decisions')
        require(isinstance(selection.get('project_fit_rationale'),str) and selection['project_fit_rationale'].strip(),
                'project-fit comparison rationale missing')
    else:
        selected=revision.get('reference_urls', [])
    require(len(sources)==len(selected),'every selected reference needs one full profile')
    require(all(isinstance(source, dict) and all(isinstance(source.get(key), dict) for key in ('snapshot', 'profile', 'review'))
                for source in sources), 'Top5 URL inventory is not full reference analysis and independent review')
    urls={x['snapshot']['payload']['source_key'] for x in sources}
    require(urls==set(selected),'full profiles must match the selected references')
    require(len(urls)==len(sources),'duplicate reference source')
    source_hashes=set()
    for source in sources:
        snap=source['snapshot'];profile=source['profile'];review=source['review']
        require(snap['brand']==brand and snap['run_id']==run_id,'reference scope mismatch')
        from .execution_integrity import validate_profile_completion
        validate_profile_completion(Path(b['run_directory']), source)
        receipt=audit_profile(snap,profile,review)
        require(receipt['payload']['status']=='PASS','profile independent audit failed')
        require(source.get('admission_receipt',{}).get('profile_id') and source.get('admission_receipt',{}).get('status')=='ADMITTED','Route A references must persist as well as Route B')
        source_hashes.add(profile['content_hash'])
    db=connection(b.get('library_path',''))
    try:
        for source in sources:
            row=db.execute('SELECT brand,payload FROM profiles WHERE id=?',(source['admission_receipt']['profile_id'],)).fetchone()
            require(row and row[0]==brand,'profile admission not found in actual library')
            stored=json.loads(row[1])
            require(not stored.get('evaluation_only') and stored['snapshot']['payload']['text_hash']==source['snapshot']['payload']['text_hash'],'held-out or mismatched admission')
        row=db.execute('SELECT payload FROM receipts WHERE id=? AND kind=?',(b.get('retrieval',{}).get('content_hash'),'retrieval')).fetchone()
        require(row and row[0]==canonical(b.get('retrieval')),'retrieval receipt not found in actual library')
    finally:db.close()
    retrieval=verify(b.get('retrieval',{}),'RetrievalReceipt',brand)
    require(b['retrieval']['run_id']==run_id,'retrieval run mismatch')
    require(retrieval.get('query')==(revision['primary_keyword'] if revision is not None else b['serp']['query']),'retrieval query mismatch')
    if revision is not None:
        strategy = revision['baseline_strategy']
        for key in ('intent', 'article_type'):
            require(retrieval.get(key) == strategy[key], 'revision retrieval changed baseline '+key+'; return to upstream topic review')
        for key in ('selected_primary_intent', 'selected_content_format'):
            require(b.get(key) == strategy[key], 'revision Plan changed baseline '+key+'; return to upstream topic review')
    require(retrieval.get('status') in {'MATCHED','LIBRARY_EMPTY','NO_SUITABLE_MATCH'},'retrieval missing or semantic fallback incomplete')
    require(type(retrieval.get('actual_rows_examined')) is int and retrieval.get('index_version'),'unverifiable retrieval receipt')
    s=b.get('synthesis',{})
    require(s.get('spine') and s.get('primary_advantage') and s.get('acceptance_criteria'),'synthesis spine/advantage acceptance required')
    components=s.get('components',[]);require(components,'missing synthesis components')
    ids=[c.get('component_id') for c in components]
    require(all(ids) and len(set(ids))==len(ids),'component IDs missing or duplicated')
    for c in components:
        require(c.get('type') in COMPONENTS and all(c.get(k) for k in ['reader_job','planned_location','function_to_preserve','originality_guard','acceptance_check']),'component function contract incomplete')
        require(set(c.get('depends_on',[]))<=set(ids[:ids.index(c['component_id'])]),'reader-job graph cycle or dependency after consumer')
        require(set(c.get('profile_hashes',[]))<=source_hashes,'component refers to unreviewed profile')
    require(s.get('compatibility_review',{}).get('status')=='PASS' and s['compatibility_review'].get('reason'),'incompatible source functions unresolved')
    require(not s.get('unresolved_conflicts'),'unresolved synthesis conflict')
    decisions=s.get('source_contributions',[])
    require({x.get('profile_hash') for x in decisions}==source_hashes,'every source needs explicit contribution or rejection')
    for d in decisions:require(d.get('decision') in {'ADAPT','EXCLUDE'} and d.get('reason'),'source contribution justification missing')
    for backlog in s.get('other_article_backlog',[]):require(backlog.get('status')=='RETURN_TO_TOPIC_APPROVAL','different article requires separate upstream approval')
    writing_contract(b, brand, run_id)
    from .research_consumption import validate_research_consumption
    validate_research_consumption('plan', bundle=bundle, root=Path(b['run_directory']))
    return b


def score(review,text,brand,run_id):
    r=verify(review,'ArticleQualityReview',brand)
    require(review['producer_role']=='seo-geo-content-auditor' and review['run_id']==run_id,'independent Audit owner/run required')
    require(r.get('article_hash')==article_hash(text),'quality review article changed')
    from .marketing import ROOT, validate_review
    from .core import load
    rubric = load(ROOT / 'config/writer-quality-rubric.json')
    require(r.get('rubric_version') == rubric['version'], 'stale or unsupported scoring rubric; historical scores are not current acceptance')
    validate_review(r.get('marketing_review'), text, brand, run_id)
    require(r.get('auditor_context') and r.get('auditor_context')!=r.get('writer_context') and r.get('writer_context'),'independent writer and audit contexts required')
    from .external import diagnose,reconcile
    diagnostics=r.get('style_diagnostics',{})
    observed=verify(diagnostics,'StyleDiagnostics',brand)
    require(diagnostics['run_id']==run_id and observed==diagnose(text,brand,run_id)['payload'],'style diagnostics not computed on current text/catalog')
    reconcile(text,diagnostics,r.get('style_adjudication',{}))
    checks=r.get('hard_checks',{})
    require(set(checks)==HARD_CHECKS,'hard gate coverage incomplete')
    for key,check in checks.items():
        require(check.get('verdict') in {'PASS','FAIL'} and check.get('evidence_ref') and check.get('reason'),'hard gate evidence missing: '+key)
    marks=r.get('criteria',{})
    expected={f'{d}.{i}' for d,n in SCORE_DIMENSIONS.items() for i in range(1,n+1)}
    require(set(marks)==expected,'exactly 20 criterion records required')
    for key,value in marks.items():
        require(type(value.get('point')) is int and value['point'] in {0,1} and value.get('reason'),'invalid criterion point/reason: '+key)
        if value['point']:
            require(value.get('evidence_ref'),'awarded point without evidence: '+key)
            if key != 'readiness.1':
                require(value.get('quote') and value['quote'] in text, 'awarded content point needs current article quote: ' + key)
    total=sum(x['point'] for x in marks.values())
    hard_fail=any(x['verdict']=='FAIL' for x in checks.values())
    return {'total':total,'maximum':20,'content_total':total-marks['readiness.1']['point'],'content_maximum':19,'delivery_readiness':marks['readiness.1']['point'],'verdict':'RED' if hard_fail or total<15 else 'YELLOW' if total<19 else 'GREEN','hard_fail':hard_fail}


def application(review,bundle,text,brand,run_id):
    r=verify(review,'ReferenceApplicationReview',brand)
    require(review['producer_role']=='seo-geo-content-auditor' and review['run_id']==run_id,'application audit owner/run required')
    require(r.get('article_hash')==article_hash(text) and r.get('plan_bundle_hash')==bundle['content_hash'],'application dependencies changed')
    components=bundle['payload']['synthesis']['components'];records=r.get('components',[])
    require(len(records)==len(components) and {x.get('component_id') for x in records}=={x['component_id'] for x in components},'application must audit each component')
    for item in records:
        require(item.get('verdict')=='PASS' and item.get('reason') and item.get('quote') and item['quote'] in text,'application missing actual final-text evidence')
        require(type(item.get('start')) is int and type(item.get('end')) is int and text[item['start']:item['end']]==item['quote'],'application location mismatch')
    contract = writing_contract(bundle['payload'], brand, run_id)
    if contract is not None:
        by_id = {c['component_id']: c for c in components}
        required_components = set(contract['affected_components'])
        for obligation in bundle['payload'].get('research_obligations', []):
            if obligation.get('disposition', {}).get('decision') == 'ADOPT':
                required_components.update(obligation['disposition'].get('component_ids', []))
        for item in records:
            if item['component_id'] in required_components:
                _component_application(item, by_id[item['component_id']], text)
        require(r.get('writing_contract_hash') == digest(contract), 'APPLICATION_WRITING_TARGET_CHANGED')
        require(r.get('hard_constraints_hash') == digest(contract['hard_constraints']) and
                r.get('hard_constraints_verdict') == 'PASS', 'APPLICATION_HARD_CONSTRAINTS_NOT_VERIFIED')
        preserved = r.get('preserve_items', [])
        expected = contract['preserve_items']
        require(len(preserved) == len(expected) and [x.get('item_id') for x in preserved] == [x['item_id'] for x in expected],
                'APPLICATION_PRESERVE_INVENTORY_MISSING')
        for item, source in zip(preserved, expected):
            require(item.get('verdict') == 'PASS' and item.get('meaning') == source['meaning'] and
                    item.get('source_item_hash') == digest(source) and
                    item.get('reason') and item.get('quote') and item['quote'] in text,
                    'APPLICATION_PRESERVED_MEANING_NOT_VERIFIED')
    from .research_consumption import validate_research_consumption
    validate_research_consumption('execution', bundle=bundle, article=text, root=bundle['payload']['run_directory'], application=r)
    require(r.get('source_concentration_review') and r.get('competitive_advantage_review',{}).get('verdict')=='PASS','missing competitive value/application review')
    return r


def originality(review,text,brand,run_id):
    r=verify(review,'OriginalityReview',brand)
    require(review['producer_role']=='seo-geo-content-auditor' and review['run_id']==run_id,'originality audit owner/run required')
    require(r.get('article_hash')==article_hash(text),'originality article changed')
    require(set(r.get('layers',{}))==ORIGINALITY_LAYERS,'five originality layers required')
    for name,item in r['layers'].items():
        require(item.get('verdict') in {'PASS','FAIL'} and item.get('method') and item.get('evidence_refs') and item.get('reason'),'originality layer evidence missing: '+name)
        require(item['verdict']=='PASS','unresolved originality finding: '+name)
    require(r.get('compared_source_hashes') and r.get('same_brand_corpus_hashes'),'external and recent internal comparisons required')
    require(r.get('plagiarism_probability') is None,'similarity is not plagiarism probability')
    for exception in r.get('exceptions',[]):require(all(exception.get(k) for k in ['scope','evidence_ref','reason','adjudicator']),'unscoped similarity exception')
    return r


def release(bundle,quality,applied,original,text,brand,run_id,approval,*,mode='PACKAGE',assets=None,override=None,reader_orientation=None,reader_review=None):
    body=plan_bundle(bundle,brand,run_id)
    q=score(quality,text,brand,run_id)
    reading=None
    from .reader_orientation import orientation_required,validate_orientation,validate_comprehension
    if orientation_required(bundle,article_present=True) or reader_orientation is not None:
        require(reader_orientation is not None and reader_review is not None,
                'new Blog release requires the user reader choice and separate comprehension score')
        validate_orientation(reader_orientation,brand,run_id)
        reading=validate_comprehension(reader_review,text,reader_orientation,quality,brand,run_id)
        require(reading['status']=='PASS','reader comprehension gate failed')
    if body.get('revision_scope') is not None:
        from .marketing import revision_scope
        baseline_hash=revision_scope(body['revision_scope'],body['run_directory'],brand)
        marketing=quality['payload']['marketing_review']
        require(marketing.get('revision_kind') == 'EXISTING_ARTICLE' and marketing.get('baseline_hash') == baseline_hash,
                'scoped article audit does not cover the retained original baseline')
    require(quality['payload'].get('plan_bundle_hash')==bundle['content_hash'],'quality review Plan dependency changed')
    if body.get('writing_contract') is not None:
        require(quality['payload'].get('application_review_hash') == applied.get('content_hash'),
                'quality review does not bind the current component acceptance review')
    application(applied,bundle,text,brand,run_id)
    from .research_consumption import validate_research_consumption
    research = validate_research_consumption('final', bundle=bundle, article=text, root=body['run_directory'], application=applied['payload'])
    o=originality(original,text,brand,run_id)
    from .similarity import compare
    corpus=o.get('corpus_snapshots',[])
    require(corpus,'actual same-brand corpus snapshots required')
    compared=compare(text,[s['snapshot'] for s in bundle['payload']['references']],corpus,brand)
    require(o.get('mechanical_comparison')==compared,'originality comparison missing, stale or not computed on actual sources')
    require(set(o['same_brand_corpus_hashes'])=={s['payload']['text_hash'] for s in corpus},'internal corpus comparison inventory mismatch')
    required={s['snapshot']['payload']['text_hash'] for s in bundle['payload']['references']}
    require(required<=set(o['compared_source_hashes']),'originality did not compare all reference sources')
    require(not q['hard_fail'],'hard failures cannot be waived')
    disposition='STANDARD'
    if q['verdict']!='GREEN':
        approve(override,'soft_quality_override',quality['content_hash'],brand,run_id=run_id)
        require(override['scope']=='SOFT_QUALITY_ONLY','override cannot waive a hard gate')
        disposition='ACCEPTED_WITH_OVERRIDE'
    approve(approval,'content',article_hash(text),brand,run_id=run_id)
    require(approval['scope']=='ARTICLE_CONTENT','wrong content approval scope')
    require(mode in {'PACKAGE','LIVE'},'invalid delivery mode')
    a=verify(assets or {},'DeliveryReview',brand)
    require(a.get('article_hash')==article_hash(text) and assets['run_id']==run_id and a.get('mode')==mode,'delivery scope changed')
    for key in ['images','image_metadata','internal_links','requested_formats']:
        require(a.get(key,{}).get('status') in {'PASS','NOT_APPLICABLE'} and a[key].get('evidence_ref') and a[key].get('reason'),'delivery validation missing: '+key)
        if a[key]['status']=='NOT_APPLICABLE':
            require(bundle['payload'].get('delivery_requirements',{}).get(key) is False,'required delivery check cannot be marked not applicable: '+key)
    if mode=='LIVE':
        approve(a.get('live_approval'),'live',a.get('change_set_hash'),brand,run_id=run_id)
        require(a.get('rendered_public_verification',{}).get('status')=='PASS','live rendered verification missing')
    dependencies={x['kind']:x['content_hash'] for x in [bundle,quality,applied,original,assets]}
    if reader_review is not None:dependencies[reader_review['kind']]=reader_review['content_hash']
    return seal('WriterReleaseReceipt',{'status':'PASS','scope':mode,'content_scope':'EXISTING_ARTICLE_REVISION' if body.get('revision_scope') else 'FULL_SEO_PIPELINE','article_hash':article_hash(text),'score':q,'reader_comprehension':reading,'disposition':disposition,'content_approval_id':approval['approval_id'],'live_performance_verified':False,
        'research_consumption': research, 'writing_contract_hash': digest(body['writing_contract']) if body.get('writing_contract') else None,
        'host_authority_verification': 'NOT_VERIFIED'},brand=brand,run_id=run_id,producer='manufacturing-content-pipeline',dependencies=dependencies)


def repair(state,*,event_id,changed_hashes,reason):
    """One shared two-cycle budget for style/originality/quality mutations."""
    require(event_id and reason and changed_hashes,'repair event must be attributable')
    result={**state,'repair_events':list(state.get('repair_events',[]))}
    old=next((x for x in result['repair_events'] if x['event_id']==event_id),None)
    if old:
        require(old['changed_hashes']==changed_hashes and old['reason']==reason,'idempotency key reused with different mutation')
        return result
    require(len(result['repair_events'])<2,'REVISION_REQUIRED: shared repair budget exhausted')
    result['repair_events'].append({'event_id':event_id,'changed_hashes':changed_hashes,'reason':reason})
    dirty=set(changed_hashes);artifacts=dict(result.get('artifacts',{}))
    while True:
        invalid=[key for key,item in artifacts.items() if key in dirty or item.get('content_hash') in dirty or set(item.get('dependencies',{}).values())&dirty]
        if not invalid:break
        for key in invalid:dirty.add(artifacts.pop(key).get('content_hash',key))
    result['artifacts']=artifacts;result['invalidated_hashes']=sorted(dirty)
    result['terminal_state']='REVISION_REQUIRED'
    return result
