"""Completion escape regressions; input_files are file-backed fixtures only."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import test_reader_package as fixture_module
from reference_engine.core import digest
from reference_engine.reader_delivery import VERSION, DELIVERABLES, validate_reader_handoff, validate_output_exception
from reference_engine.execution_integrity import delivery
from validate_reader_package import validate


BODY_TEXT = 'Article body. ' + ('Tooling engineers inspect plastic features before production. ' * 290)


class ReaderDeliveryTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixture_module.ReaderPackageTests('test_complete_word_image_package_passes')
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root = self.fixture.root
        self.contract = self.fixture.contract
        article_name = DELIVERABLES['ARTICLE_BODY']
        self.fixture.data[article_name] = self.fixture._word(article_text=BODY_TEXT, article_image=True)
        self.contract['entries'][article_name] = self.fixture._entry(article_name, self.fixture.data[article_name])
        self.fixture._zip(self.fixture.data)
        for name,data in self.fixture.data.items():
            path=self.root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
        self.contract_proof = self.put('contract.json', self.contract)
        self.receipt = validate(self.fixture.archive, self.contract)
        self.receipt_proof = self.put('receipt.json', self.receipt)
        documents=[]
        pages=[]
        for index, (name, entry) in enumerate(self.contract['entries'].items()):
            if not name.endswith('.docx'):
                continue
            page=self.root/f'page-{index}.png';page.write_bytes(self.fixture.png)
            proof=self.proof(page);pages.append(proof)
            documents.append({'file':name,'sha256':entry['sha256'],'visual_qa':'PASS','pages':1,'page_images':[proof]})
        self.visual={'status':'PASS','evidence_type':'file-backed fixture, not actual rendering or reviewer approval',
                     'documents':documents,'faq':{'desktop_render':'PASS','mouse_expand_all':'PASS','keyboard_enter_collapse':'PASS','mobile_render':'PASS',
                     'artifact_sha256':self.contract['entries'][DELIVERABLES['FAQ_SNIPPET']]['sha256'],
                     'html_sha256':self.contract['faq_html_sha256'],'question_count':3,'evidence':pages[:2]}}
        self.handoff={'contract_version':VERSION,'archive':self.proof(self.fixture.archive),'contract':self.contract_proof,
                      'receipt':self.receipt_proof,'visual_qa':self.put('visual.json',self.visual),
                      'deliverables':{role:self.proof(self.root/name) for role,name in DELIVERABLES.items()}}
        article=self.root/'article.md';article.write_text('# Fixture\n\n## Process\n\n' + BODY_TEXT,encoding='utf-8')
        preview=self.root/'review.html';preview.write_text('<article>Article body.</article>',encoding='utf-8')
        self.coverage={'status':'PASS','article_sha256':self.proof(article)['sha256'],'sections':[
            {'heading':'Process','need':'REQUIRED','reason':'Explain a hidden mechanism','reader_question':'How does it work?',
             'quote':'Article body.','images':['sample.png']}]}
        self.handoff.update(article_source=self.proof(article),visual_coverage=self.put('coverage.json',self.coverage),
            review_preview={'status':'READY_FOR_USER_REVIEW','url':'http://127.0.0.1/review.html',
                            'article_sha256':self.proof(article)['sha256'],'archive_sha256':self.handoff['archive']['sha256'],
                            'file':self.proof(preview),'screenshot':pages[0]})

    def proof(self,path):
        return {'path':path.relative_to(self.root).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

    def put(self,name,value):
        path=self.root/name
        path.write_text(json.dumps(value,ensure_ascii=False),encoding='utf-8')
        return self.proof(path)

    def test_complete_bound_handoff_passes(self):
        result=validate_reader_handoff(self.root,self.handoff)
        self.assertEqual((result['status'],result['word_documents'],result['image_count']),('PASS',5,3))
        self.assertEqual(result['word_count']['article_sha256'], self.handoff['article_source']['sha256'])
        self.assertEqual(result['delivered_word_count']['docx_sha256'],
                         self.handoff['deliverables']['ARTICLE_BODY']['sha256'])

    def test_short_word_blocks_reader_package_even_with_current_long_source(self):
        self.fixture.data[DELIVERABLES['ARTICLE_BODY']] = self.fixture._word(article_text='Only brief prose.', article_image=True)
        self.refresh_archive(sync_deliverables=True)
        self.put('handoff.json', self.handoff)
        receipt = self.root/'completion.json'
        output = subprocess.run([sys.executable, str(ROOT/'scripts/finalize_reader_delivery.py'),
                                 '--run-dir', str(self.root), '--handoff', 'handoff.json', '--receipt', str(receipt)],
                                capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(output.returncode, 1, output.stderr)
        result = json.loads(receipt.read_text(encoding='utf-8'))
        self.assertEqual(result['status'], 'BLOCKED')
        self.assertFalse(result['completion_allowed'])
        self.assertEqual(result['counted_artifact'], 'english_article_docx')
        self.assertEqual(result['word_count']['english_body_words'], 3)
        self.assertEqual(result['word_count']['docx_sha256'],
                         self.handoff['deliverables']['ARTICLE_BODY']['sha256'])
        self.assertNotIn('[下载', output.stdout)

    def test_faq_and_publishing_word_need_page_review_too(self):
        for omitted in ('03_FAQ_Accordion_EN.docx','05_Publishing_Guide.docx'):
            with self.subTest(omitted=omitted):
                altered=dict(self.visual,documents=[item for item in self.visual['documents'] if item['file']!=omitted])
                self.handoff['visual_qa']=self.put('visual-missing.json',altered)
                with self.assertRaisesRegex(ValueError,'all five Word'):
                    validate_reader_handoff(self.root,self.handoff)

    def test_three_images_do_not_waive_missing_explanatory_visual(self):
        self.coverage['sections'][0]['images']=[]
        self.handoff['visual_coverage']=self.put('coverage.json',self.coverage)
        with self.assertRaisesRegex(ValueError,'required explanatory visual is missing'):
            validate_reader_handoff(self.root,self.handoff)

    def test_visual_coverage_cannot_point_at_unpackaged_image(self):
        self.coverage['sections'][0]['images']=['missing-process-diagram.png']
        self.handoff['visual_coverage']=self.put('coverage.json',self.coverage)
        with self.assertRaisesRegex(ValueError,'absent image'):
            validate_reader_handoff(self.root,self.handoff)

    def test_all_current_sections_need_visual_assessment(self):
        self.coverage['sections']=[]
        self.handoff['visual_coverage']=self.put('coverage.json',self.coverage)
        with self.assertRaisesRegex(ValueError,'every current H2'):
            validate_reader_handoff(self.root,self.handoff)

    def test_visual_review_must_bind_current_article(self):
        self.coverage['article_sha256']='0'*64
        self.handoff['visual_coverage']=self.put('coverage.json',self.coverage)
        with self.assertRaisesRegex(ValueError,'coverage review missing or stale'):
            validate_reader_handoff(self.root,self.handoff)

    def test_plain_section_does_not_require_decorative_filler(self):
        self.coverage['sections'][0].update(need='NOT_NEEDED',images=[],reason='Plain explanation already clear')
        self.handoff['visual_coverage']=self.put('coverage.json',self.coverage)
        validate_reader_handoff(self.root,self.handoff)

    def test_no_user_preview_blocks_file_completion(self):
        del self.handoff['review_preview']
        with self.assertRaisesRegex(ValueError,'current review preview required'):
            validate_reader_handoff(self.root,self.handoff)

    def test_preview_of_old_package_blocks_file_completion(self):
        self.handoff['review_preview']['archive_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'current review preview required'):
            validate_reader_handoff(self.root,self.handoff)

    def test_chat_text_cannot_replace_package(self):
        with self.assertRaisesRegex(ValueError,'READER_PACKAGE_REQUIRED'):
            validate_reader_handoff(self.root,{'article_text':'正文已输出'})

    def test_generic_package_profile_cannot_replace_blog(self):
        self.contract['profile']='declared_reader_package'
        self.handoff['contract']=self.put('contract.json',self.contract)
        with self.assertRaisesRegex(ValueError,'generic packages'):
            validate_reader_handoff(self.root,self.handoff)

    def test_zip_change_invalidates_completion(self):
        self.fixture.archive.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'changed evidence file'):
            validate_reader_handoff(self.root,self.handoff)

    def test_rehashed_stale_receipt_is_rejected(self):
        self.receipt['archive_sha256']='0'*64
        self.handoff['receipt']=self.put('receipt.json',self.receipt)
        with self.assertRaisesRegex(ValueError,'receipt missing or stale'):
            validate_reader_handoff(self.root,self.handoff)

    def test_rehashed_wrong_word_visual_binding_is_rejected(self):
        self.visual['documents'][0]['sha256']='0'*64
        self.handoff['visual_qa']=self.put('visual.json',self.visual)
        with self.assertRaisesRegex(ValueError,'does not bind'):
            validate_reader_handoff(self.root,self.handoff)

    def test_missing_page_blocks_completion(self):
        (self.root/self.visual['documents'][0]['page_images'][0]['path']).unlink()
        with self.assertRaisesRegex(ValueError,'missing evidence file'):
            validate_reader_handoff(self.root,self.handoff)

    def test_missing_mobile_faq_review_blocks_completion(self):
        self.visual['faq']['mobile_render']='NOT_RUN'
        self.handoff['visual_qa']=self.put('visual.json',self.visual)
        with self.assertRaisesRegex(ValueError,'FAQ needs'):
            validate_reader_handoff(self.root,self.handoff)

    def test_cli_no_artifacts_emits_blocked_without_download(self):
        self.put('handoff.json',{})
        output=subprocess.run([sys.executable,str(ROOT/'scripts/finalize_reader_delivery.py'),'--run-dir',str(self.root),'--handoff','handoff.json','--receipt',str(self.root/'completion.json')],capture_output=True,text=True,encoding='utf-8')
        self.assertNotEqual(output.returncode,0)
        self.assertEqual(json.loads((self.root/'completion.json').read_text())['status'],'BLOCKED')
        self.assertNotIn('[下载',output.stdout)

    def test_bare_output_body_string_cannot_waive_package(self):
        with self.assertRaisesRegex(ValueError,'DELIVERY_OVERRIDE_REQUIRED'):
            delivery(self.root,{'formats':[{'path':'unused.md'}],'delivery_profile':'EXPLICIT_ALTERNATIVE','user_output_instruction':'输出正文'},plan={'WRITER_CONTRACT_VERSION':'9.0.0'})

    def test_file_backed_ambiguous_instruction_still_cannot_waive(self):
        for statement in ['输出正文','继续','用新版Agent重跑','升级后重新输出文章','输出最终稿']:
            with self.subTest(statement=statement):
                proof=self.put('event.json',{'origin':'HOST_USER_MESSAGE','source_ref':'fixture:user','scope':'DELIVERY_FORMAT_OVERRIDE','statement':statement})
                with self.assertRaisesRegex(ValueError,'do not change delivery format'):
                    validate_output_exception(self.root,proof)

    def test_actual_explicit_text_only_scope_is_supported(self):
        for statement in ['这次只要纯文字草稿，不要Word文件和配图','这次只要纯文字草稿，不要整篇HTML代码。']:
            proof=self.put('event.json',{'origin':'HOST_USER_MESSAGE','source_ref':'fixture:user','scope':'DELIVERY_FORMAT_OVERRIDE','statement':statement})
            result=validate_output_exception(self.root,proof)
            self.assertEqual(result['origin'],'HOST_USER_MESSAGE')
            self.assertEqual(result['_validated_format'],'TEXT_ONLY')

    def test_negative_reference_to_text_only_is_not_an_override(self):
        proof=self.put('event.json',{'origin':'HOST_USER_MESSAGE','source_ref':'fixture:user','scope':'DELIVERY_FORMAT_OVERRIDE','statement':'我不是只要纯文字，我要完整WordPress文件包'})
        with self.assertRaisesRegex(ValueError,'do not change delivery format'):
            validate_output_exception(self.root,proof)

    def test_negated_english_or_neutral_mentions_do_not_waive_package(self):
        for statement in ['Do not use text-only; keep the complete WordPress package.',
                          "Don't provide plain text only.", 'Never use text-only.',
                          'The previous agent mentioned text-only.', 'Should we use text-only?',
                          '我不只要纯文字草稿，还要完整Word和图片文件包。',
                          'Please provide full-article HTML alongside the complete WordPress package.']:
            with self.subTest(statement=statement):
                proof=self.put('event.json',{'origin':'HOST_USER_MESSAGE','source_ref':'fixture:user','scope':'DELIVERY_FORMAT_OVERRIDE','statement':statement})
                with self.assertRaisesRegex(ValueError,'do not change delivery format'):
                    validate_output_exception(self.root,proof)

    def test_explicit_english_text_only_request_is_supported(self):
        proof=self.put('event.json',{'origin':'HOST_USER_MESSAGE','source_ref':'fixture:user','scope':'DELIVERY_FORMAT_OVERRIDE','statement':'Please provide a text-only draft for this run.'})
        validate_output_exception(self.root,proof)

    def test_explicit_chinese_full_html_request_is_supported(self):
        statement='请输出整篇HTML代码。'
        event=self.put('event.json',{'origin':'HOST_USER_MESSAGE','source_ref':'fixture:user','scope':'DELIVERY_FORMAT_OVERRIDE','statement':statement})
        self.assertEqual(validate_output_exception(self.root,event)['_validated_format'],'HTML')
        plan={'WRITER_CONTRACT_VERSION':'9.0.0','PRIMARY_KEYWORD':'injection molding'}
        body=self.root/'article.html';body.write_text('<article><h1>Injection molding</h1><p>A complete fixture article.</p></article>',encoding='utf-8')
        manifest={'delivery_profile':'EXPLICIT_ALTERNATIVE','user_output_instruction':event,
                  'formats':[{**self.proof(body),'role':'ARTICLE_BODY','structural_qa':'PASS'}],
                  'publishing_metadata':self.put('publishing.json',{'primary_keyword':'injection molding'})}
        delivery(self.root,manifest,plan=plan)
        plain=self.root/'plain.txt';plain.write_text('Plain prose cannot satisfy a full HTML request.',encoding='utf-8')
        manifest['formats'][0].update(self.proof(plain))
        with self.assertRaisesRegex(ValueError,'actual full-article HTML'):
            delivery(self.root,manifest,plan=plan)

    def refresh_archive(self, sync_deliverables=False):
        self.fixture._zip(self.fixture.data)
        self.contract['entries']={name:self.fixture._entry(name,data) for name,data in self.fixture.data.items()}
        self.handoff['archive']=self.proof(self.fixture.archive)
        self.handoff['review_preview']['archive_sha256']=self.handoff['archive']['sha256']
        self.handoff['contract']=self.put('contract.json',self.contract)
        self.handoff['receipt']=self.put('receipt.json',validate(self.fixture.archive,self.contract))
        for item in self.visual['documents']:
            item['sha256']=self.contract['entries'][item['file']]['sha256']
        if sync_deliverables:
            for role,name in DELIVERABLES.items():
                (self.root/name).write_bytes(self.fixture.data[name])
                self.handoff['deliverables'][role]=self.proof(self.root/name)
        self.handoff['visual_qa']=self.put('visual.json',self.visual)

    def test_rebuilt_zip_cannot_detach_from_current_word(self):
        self.fixture.data[DELIVERABLES['ARTICLE_BODY']]=self.fixture._word(article_text='Unrelated replacement body',article_image=True)
        self.refresh_archive()
        with self.assertRaisesRegex(ValueError,'ZIP deliverable differs from current file'):
            validate_reader_handoff(self.root,self.handoff)

    def test_rebuilt_zip_cannot_detach_from_runtime_word(self):
        manifest,plan=self.runtime_manifest()
        self.fixture.data[DELIVERABLES['ARTICLE_BODY']]=self.fixture._word(article_text='Unrelated replacement body',article_image=True)
        self.refresh_archive(sync_deliverables=True)
        with self.assertRaisesRegex(ValueError,'ZIP deliverable differs from runtime format'):
            validate_reader_handoff(self.root,self.handoff,manifest['formats'],plan)

    def test_changed_faq_requires_current_visual_review(self):
        name=DELIVERABLES['FAQ_SNIPPET']
        changed_html=self.fixture._faq_html().replace('Yes.','Changed answer.')
        self.fixture.data[name]=self.fixture._faq_word(changed_html)
        self.contract['faq_html_sha256']=hashlib.sha256(changed_html.encode('utf-8')).hexdigest()
        self.refresh_archive(sync_deliverables=True)
        with self.assertRaisesRegex(ValueError,'FAQ visual evidence does not bind'):
            validate_reader_handoff(self.root,self.handoff)

    def retained_single_image(self):
        self.fixture.samples=self.fixture.samples[:1]
        retained_faq=self.fixture.data[DELIVERABLES['FAQ_SNIPPET']]
        self.fixture.data=self.fixture._entries()
        self.fixture.data[DELIVERABLES['ARTICLE_BODY']] = self.fixture._word(article_text=BODY_TEXT, article_image=True)
        self.fixture.data[DELIVERABLES['FAQ_SNIPPET']]=retained_faq
        self.contract['images']=self.contract['images'][:1]
        baseline=self.root/'baseline.docx';baseline.write_bytes(self.fixture.data[DELIVERABLES['ARTICLE_BODY']])
        self.contract['article_scope']='EXISTING_ARTICLE_REVISION'
        self.contract['retained_image_baseline']=self.proof(baseline)
        self.refresh_archive(sync_deliverables=True)
        return baseline

    def test_new_article_cannot_self_grant_retained_image_exception(self):
        self.retained_single_image()
        with self.assertRaisesRegex(ValueError,'current accepted revision Plan'):
            validate_reader_handoff(self.root,self.handoff,plan={'WRITER_CONTRACT_VERSION':'9.0.0'})

    def test_accepted_revision_keeps_its_bound_existing_images(self):
        baseline=self.retained_single_image()
        scope={'kind':'EXISTING_ARTICLE_REVISION','preserve_strategy':True,
               'baseline_path':baseline.name,'baseline_sha256':self.proof(baseline)['sha256']}
        plan={'WRITER_PLAN_BUNDLE':{'payload':{'revision_scope':scope}}}
        self.contract['retained_image_baseline']['revision_scope_hash']=digest(scope)
        self.handoff['contract']=self.put('contract.json',self.contract)
        self.assertEqual(validate_reader_handoff(self.root,self.handoff,plan=plan)['image_count'],1)

    def test_public_release_cli_cannot_skip_runtime_files(self):
        proof=self.put('release-input.json',{'plan_bundle':{},'quality':{},'application':{},'originality':{}})
        output=subprocess.run([sys.executable,str(ROOT/'scripts/reference_pipeline.py'),'release','--input',str(self.root/proof['path']),
            '--output',str(self.root/'release.json'),'--article',str(self.root/'article.md'),'--brand','PlasticHubs','--run-id','fixture'],
            capture_output=True,text=True,encoding='utf-8')
        self.assertNotEqual(output.returncode,0)
        result=json.loads((self.root/'release.json').read_text())
        self.assertEqual(result['status'],'BLOCKED')
        self.assertIn('runtime evidence',result['error'])

    def runtime_manifest(self):
        for name,data in self.fixture.data.items():
            path=self.root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
        images=[{'asset_id':str(i),'word_sha256':hashlib.sha256(s['png']).hexdigest(),'public_sha256':hashlib.sha256(s['png']).hexdigest()} for i,s in enumerate(self.fixture.samples)]
        metadata=[{'media_default_alt':s['fields']['Alt text'],'page_instance_alt':s['fields']['Alt text'],'title':s['fields']['Title'],'description':s['fields']['Description']} for s in self.fixture.samples]
        inputs=[self.put('images.json',{'assets':images}),self.put('metadata.json',{'assets':metadata}),self.handoff['article_source']]
        visual=self.put('views.json',{'evidence_type':'file-backed fixture only'})
        formats=[]
        for role,name in [('ARTICLE_BODY','01_Illustrated_Article_EN.docx'),('IMAGE_FIELDS','04_Image_Fields_EN.docx'),('FAQ_SNIPPET','03_FAQ_Accordion_EN.docx'),('IMAGE_PACKAGE','package.zip')]:
            row={**self.proof(self.root/name),'role':role,'structural_qa':'PASS'}
            if name.endswith('.docx'):row.update(visual_qa='PASS',visual_evidence=visual)
            if role=='ARTICLE_BODY':row['content_inventory']={'table_count':0,'hyperlink_targets':[],'text_quotes':['Article body']}
            formats.append(row)
        manifest={'delivery_profile':'PROSE_WITH_SEPARATE_FAQ','inputs':inputs,'formats':formats,
                  'publishing_metadata':self.put('publishing.json',{'primary_keyword':'injection molding','secondary_keywords':[]})}
        plan={'WRITER_CONTRACT_VERSION':'9.0.0','PRIMARY_KEYWORD':'injection molding','SECONDARY_KEYWORDS':[]}
        return manifest,plan

    def test_full_prose_runtime_requires_reader_handoff(self):
        manifest,plan=self.runtime_manifest()
        with self.assertRaisesRegex(ValueError,'current runtime article proof|READER_PACKAGE_REQUIRED'):
            delivery(self.root,manifest,plan=plan)

    def test_visual_coverage_cannot_substitute_an_unrelated_article(self):
        manifest,plan=self.runtime_manifest()
        other=self.root/'unrelated.md';other.write_text('# Other\n\n## Plain section\n\nUnrelated explanation.\n',encoding='utf-8')
        self.handoff['article_source']=self.proof(other)
        self.coverage.update(article_sha256=self.proof(other)['sha256'],sections=[{
            'heading':'Plain section','need':'NOT_NEEDED','reader_question':'Plain?',
            'quote':'Unrelated explanation.','reason':'Plain prose','images':[]}])
        self.handoff['visual_coverage']=self.put('coverage.json',self.coverage)
        self.handoff['review_preview']['article_sha256']=self.proof(other)['sha256']
        manifest['reader_package']=self.handoff
        with self.assertRaisesRegex(ValueError,'current runtime article proof'):
            delivery(self.root,manifest,required_inputs=[x['path'] for x in manifest['inputs']],plan=plan)

    def test_full_prose_runtime_accepts_current_bound_package(self):
        manifest,plan=self.runtime_manifest()
        manifest['reader_package']=self.handoff
        delivery(self.root,manifest,plan=plan)


if __name__=='__main__':
    unittest.main()
