"""Bind user-facing Blog completion to actual validated files, not prose tags."""
from pathlib import Path
import re

from .blog_word_count import assess_blog_word_count
from .core import GateError, child, digest, load, require

VERSION = 'reader-delivery-20261028-3'
DELIVERABLES = {
    'ARTICLE_BODY': '01_Illustrated_Article_EN.docx',
    'CHINESE_REVIEW': '02_Chinese_Review_Draft.docx',
    'FAQ_SNIPPET': '03_FAQ_Accordion_EN.docx',
    'IMAGE_FIELDS': '04_Image_Fields_EN.docx',
    'README': '05_Publishing_Guide.docx',
}

class ReaderWordCountError(GateError):
    def __init__(self, count, artifact):
        super().__init__(
            f"{count['error']} ({artifact}: {count['english_body_words']} counted, "
            f"{count['minimum_english_body_words']} required)"
        )
        self.word_count = count
        self.artifact = artifact


def validate_output_exception(root, instruction):
    from .execution_integrity import file_proof
    require(isinstance(instruction, dict),
            'DELIVERY_OVERRIDE_REQUIRED: retain the actual user instruction event; a bare string cannot waive the package')
    event = load(file_proof(root, instruction))
    require(event.get('origin') == 'HOST_USER_MESSAGE' and event.get('source_ref') and
            event.get('scope') == 'DELIVERY_FORMAT_OVERRIDE',
            'DELIVERY_OVERRIDE_REQUIRED: retain the actual scoped user event')
    statement = event.get('statement', '')
    require(isinstance(statement, str), 'delivery override statement missing')
    denied = re.search(
        r'(?:不是|并非|不要只|不只|不只是|不单).{0,20}(?:纯文字|文字草稿|text.only)'
        r'|\b(?:do not|don\x27t|not|never|avoid|instead of)\b[^.!?;,\n]{0,55}'
        r'\b(?:text[- ]only|plain text|markdown|html)\b'
        r'|\b(?:alongside|in addition to|as well as|together with|and|with|plus|keep|retain|preserve)\b'
        r'[^.!?;,\n]{0,55}\b(?:complete (?:wordpress|word|publishing|file)|full (?:wordpress|word|publishing|file)|wordpress package|word and images)\b'
        r'|(?:另外|额外|同时|还要|也要|并保留|保留).{0,30}(?:完整.{0,8}(?:文件包|Word|发布包)|Word.{0,8}图片)', statement, re.I)
    explicit = re.search(
        r'(?:只要|仅要|只需|仅需|只输出)[^，。；,.;\n]{0,16}?(?:纯文字|文字草稿|Markdown|整篇\s*HTML|全文\s*HTML)'
        r'|(?:请)?(?:输出|提供|给我|生成).{0,12}(?:整篇|全文)\s*(?:文章\s*)?HTML(?:代码)?'
        r'|(?:(?:^|[.;:\n])\s*(?:please\s+)?(?:provide|give|output|send|return|use)\b|'
        r'\bI (?:want|need)\b|\b(?:can|could|would) you (?:please )?(?:provide|give|output|send|return)\b)[^.!?;,\n]{0,45}'
        r'\b(?:text[- ]only|plain text only|only (?:a )?text draft|only (?:the )?markdown|'
        r'full[- ]article html|entire article in html)\b', statement, re.I)
    require(explicit and not denied,
            'DELIVERY_OVERRIDE_REQUIRED: output body, continue, rerun, or finish do not change delivery format')
    affirmative = explicit.group(0)
    if re.search(r'(?:整篇|全文)\s*(?:文章\s*)?HTML|full[- ]article html|entire article in html', affirmative, re.I):
        event['_validated_format'] = 'HTML'
    elif re.search(r'\bmarkdown\b', affirmative, re.I):
        event['_validated_format'] = 'MARKDOWN'
    else:
        event['_validated_format'] = 'TEXT_ONLY'
    return event


def _local_proof(root, proof):
    """Permit old QA paths only when they resolve inside this exact run root."""
    from .execution_integrity import file_proof
    require(isinstance(proof, dict), 'visual evidence needs a path/hash')
    value = dict(proof)
    path = Path(value.get('path', ''))
    if path.is_absolute():
        resolved = path.resolve()
        require(resolved.is_relative_to(Path(root).resolve()), 'visual evidence escapes run directory')
        value['path'] = resolved.relative_to(Path(root).resolve()).as_posix()
    return file_proof(root, value)


def validate_visual_review(root, handoff, contract, archive_sha256):
    """Check reviewed section needs, not a fixed target number of pictures."""
    from .execution_integrity import file_proof
    source = file_proof(root, handoff.get('article_source', {}))
    source_hash = handoff['article_source']['sha256']
    text = source.read_text(encoding='utf-8-sig')
    sections = {match.group(1).strip(): match.group(2) for match in
                re.finditer(r'^## ([^\n]+)\n(.*?)(?=^## |\Z)', text, re.M | re.S)}
    require(sections, 'visual coverage needs the current article sections')
    coverage = load(file_proof(root, handoff.get('visual_coverage', {})))
    require(coverage.get('status') == 'PASS' and coverage.get('article_sha256') == source_hash,
            'visual coverage review missing or stale')
    rows = coverage.get('sections', [])
    require({row.get('heading') for row in rows} == set(sections),
            'every current H2 needs a visual-need assessment')
    known = {image['filename'] for image in contract['images']}
    for row in rows:
        need = row.get('need')
        require(need in {'REQUIRED','OPTIONAL','NOT_NEEDED'} and row.get('reason') and
                row.get('reader_question') and row.get('quote') and
                row['quote'] in sections[row['heading']], 'visual need must bind the actual section wording')
        images = row.get('images', [])
        require(isinstance(images, list) and set(images) <= known, 'visual coverage refers to an absent image')
        require(need != 'REQUIRED' or images, 'required explanatory visual is missing; three other images do not waive it')
    preview = handoff.get('review_preview', {})
    require(preview.get('status') in {'READY_FOR_USER_REVIEW','USER_REVIEWED'} and
            preview.get('article_sha256') == source_hash and preview.get('archive_sha256') == archive_sha256,
            'current review preview required before file completion')
    require(isinstance(preview.get('url'), str) and preview['url'].startswith(('http://','https://')),
            'review preview needs an openable URL')
    file_proof(root, preview.get('file', {}))
    screenshot = file_proof(root, preview.get('screenshot', {}))
    require(screenshot.suffix.lower() == '.png', 'review preview screenshot required')


def validate_reader_handoff(root, handoff, formats=None, plan=None):
    """Re-open the ZIP and all bound QA evidence on every completion attempt."""
    from .execution_integrity import file_proof
    from validate_reader_package import validate, extract_article_markdown, extract_faq_html
    require(isinstance(handoff, dict) and handoff.get('contract_version') == VERSION,
            'READER_PACKAGE_REQUIRED: fixed Blog delivery handoff is missing')
    archive = file_proof(root, handoff.get('archive', {}))
    contract = load(file_proof(root, handoff.get('contract', {})))
    require(contract.get('profile') == 'manual_blog_review',
            'READER_PACKAGE_REQUIRED: generic packages cannot replace the Blog package')
    actual = validate(archive, contract)
    require(actual.get('status') == 'PASS', 'reader package has a known unresolved layout issue')
    validate_visual_review(root, handoff, contract, actual['archive_sha256'])
    deliverables = handoff.get('deliverables', {})
    require(set(deliverables) == set(DELIVERABLES), 'reader handoff needs all five current deliverable proofs')
    for role, name in DELIVERABLES.items():
        file_proof(root, deliverables[role])
        require(deliverables[role]['sha256'] == contract['entries'][name]['sha256'],
                'ZIP deliverable differs from current file: ' + role)
    if formats is not None:
        for role in ('ARTICLE_BODY', 'FAQ_SNIPPET', 'IMAGE_FIELDS'):
            rows = [row for row in formats if row.get('role') == role]
            require(len(rows) == 1 and rows[0].get('sha256') == deliverables[role]['sha256'],
                    'ZIP deliverable differs from runtime format: ' + role)
    if actual['image_count'] < 3:
        revision = (plan or {}).get('WRITER_PLAN_BUNDLE', {}).get('payload', {}).get('revision_scope', {})
        require(revision.get('kind') == 'EXISTING_ARTICLE_REVISION' and revision.get('preserve_strategy') is True,
                'retained-image exception needs the current accepted revision Plan')
        baseline = contract['retained_image_baseline']
        declared = revision.get('image_baseline') or {
            'path': revision.get('baseline_path'), 'sha256': revision.get('baseline_sha256')}
        original = file_proof(root, declared)
        require(original.suffix.lower() == '.docx' and original.resolve() ==
                (archive.parent / baseline['path']).resolve() and
                declared['sha256'] == baseline['sha256'] and
                baseline.get('revision_scope_hash') == digest(revision),
                'retained images do not bind the accepted revision baseline')
    receipt = load(file_proof(root, handoff.get('receipt', {})))
    for key in ('status', 'archive_sha256', 'entry_count', 'image_count'):
        require(receipt.get(key) == actual[key], 'reader package receipt missing or stale: ' + key)
    visual = load(file_proof(root, handoff.get('visual_qa', {})))
    require(visual.get('status') == 'PASS', 'reader package visual QA incomplete')
    expected = {name: value['sha256'] for name, value in contract['entries'].items() if name.endswith('.docx')}
    documents = visual.get('documents', [])
    require(len(documents) == len(expected) and {d.get('file') for d in documents} == set(expected),
            'all five Word documents need current visual evidence')
    for document in documents:
        require(document.get('sha256') == expected[document['file']] and document.get('visual_qa') == 'PASS',
                'Word visual review does not bind the delivered document')
        pages = document.get('page_images', [])
        require(type(document.get('pages')) is int and document['pages'] > 0 and
                len(pages) == document['pages'], 'every Word page needs rendered evidence')
        require(len({p.get('path') for p in pages}) == len(pages), 'repeated page evidence')
        for page in pages:
            path = _local_proof(root, page)
            require(path.suffix.lower() == '.png', 'Word page evidence must be a rendered PNG')
    faq = visual.get('faq', {})
    faq_file = file_proof(root, deliverables['FAQ_SNIPPET'])
    faq_html = extract_faq_html(faq_file.read_bytes())
    require(faq.get('artifact_sha256') == deliverables['FAQ_SNIPPET']['sha256'] and
            faq.get('html_sha256') == contract.get('faq_html_sha256') and
            faq.get('question_count') == len(re.findall(r'<details\b', faq_html)),
            'FAQ visual evidence does not bind the current snippet')
    require(all(faq.get(key) == 'PASS' for key in
                ('desktop_render', 'mouse_expand_all', 'keyboard_enter_collapse', 'mobile_render')),
            'FAQ needs desktop/mobile rendering and mouse/keyboard verification')
    evidence = faq.get('evidence', [])
    require(len(evidence) >= 2, 'FAQ render evidence missing')
    for item in evidence:
        _local_proof(root, item)
    source = file_proof(root, handoff['article_source'])
    source_count = assess_blog_word_count(source.read_bytes().decode('utf-8'), plan)
    require(source_count['article_sha256'] == handoff['article_source']['sha256'],
            'English article changed during word count')
    if source_count['status'] != 'PASS':
        raise ReaderWordCountError(source_count, 'article_source')
    word_docx = file_proof(root, deliverables['ARTICLE_BODY'])
    word_docx_bytes = word_docx.read_bytes()
    docx_sha256 = digest(word_docx_bytes)
    require(docx_sha256 == deliverables['ARTICLE_BODY']['sha256'],
            'English article Word document changed during word count')
    delivered_count = assess_blog_word_count(extract_article_markdown(word_docx_bytes), plan)
    delivered_count['docx_sha256'] = docx_sha256
    if delivered_count['status'] != 'PASS':
        raise ReaderWordCountError(delivered_count, 'english_article_docx')
    return {
        'status': 'PASS', 'contract_version': VERSION, 'archive': str(archive),
        'word_count': source_count, 'delivered_word_count': delivered_count,
        'archive_sha256': actual['archive_sha256'], 'entry_count': actual['entry_count'],
        'image_count': actual['image_count'], 'word_documents': len(documents),
        'visual_pages': sum(d['pages'] for d in documents),
        'scope': 'Manual publishing files only; not an SEO release verdict or live deployment',
    }
