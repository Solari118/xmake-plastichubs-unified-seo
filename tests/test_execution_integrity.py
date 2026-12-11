"""Negative release probes; file-backed fixtures, not live review proof."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from reference_engine.execution_integrity import file_proof, delivery, assets, execution
from topic_opportunity import next_step


class IntegrityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def put(self, name, value):
        path = self.root / name
        path.write_text(value, encoding='utf-8')
        return {'path': name, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}

    def test_changed_file(self):
        proof = self.put('a.md', 'original')
        self.assertTrue(file_proof(self.root, proof).is_file())
        (self.root / 'a.md').write_text('changed')
        with self.assertRaises(ValueError): file_proof(self.root, proof)

    def test_missing_manifests(self):
        with self.assertRaises(OSError): assets(self.root, 'missing.json', 'missing2.json')

    def test_structural_word_not_complete(self):
        row = self.put('a.docx', 'fixture bytes')
        with self.assertRaisesRegex(ValueError, 'visual QA pending'):
            delivery(self.root, {'formats': [{**row, 'structural_qa': 'PASS'}]})

    def test_required_input_binding(self):
        row = self.put('a.md', 'ok')
        with self.assertRaisesRegex(ValueError, 'binding incomplete'):
            delivery(self.root, {'formats': [{**row, 'structural_qa': 'PASS'}]}, ['images.json'])

    def test_valid_file_delivery(self):
        row = self.put('a.md', 'ok')
        delivery(self.root, {'inputs': [row], 'formats': [{**row, 'structural_qa': 'PASS'}]}, ['a.md'])

    def test_revised_keyword_requires_review(self):
        result = next_step({'adopted_input': {'primary_keyword': 'new'}, 'keyword_revision': {'former_keyword': 'old'}}, self.root)
        self.assertEqual(result['current_stage'], 'topic-audit')
        self.assertNotEqual(result['terminal_state'], 'COMPLETED')

    def test_context_label_cannot_replace_host_result(self):
        text = 'article'
        with self.assertRaises((KeyError, ValueError)):
            execution(self.root, {'article_hash': hashlib.sha256(text.encode()).hexdigest(),
                      'independent_review': {'writer_task_id': 'writer', 'auditor_task_id': 'auditor'}}, text, {})

    def test_grounded_execution_and_wrong_keyword_inventory(self):
        text = 'Acrylic comparison article.'
        digest = hashlib.sha256(text.encode()).hexdigest()
        raw = self.put('raw.txt', 'file-backed fixture; not a real host review')
        event = self.put('event.json', json.dumps({'origin': 'HOST_TASK_RESULT', 'task_id': 'audit',
                         'status': 'COMPLETED', 'article_hash': digest, 'input_scope': 'FROZEN_HANDOFF', 'raw_result': raw}))
        catalog = json.loads((Path(__file__).resolve().parents[1] / 'config/writer-external-rules.json').read_text())
        proof = {'article_hash': digest, 'independent_review': {'writer_task_id': 'write', 'auditor_task_id': 'audit',
                 'completion_record': event}, 'keywords': [{'keyword': 'acrylic', 'status': 'COVERED', 'quote': text, 'reason': 'fixture'}],
                 'external_rules': [{'id': x['id'], 'quote': text, 'reason': 'fixture', 'decision': 'KEEP'} for x in catalog['semantic_checks']]}
        plan = {'PRIMARY_KEYWORD': 'acrylic'}
        execution(self.root, proof, text, plan)
        proof['keywords'] = []
        with self.assertRaisesRegex(ValueError, 'keyword coverage'):
            execution(self.root, proof, text, plan)

    def test_metadata_keyword_drift(self):
        row = self.put('a.md', 'ok')
        meta = self.put('meta.json', json.dumps({'primary_keyword': 'wrong'}))
        with self.assertRaisesRegex(ValueError, 'keyword roles'):
            delivery(self.root, {'formats': [{**row, 'structural_qa': 'PASS'}], 'publishing_metadata': meta}, plan={'PRIMARY_KEYWORD': 'acrylic'})


if __name__ == '__main__': unittest.main()
