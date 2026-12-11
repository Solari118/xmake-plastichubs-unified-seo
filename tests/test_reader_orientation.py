import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from reference_engine.core import GateError, digest, seal  # noqa: E402
from reference_engine.gates import article_hash  # noqa: E402
from reference_engine.reader_orientation import (  # noqa: E402
    CRITERIA, orientation_required, validate_comprehension, validate_orientation,
)


class ReaderOrientationTests(unittest.TestCase):
    def setUp(self):
        self.brand = 'PlasticHubs'
        self.run_id = 'synthetic-reader-test'
        self.text = 'PTFE can slowly change shape under a steady load. This is called creep.'
        self.orientation = {
            'actor': 'user', 'decision': 'approved', 'approval_id': 'synthetic-only',
            'source_ref': 'synthetic-test-fixture', 'user_statement': '偏向无专业知识的大众',
            'timestamp': '2026-09-24T00:00:00Z', 'scope': '偏向无专业知识的大众',
            'kind': 'reader_orientation',
            'subject_hash': digest({'brand': self.brand, 'run_id': self.run_id}),
            'brand': self.brand, 'run_id': self.run_id,
        }
        self.quality = seal('ArticleQualityReview', {}, brand=self.brand, run_id=self.run_id,
                            producer='seo-geo-content-auditor')

    def review(self, *, grade=10.4, points=4):
        marks = {key: {'point': 1 if index < points else 0, 'reason': 'synthetic fixture',
                       'quote': self.text if index < points else ''}
                 for index, key in enumerate(sorted(CRITERIA))}
        payload = {
            'article_hash': article_hash(self.text),
            'orientation_hash': digest(self.orientation),
            'quality_review_hash': self.quality['content_hash'],
            'choice': self.orientation['scope'],
            'writer_context': 'synthetic-writer', 'auditor_context': 'synthetic-auditor',
            'criteria': marks, 'estimated_us_grade': grade,
            'grade_method': 'synthetic SMOG fixture', 'grade_limitations': 'not a real article',
            'score': points, 'maximum': 4,
        }
        return seal('ReaderComprehensionReview', payload, brand=self.brand,
                    run_id=self.run_id, producer='seo-geo-content-auditor')

    def test_choice_is_not_inferred_from_funnel_or_serp(self):
        self.assertEqual(validate_orientation(self.orientation, self.brand, self.run_id),
                         '偏向无专业知识的大众')
        invalid = {**self.orientation, 'scope': 'BOFU'}
        with self.assertRaises(GateError):
            validate_orientation(invalid, self.brand, self.run_id)

    def test_old_frozen_article_is_compatible_but_new_writing_waits(self):
        old = {'created_at': '2026-09-20T00:00:00Z'}
        new = {'created_at': '2026-09-28T00:00:00Z'}
        self.assertFalse(orientation_required(old, article_present=True))
        self.assertTrue(orientation_required(old, article_present=False))
        self.assertTrue(orientation_required(new, article_present=True))

    def test_four_point_review_passes_and_low_score_requires_revision(self):
        passed = validate_comprehension(self.review(), self.text, self.orientation,
                                        self.quality, self.brand, self.run_id)
        self.assertEqual((passed['status'], passed['score']), ('PASS', 4))
        failed = validate_comprehension(self.review(points=3), self.text,
                                        self.orientation, self.quality, self.brand, self.run_id)
        self.assertEqual((failed['status'], failed['score']), ('REVISION_REQUIRED', 3))

    def test_out_of_band_grade_and_stale_article_fail(self):
        with self.assertRaises(GateError):
            validate_comprehension(self.review(grade=8.0), self.text,
                                   self.orientation, self.quality, self.brand, self.run_id)
        with self.assertRaises(GateError):
            validate_comprehension(self.review(), self.text + ' Changed.',
                                   self.orientation, self.quality, self.brand, self.run_id)


if __name__ == '__main__':
    unittest.main()
