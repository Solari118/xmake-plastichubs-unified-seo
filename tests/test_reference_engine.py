"""Behavioral regressions for source evidence, transactions, retrieval and gates."""
import copy,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from reference_engine.core import GateError,approve,connection,digest,seal,verify
from reference_engine.features import MODULES,parse,lexical
from reference_engine.profiles import ONTOLOGY,_metrics_equal,profile,audit_profile
from reference_engine.library import admit,retrieve
from reference_engine.gates import HARD_CHECKS,SCORE_DIMENSIONS,repair,score,serp
from reference_engine.marketing import policy_binding


def marketing_fixture(text):
    return {'policy_binding':policy_binding(),'article_hash':digest(text.encode()),
            'relationship_decision':'NO_RELEVANT_MENTION','relationship_reason':'Synthetic fixture has no brand claim',
            'revision_kind':'NEW_ARTICLE','claims':[],'capability_changes':[]}


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.input=self.root/'source.md'
        self.input.write_text('# Choosing resin\n\nResin selection depends on heat, load and chemical exposure. Compare relevant grades before choosing a process.',encoding='utf-8')
        self.snap=parse(self.input,'https://example.org/resin','PlasticHubs','test')
        self.ev={'span_id':'b00002','quote':'Resin selection depends on heat, load and chemical exposure.'}
        labels={k:{'value':v[0],'evidence':[self.ev],'reason':'fixture observation'} for k,v in ONTOLOGY.items()}
        semantic={'labels':labels,'modules':{k:{'status':'OBSERVED','value':'fixture','evidence':[self.ev]} for k in MODULES},'performance_claim_type':'NO_CAUSAL_CLAIM','confidence_probability':None,'style_card':{k:'fixture' for k in ['answer_timing','section_functions','technical_explanation','evidence_presentation','reader_relationship','commercial_intensity','limits']}}
        semantic['style_card']['rules']=[{**{k:'fixture' for k in ['observed_form','reader_function','best_use','failure_conditions','adaptation','source_expression_prohibited']},'evidence':[self.ev]}]
        self.prof=profile(self.snap,semantic,'writer-analysis')
        self.review=seal('ProfileReview',{'snapshot_hash':self.snap['content_hash'],'context_id':'blind-auditor','blind_input_scope':'SNAPSHOT_ONLY','labels':labels,'checks':{k:{'verdict':'PASS','reason':'fixture','evidence':[self.ev]} for k in ['body_complete','critical_values_checked','provenance_valid','transfer_limits_valid','no_unsupported_causality','no_copied_expression']}},brand='PlasticHubs',run_id='test',producer='reference-profile-audit')
        self.pattern={'name':'树脂选择 / resin selection','function':'compare conditions','topic_tags':['resin'],'intent':'INFORMATIONAL','article_type':'guide','transfer_limits':'topic-specific','anti_copy_guard':'no copied wording','evidence_spans':[self.ev]}
        self.db=self.root/'library.sqlite'

    def host_profile_completion(self, source, suffix):
        """Synthetic events only: these fixtures do not establish host identity."""
        from reference_engine.core import atomic
        raw=self.root/f'profile-raw-{suffix}.json'
        atomic(raw,{'SYNTHETIC_HOST_RESULT':True,'review':source['review']})
        event=self.root/f'profile-completion-{suffix}.json'
        atomic(event,{'SYNTHETIC_HOST_RESULT':True,'origin':'HOST_TASK_RESULT','status':'COMPLETED',
            'task_id':'synthetic-profile-auditor','writer_task_id':'synthetic-profile-author',
            'input_scope':'SNAPSHOT_ONLY','snapshot_hash':source['snapshot']['content_hash'],
            'review_hash':source['review']['content_hash'],
            'raw_result':{'path':raw.name,'sha256':digest(raw.read_bytes())}})
        return {'path':event.name,'sha256':digest(event.read_bytes())}

    def test_source_hash_tampering(self):
        self.snap['payload']['text']='different'
        with self.assertRaises(GateError):verify(self.snap)

    def test_wrong_evidence_rejected(self):
        semantic=copy.deepcopy(self.prof['payload']['semantic']);semantic['labels']['opening_type']['evidence'][0]['quote']='fabricated'
        with self.assertRaises(GateError):profile(self.snap,semantic,'new')

    def test_uncalibrated_probability_rejected(self):
        semantic=copy.deepcopy(self.prof['payload']['semantic']);semantic['confidence_probability']=.99
        with self.assertRaises(GateError):profile(self.snap,semantic,'new')

    def test_independence_required(self):
        payload=copy.deepcopy(self.review['payload']);payload['context_id']='writer-analysis'
        review=seal('ProfileReview',payload,brand='PlasticHubs',run_id='test',producer='reference-profile-audit')
        self.assertEqual(audit_profile(self.snap,self.prof,review)['payload']['status'],'FAIL')

    def test_transactional_duplicate_admission(self):
        first=admit(self.db,self.snap,self.prof,self.review,[self.pattern])
        second=admit(self.db,self.snap,self.prof,self.review,[self.pattern])
        self.assertEqual(first['profile_id'],second['profile_id'])
        db=connection(self.db);self.addCleanup(db.close)
        self.assertEqual(db.execute('SELECT count(*) FROM profiles').fetchone()[0],1)
        self.assertEqual(db.execute('SELECT count(*) FROM evidence').fetchone()[0],1)

    def test_missing_library_is_not_empty(self):
        with self.assertRaises(GateError):retrieve(self.db,'PlasticHubs','test','resin','INFORMATIONAL','guide')

    def test_lexical_miss_requires_semantic_review(self):
        admit(self.db,self.snap,self.prof,self.review,[self.pattern])
        r=retrieve(self.db,'PlasticHubs','test','polymer choice','INFORMATIONAL','guide')
        self.assertEqual(r['payload']['status'],'SEMANTIC_RETRIEVAL_REQUIRED')
        payload={'query':'polymer choice','intent':'INFORMATIONAL','article_type':'guide','index_version':r['payload']['index_version'],'decisions':[{'pattern_id':r['payload']['semantic_review_candidates'][0]['pattern_id'],'verdict':'MATCH','reason':'polymer/resin selection task equivalence'}]}
        sr=seal('SemanticRetrievalReview',payload,brand='PlasticHubs',run_id='test',producer='reference-intelligence')
        r=retrieve(self.db,'PlasticHubs','test','polymer choice','INFORMATIONAL','guide',semantic_review=sr)
        self.assertEqual(r['payload']['status'],'MATCHED')

    def test_heldout_corpus_excluded(self):
        admit(self.db,self.snap,self.prof,self.review,[self.pattern],evaluation_only=True)
        r=retrieve(self.db,'PlasticHubs','test','resin','INFORMATIONAL','guide')
        self.assertEqual(r['payload']['selected'],[])
        with self.assertRaises(GateError):admit(self.db,self.snap,self.prof,self.review,[self.pattern],evaluation_only=False)

    def test_source_partition_and_group_reuse(self):
        admit(self.db,self.snap,self.prof,self.review,[self.pattern])
        self.assertEqual(retrieve(self.db,'XMAKE','test','resin','INFORMATIONAL','guide')['payload']['total_patterns'],1)
        self.assertEqual(retrieve(self.db,'XMAKE','test','resin','INFORMATIONAL','guide',share_group=False)['payload']['total_patterns'],0)

    def test_short_lexical_samples_are_null(self):
        result=lexical(['a','b']);self.assertIsNone(result['mattr']);self.assertIsNone(result['hdd']);self.assertIsNone(result['mtld'])

    def test_metric_comparison_tolerates_only_float_roundoff(self):
        baseline={'metric':{'score':0.8724086371407479,'count':3},'labels':['a']}
        last_bit={'metric':{'score':0.8724086371407483,'count':3},'labels':['a']}
        changed={'metric':{'score':0.8724096371407479,'count':3},'labels':['a']}
        wrong_structure={'metric':{'score':0.8724086371407479,'count':3},'labels':['a'],'extra':True}
        self.assertTrue(_metrics_equal(baseline,last_bit))
        self.assertFalse(_metrics_equal(baseline,changed))
        self.assertFalse(_metrics_equal(baseline,wrong_structure))

    def test_shared_repair_budget_idempotency_and_invalidation(self):
        state={'artifacts':{'draft':{'content_hash':'d','dependencies':{}},'audit':{'content_hash':'a','dependencies':{'draft':'d'}},'assets':{'content_hash':'i','dependencies':{'audit':'a'}}}}
        s=repair(state,event_id='1',changed_hashes=['d'],reason='style and quality')
        self.assertNotIn('draft',s['artifacts'])
        self.assertNotIn('audit',s['artifacts']);self.assertNotIn('assets',s['artifacts'])
        s=repair(s,event_id='1',changed_hashes=['d'],reason='style and quality');self.assertEqual(len(s['repair_events']),1)
        s=repair(s,event_id='2',changed_hashes=['e'],reason='originality')
        with self.assertRaises(GateError):repair(s,event_id='3',changed_hashes=['f'],reason='extra writer retry')

    def test_score_cannot_hide_hard_failure(self):
        text='Fixture.'
        from reference_engine.gates import article_hash
        payload={'article_hash':article_hash(text),'rubric_version':'20-point-v9-group-marketing-2','writer_context':'a','auditor_context':'b','hard_checks':{k:{'verdict':'PASS','reason':'fixture','evidence_ref':'test'} for k in HARD_CHECKS},'criteria':{f'{d}.{i}':{'point':1,'reason':'fixture','evidence_ref':'test'} for d,n in SCORE_DIMENSIONS.items() for i in range(1,n+1)}}
        payload['hard_checks']['factual_accuracy']['verdict']='FAIL'
        from reference_engine.external import diagnose
        diagnostics=diagnose(text,'PlasticHubs','test')
        payload['style_diagnostics']=diagnostics
        payload['style_adjudication']={'diagnostic_hash':diagnostics['content_hash'],'findings':[],'semantic_checks':[{'id':x['id'],'verdict':'PASS','reason':'fixture only','evidence_ref':'test'} for x in diagnostics['payload']['semantic_checks']]}
        payload.update(marketing_review=marketing_fixture(text))
        for value in payload['criteria'].values(): value['quote']=text
        r=seal('ArticleQualityReview',payload,brand='PlasticHubs',run_id='test',producer='seo-geo-content-auditor')
        q=score(r,text,'PlasticHubs','test');self.assertEqual(q['total'],20);self.assertEqual(q['verdict'],'RED')

    def test_natural_ranks_preserved(self):
        rows=[{'absolute_serp_rank':i,'url':f'https://example.org/{i}','source_ref':'fixture','page_type':'blog','primary_intent':'INFORMATIONAL','eligible':True} for i in range(1,11)]
        pack={'access_status':'EXACT_VERIFIED','run_id':'test','query':'resin','captured_at':'2026-09-10','source_ref':'test','scanned_results':rows,'RAW_SERP_TOP10':rows,'eligible_blog_results':[{**x,'benchmark_index':i} for i,x in enumerate(rows,1)]}
        self.assertEqual(len(serp(pack,'PlasticHubs','test')),10)
        pack['eligible_blog_results'][0]['absolute_serp_rank']=11
        with self.assertRaises(GateError):serp(pack,'PlasticHubs','test')

    def test_non_blog_page_cannot_be_marked_eligible(self):
        rows=[{'absolute_serp_rank':i,'url':f'https://example.org/{i}','source_ref':'fixture',
               'page_type':'service-page' if i==1 else 'blog','primary_intent':'INFORMATIONAL',
               'eligible':True} for i in range(1,11)]
        pack={'access_status':'EXACT_VERIFIED','run_id':'test','query':'resin','captured_at':'2026-09-10',
              'source_ref':'test','scanned_results':rows,'RAW_SERP_TOP10':rows,
              'eligible_blog_results':[{**x,'benchmark_index':i} for i,x in enumerate(rows,1)]}
        with self.assertRaisesRegex(GateError,'non-Blog page'):
            serp(pack,'PlasticHubs','test')

    def test_model_cannot_claim_user_approval(self):
        a={'actor':'assistant','decision':'approved','approval_id':'x','source_ref':'x','user_statement':'x','timestamp':'2026-01-01T00:00:00Z','scope':'ARTICLE_CONTENT','kind':'content','subject_hash':'x','brand':'PlasticHubs'}
        with self.assertRaises(GateError):approve(a,'content','x','PlasticHubs')

    def make_bundle(self):
        refs=[]
        selected_ranks=(2,4,6,8,10)
        for i in selected_ranks:
            snap=parse(self.input,f'https://example.org/{i}','PlasticHubs','test')
            prof=profile(snap,self.prof['payload']['semantic'],'analysis-'+str(i))
            payload={**self.review['payload'],'snapshot_hash':snap['content_hash']}
            review=seal('ProfileReview',payload,brand='PlasticHubs',run_id='test',producer='reference-profile-audit')
            admission=admit(self.db,snap,prof,review,[self.pattern])
            refs.append({'snapshot':snap,'profile':prof,'review':review,'admission_receipt':admission})
        rows=[{'absolute_serp_rank':i,'url':f'https://example.org/{i}','source_ref':'synthetic fixture','page_type':'blog','primary_intent':'INFORMATIONAL','eligible':True} for i in range(1,11)]
        sp={'access_status':'EXACT_VERIFIED','run_id':'test','query':'resin','captured_at':'2026-09-10','source_ref':'synthetic fixture','scanned_results':rows,'RAW_SERP_TOP10':rows,'eligible_blog_results':[{**r,'benchmark_index':i} for i,r in enumerate(rows,1)]}
        hashes=[s['profile']['content_hash'] for s in refs]
        synthesis={'spine':'Choose by operating conditions','primary_advantage':'explicit conditions','acceptance_criteria':'answer the fixture task','components':[{'component_id':'c1','type':'decision_rule','reader_job':'select resin','planned_location':'opening','function_to_preserve':'condition before selection','originality_guard':'fresh wording','acceptance_check':'explicit operating conditions','profile_hashes':hashes,'depends_on':[]}],'compatibility_review':{'status':'PASS','reason':'synthetic compatible functions'},'source_contributions':[{'profile_hash':h,'decision':'ADAPT','reason':'synthetic source function'} for h in hashes]}
        selection={'contract':'BEST_FIVE_FROM_ELIGIBLE_TEN_V1','project_fit_rationale':'Synthetic project fit favors even-ranked examples, independent of their SERP rank.',
                   'candidates':[{'url':row['url'],'benchmark_index':row['benchmark_index'],
                                  'absolute_serp_rank':row['absolute_serp_rank'],'selected':row['benchmark_index'] in selected_ranks,
                                  'intent_fit':'matches reader task','structure_value':'usable sequence',
                                  'evidence_value':'observable example','style_value':'clear technical prose',
                                  'transfer_limits':'do not copy expression','reason':'synthetic comparative decision'}
                                 for row in sp['eligible_blog_results']],
                   'selected_urls':[f'https://example.org/{i}' for i in selected_ranks]}
        payload={'serp':sp,'reference_mode':'COMPOSITE_REFERENCE','reference_selection':selection,'CURRENT_SERP_EXPECTATION_MAP':{'reader_tasks':['resin selection'],'required_coverage':['conditions'],'differentiation_opportunities':['explicit boundary'],'limits':'fixture only'},'upstream_topic_hash':'fixture-topic','upstream_cta_hash':'fixture-cta','references':refs,'library_path':str(self.db),'retrieval':retrieve(self.db,'PlasticHubs','test','resin','INFORMATIONAL','guide'),'synthesis':synthesis,'delivery_requirements':{'images':True,'image_metadata':True,'internal_links':True,'requested_formats':True}}
        from topic_opportunity import digest as ud
        topic={'brand':'PlasticHubs','primary_keyword':'resin','source':'explicitly adopted synthetic topic'}
        cta={'mode':'NONE','topic_hash':ud(topic)}
        def ua(kind,obj):return {'kind':kind,'subject_hash':ud(obj),'actor':'user','decision':'APPROVED','user_statement':'SYNTHETIC FIXTURE APPROVAL','timestamp':'2026-01-01T00:00:00Z'}
        upstream={'run_id':'test','brand':'PlasticHubs','adopted_input':topic,'topic_approval':ua('topic',topic),'cta':cta,'cta_approval':ua('cta',cta)}
        payload.update(upstream_state=upstream,run_directory=str(self.root),upstream_topic_hash=ud(topic),upstream_cta_hash=ud(cta))
        payload['marketing_policy_binding']=policy_binding()
        for i, source in enumerate(payload['references']):
            source['review_completion']=self.host_profile_completion(source,i)
        return seal('WriterPlanBundle',payload,brand='PlasticHubs',run_id='test',producer='b2b-seo-topic-map-builder')

    def make_release(self):
        from reference_engine.gates import article_hash,ORIGINALITY_LAYERS
        from reference_engine.external import diagnose
        bundle=self.make_bundle();text='Choose resin by matching operating temperature and chemical exposure.'
        diag=diagnose(text,'PlasticHubs','test')
        q={'article_hash':article_hash(text),'plan_bundle_hash':bundle['content_hash'],'rubric_version':'20-point-v9-group-marketing-2','writer_context':'writer','auditor_context':'auditor','hard_checks':{k:{'verdict':'PASS','reason':'synthetic test decision','evidence_ref':'fixture'} for k in HARD_CHECKS},'criteria':{f'{d}.{i}':{'point':1,'reason':'synthetic test decision','evidence_ref':'fixture'} for d,n in SCORE_DIMENSIONS.items() for i in range(1,n+1)},'style_diagnostics':diag,'style_adjudication':{'diagnostic_hash':diag['content_hash'],'findings':[{'finding_id':x['finding_id'],'decision':'KEEP_JUSTIFIED','reason':'fixture'} for x in diag['payload']['findings']],'semantic_checks':[{'id':x['id'],'verdict':'PASS','reason':'fixture','evidence_ref':'fixture'} for x in diag['payload']['semantic_checks']]}}
        q['marketing_review']=marketing_fixture(text)
        for value in q['criteria'].values(): value['quote']=text
        quality=seal('ArticleQualityReview',q,brand='PlasticHubs',run_id='test',producer='seo-geo-content-auditor')
        app=seal('ReferenceApplicationReview',{'article_hash':article_hash(text),'plan_bundle_hash':bundle['content_hash'],'components':[{'component_id':'c1','verdict':'PASS','reason':'fixture','quote':text,'start':0,'end':len(text)}],'source_concentration_review':'fixture','competitive_advantage_review':{'verdict':'PASS'}},brand='PlasticHubs',run_id='test',producer='seo-geo-content-auditor')
        ori=seal('OriginalityReview',{'article_hash':article_hash(text),'layers':{x:{'verdict':'PASS','method':'synthetic judgment','evidence_refs':['fixture'],'reason':'fixture'} for x in ORIGINALITY_LAYERS},'compared_source_hashes':[r['snapshot']['payload']['text_hash'] for r in bundle['payload']['references']],'same_brand_corpus_hashes':['fixture-corpus'],'plagiarism_probability':None},brand='PlasticHubs',run_id='test',producer='seo-geo-content-auditor')
        from reference_engine.similarity import compare
        corp=parse(self.input,'https://plastichubs.com/synthetic-test-only/','PlasticHubs','test')
        op=ori['payload'];op.update(corpus_snapshots=[corp],same_brand_corpus_hashes=[corp['payload']['text_hash']],mechanical_comparison=compare(text,[r['snapshot'] for r in bundle['payload']['references']],[corp],'PlasticHubs'))
        ori=seal('OriginalityReview',op,brand='PlasticHubs',run_id='test',producer='seo-geo-content-auditor')
        approval={'actor':'user','decision':'approved','approval_id':'synthetic-not-real','source_ref':'test-fixture','user_statement':'SYNTHETIC APPROVAL; NOT A REAL USER EVENT','timestamp':'2026-01-01T00:00:00Z','scope':'ARTICLE_CONTENT','kind':'content','subject_hash':article_hash(text),'brand':'PlasticHubs','run_id':'test'}
        delivery=seal('DeliveryReview',{'article_hash':article_hash(text),'mode':'PACKAGE',**{x:{'status':'PASS','reason':'synthetic delivery check','evidence_ref':'fixture'} for x in ['images','image_metadata','internal_links','requested_formats']}},brand='PlasticHubs',run_id='test',producer='xmake-plastichubs-website-ops')
        from reference_engine.reader_orientation import CRITERIA
        orientation={'actor':'user','decision':'approved','approval_id':'synthetic-reader-choice',
            'source_ref':'test-fixture','user_statement':'SYNTHETIC: 偏向无专业知识的大众',
            'timestamp':'2026-09-28T00:00:00Z','scope':'偏向无专业知识的大众',
            'kind':'reader_orientation','subject_hash':digest({'brand':'PlasticHubs','run_id':'test'}),
            'brand':'PlasticHubs','run_id':'test'}
        reading=seal('ReaderComprehensionReview',{'article_hash':article_hash(text),
            'orientation_hash':digest(orientation),'quality_review_hash':quality['content_hash'],
            'choice':orientation['scope'],'writer_context':'synthetic-writer','auditor_context':'synthetic-auditor',
            'criteria':{key:{'point':1,'reason':'synthetic fixture only','quote':text} for key in CRITERIA},
            'estimated_us_grade':10.0,'grade_method':'synthetic fixture, not a model judgment',
            'grade_limitations':'Synthetic test value only','score':4,'maximum':4},
            brand='PlasticHubs',run_id='test',producer='seo-geo-content-auditor')
        return bundle,quality,app,ori,text,approval,delivery,orientation,reading

    def test_full_v9_mechanical_release_chain(self):
        from reference_engine.gates import release
        b,q,a,o,text,approval,delivery,orientation,reading=self.make_release()
        r=release(b,q,a,o,text,'PlasticHubs','test',approval,assets=delivery,reader_orientation=orientation,reader_review=reading)
        self.assertEqual(r['payload']['status'],'PASS');self.assertFalse(r['payload']['live_performance_verified'])
        self.assertEqual(r['payload']['reader_comprehension']['score'],4)

    def test_new_release_cannot_skip_reader_review(self):
        from reference_engine.gates import release
        b,q,a,o,text,approval,delivery,orientation,reading=self.make_release()
        with self.assertRaisesRegex(GateError,'reader choice'):
            release(b,q,a,o,text,'PlasticHubs','test',approval,assets=delivery)

    def test_mutated_article_invalidates_release(self):
        from reference_engine.gates import release
        b,q,a,o,text,approval,delivery,orientation,reading=self.make_release()
        with self.assertRaises(GateError):release(b,q,a,o,text+' Changed.','PlasticHubs','test',approval,assets=delivery,reader_orientation=orientation,reader_review=reading)

    def test_required_assets_cannot_be_na(self):
        from reference_engine.gates import release
        b,q,a,o,text,approval,delivery,orientation,reading=self.make_release()
        payload=copy.deepcopy(delivery['payload']);payload['images']['status']='NOT_APPLICABLE'
        d=seal('DeliveryReview',payload,brand='PlasticHubs',run_id='test',producer='xmake-plastichubs-website-ops')
        with self.assertRaises(GateError):release(b,q,a,o,text,'PlasticHubs','test',approval,assets=d,reader_orientation=orientation,reader_review=reading)

    def test_fake_admission_is_blocked(self):
        from reference_engine.gates import plan_bundle
        b=self.make_bundle();payload=copy.deepcopy(b['payload']);payload['references'][0]['admission_receipt']['profile_id']='nonexistent'
        b=seal('WriterPlanBundle',payload,brand='PlasticHubs',run_id='test',producer='b2b-seo-topic-map-builder')
        with self.assertRaises(GateError):plan_bundle(b,'PlasticHubs','test')

    def test_reference_selection_must_match_five_reviewed_profiles(self):
        from reference_engine.gates import plan_bundle
        b=self.make_bundle();self.assertEqual(plan_bundle(b,'PlasticHubs','test')['reference_selection']['selected_urls'],
                                                [f'https://example.org/{i}' for i in (2,4,6,8,10)])
        payload=copy.deepcopy(b['payload']);payload['reference_selection']['candidates'][0]['selected']=True
        tampered=seal('WriterPlanBundle',payload,brand='PlasticHubs',run_id='test',producer='b2b-seo-topic-map-builder')
        with self.assertRaises(GateError):plan_bundle(tampered,'PlasticHubs','test')

    def test_profile_pass_without_completed_host_review_is_blocked(self):
        from reference_engine.gates import plan_bundle
        b=self.make_bundle();payload=copy.deepcopy(b['payload'])
        payload['references'][0].pop('review_completion')
        b=seal('WriterPlanBundle',payload,brand='PlasticHubs',run_id='test',producer='b2b-seo-topic-map-builder')
        with self.assertRaises(GateError):plan_bundle(b,'PlasticHubs','test')

    def test_new_writer_cannot_bypass_upstream(self):
        from reference_engine.routing import next_writer_step
        r=next_writer_step({'brand':'PlasticHubs','run_id':'test','mode':'write'},self.root)
        self.assertEqual(r['terminal_state'],'BLOCKED')

    def revision_bundle(self):
        bundle=self.make_bundle();payload=copy.deepcopy(bundle['payload'])
        from reference_engine.core import atomic
        strategy={'baseline_sha256':digest(self.input.read_bytes()),'primary_keyword':'resin',
            'intent':'INFORMATIONAL','article_type':'guide',
            'selected_primary_intent':'mixed-informational-commercial','selected_content_format':'introductory-guide'}
        raw=self.root/'strategy-raw.json';atomic(raw,{'SYNTHETIC_HOST_RESULT':True,'strategy':strategy})
        event=self.root/'strategy-completion.json'
        atomic(event,{'SYNTHETIC_HOST_RESULT':True,'origin':'HOST_TASK_RESULT','status':'COMPLETED',
            'task_id':'synthetic-strategy-auditor','writer_task_id':'synthetic-writer',
            'input_scope':'BASELINE_ARTICLE_ONLY','baseline_sha256':strategy['baseline_sha256'],
            'strategy_hash':digest(strategy),'raw_result':{'path':raw.name,'sha256':digest(raw.read_bytes())}})
        scope={'kind':'EXISTING_ARTICLE_REVISION','preserve_strategy':True,
            'target_url':'https://plastichubs.com/blog/existing-fixture/',
            'baseline_path':self.input.name,'baseline_sha256':digest(self.input.read_bytes()),
            'primary_keyword':'resin','reference_urls':[r['snapshot']['payload']['source_key'] for r in payload['references']],
            'baseline_strategy':strategy,'baseline_strategy_review':{'path':event.name,'sha256':digest(event.read_bytes())},
            'user_instruction':{'origin':'HOST_USER_MESSAGE','source_ref':'SYNTHETIC FIXTURE',
                'statement':'SYNTHETIC: revise the existing guide using these specified sources'}}
        for key in ['serp','upstream_state','upstream_topic_hash','upstream_cta_hash']:payload.pop(key,None)
        payload.update(revision_scope=scope,reference_selection_mode='USER_SUPPLIED',
            selected_primary_intent=strategy['selected_primary_intent'],selected_content_format=strategy['selected_content_format'])
        return seal('WriterPlanBundle',payload,brand='PlasticHubs',run_id='test',producer='b2b-seo-topic-map-builder')

    def test_supplied_reference_revision_enters_info_without_new_topic_approval(self):
        from reference_engine.core import atomic
        from reference_engine.routing import next_writer_step
        b=self.revision_bundle();atomic(self.root/'revision-plan.json',b)
        orientation={'actor':'user','decision':'approved','approval_id':'synthetic-reader-choice',
            'source_ref':'test-fixture','user_statement':'SYNTHETIC: 偏向科普文',
            'timestamp':'2026-09-28T00:00:00Z','scope':'偏向科普文',
            'kind':'reader_orientation','subject_hash':digest({'brand':'PlasticHubs','run_id':'test'}),
            'brand':'PlasticHubs','run_id':'test'}
        result=next_writer_step({'brand':'PlasticHubs','run_id':'test','plan_bundle':'revision-plan.json',
            'revision_scope_hash':digest(b['payload']['revision_scope']),
            'reader_orientation':orientation},self.root)
        self.assertEqual(result['current_stage'],'info');self.assertEqual(result['terminal_state'],'PHASE_READY')

    def test_new_revision_waits_for_independent_reader_choice(self):
        from reference_engine.core import atomic
        from reference_engine.routing import next_writer_step
        b=self.revision_bundle();atomic(self.root/'revision-plan.json',b)
        result=next_writer_step({'brand':'PlasticHubs','run_id':'test','plan_bundle':'revision-plan.json',
            'revision_scope_hash':digest(b['payload']['revision_scope'])},self.root)
        self.assertEqual((result['current_stage'],result['terminal_state']),
            ('reader-orientation','WAITING_FOR_READER_ORIENTATION'))

    def test_audit_rollback_with_predecessor_requires_choice_before_info(self):
        from reference_engine.core import atomic
        from reference_engine.routing import next_writer_step
        b=self.revision_bundle();atomic(self.root/'revision-plan.json',b)
        (self.root/'old-article.md').write_text('Historical draft only.',encoding='utf-8')
        state={'brand':'PlasticHubs','run_id':'test','plan_bundle':'revision-plan.json',
            'revision_scope_hash':digest(b['payload']['revision_scope']),
            'article':'old-article.md','info_rewrite_requested':True}
        waiting=next_writer_step(state,self.root)
        self.assertEqual(waiting['terminal_state'],'WAITING_FOR_READER_ORIENTATION')
        state['reader_orientation']={'actor':'user','decision':'approved','approval_id':'synthetic-reader-choice',
            'source_ref':'test-fixture','user_statement':'SYNTHETIC: 偏向无专业知识的大众',
            'timestamp':'2026-09-24T00:00:00Z','scope':'偏向无专业知识的大众',
            'kind':'reader_orientation','subject_hash':digest({'brand':'PlasticHubs','run_id':'test'}),
            'brand':'PlasticHubs','run_id':'test'}
        resumed=next_writer_step(state,self.root)
        self.assertEqual((resumed['current_stage'],resumed['terminal_state']),('info','PHASE_READY'))

    def test_scoped_revision_requires_completed_baseline_strategy_review(self):
        from reference_engine.gates import plan_bundle
        b=self.revision_bundle();p=copy.deepcopy(b['payload']);p['revision_scope'].pop('baseline_strategy_review')
        b=seal('WriterPlanBundle',p,brand='PlasticHubs',run_id='test',producer='b2b-seo-topic-map-builder')
        with self.assertRaisesRegex(GateError,'file evidence'):
            plan_bundle(b,'PlasticHubs','test')

    def test_changed_baseline_strategy_cannot_reuse_original_diagnosis(self):
        from reference_engine.gates import plan_bundle
        b=self.revision_bundle();p=copy.deepcopy(b['payload'])
        p['revision_scope']['baseline_strategy']['intent']='TRANSACTIONAL'
        b=seal('WriterPlanBundle',p,brand='PlasticHubs',run_id='test',producer='b2b-seo-topic-map-builder')
        with self.assertRaisesRegex(GateError,'strategy diagnosis stale'):
            plan_bundle(b,'PlasticHubs','test')

    def test_scoped_revision_primary_keyword_is_bound_to_baseline(self):
        from reference_engine.gates import plan_bundle
        b=self.revision_bundle();p=copy.deepcopy(b['payload']);p['revision_scope']['primary_keyword']='machining quote'
        b=seal('WriterPlanBundle',p,brand='PlasticHubs',run_id='test',producer='b2b-seo-topic-map-builder')
        with self.assertRaisesRegex(GateError,'baseline primary keyword'):
            plan_bundle(b,'PlasticHubs','test')

    def test_true_preserve_flag_cannot_hide_scope_intent_or_format_change(self):
        from reference_engine.gates import plan_bundle
        for key,value in [('intent','TRANSACTIONAL'),('article_type','quote landing page')]:
            with self.subTest(key=key):
                b=self.revision_bundle();p=copy.deepcopy(b['payload']);p['revision_scope'][key]=value
                b=seal('WriterPlanBundle',p,brand='PlasticHubs',run_id='test',producer='b2b-seo-topic-map-builder')
                with self.assertRaisesRegex(GateError,'return to upstream topic review'):
                    plan_bundle(b,'PlasticHubs','test')

    def test_scoped_retrieval_intent_and_article_type_cannot_change(self):
        from reference_engine.gates import plan_bundle
        for intent,article_type in [('TRANSACTIONAL','guide'),('INFORMATIONAL','quote landing page')]:
            with self.subTest(intent=intent,article_type=article_type):
                b=self.revision_bundle();p=copy.deepcopy(b['payload'])
                p['retrieval']=retrieve(self.db,'PlasticHubs','test','resin',intent,article_type)
                b=seal('WriterPlanBundle',p,brand='PlasticHubs',run_id='test',producer='b2b-seo-topic-map-builder')
                with self.assertRaisesRegex(GateError,'retrieval changed baseline'):
                    plan_bundle(b,'PlasticHubs','test')

    def test_scoped_bundle_selected_plan_labels_cannot_change(self):
        from reference_engine.gates import plan_bundle
        for key,value in [('selected_primary_intent','TRANSACTIONAL'),('selected_content_format','quote landing page')]:
            with self.subTest(key=key):
                b=self.revision_bundle();p=copy.deepcopy(b['payload']);p[key]=value
                b=seal('WriterPlanBundle',p,brand='PlasticHubs',run_id='test',producer='b2b-seo-topic-map-builder')
                with self.assertRaisesRegex(GateError,'Plan changed baseline'):
                    plan_bundle(b,'PlasticHubs','test')

    def test_scoped_brief_selected_intent_and_format_cannot_change(self):
        from validate_plan_gate import validate,sample
        for key,value in [('SELECTED_PRIMARY_INTENT','TRANSACTIONAL'),('SELECTED_CONTENT_FORMAT','quote landing page')]:
            with self.subTest(key=key):
                b=self.revision_bundle();data=sample(False)
                data.update(WRITER_CONTRACT_VERSION='9.0.0',WRITER_PLAN_BUNDLE=b,RUN_ID='test',
                    PRIMARY_KEYWORD='resin',TOP_TEN_SERP_RESULTS=[])
                data[key]=value
                status,errors=validate(data)
                self.assertEqual(status,'BLOCKED');self.assertTrue(any('changed baseline '+key in e for e in errors))

    def test_scoped_revision_cannot_omit_a_supplied_reference(self):
        from reference_engine.gates import plan_bundle
        b=self.revision_bundle();p=copy.deepcopy(b['payload']);p['references'].pop()
        b=seal('WriterPlanBundle',p,brand='PlasticHubs',run_id='test',producer='b2b-seo-topic-map-builder')
        with self.assertRaises(GateError):plan_bundle(b,'PlasticHubs','test')

    def test_scoped_revision_cannot_claim_supplied_sources_are_ranked_serp(self):
        from reference_engine.gates import plan_bundle
        b=self.revision_bundle();p=copy.deepcopy(b['payload']);p['serp']={'access_status':'EXACT_VERIFIED'}
        b=seal('WriterPlanBundle',p,brand='PlasticHubs',run_id='test',producer='b2b-seo-topic-map-builder')
        with self.assertRaisesRegex(GateError,'masquerade'):plan_bundle(b,'PlasticHubs','test')

    def test_scoped_revision_cannot_bypass_a_material_strategy_change(self):
        from reference_engine.gates import plan_bundle
        b=self.revision_bundle();p=copy.deepcopy(b['payload']);p['revision_scope']['preserve_strategy']=False
        b=seal('WriterPlanBundle',p,brand='PlasticHubs',run_id='test',producer='b2b-seo-topic-map-builder')
        with self.assertRaisesRegex(GateError,'preserve existing'):plan_bundle(b,'PlasticHubs','test')

    def test_scoped_plan_still_requires_faq_heading_and_conversion_contracts(self):
        from validate_plan_gate import validate
        b=self.revision_bundle()
        status,errors=validate({'WRITER_CONTRACT_VERSION':'9.0.0','WRITER_PLAN_BUNDLE':b,
            'BRAND':'PlasticHubs','RUN_ID':'test','PRIMARY_KEYWORD':'resin','PLAN_GATE_STATUS':'PASS'})
        self.assertEqual(status,'BLOCKED');self.assertTrue(any('SECTION_REFERENCE_MAP' in e for e in errors))

    def test_corpus_route_requires_real_admission(self):
        from reference_engine.routing import next_writer_step
        from reference_engine.core import atomic
        admission=admit(self.db,self.snap,self.prof,self.review,[self.pattern])
        for name,value in [('snapshot',self.snap),('profile',self.prof),('review',self.review),('admission',admission)]:atomic(self.root/(name+'.json'),value)
        state={'brand':'PlasticHubs','run_id':'test','mode':'corpus_ingest','library_path':str(self.db),'sources':[{name:name+'.json' for name in ['snapshot','profile','review','admission']}]}
        state['sources'][0]['review_completion']=self.host_profile_completion({'snapshot':self.snap,'review':self.review},'corpus')
        self.assertEqual(next_writer_step(state,self.root)['terminal_state'],'PHASE_COMPLETED')
        admission['profile_id']='fake';atomic(self.root/'admission.json',admission)
        self.assertEqual(next_writer_step(state,self.root)['terminal_state'],'BLOCKED')

    def corpus_state(self):
        from reference_engine.core import atomic
        for key,value in [('snapshot',self.snap),('profile',self.prof),('review',self.review)]:
            atomic(self.root/(key+'.json'),value)
        return {'brand':'PlasticHubs','run_id':'test','mode':'corpus_ingest','library_path':str(self.db),
            'sources':[{key:key+'.json' for key in ('snapshot','profile','review')}]}

    def test_corpus_missing_host_proof_inserts_profile_audit_before_admission(self):
        from reference_engine.routing import next_writer_step
        result=next_writer_step(self.corpus_state(),self.root)
        self.assertEqual((result['current_stage'],result['terminal_state']),('reference-profile-audit','PHASE_READY'))
        self.assertFalse(self.db.exists())

    def test_corpus_stale_or_uncompleted_host_proof_blocks_before_admission(self):
        from reference_engine.routing import next_writer_step
        from reference_engine.core import atomic,load
        for key,value in [('review_hash','old-review'),('snapshot_hash','old-snapshot'),
                          ('status','RUNNING'),('origin','MANUAL_LABEL'),('task_id','synthetic-profile-author')]:
            with self.subTest(key=key):
                state=self.corpus_state();proof=self.host_profile_completion({'snapshot':self.snap,'review':self.review},key)
                path=self.root/proof['path'];event=load(path);event[key]=value;atomic(path,event)
                proof['sha256']=digest(path.read_bytes());state['sources'][0]['review_completion']=proof
                result=next_writer_step(state,self.root)
                self.assertEqual((result['current_stage'],result['terminal_state']),('reference-profile-audit','BLOCKED'))
                self.assertFalse(self.db.exists())

    def test_corpus_completed_host_review_enters_admission_stage(self):
        from reference_engine.routing import next_writer_step
        state=self.corpus_state()
        state['sources'][0]['review_completion']=self.host_profile_completion({'snapshot':self.snap,'review':self.review},'ready')
        result=next_writer_step(state,self.root)
        self.assertEqual((result['current_stage'],result['terminal_state']),('reference-intelligence','PHASE_READY'))
        self.assertFalse(self.db.exists())

    def test_plan_missing_host_proof_inserts_separate_profile_audit(self):
        from reference_engine.core import atomic
        from reference_engine.routing import next_writer_step
        b=self.make_bundle();p=copy.deepcopy(b['payload']);p['references'][0].pop('review_completion')
        b=seal('WriterPlanBundle',p,brand='PlasticHubs',run_id='test',producer='b2b-seo-topic-map-builder')
        atomic(self.root/'plan.json',b)
        result=next_writer_step({'brand':'PlasticHubs','run_id':'test','upstream':p['upstream_state'],'plan_bundle':'plan.json'},self.root)
        self.assertEqual((result['current_stage'],result['terminal_state']),('reference-profile-audit','PHASE_READY'))

    def test_invalid_library_cli_emits_blocked_receipt(self):
        from reference_engine.cli import main
        from reference_engine.core import load
        self.db.write_text('not a database',encoding='utf-8')
        out=self.root/'blocked.json'
        self.assertEqual(main(['retrieve','--library',str(self.db),'--brand','PlasticHubs','--run-id','test','--query','resin','--intent','INFORMATIONAL','--article-type','guide','--output',str(out)]),2)
        self.assertEqual(load(out)['status'],'BLOCKED')

    def test_actual_linguistic_backend_offline(self):
        from reference_engine.linguistics import analyze
        from unittest.mock import patch
        with patch('socket.create_connection',side_effect=AssertionError('unexpected runtime network')):
            result=analyze('Engineers compare resin grades before choosing the manufacturing process.','en')
        self.assertEqual(result['status'],'AVAILABLE')
        self.assertTrue(result['dependency_counts'])
        self.assertEqual(result['readability']['status'],'AVAILABLE')
        self.assertEqual(result['external_lexical']['status'],'AVAILABLE')
        self.assertEqual(result['rst']['status'],'SEMANTIC_REVIEW_REQUIRED')

    def test_external_diagnostics_require_all_complementary_checks(self):
        from reference_engine.external import diagnose,reconcile
        text='The robust process plays a pivotal role.';d=diagnose(text,'PlasticHubs','test')
        self.assertGreater(len(d['payload']['findings']),0)
        with self.assertRaises(GateError):reconcile(text,d,{'diagnostic_hash':d['content_hash'],'findings':[],'semantic_checks':[]})

    def test_synthesis_dependency_cycle_is_blocked(self):
        from reference_engine.gates import plan_bundle
        b=self.make_bundle();p=copy.deepcopy(b['payload']);p['synthesis']['components'][0]['depends_on']=['c1']
        b=seal('WriterPlanBundle',p,brand='PlasticHubs',run_id='test',producer='b2b-seo-topic-map-builder')
        with self.assertRaises(GateError):plan_bundle(b,'PlasticHubs','test')


if __name__=='__main__':unittest.main()
