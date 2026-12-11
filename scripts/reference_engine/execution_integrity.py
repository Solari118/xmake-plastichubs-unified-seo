"""File-backed runtime checks; status strings are not execution evidence."""
import hashlib
import importlib.util
import re
from pathlib import Path
from .core import child, load, require


def file_proof(root, item):
    require(isinstance(item, dict) and item.get('path') and item.get('sha256'), 'file evidence path/hash required')
    path = child(root, item['path'])
    require(path.is_file(), 'missing evidence file: ' + str(path))
    require(hashlib.sha256(path.read_bytes()).hexdigest() == item.get('sha256'),
            'changed evidence file: ' + str(path))
    return path


def validate_profile_completion(root, source):
    """Validate retained host evidence; the host authenticates actual task origin."""
    event = load(file_proof(root, source.get('review_completion', {})))
    require(event.get('origin') == 'HOST_TASK_RESULT' and event.get('status') == 'COMPLETED' and
            event.get('task_id') and event.get('writer_task_id') and event['task_id'] != event['writer_task_id'],
            'actual independent profile task completion required')
    require(event.get('input_scope') == 'SNAPSHOT_ONLY' and
            event.get('snapshot_hash') == source['snapshot']['content_hash'] and
            event.get('review_hash') == source['review']['content_hash'],
            'profile host review inputs/output changed')
    file_proof(root, event['raw_result'])
    return event


def assets(root, image_path, metadata_path):
    images = load(child(root, image_path))
    metadata = load(child(root, metadata_path))
    validator = Path(__file__).resolve().parents[2] / 'skills/wordpress-image-metadata/scripts/validate_image_metadata.py'
    spec = importlib.util.spec_from_file_location('image_metadata_gate', validator)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    errors, _ = module.validate_manifest(metadata)
    require(not errors, 'image metadata: ' + '; '.join(errors))
    rows = images.get('assets', [])
    require(rows, 'image inventory empty')
    ids = [x['asset_id'] for x in rows]
    require(len(ids) == len(set(ids)), 'duplicate image identity')
    mapped = {x['asset_id']: x for x in metadata['assets']}
    require(set(ids) == set(mapped), 'image/metadata inventory mismatch')
    for row in rows:
        require(row.get('visual_qa') == 'PASS', 'image visual QA incomplete')
        require(row.get('generation_status') == 'PASS' or row.get('asset_origin') in {'RETAINED_ORIGINAL','APPROVED_RETOUCH'}, 'image origin/generation evidence incomplete')
        for prefix in ('public', 'word'):
            file_proof(root, {'path': row[prefix + '_file'], 'sha256': row[prefix + '_sha256']})
        require(mapped[row['asset_id']]['file'] == row['public_file'], 'metadata points to another image')
        require(row.get('placement') and row.get('purpose'), 'image placement/purpose missing')


def execution(root, proof, text, plan, quality=None, bundle=None, applied=None, current_state=None):
    """Host completion records remain the trust boundary, not invented context names."""
    require(proof.get('article_hash') == hashlib.sha256(text.encode()).hexdigest(), 'execution article changed')
    from .research_consumption import enabled, validate_research_consumption
    if enabled(current_state, bundle):
        require(bundle and applied, 'RESEARCH_ARTICLE_APPLICATION_MISSING: execution needs the current application')
        validate_research_consumption('execution', state=current_state, bundle=bundle, article=text,
                                      root=root, application=applied.get('payload', applied))
    review = proof.get('independent_review', {})
    require(review.get('writer_task_id') and review.get('auditor_task_id') and
            review['writer_task_id'] != review['auditor_task_id'], 'distinct actual review tasks required')
    event = load(file_proof(root, review['completion_record']))
    require(event.get('task_id') == review['auditor_task_id'] and event.get('status') == 'COMPLETED'
            and event.get('article_hash') == proof['article_hash'] and event.get('origin') == 'HOST_TASK_RESULT',
            'host review completion missing or stale')
    file_proof(root, event['raw_result'])
    require(event.get('input_scope') == 'FROZEN_HANDOFF', 'review context not isolated')
    if str(plan.get('WRITER_CONTRACT_VERSION', '')).startswith('9'):
        from .marketing import policy_binding
        require(quality and bundle, 'review output and reference bundle required')
        require(event.get('review_hash') == quality['content_hash'] and
                event.get('plan_bundle_hash') == bundle['content_hash'] and
                event.get('marketing_policy_binding') == policy_binding(),
                'host review used stale policy/references or another review output')
        if bundle['payload'].get('writing_contract') is not None:
            require(applied and event.get('application_review_hash') == applied.get('content_hash') and
                    quality['payload'].get('application_review_hash') == applied.get('content_hash'),
                    'host review did not bind the current component acceptance review')
    expected = {plan['PRIMARY_KEYWORD'], *plan.get('SECONDARY_KEYWORDS', [])}
    records = proof.get('keywords', [])
    require(len(records) == len(expected) and {x.get('keyword') for x in records} == expected,
            'Plan keyword coverage inventory mismatch')
    for row in records:
        require(row.get('reason'), 'keyword coverage reason missing')
        if row['keyword'] == plan['PRIMARY_KEYWORD']:
            require(row.get('status') == 'COVERED', 'primary keyword must be covered')
        if row.get('status') == 'COVERED':
            require(row.get('quote') and row['quote'] in text, 'keyword coverage quote absent')
            pattern = r'(?<!\w)' + r'\s+'.join(re.escape(word) for word in row['keyword'].split()) + r'(?!\w)'
            require(re.search(pattern, row['quote'], re.IGNORECASE), 'coverage quote does not contain keyword')
        else:
            require(row.get('status') == 'JUSTIFIED_OMISSION', 'keyword disposition invalid')
    catalog = load(Path(__file__).resolve().parents[2] / 'config/writer-external-rules.json')
    checks = proof.get('external_rules', [])
    expected_rules = {x['id'] for x in catalog['semantic_checks']}
    require(len(checks) == len(expected_rules) and {x.get('id') for x in checks} == expected_rules,
            'external semantic rule coverage incomplete')
    for row in checks:
        require(row.get('reason') and row.get('decision'), 'external rule adjudication missing')
        require(row.get('quote') and row['quote'] in text, 'external rule needs grounded text')
        if str(plan.get('WRITER_CONTRACT_VERSION', '')).startswith('9'):
            require(row['decision'] in {'KEEP_JUSTIFIED','REWRITE_APPLIED'}, 'external rule must record justified retention or applied rewrite')
            if row['decision'] == 'REWRITE_APPLIED':
                before=file_proof(root,row.get('before_draft',{})).read_text(encoding='utf-8-sig')
                require(row.get('before_quote') and row['before_quote'] in before and row['before_quote'] != row['quote'],
                        'external rewrite needs actual previous draft wording and changed final wording')


def delivery(root, manifest, required_inputs=(), plan=None):
    inputs = manifest.get('inputs', [])
    require(set(required_inputs) <= {x.get('path') for x in inputs}, 'delivery input binding incomplete')
    for item in inputs:
        file_proof(root, item)
    require(manifest.get('formats'), 'delivered format inventory required')
    if plan is not None and str(plan.get('WRITER_CONTRACT_VERSION', '')).startswith('9'):
        profile = manifest.get('delivery_profile')
        require(profile in {'PROSE_WITH_SEPARATE_FAQ', 'EXPLICIT_ALTERNATIVE'}, 'delivery profile required')
        if profile == 'PROSE_WITH_SEPARATE_FAQ':
            roles = {r.get('role') for r in manifest['formats']}
            require({'ARTICLE_BODY','FAQ_SNIPPET','IMAGE_FIELDS','IMAGE_PACKAGE'} <= roles,
                    'complete prose package needs body, FAQ, image fields and image files')
            require(any(r.get('role') == 'ARTICLE_BODY' and r['path'].lower().endswith('.docx') for r in manifest['formats']),
                    'readable illustrated Word body required')
        else:
            from .reader_delivery import validate_output_exception
            exception = validate_output_exception(root, manifest.get('user_output_instruction'))
            body = [row for row in manifest['formats'] if row.get('role') == 'ARTICLE_BODY']
            require(len(body) == 1, 'format override needs one actual article body')
            path = file_proof(root, body[0])
            kind = exception['_validated_format']
            if kind == 'HTML':
                text = path.read_text(encoding='utf-8-sig')
                require(path.suffix.lower() in {'.html','.htm','.txt'} and
                        re.search(r'<(?:article|h[1-6])\b', text, re.I) and re.search(r'<p\b', text, re.I),
                        'HTML override needs the actual full-article HTML file, not a plain-text substitute')
            elif kind == 'MARKDOWN':
                require(path.suffix.lower() == '.md', 'Markdown override needs the actual Markdown article')
            else:
                require(path.suffix.lower() in {'.txt','.md'}, 'text-only override needs the actual text draft')
    if plan is not None:
        metadata = load(file_proof(root, manifest['publishing_metadata']))
        require(metadata.get('primary_keyword') == plan['PRIMARY_KEYWORD'] and
                set(metadata.get('secondary_keywords', [])) == set(plan.get('SECONDARY_KEYWORDS', [])),
                'publishing keyword roles differ from Plan')
    image_assets = []
    metadata_assets = []
    for item in inputs:
        if item['path'].lower().endswith('.json'):
            value = load(child(root, item['path']))
            if value.get('assets') and all('word_sha256' in a for a in value['assets']):
                image_assets = value['assets']
            elif value.get('assets') and all('media_default_alt' in a for a in value['assets']):
                metadata_assets = value['assets']
    if plan is not None and str(plan.get('WRITER_CONTRACT_VERSION', '')).startswith('9') and manifest.get('delivery_profile') == 'PROSE_WITH_SEPARATE_FAQ':
        require(image_assets and metadata_assets, 'complete illustrated package needs actual asset and metadata inventories')
    for row in manifest['formats']:
        file_proof(root, row)
        require(row.get('structural_qa') == 'PASS', 'format structural QA incomplete')
        if row.get('role') == 'FAQ_SNIPPET':
            snippet_path = child(root,row['path'])
            if manifest.get('delivery_profile') == 'PROSE_WITH_SEPARATE_FAQ':
                require(snippet_path.suffix.lower() == '.docx', 'default accordion FAQ must be a Word document')
                from validate_reader_package import extract_faq_html
                snippet = extract_faq_html(snippet_path.read_bytes())
            else:
                snippet = snippet_path.read_text(encoding='utf-8-sig')
            require('<details' in snippet.lower() and '<summary' in snippet.lower(), 'accordion FAQ snippet missing')
        if row.get('role') == 'IMAGE_FIELDS' and manifest.get('delivery_profile') == 'PROSE_WITH_SEPARATE_FAQ':
            require(row['path'].lower().endswith('.docx'), 'image fields must be illustrated Word, not a text inventory')
        if row.get('role') == 'IMAGE_PACKAGE':
            from .document_payload import inspect_image_package
            inspect_image_package(child(root,row['path']), [a['public_sha256'] for a in image_assets])
        if row['path'].lower().endswith('.docx'):
            require(row.get('visual_qa') == 'PASS', 'DOCX visual QA pending; Structural QA Only')
            file_proof(root, row['visual_evidence'])
            from .document_payload import inspect_docx
            expected = dict(row.get('content_inventory', {}))
            if row.get('role', 'ARTICLE_BODY') == 'ARTICLE_BODY':
                if plan is not None and str(plan.get('WRITER_CONTRACT_VERSION', '')).startswith('9'):
                    require({'table_count','hyperlink_targets','text_quotes'} <= set(expected), 'DOCX content inventory incomplete')
                    require(expected['text_quotes'], 'DOCX current body wording proof required')
                body = [a for a in image_assets if a.get('role','BODY') != 'FEATURED']
                expected['image_sha256'] = [a['word_sha256'] for a in body]
                expected['body_image_count'] = len(body)
            elif row.get('role') == 'IMAGE_FIELDS':
                expected['body_image_count'] = len(metadata_assets)
                expected['text_quotes'] = [str(a[key]) for a in metadata_assets
                    for key in ('media_default_alt','page_instance_alt','title','description') if a.get(key)]
            inspect_docx(child(root,row['path']), expected)
    if plan is not None and str(plan.get('WRITER_CONTRACT_VERSION', '')).startswith('9') and manifest.get('delivery_profile') == 'PROSE_WITH_SEPARATE_FAQ':
        from .reader_delivery import validate_reader_handoff
        source = (manifest.get('reader_package') or {}).get('article_source', {})
        current = [item for item in inputs if item.get('path') == required_inputs[-1]] if required_inputs else [
            item for item in inputs if Path(item.get('path','')).suffix.lower() in {'.md','.txt','.html','.htm'}]
        require(len(current) == 1 and all(source.get(key) == current[0].get(key) for key in ('path','sha256')),
                'visual coverage source differs from the current runtime article proof')
        validate_reader_handoff(root, manifest.get('reader_package'), manifest['formats'], plan)
