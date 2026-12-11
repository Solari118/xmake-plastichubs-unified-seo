"""Finite v1 D/T regressions. All approvals/reviews here are file-backed fixtures.

These tests demonstrate local contracts and rejection paths, never host identity,
source authenticity, independent semantic quality or real article improvement.
"""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from reference_engine.core import GateError, digest, seal
from reference_engine.research_consumption import validate_research_consumption
from topic_opportunity import next_step, digest as upstream_digest


def put(root, name, value):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value if isinstance(value, str) else json.dumps(value), encoding='utf-8')
    return {'path': name, 'sha256': digest(path.read_bytes())}


def research_fixture(root, contract=None, *, source='SYNTHETIC_SOURCE',
                     locators=('fixture://row/1',), wechat_requested=False, duplicate_content=False):
    spec = {'obligation_id': 'D1-source', 'source': source, 'operation': 'read',
            'scope': {'brand': 'PlasticHubs', 'site': 'fixture.example'},
            'period': {'from': '2026-10-01', 'to': '2026-10-07'},
            'purpose': 'compare operating conditions', 'revision': 'r1'}
    event = {'origin': 'HOST_USER_MESSAGE', 'source_ref': 'SYNTHETIC_USER_EVENT',
             'brand': 'PlasticHubs', 'run_id': 'test',
             'statement': 'FILE-BACKED FIXTURE ONLY; no real human approval or live data',
             'revision': 'r1', 'research_obligations': [spec]}
    if contract is not None:
        event['writing_contract'] = copy.deepcopy(contract)
    if wechat_requested:
        event['wechat_reference'] = True
    request = put(root, 'request.json', event)
    inputs = [
        {**put(root, 'data.txt' if index == 0 else f'data-{index}.txt',
               'Dry resin has lower rework cost. Wet resin can fail acceptance.'
               + (f' Source evidence {index}.' if index and not duplicate_content else '')),
         'dataset_id': 'accepted-A' if index == 0 else f'accepted-{index}',
         'source': spec['source'], 'operation': spec['operation'],
         'scope': spec['scope'], 'period': spec['period'], 'source_locator': locator,
         'capture_status': 'CAPTURED', 'row_count': 1, 'sufficiency': 'SUFFICIENT'}
        for index, locator in enumerate(locators)
    ]
    hashes = [digest(item) for item in inputs]
    analysis = put(root, 'analysis.json', {'obligation_hash': digest(spec), 'request_sha256': request['sha256'],
        'input_hashes': hashes, 'analysis': 'The captured comparison supports an operating-condition boundary, not a causal performance claim.',
        'findings': [{'dataset_id': 'accepted-A', 'quote': 'Wet resin can fail acceptance.',
                      'reason': 'Retain the wet-condition failure boundary in the comparison.'}]})
    obligation = {**spec, 'approval_ref': request, 'accepted_inputs': inputs, 'analysis_ref': analysis,
        'disposition': {'decision': 'ADOPT', 'reason': 'Use the observed operating-condition boundary.',
            'decision_ref': 'existing-state#/research_obligations/0/disposition', 'input_hashes': hashes,
            'analysis_sha256': analysis['sha256'], 'obligation_hash': digest(spec), 'component_ids': ['c1']}}
    return {'research_request': request, 'research_obligations': [obligation]}


def adopted_state(research):
    topic = {'brand': 'PlasticHubs', 'primary_keyword': 'resin'}
    cta = {'mode': 'NONE', 'topic_hash': upstream_digest(topic)}
    def approval(kind, obj):
        return {'kind': kind, 'subject_hash': upstream_digest(obj), 'actor': 'user', 'decision': 'APPROVED',
                'user_statement': 'SYNTHETIC FIXTURE', 'timestamp': '2026-01-01T00:00:00Z'}
    return {'run_id': 'test', 'brand': 'PlasticHubs', 'adopted_input': topic,
            'topic_approval': approval('topic', topic), 'cta': cta, 'cta_approval': approval('cta', cta), **research}


class ResearchConsumptionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.research = research_fixture(self.root)
        self.state = adopted_state(self.research)
        self.bundle = seal('WriterPlanBundle', {**self.research, 'upstream_state': self.state,
            'synthesis': {'components': [{'component_id': 'c1'}]}}, brand='PlasticHubs', run_id='test', producer='fixture')
        self.text = 'Compare resin operating conditions and rework cost.'
        self.application = {'article_hash': digest(self.text.encode()), 'plan_bundle_hash': self.bundle['content_hash'],
            'components': [{'component_id': 'c1', 'verdict': 'PASS', 'reason': 'Synthetic acceptance decision.',
                'quote': self.text, 'start': 0, 'end': len(self.text)}]}

    def check(self, stage='plan', state=None, bundle=None, text=None, application=None):
        return validate_research_consumption(stage, state=self.state if state is None else state,
            bundle=self.bundle if bundle is None else bundle, root=self.root,
            article=self.text if text is None else text,
            application=self.application if application is None else application)

    def test_D1_valid_plan_and_current_application(self):
        for stage in ('plan', 'execution', 'final'):
            with self.subTest(stage=stage):
                result = self.check(stage)
                self.assertEqual(result['status'], 'PASS')
                self.assertFalse(result['business_effect_verified'])
                self.assertIn('NOT_VERIFIED', result['limitations'][0])

    def test_D2_adopted_is_not_a_source_waiver(self):
        self.state['research_obligations'] = []
        result = next_step(self.state, self.root)
        self.assertEqual(result['terminal_state'], 'BLOCKED', result)
        self.assertIn('RESEARCH_REQUIRED_SOURCE_MISSING', result['detail']['error'])

    def test_D3_capture_without_analysis_or_disposition(self):
        for missing in ('analysis_ref', 'disposition'):
            state = copy.deepcopy(self.state)
            state['research_obligations'][0].pop(missing)
            with self.subTest(missing=missing), self.assertRaises(GateError):
                validate_research_consumption('plan', state=state, root=self.root)

    def test_D4_decision_cannot_use_unaccepted_B(self):
        self.state['research_obligations'][0]['disposition']['input_hashes'] = ['unaccepted-B']
        with self.assertRaisesRegex(GateError, 'RESEARCH_DECISION_INPUT_CHANGED'):
            validate_research_consumption('plan', state=self.state, root=self.root)

    def test_D5_evidenced_non_adoption_needs_no_article_quote(self):
        for decision in ('EXCLUDE', 'NO_IMPACT'):
            state = copy.deepcopy(self.state)
            state['research_obligations'][0]['disposition'].update(decision=decision, component_ids=[])
            result = validate_research_consumption('final', state=state, root=self.root)
            self.assertEqual(result['status'], 'PASS')

    def test_D5_zero_failed_unknown_and_thin_are_not_sufficient(self):
        for count, sufficiency, captured in ((0, 'SUFFICIENT', 'CAPTURED'), (1, 'THIN', 'CAPTURED'),
                                             (1, 'UNKNOWN', 'CAPTURED'), (1, 'SUFFICIENT', 'FAILED')):
            state = copy.deepcopy(self.state)
            state['research_obligations'][0]['accepted_inputs'][0].update(row_count=count, sufficiency=sufficiency, capture_status=captured)
            with self.subTest(count=count, sufficiency=sufficiency, captured=captured), self.assertRaises(GateError):
                validate_research_consumption('plan', state=state, root=self.root)

    def test_D6_current_data_hash_invalidates_saved_analysis(self):
        (self.root / 'data.txt').write_text('Changed evidence.', encoding='utf-8')
        with self.assertRaisesRegex(GateError, 'changed evidence'):
            self.check()

    def test_D6_plan_component_change_invalidates_consumption(self):
        bundle = copy.deepcopy(self.bundle)
        bundle['payload']['synthesis']['components'][0]['component_id'] = 'different'
        with self.assertRaisesRegex(GateError, 'RESEARCH_PLAN_COMPONENT_MISSING'):
            self.check(bundle=bundle)

    def test_D6_article_change_invalidates_old_application(self):
        with self.assertRaisesRegex(GateError, 'article hash'):
            self.check('final', text=self.text + ' New condition.')

    def test_D6_latest_user_request_change_invalidates_old_binding(self):
        event = json.loads((self.root / 'request.json').read_text())
        event['revision'] = 'r2'
        put(self.root, 'request.json', event)
        with self.assertRaisesRegex(GateError, 'changed evidence'):
            self.check()

    def test_D8_actual_adopted_resume_command(self):
        put(self.root, 'state.json', self.state)
        command = [sys.executable, str(ROOT / 'scripts/route_task.py'), '--state', str(self.root / 'state.json'),
                   '--run-dir', str(self.root)]
        passed = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(passed.returncode, 0, passed.stdout + passed.stderr)
        self.assertEqual(json.loads(passed.stdout)['current_stage'], 'plan')
        self.state['research_obligations'][0].pop('analysis_ref')
        put(self.root, 'state.json', self.state)
        failed = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(failed.returncode, 2, failed.stdout + failed.stderr)
        self.assertIn('RESEARCH_ANALYSIS_MISSING', failed.stdout)

    def test_T7_unenabled_does_not_require_wechat(self):
        state = adopted_state({})
        self.assertEqual(next_step(state, self.root)['terminal_state'], 'PHASE_READY')

    def test_T7_writer_state_flag_persists_and_blocks_missing_research(self):
        writer = {'run_id': 'test', 'brand': 'PlasticHubs', 'mode': 'write', 'upstream': adopted_state({})}
        put(self.root, 'writer.json', writer)
        command = [sys.executable, str(ROOT / 'scripts/route_task.py'), '--writer-state', str(self.root / 'writer.json'),
                   '--run-dir', str(self.root), '--wechat-reference', '--persist']
        failed = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(failed.returncode, 2, failed.stdout + failed.stderr)
        self.assertIn('RESEARCH_NEEDS_RECONCILIATION', failed.stdout)
        self.assertTrue(json.loads((self.root / 'writer.json').read_text())['wechat_reference'])
        resumed = subprocess.run(command[:-2], capture_output=True, text=True)
        self.assertEqual(resumed.returncode, 2)
        self.assertIn('RESEARCH_NEEDS_RECONCILIATION', resumed.stdout)

    def test_explicit_wechat_cannot_pass_with_no_or_unrelated_obligations(self):
        with_empty = put(self.root, 'empty-request.json', {
            'origin': 'HOST_USER_MESSAGE', 'source_ref': 'SYNTHETIC_USER_EVENT',
            'statement': 'Please use WeChat Official Account articles only as research.',
            'revision': 'r1', 'brand': 'PlasticHubs', 'run_id': 'test',
            'wechat_reference': True, 'research_obligations': [],
        })
        cases = (
            {'research_request': with_empty, 'research_obligations': []},
            {**self.state, 'wechat_reference': True},
        )
        for case in cases:
            for stage in ('plan', 'execution', 'final'):
                with self.subTest(case=case['research_request']['path'], stage=stage), self.assertRaisesRegex(
                    GateError, 'RESEARCH_REQUIRED_WECHAT_SOURCE_MISSING'
                ):
                    validate_research_consumption(stage, state=case, root=self.root)

    def test_wechat_evidence_rechecks_public_article_urls_and_original_thin_boundary(self):
        articles = ('https://mp.weixin.qq.com/s/fixture-a',
                    'https://mp.weixin.qq.com/s/fixture-b',
                    'https://mp.weixin.qq.com/s?__biz=test&mid=1&idx=1')
        cases = (
            (articles, False, None),
            (articles[:1], False, 'RESEARCH_WECHAT_THIN_EVIDENCE'),
            (articles, True, 'RESEARCH_WECHAT_THIN_EVIDENCE'),
            ((articles[0], articles[0] + '?scene=1', articles[0] + '#read'), False, 'RESEARCH_WECHAT_THIN_EVIDENCE'),
            (('https://mp.weixin.qq.com.invalid/s/fixture-a', *articles[1:]),
             False, 'RESEARCH_WECHAT_SOURCE_LOCATOR_INVALID'),
        )
        for locators, duplicate_content, error in cases:
            state = adopted_state(research_fixture(
                self.root, source='WeChat Official Account', locators=locators,
                wechat_requested=True, duplicate_content=duplicate_content
            ))
            for stage in ('plan', 'execution', 'final'):
                with self.subTest(locators=locators, duplicate_content=duplicate_content, stage=stage):
                    if error:
                        with self.assertRaisesRegex(GateError, error):
                            validate_research_consumption(stage, state=state, root=self.root,
                                                          article=self.text, application=self.application)
                    else:
                        result = validate_research_consumption(stage, state=state, root=self.root,
                                                               article=self.text, application=self.application)
                        self.assertEqual(result['status'], 'PASS')

    def test_approved_exact_wechat_article_read_does_not_claim_broad_coverage(self):
        source = 'https://mp.weixin.qq.com/s/fixture-specific'
        for locator, error in (
            (source + '?scene=1', None),
            ('https://mp.weixin.qq.com/s/fixture-other', 'RESEARCH_WECHAT_REQUESTED_ARTICLE_MISSING'),
        ):
            state = adopted_state(research_fixture(
                self.root, source=source, locators=(locator,), wechat_requested=True
            ))
            for stage in ('plan', 'execution', 'final'):
                with self.subTest(locator=locator, stage=stage):
                    if error:
                        with self.assertRaisesRegex(GateError, error):
                            validate_research_consumption(stage, state=state, root=self.root,
                                                          article=self.text, application=self.application)
                    else:
                        result = validate_research_consumption(stage, state=state, root=self.root,
                                                               article=self.text, application=self.application)
                        self.assertEqual(result['status'], 'PASS')
                        self.assertFalse(result['business_effect_verified'])

    def test_legacy_known_required_source_is_not_defaulted_to_none(self):
        with self.assertRaisesRegex(GateError, 'RESEARCH_NEEDS_RECONCILIATION'):
            validate_research_consumption('plan', state={'research_requested': True}, root=self.root)


class WritingApplicationTests(unittest.TestCase):
    def setUp(self):
        import test_reference_engine as fixtures
        self.fixture = fixtures.ReferenceTests('runTest')
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root = self.fixture.root

    def attach(self, bundle, section='opening', preserve=None, research=True):
        body = copy.deepcopy(bundle['payload'])
        body['synthesis']['components'][0]['section_id'] = section
        contract = {'style_target': {'reader': 'technical popularization', 'tone': 'plain', 'form': 'condition-led comparison',
                    'basis': 'explicit text instruction; no sample URL is invented'},
            'selected_rules': [{'rule_id': 'condition-cost', 'source_ref': 'SYNTHETIC_USER_EVENT',
                'decision': 'ADAPT', 'reason': 'Retain a useful operating-condition answer.', 'component_ids': ['c1']}],
            'hard_constraints': ['Do not remove approved conditions or copy reference wording.'],
            'preserve_items': preserve or [], 'affected_components': ['c1']}
        if body.get('revision_scope'):
            contract['revision_scope_hash'] = digest(body['revision_scope'])
            if body['revision_scope'].get('style_target'):
                contract['style_target'] = body['revision_scope']['style_target']
        if research:
            data = research_fixture(self.root, contract)
        else:
            event = {'origin': 'HOST_USER_MESSAGE', 'source_ref': 'SYNTHETIC_USER_EVENT', 'brand': 'PlasticHubs', 'run_id': 'test',
                'statement': 'SYNTHETIC TEXT-ONLY INSTRUCTION; no separately required research', 'revision': 'r1',
                'research_obligations': [], 'writing_contract': copy.deepcopy(contract)}
            data = {'research_request': put(self.root, 'request.json', event), 'research_obligations': []}
        body.update(data)
        if body.get('upstream_state') is not None:
            body['upstream_state'].update(copy.deepcopy(data))
        contract['approval_ref'] = data['research_request']
        body['writing_contract'] = contract
        return seal('WriterPlanBundle', body, brand='PlasticHubs', run_id='test', producer='b2b-seo-topic-map-builder')

    def app(self, bundle, text, quote=None):
        component = bundle['payload']['synthesis']['components'][0]
        contract = bundle['payload']['writing_contract']
        quote = quote or text
        start = text.index(quote)
        expected = component['acceptance_check']
        expected = [expected] if isinstance(expected, str) else expected
        item = {'component_id': 'c1', 'section_id': component['section_id'], 'verdict': 'PASS',
                'reason': 'Synthetic independent semantic decision, not a real review.', 'quote': quote,
                'start': start, 'end': start + len(quote), 'acceptance_checks': [
                    {'acceptance_check': check, 'verdict': 'PASS', 'reason': 'Synthetic test decision.',
                     'quote': quote, 'start': start, 'end': start + len(quote)} for check in expected]}
        payload = {'article_hash': digest(text.encode()), 'plan_bundle_hash': bundle['content_hash'], 'components': [item],
            'writing_contract_hash': digest(contract), 'hard_constraints_hash': digest(contract['hard_constraints']),
            'hard_constraints_verdict': 'PASS', 'preserve_items': [], 'source_concentration_review': 'fixture',
            'competitive_advantage_review': {'verdict': 'PASS'}}
        return seal('ReferenceApplicationReview', payload, brand='PlasticHubs', run_id='test', producer='seo-geo-content-auditor')

    def test_D1_T2_valid_plan_and_target_section_application(self):
        from reference_engine.gates import plan_bundle, application
        bundle = self.attach(self.fixture.make_bundle(), 'Cost and conditions')
        text = '# Resin\n\n## Cost and conditions\n\nDry resin limits rework cost under the approved operating conditions.\n'
        quote = 'Dry resin limits rework cost under the approved operating conditions.'
        plan_bundle(bundle, 'PlasticHubs', 'test')
        self.assertTrue(application(self.app(bundle, text, quote), bundle, text, 'PlasticHubs', 'test'))

    def test_T2_wrong_section_or_missing_or_failed_acceptance(self):
        from reference_engine.gates import application
        bundle = self.attach(self.fixture.make_bundle(), 'Cost and conditions')
        quote = 'Dry resin limits rework cost under the approved operating conditions.'
        text = '# Resin\n\n## Cost and conditions\n\n' + quote + '\n\n## Other\n\nA generic benefit sentence.\n'
        good = self.app(bundle, text, quote)
        application(good, bundle, text, 'PlasticHubs', 'test')
        for mutation in ('wrong-section', 'missing-check', 'semantic-failure'):
            payload = copy.deepcopy(good['payload'])
            item = payload['components'][0]
            if mutation == 'wrong-section':
                item.update(quote='A generic benefit sentence.', start=text.index('A generic'), end=text.index('A generic') + len('A generic benefit sentence.'))
            elif mutation == 'missing-check':
                item.pop('acceptance_checks')
            else:
                item['acceptance_checks'][0]['verdict'] = 'FAIL'
                item['acceptance_checks'][0]['reason'] = 'Independent fixture judgment: the general sentence does not compare costs and conditions.'
            changed = seal('ReferenceApplicationReview', payload, brand='PlasticHubs', run_id='test', producer='seo-geo-content-auditor')
            with self.subTest(mutation=mutation), self.assertRaises(GateError):
                application(changed, bundle, text, 'PlasticHubs', 'test')

    def test_T2_each_component_criterion_needs_its_own_decision(self):
        from reference_engine.gates import application
        original = self.fixture.make_bundle()
        payload = copy.deepcopy(original['payload'])
        payload['synthesis']['components'][0]['acceptance_check'] = ['Explain cost', 'State dry-condition boundary']
        bundle = self.attach(seal('WriterPlanBundle', payload, brand='PlasticHubs', run_id='test', producer='fixture'))
        text = 'Resin cost depends on processing only in dry conditions.'
        good = self.app(bundle, text)
        application(good, bundle, text, 'PlasticHubs', 'test')
        broken = copy.deepcopy(good['payload'])
        broken['components'][0]['acceptance_checks'].pop()
        with self.assertRaisesRegex(GateError, 'APPLICATION_ACCEPTANCE_CHECK'):
            application(seal('ReferenceApplicationReview', broken, brand='PlasticHubs', run_id='test', producer='seo-geo-content-auditor'), bundle, text, 'PlasticHubs', 'test')

    def test_D7_top5_urls_are_not_analysis(self):
        from reference_engine.gates import plan_bundle
        bundle = self.fixture.make_bundle()
        payload = copy.deepcopy(bundle['payload'])
        payload['references'] = [{'url': row['snapshot']['payload']['source_key']} for row in payload['references']]
        with self.assertRaisesRegex(GateError, 'Top5 URL'):
            plan_bundle(seal('WriterPlanBundle', payload, brand='PlasticHubs', run_id='test', producer='fixture'), 'PlasticHubs', 'test')

    def test_T1_compact_keeps_tail_constraints_and_prohibited_expression(self):
        from build_compact_writer_handoff import compact
        bundle = self.attach(self.fixture.make_bundle())
        payload = bundle['payload']
        long = 'condition ' * 120 + 'ONLY UNDER DRY CONDITIONS; NEVER COPY THIS EXPRESSION'
        style = payload['references'][0]['profile']['payload']['semantic']['style_card']
        style['rules'][0]['failure_conditions'] = long
        style['rules'][0]['source_expression_prohibited'] = long
        style['limits'] = long
        put(self.root, 'compact-source.json', bundle)
        result = compact(self.root / 'compact-source.json')
        self.assertEqual(result['references'][0]['style_rules'][0]['failure_conditions'], long)
        self.assertEqual(result['references'][0]['style_rules'][0]['source_expression_prohibited'], long)
        self.assertEqual(result['references'][0]['style_card']['limits'], long)
        self.assertEqual(result['writing_contract'], payload['writing_contract'])

    def test_T3_current_target_and_preservation_review_are_required(self):
        from reference_engine.gates import application
        baseline_ref = put(self.root, 'facts.md', 'This route works only in dry conditions; wet resin is not accepted.')
        preserve = [{'item_id': 'condition', 'fact_ref': 'existing-fact-ledger#/condition', 'baseline_ref': baseline_ref,
                     'baseline_quote': 'only in dry conditions', 'meaning': 'Dry conditions are required; wet resin is not accepted.'}]
        bundle = self.attach(self.fixture.make_bundle(), preserve=preserve)
        text = 'Resin must be dry for this route; reject wet material.'
        good = self.app(bundle, text)
        good['payload']['preserve_items'] = [{'item_id': 'condition', 'source_item_hash': digest(preserve[0]),
            'verdict': 'PASS', 'meaning': preserve[0]['meaning'], 'reason': 'Synthetic reviewer accepts the changed wording and retained negation.', 'quote': text}]
        good = seal('ReferenceApplicationReview', good['payload'], brand='PlasticHubs', run_id='test', producer='seo-geo-content-auditor')
        application(good, bundle, text, 'PlasticHubs', 'test')
        for problem in ('old-target', 'lost-condition'):
            payload = copy.deepcopy(good['payload'])
            if problem == 'old-target':
                payload['writing_contract_hash'] = 'previous-reader-target'
            else:
                payload['preserve_items'][0]['verdict'] = 'FAIL'
            with self.subTest(problem=problem), self.assertRaises(GateError):
                application(seal('ReferenceApplicationReview', payload, brand='PlasticHubs', run_id='test', producer='seo-geo-content-auditor'), bundle, text, 'PlasticHubs', 'test')

    def test_D8_positive_core_release_calls_all_shared_stages(self):
        from reference_engine.gates import release
        b, q, a, o, text, approval, delivery, orientation, reading = self.fixture.make_release()
        b = self.attach(b)
        a = self.app(b, text)
        q['payload']['plan_bundle_hash'] = b['content_hash']
        q['payload']['application_review_hash'] = a['content_hash']
        q = seal('ArticleQualityReview', q['payload'], brand='PlasticHubs', run_id='test', producer='seo-geo-content-auditor')
        reading['payload']['quality_review_hash'] = q['content_hash']
        reading = seal('ReaderComprehensionReview', reading['payload'], brand='PlasticHubs', run_id='test', producer='seo-geo-content-auditor')
        with patch('reference_engine.research_consumption.validate_research_consumption', wraps=validate_research_consumption) as traced:
            result = release(b, q, a, o, text, 'PlasticHubs', 'test', approval, assets=delivery,
                             reader_orientation=orientation, reader_review=reading)
        self.assertEqual(result['payload']['status'], 'PASS')
        self.assertTrue({'plan', 'execution', 'final'} <= {call.args[0] for call in traced.call_args_list})

    def orientation(self):
        return {'actor': 'user', 'decision': 'approved', 'approval_id': 'synthetic-reader', 'source_ref': 'fixture',
            'user_statement': 'SYNTHETIC: 偏向科普文', 'timestamp': '2026-09-28T00:00:00Z', 'scope': '偏向科普文',
            'kind': 'reader_orientation', 'subject_hash': digest({'brand': 'PlasticHubs', 'run_id': 'test'}),
            'brand': 'PlasticHubs', 'run_id': 'test'}

    def writer_state(self, bundle):
        put(self.root, 'plan-bundle.json', bundle)
        body = bundle['payload']
        state = {'run_id': 'test', 'brand': 'PlasticHubs', 'mode': 'write', 'plan_bundle': 'plan-bundle.json',
                 'reader_orientation': self.orientation()}
        if body.get('revision_scope'):
            state['revision_scope_hash'] = digest(body['revision_scope'])
            state.update({key: copy.deepcopy(body[key]) for key in ('research_request', 'research_obligations')})
        else:
            state['upstream'] = copy.deepcopy(body['upstream_state'])
        return state

    def test_D8_actual_new_writer_route_and_resume(self):
        bundle = self.attach(self.fixture.make_bundle())
        state = self.writer_state(bundle)
        put(self.root, 'writer.json', state)
        command = [sys.executable, str(ROOT / 'scripts/route_task.py'), '--writer-state', str(self.root / 'writer.json'),
                   '--run-dir', str(self.root), '--persist']
        for _ in range(2):
            completed = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
            self.assertEqual((json.loads(completed.stdout)['current_stage'], json.loads(completed.stdout)['terminal_state']), ('info', 'PHASE_READY'))
        state['upstream']['research_obligations'] = []
        put(self.root, 'writer.json', state)
        failed = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(failed.returncode, 2)
        self.assertIn('RESEARCH_REQUIRED_SOURCE', failed.stdout)

    def test_T3_actual_text_only_revision_route_without_invented_URLs(self):
        original = self.fixture.revision_bundle()
        body = copy.deepcopy(original['payload'])
        body['revision_scope']['reference_urls'] = []
        body['revision_scope']['style_target'] = {'reader': 'technical popularization', 'tone': 'plain',
            'form': 'condition-led explanation', 'basis': 'explicit user text; no style sample was supplied'}
        body['reference_selection_mode'] = 'USER_STYLE_INSTRUCTION'
        body['references'] = []
        body['synthesis']['components'][0]['profile_hashes'] = []
        body['synthesis']['source_contributions'] = []
        bundle = self.attach(seal('WriterPlanBundle', body, brand='PlasticHubs', run_id='test', producer='fixture'), research=False)
        state = self.writer_state(bundle)
        put(self.root, 'writer.json', state)
        completed = subprocess.run([sys.executable, str(ROOT / 'scripts/route_task.py'), '--writer-state',
            str(self.root / 'writer.json'), '--run-dir', str(self.root)], capture_output=True, text=True)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertEqual(json.loads(completed.stdout)['current_stage'], 'info')
        self.assertEqual(bundle['payload']['revision_scope']['reference_urls'], [])

    def test_T1_deleted_hard_constraint_binding_cannot_pass_application(self):
        from reference_engine.gates import application
        bundle = self.attach(self.fixture.make_bundle())
        text = 'Resin selection depends on operating conditions.'
        good = self.app(bundle, text)
        application(good, bundle, text, 'PlasticHubs', 'test')
        bad = copy.deepcopy(good['payload'])
        bad['hard_constraints_hash'] = digest([])
        with self.assertRaisesRegex(GateError, 'HARD_CONSTRAINTS'):
            application(seal('ReferenceApplicationReview', bad, brand='PlasticHubs', run_id='test', producer='seo-geo-content-auditor'), bundle, text, 'PlasticHubs', 'test')

    def test_D8_execution_checks_real_completion_and_research(self):
        from reference_engine.execution_integrity import execution
        from reference_engine.marketing import policy_binding
        bundle = self.attach(self.fixture.make_bundle())
        text = 'Resin selection depends on operating conditions.'
        app = self.app(bundle, text)
        quality = seal('ArticleQualityReview', {'application_review_hash': app['content_hash']},
            brand='PlasticHubs', run_id='test', producer='seo-geo-content-auditor')
        raw = put(self.root, 'actual-raw.json', {'SYNTHETIC_HOST_RESULT': True, 'quality': quality, 'application': app})
        event = put(self.root, 'actual-event.json', {'SYNTHETIC_HOST_RESULT': True, 'origin': 'HOST_TASK_RESULT',
            'status': 'COMPLETED', 'task_id': 'fixture-auditor', 'article_hash': digest(text.encode()),
            'input_scope': 'FROZEN_HANDOFF', 'raw_result': raw, 'review_hash': quality['content_hash'],
            'application_review_hash': app['content_hash'], 'plan_bundle_hash': bundle['content_hash'],
            'marketing_policy_binding': policy_binding()})
        catalog = json.loads((ROOT / 'config/writer-external-rules.json').read_text())
        proof = {'article_hash': digest(text.encode()), 'independent_review': {'writer_task_id': 'fixture-writer',
            'auditor_task_id': 'fixture-auditor', 'completion_record': event},
            'keywords': [{'keyword': 'resin', 'status': 'COVERED', 'quote': text, 'reason': 'Fixture topic is unchanged.'}],
            'external_rules': [{'id': row['id'], 'quote': text, 'reason': 'Fixture current-text decision.',
                                'decision': 'KEEP_JUSTIFIED'} for row in catalog['semantic_checks']]}
        plan = {'WRITER_CONTRACT_VERSION': '9.0.0', 'PRIMARY_KEYWORD': 'resin'}
        execution(self.root, proof, text, plan, quality, bundle, app, self.writer_state(bundle))
        state = self.writer_state(bundle)
        state['upstream']['research_obligations'] = []
        with self.assertRaisesRegex(GateError, 'RESEARCH_REQUIRED_SOURCE'):
            execution(self.root, proof, text, plan, quality, bundle, app, state)

    def test_D8_comprehensive_final_entry_rechecks_current_state(self):
        import test_blog_release_gates as fixtures
        from validate_final_blog_release import validate_release
        fixture = fixtures.BlogReleaseGateTests('runTest')
        fixture.setUp()
        self.addCleanup(fixture.tearDown)
        bundle = self.attach(self.fixture.make_bundle())
        state = self.writer_state(bundle)
        # Change only the current state: the frozen release bundle still has its
        # older complete inventory. Final must inspect the actual current file.
        state['upstream']['research_obligations'] = []
        state_ref = put(self.root, 'current-writer.json', state)
        article = self.root / 'article/article.md'
        article.parent.mkdir()
        article.write_text(fixtures.ARTICLE, encoding='utf-8')
        plan = copy.deepcopy(fixture.plan)
        plan.update(WRITER_CONTRACT_VERSION='9.0.0', WRITER_PLAN_BUNDLE=bundle, RUN_ID='test', BRAND='PlasticHubs')
        plan_path = self.root / 'final-plan.json'
        put(self.root, plan_path.name, plan)
        app = self.app(bundle, fixtures.ARTICLE)
        release_path = self.root / 'final-input.json'
        put(self.root, release_path.name, {'plan_bundle': bundle, 'application': app,
            'runtime_evidence': {'writer_state': state_ref}})
        with patch('reference_engine.research_consumption.validate_research_consumption', wraps=validate_research_consumption) as traced:
            result = validate_release(plan_path, article, fixture.audit_path, 'PlasticHubs',
                [fixture.peer_path], fixture.change_path, release_path)
        self.assertEqual(result['final_blog_release_gate'], 'FAIL')
        self.assertTrue(any('RESEARCH_REQUIRED_SOURCE_MISSING' in error for error in result['errors']), result)
        self.assertIn('final', [call.args[0] for call in traced.call_args_list])

    def test_research_cannot_be_dropped_from_a_writing_request(self):
        from reference_engine.gates import writing_contract
        bundle = self.attach(self.fixture.make_bundle())
        body = copy.deepcopy(bundle['payload'])
        body.pop('research_request')
        with self.assertRaisesRegex(GateError, 'WRITING_APPROVED_RESEARCH_NOT_COMPILED'):
            writing_contract(body, 'PlasticHubs', 'test')

    def test_D8_complete_new_contract_final_entry_positive_then_stale_state(self):
        """Local file-backed full entry, including the original release gates.

        All host/semantic/visual decisions are synthetic fixture inputs. This
        proves executable wiring, not actual host review or image quality.
        """
        import test_blog_release_gates as fixtures
        import test_reference_engine as reference_fixtures
        from reference_engine.external import diagnose
        from reference_engine.features import parse
        from reference_engine.marketing import policy_binding
        from reference_engine.similarity import compare
        from validate_final_blog_release import validate_release
        fixture = fixtures.BlogReleaseGateTests('runTest')
        fixture.setUp()
        self.addCleanup(fixture.tearDown)
        old_b, old_q, _, old_o, _, approval, delivery, orientation, reading = self.fixture.make_release()
        plan = copy.deepcopy(fixture.plan)
        body = copy.deepcopy(old_b['payload'])
        for inventory in ('scanned_results', 'RAW_SERP_TOP10', 'eligible_blog_results'):
            for row in body['serp'][inventory]:
                row['primary_intent'] = plan['DOMINANT_SERP_INTENT']
        body['upstream_state']['cta']['mode'] = 'FULL'
        body['upstream_state']['cta_approval']['subject_hash'] = upstream_digest(body['upstream_state']['cta'])
        body['upstream_cta_hash'] = upstream_digest(body['upstream_state']['cta'])
        bundle = self.attach(seal('WriterPlanBundle', body, brand='PlasticHubs', run_id='test', producer='fixture'))
        text = fixtures.ARTICLE_WITH_BODY_LENGTH.replace('# Manufacturing Process Guide',
            '# Manufacturing Process Guide\n\nResin selection depends on operating conditions and the agreed inspection boundary.')
        article = self.root / 'article/article.md'
        article.parent.mkdir()
        article.write_text(text, encoding='utf-8')
        quote = 'Resin selection depends on operating conditions and the agreed inspection boundary.'
        app = self.app(bundle, text, quote)
        q = copy.deepcopy(old_q['payload'])
        q.update(article_hash=digest(text.encode()), plan_bundle_hash=bundle['content_hash'],
                 application_review_hash=app['content_hash'], marketing_review=reference_fixtures.marketing_fixture(text))
        diagnostics = diagnose(text, 'PlasticHubs', 'test')
        q['style_diagnostics'] = diagnostics
        q['style_adjudication'] = {'diagnostic_hash': diagnostics['content_hash'],
            'findings': [{'finding_id': row['finding_id'], 'decision': 'KEEP_JUSTIFIED', 'reason': 'Synthetic current-text judgment.'}
                         for row in diagnostics['payload']['findings']],
            'semantic_checks': [{'id': row['id'], 'verdict': 'PASS', 'reason': 'Synthetic fixture judgment.', 'evidence_ref': 'fixture'}
                                for row in diagnostics['payload']['semantic_checks']]}
        for mark in q['criteria'].values():
            mark['quote'] = quote
        quality = seal('ArticleQualityReview', q, brand='PlasticHubs', run_id='test', producer='seo-geo-content-auditor')
        op = copy.deepcopy(old_o['payload'])
        frozen_peer = self.root / 'reviewed-peer.md'
        frozen_peer.write_bytes(fixture.peer_path.read_bytes())
        peer_snapshot = parse(frozen_peer, None, 'PlasticHubs', 'test')
        op.update(corpus_snapshots=[peer_snapshot], same_brand_corpus_hashes=[peer_snapshot['payload']['text_hash']])
        op.update(article_hash=digest(text.encode()), mechanical_comparison=compare(text,
            [row['snapshot'] for row in bundle['payload']['references']], op['corpus_snapshots'], 'PlasticHubs'))
        original = seal('OriginalityReview', op, brand='PlasticHubs', run_id='test', producer='seo-geo-content-auditor')
        approval = {**approval, 'subject_hash': digest(text.encode())}
        rp = copy.deepcopy(reading['payload'])
        rp.update(article_hash=digest(text.encode()), quality_review_hash=quality['content_hash'])
        for mark in rp['criteria'].values():
            mark['quote'] = quote
        reading = seal('ReaderComprehensionReview', rp, brand='PlasticHubs', run_id='test', producer='seo-geo-content-auditor')
        dp = copy.deepcopy(delivery['payload'])
        dp['article_hash'] = digest(text.encode())
        delivery = seal('DeliveryReview', dp, brand='PlasticHubs', run_id='test', producer='xmake-plastichubs-website-ops')
        # A real 1-pixel PNG fixture, not a production image or visual approval.
        import base64
        image_path = self.root / 'fixture-image.png'
        image_path.write_bytes(base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII='))
        image = {'path': image_path.name, 'sha256': digest(image_path.read_bytes())}
        asset = {'asset_id': 'fixture-image', 'public_file': image['path'], 'word_file': image['path'],
            'public_sha256': image['sha256'], 'word_sha256': image['sha256'], 'visual_qa': 'PASS',
            'asset_origin': 'RETAINED_ORIGINAL', 'purpose': 'Synthetic inventory only.', 'placement': 'opening'}
        image_ref = put(self.root, 'images.json', {'SYNTHETIC_TEST': True, 'assets': [asset]})
        meta = {'asset_id': 'fixture-image', 'file': image['path'], 'filename': image['path'], 'classification': 'informative',
            'purpose': 'Synthetic inventory only.', 'placement': 'opening', 'section_heading': 'opening',
            'media_default_alt': 'Synthetic operating-condition fixture', 'page_instance_alt': 'Synthetic operating-condition fixture',
            'title': 'Illustrated operating conditions', 'caption': '', 'caption_policy': 'hidden',
            'caption_reason': 'No visible caption in this file-backed fixture.', 'description': 'Synthetic metadata fixture.',
            'upload_receipt': None}
        meta['wordpress_payload'] = {'alt_text': meta['media_default_alt'], 'title': meta['title'], 'caption': '', 'description': meta['description']}
        metadata_ref = put(self.root, 'metadata.json', {'run_id': 'test', 'brand': 'PlasticHubs', 'mode': 'manual-package',
            'page_type': 'blog', 'page_title': 'Synthetic guide', 'assets': [meta], 'qa_status': 'PASS', 'terminal_state': 'PHASE_COMPLETED'})
        for index, row in enumerate(plan['TOP_TEN_SERP_RESULTS'], 1):
            row.update(url=f'https://example.org/{index}', absolute_serp_rank=index)
        for section in plan['SECTION_REFERENCE_MAP']:
            section['reference_urls'] = ['https://example.org/1']
        plan['FAQ_PLAN']['placement_reference_urls'] = ['https://example.org/1']
        plan.update(WRITER_CONTRACT_VERSION='9.0.0', WRITER_PLAN_BUNDLE=bundle, RUN_ID='test', BRAND='PlasticHubs',
                    PRIMARY_KEYWORD='resin', SECONDARY_KEYWORDS=[])
        plan_path = self.root / 'complete-plan.json'
        put(self.root, plan_path.name, plan)
        audit = json.loads(fixture.audit_path.read_text())
        audit['article_sha256'] = digest(article.read_bytes())
        for row in audit['sections']:
            row['reference_sources'] = ['https://example.org/1']
        audit_path = self.root / 'complete-audit.json'
        put(self.root, audit_path.name, audit)
        original_ref = put(self.root, 'reviewed-originality.json', original)
        raw = put(self.root, 'review-raw.json', {'SYNTHETIC_HOST_RESULT': True, 'quality': quality,
            'application': app, 'originality': original_ref})
        event = put(self.root, 'review-event.json', {'origin': 'HOST_TASK_RESULT', 'SYNTHETIC_HOST_RESULT': True,
            'status': 'COMPLETED', 'task_id': 'synthetic-auditor', 'article_hash': digest(text.encode()),
            'input_scope': 'FROZEN_HANDOFF', 'raw_result': raw, 'review_hash': quality['content_hash'],
            'application_review_hash': app['content_hash'], 'plan_bundle_hash': bundle['content_hash'], 'marketing_policy_binding': policy_binding()})
        catalog = json.loads((ROOT / 'config/writer-external-rules.json').read_text())
        execution_ref = put(self.root, 'execution.json', {'article_hash': digest(text.encode()),
            'independent_review': {'writer_task_id': 'synthetic-writer', 'auditor_task_id': 'synthetic-auditor', 'completion_record': event},
            'keywords': [{'keyword': 'resin', 'status': 'COVERED', 'quote': quote, 'reason': 'Synthetic keyword check.'}],
            'external_rules': [{'id': row['id'], 'quote': quote, 'reason': 'Synthetic current-text check.', 'decision': 'KEEP_JUSTIFIED'}
                               for row in catalog['semantic_checks']]})
        publishing = put(self.root, 'publishing.json', {'primary_keyword': 'resin', 'secondary_keywords': []})
        article_ref = {'path': 'article/article.md', 'sha256': digest(article.read_bytes())}
        output_event = put(self.root, 'delivery-user-event.json', {'origin': 'HOST_USER_MESSAGE',
            'SYNTHETIC_TEST': True, 'source_ref': 'fixture:user-format-request', 'scope': 'DELIVERY_FORMAT_OVERRIDE',
            'statement': 'SYNTHETIC FIXTURE: Please provide a text-only draft in one UTF-8 file; no DOCX or production package.'})
        delivery_ref = put(self.root, 'delivery-files.json', {'inputs': [image_ref, metadata_ref, article_ref],
            'formats': [{**article_ref, 'structural_qa': 'PASS', 'role': 'ARTICLE_BODY'}],
            'delivery_profile': 'EXPLICIT_ALTERNATIVE',
            'user_output_instruction': output_event, 'publishing_metadata': publishing})
        state = self.writer_state(bundle)
        state_ref = put(self.root, 'complete-writer.json', state)
        release_path = self.root / 'complete-release.json'
        release_input = {'plan_bundle': bundle, 'quality': quality, 'application': app, 'originality': original,
            'content_approval': approval, 'delivery': delivery, 'reader_orientation': orientation, 'reader_comprehension_review': reading,
            'runtime_evidence': {'writer_state': state_ref, 'image_manifest': image_ref['path'], 'metadata_manifest': metadata_ref['path'],
                'execution_evidence': execution_ref['path'], 'delivery_files': delivery_ref['path'],
                'corpus': [frozen_peer.name]}}
        put(self.root, release_path.name, release_input)
        result = validate_release(plan_path, article, audit_path, 'PlasticHubs', [frozen_peer], fixture.change_path, release_path)
        self.assertEqual(result['final_blog_release_gate'], 'PASS', result)
        self.assertEqual(result['corpus_scope']['pair_count'], 1)
        self.assertEqual(result['writer_v9_release']['payload']['research_consumption']['status'], 'PASS')
        self.assertFalse(result['writer_v9_release']['payload']['live_performance_verified'])
        state['upstream']['research_obligations'] = []
        release_input['runtime_evidence']['writer_state'] = put(self.root, 'complete-writer.json', state)
        put(self.root, release_path.name, release_input)
        changed = validate_release(plan_path, article, audit_path, 'PlasticHubs', [frozen_peer], fixture.change_path, release_path)
        self.assertEqual(changed['final_blog_release_gate'], 'FAIL')
        self.assertTrue(any('RESEARCH_REQUIRED_SOURCE_MISSING' in error for error in changed['errors']), changed)


class NarrativeContextTests(unittest.TestCase):
    def test_T1_current_adjudication_not_literal_word_decides(self):
        import test_blog_release_gates as fixtures
        from reference_engine.external import diagnose
        from validate_blog_narrative_quality import validate
        fixture = fixtures.BlogReleaseGateTests('runTest')
        fixture.setUp()
        self.addCleanup(fixture.tearDown)
        text = fixtures.ARTICLE.replace('This process fits', 'High tooling cost can limit small runs. However, this process fits')
        fixture.article_path.write_text(text, encoding='utf-8')
        plan = {**fixture.plan, 'BRAND': 'PlasticHubs', 'RUN_ID': 'test'}
        diagnostics = diagnose(text, 'PlasticHubs', 'test')
        quality = seal('ArticleQualityReview', {'article_hash': digest(text.encode()), 'style_diagnostics': diagnostics,
            'style_adjudication': {'diagnostic_hash': diagnostics['content_hash'],
                'findings': [{'finding_id': finding['finding_id'], 'decision': 'KEEP_JUSTIFIED',
                    'reason': 'Synthetic reviewer accepts the stated tooling-versus-fit contrast.'} for finding in diagnostics['payload']['findings']],
                'semantic_checks': [{'id': row['id'], 'verdict': 'PASS', 'reason': 'Synthetic context judgment.',
                                     'evidence_ref': 'fixture'} for row in diagnostics['payload']['semantic_checks']]}},
            brand='PlasticHubs', run_id='test', producer='seo-geo-content-auditor')
        self.assertEqual(validate(fixture.article_path, plan)['status'], 'FAIL')
        self.assertEqual(validate(fixture.article_path, plan, quality)['status'], 'PASS')
        hard_text = text + '\nDelve into an unspecified advantage.\n'
        fixture.article_path.write_text(hard_text, encoding='utf-8')
        hard_diagnostics = diagnose(hard_text, 'PlasticHubs', 'test')
        hard_payload = copy.deepcopy(quality['payload'])
        hard_payload.update(article_hash=digest(hard_text.encode()), style_diagnostics=hard_diagnostics)
        hard_payload['style_adjudication']['diagnostic_hash'] = hard_diagnostics['content_hash']
        hard_payload['style_adjudication']['findings'] = [{'finding_id': row['finding_id'], 'decision': 'KEEP_JUSTIFIED',
            'reason': 'Synthetic decision cannot waive a legacy hard ban.'} for row in hard_diagnostics['payload']['findings']]
        hard_result = validate(fixture.article_path, plan, seal('ArticleQualityReview', hard_payload,
            brand='PlasticHubs', run_id='test', producer='seo-geo-content-auditor'))
        self.assertEqual(hard_result['status'], 'FAIL')
        self.assertIn('delve', hard_result['unresolved_tone_hits'])
        fixture.article_path.write_text(text, encoding='utf-8')
        bad = copy.deepcopy(quality['payload'])
        bad['style_adjudication']['semantic_checks'][0]['verdict'] = 'FAIL'
        self.assertEqual(validate(fixture.article_path, plan, seal('ArticleQualityReview', bad,
            brand='PlasticHubs', run_id='test', producer='seo-geo-content-auditor'))['status'], 'FAIL')
        fixture.article_path.write_text(text + '\nChanged text.', encoding='utf-8')
        self.assertEqual(validate(fixture.article_path, plan, quality)['status'], 'FAIL')


if __name__ == '__main__':
    unittest.main()
