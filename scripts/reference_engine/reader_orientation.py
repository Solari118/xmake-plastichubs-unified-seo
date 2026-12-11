"""Independent user choice and supplemental Blog comprehension gate."""
from __future__ import annotations

from datetime import datetime, timezone

from .core import approve, digest, require, verify
from .gates import article_hash

CHOICES = {'偏向科普文', '偏向无专业知识的大众'}
CUTOVER = datetime(2026, 9, 27, 16, 0, tzinfo=timezone.utc)  # 2026-09-28 Asia/Shanghai
CRITERIA = {'plain_language', 'logical_signposts', 'terms_and_evidence', 'us_grade_9_12'}


def orientation_required(bundle: dict, *, article_present: bool) -> bool:
    """Grandfather frozen pre-cutover articles, not new writing from old Plans."""
    created = datetime.fromisoformat(bundle['created_at'].replace('Z', '+00:00'))
    require(created.tzinfo is not None, 'Plan creation date must include timezone')
    return not (article_present and created < CUTOVER)


def validate_orientation(record: dict, brand: str, run_id: str) -> str:
    require(isinstance(record, dict), 'reader orientation must be a user decision record')
    choice = record.get('scope')
    require(choice in CHOICES, 'reader orientation must use one of the two user-approved choices')
    approve(record, 'reader_orientation', digest({'brand': brand, 'run_id': run_id}), brand, run_id=run_id)
    return choice


def validate_comprehension(review: dict, text: str, orientation: dict, quality: dict,
                           brand: str, run_id: str) -> dict:
    """Validate the extra 0-4 Audit score without changing the established 20-point rubric."""
    body = verify(review, 'ReaderComprehensionReview', brand)
    require(review['producer_role'] == 'seo-geo-content-auditor' and review['run_id'] == run_id,
            'reader comprehension must come from the independent Audit owner/run')
    require(body.get('article_hash') == article_hash(text), 'reader review article changed')
    require(body.get('orientation_hash') == digest(orientation), 'reader choice changed')
    require(body.get('quality_review_hash') == quality['content_hash'], '20-point Audit review changed')
    require(body.get('choice') == validate_orientation(orientation, brand, run_id), 'reader review choice mismatch')
    require(body.get('auditor_context') and body.get('writer_context')
            and body['auditor_context'] != body['writer_context'], 'independent reader review context missing')
    marks = body.get('criteria', {})
    require(set(marks) == CRITERIA, 'reader comprehension requires exactly four criteria')
    for key, mark in marks.items():
        require(type(mark.get('point')) is int and mark['point'] in {0, 1} and mark.get('reason'),
                'invalid reader criterion: ' + key)
        if mark['point']:
            require(mark.get('quote') and mark['quote'] in text,
                    'reader point lacks current article evidence: ' + key)
    grade = body.get('estimated_us_grade')
    require(body.get('grade_method') and body.get('grade_limitations'),
            'grade method and limitations required')
    require(grade is None or (type(grade) in {float, int} and 0 <= grade <= 20),
            'invalid estimated US grade')
    if marks['us_grade_9_12']['point']:
        require(grade is not None and 9 <= grade <= 12,
                'US grade 9-12 point requires an in-band estimate')
    total = sum(mark['point'] for mark in marks.values())
    require(body.get('score') == total and body.get('maximum') == 4,
            'reader score does not match criterion records')
    return {'score': total, 'maximum': 4, 'status': 'PASS' if total == 4 else 'REVISION_REQUIRED',
            'estimated_us_grade': grade, 'choice': body['choice']}
