"""Regression cases motivated by real owner feedback, not live SEO validation."""
import copy
import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from reference_engine.core import GateError, digest, seal
from reference_engine.marketing import policy_binding, validate_review
from reference_engine.document_payload import inspect_docx
from reference_engine.execution_integrity import delivery, execution


def review(text):
    return {'policy_binding':policy_binding(),'article_hash':digest(text.encode()),
            'relationship_decision':'RELEVANT_MENTION','relationship_reason':'Group capability supports the buying decision',
            'revision_kind':'NEW_ARTICLE','claims':[],'capability_changes':[]}


class GroupMarketingTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        from reference_engine import marketing
        registry_path = marketing.ROOT / 'config/group-marketing-policy.json'
        original_load = marketing.load
        registry = original_load(registry_path)
        registry['capabilities'] = [
            {'id': 'cnc_milling_tolerance', 'value': '±0.01 mm'},
            {'id': 'xmake_iso_credentials', 'value': 'Synthetic credential for regression coverage'},
        ]

        def load_fixture(path):
            return registry if path == registry_path else original_load(path)

        self.enterContext(patch.object(marketing, 'load', side_effect=load_fixture))

    def proof(self,name,value):
        data=value if isinstance(value,bytes) else json.dumps(value).encode()
        path=self.root/name;path.write_bytes(data)
        return {'path':name,'sha256':hashlib.sha256(data).hexdigest()}

    def test_affiliated_names_are_allowed_without_raw_factory_proof(self):
        text='PlasticHubs is a plastic manufacturing subsidiary of XMAKE, a RapidDirect subsidiary.'
        validate_review(review(text),text,'PlasticHubs','test')

    def test_no_forced_parent_mention_in_irrelevant_content(self):
        text='Sharp tools and chip evacuation control cutting heat.'
        row=review(text);row.update(relationship_decision='NO_RELEVANT_MENTION',relationship_reason='This process explanation needs no corporate introduction')
        validate_review(row,text,'PlasticHubs','test')

    def test_owner_confirmed_precision_is_accepted(self):
        text='CNC milling tolerances as tight as ±0.01 mm are available.'
        row=review(text);row['claims']=[{'claim_id':'cnc_milling_tolerance','quote':text,
            'source_type':'OWNER_CONFIRMED','scope_verdict':'PASS','reason':'Owner-approved achievable CNC milling capability'}]
        validate_review(row,text,'PlasticHubs','test')

    def test_registry_number_cannot_skip_scope_review(self):
        text='CNC milling can reach ±0.01 mm.'
        with self.assertRaisesRegex(GateError,'no source/scope decision'):
            validate_review(review(text),text,'PlasticHubs','test')

    def test_new_group_capability_requires_source_record(self):
        text='A new machining capability.';row=review(text)
        row['claims']=[{'claim_id':'new_capability','quote':text,'source_type':'OFFICIAL_GROUP_SOURCE','scope_verdict':'PASS','reason':'Applicable service'}]
        with self.assertRaisesRegex(GateError,'source record'):
            validate_review(row,text,'PlasticHubs','test')
        row['claims'][0]['source_ref']='Synthetic official group record; no real capability assertion'
        validate_review(row,text,'PlasticHubs','test')

    def test_registered_group_credential_does_not_need_separate_holder_check(self):
        text='PlasticHubs uses the approved group ISO 9001 and ISO 13485 qualifications.';row=review(text)
        row['claims']=[{'claim_id':'xmake_iso_credentials','quote':text,
                        'source_type':'APPROVED_COMPANY_KNOWLEDGE',
                        'reason':'Registered group qualification directly inherited by PlasticHubs'}]
        validate_review(row,text,'PlasticHubs','test')

    def test_stale_marketing_policy_invalidates_review(self):
        row=review('Text');row['policy_binding']['registry_hash']='old'
        with self.assertRaisesRegex(GateError,'policy/registry changed'):
            validate_review(row,'Text','PlasticHubs','test')

    def test_silent_capability_removal_is_blocked(self):
        text='Generic machining support.';row=review(text)
        row['capability_changes']=[{'before_quote':'We offer CMM inspection.','action':'REMOVE','reason':'No independently searchable test report'}]
        with self.assertRaisesRegex(GateError,'missing approval'):
            validate_review(row,text,'PlasticHubs','test')

    def test_numeric_removal_disguised_as_rewording_is_blocked(self):
        text='Accurate machining.';row=review(text)
        row['capability_changes']=[{'before_quote':'Turning as tight as ±0.005 mm.',
            'after_quote':text,'action':'REWORD','reason':'Remove the figure without a raw report'}]
        with self.assertRaisesRegex(GateError,'missing approval'):
            validate_review(row,text,'PlasticHubs','test')

    def test_exact_owner_approved_capability_change_is_allowed(self):
        text='Generic machining support.';row=review(text)
        change={'before_quote':'Old capability.','action':'REMOVE','reason':'Owner explicitly withdraws this obsolete capability'}
        change['approval']={'approval_id':'synthetic','source_ref':'unit-test','user_statement':'SYNTHETIC FIXTURE APPROVAL',
            'timestamp':'2026-01-01T00:00:00Z','scope':'EXACT_CAPABILITY_CHANGE','actor':'user','decision':'approved',
            'kind':'capability_change','subject_hash':digest(change),'brand':'PlasticHubs','run_id':'test'}
        row['capability_changes']=[change];validate_review(row,text,'PlasticHubs','test')

    def test_unrelated_claim_may_be_omitted_without_needless_approval(self):
        text='Plastic process guide.';row=review(text)
        row['capability_changes']=[{'before_quote':'Unrelated metal finishing service.','action':'OUT_OF_SCOPE','reason':'Not part of this plastic article'}]
        validate_review(row,text,'PlasticHubs','test')

    def test_existing_article_requires_baseline_and_preservation_inventory(self):
        row=review('New text');row['revision_kind']='EXISTING_ARTICLE'
        with self.assertRaisesRegex(GateError,'baseline text/hash'):
            validate_review(row,'New text','PlasticHubs','test')
        row.update(baseline_text='Original CMM support.',baseline_hash=digest(b'Original CMM support.'),
            baseline_capabilities=[{'quote':'Original CMM support.'}],
            baseline_inventory_review={'verdict':'PASS','reason':'Synthetic reviewer inventoried capability','evidence_ref':'fixture'})
        with self.assertRaisesRegex(GateError,'no preservation/change decision'):
            validate_review(row,'New text','PlasticHubs','test')

    def make_docx(self,image=False):
        from docx import Document
        from PIL import Image
        doc=Document();doc.add_paragraph('CMM verification and machining support.')
        if image:
            pixels=io.BytesIO();Image.new('RGB',(16,12),'blue').save(pixels,format='PNG')
            data=pixels.getvalue();doc.add_picture(io.BytesIO(data))
        else:data=b'not present'
        path=self.root/'article.docx';doc.save(path)
        return path,data

    def test_word_pass_labels_cannot_hide_missing_images(self):
        path,pixels=self.make_docx()
        with self.assertRaisesRegex(GateError,'missing required body image'):
            inspect_docx(path,{'image_sha256':[hashlib.sha256(pixels).hexdigest()]})

    def test_word_actual_embedded_pixels_are_verified(self):
        path,pixels=self.make_docx(True)
        actual=inspect_docx(path,{'image_sha256':[hashlib.sha256(pixels).hexdigest()],
            'body_image_count':1,'text_quotes':['CMM verification']})
        self.assertEqual(actual['body_images'],1)

    def test_word_required_table_and_clickable_link_are_checked(self):
        path,_=self.make_docx()
        for expected in [{'table_count':1},{'hyperlink_targets':['https://plastichubs.com/contact-us/']}]:
            with self.assertRaises(GateError):inspect_docx(path,expected)

    def test_word_correct_pixels_in_wrong_order_are_blocked(self):
        from docx import Document
        from PIL import Image
        doc=Document();hashes=[]
        for color in ['red','blue']:
            buffer=io.BytesIO();Image.new('RGB',(16,12),color).save(buffer,format='PNG')
            pixels=buffer.getvalue();hashes.append(hashlib.sha256(pixels).hexdigest());doc.add_picture(io.BytesIO(pixels))
        path=self.root/'reordered.docx';doc.save(path)
        with self.assertRaisesRegex(GateError,'wrong order'):
            inspect_docx(path,{'image_sha256':hashes[::-1]})

    def test_empty_image_zip_is_not_a_complete_image_package(self):
        from reference_engine.document_payload import inspect_image_package
        path=self.root/'images.zip'
        with ZipFile(path,'w') as archive:archive.writestr('readme.txt','No images')
        with self.assertRaisesRegex(GateError,'missing required original pixels'):
            inspect_image_package(path,[hashlib.sha256(b'required-image').hexdigest()])

    def test_old_score_cannot_be_reused_as_new_policy_acceptance(self):
        from reference_engine.gates import score
        row=seal('ArticleQualityReview',{'article_hash':digest(b'Article.'),'rubric_version':'20-point-v9-anchors-1'},
            brand='PlasticHubs',run_id='test',producer='seo-geo-content-auditor')
        with self.assertRaisesRegex(GateError,'stale or unsupported scoring rubric'):
            score(row,'Article.','PlasticHubs','test')

    def test_incomplete_copy_paste_package_is_blocked(self):
        row=self.proof('text.txt',b'body')
        with self.assertRaisesRegex(GateError,'body, FAQ, image fields'):
            delivery(self.root,{'delivery_profile':'PROSE_WITH_SEPARATE_FAQ',
                'formats':[{**row,'role':'ARTICLE_BODY','structural_qa':'PASS'}]},
                plan={'WRITER_CONTRACT_VERSION':'9.0.0'})

    def test_unrequested_whole_article_code_profile_is_blocked(self):
        row=self.proof('text.html',b'<p>body</p>')
        with self.assertRaisesRegex(GateError,'actual user instruction'):
            delivery(self.root,{'delivery_profile':'EXPLICIT_ALTERNATIVE',
                'formats':[{**row,'structural_qa':'PASS'}]},plan={'WRITER_CONTRACT_VERSION':'9.0.0'})

    def test_declared_keyword_coverage_needs_actual_keyword(self):
        from reference_engine.marketing import ROOT
        text='Acrylic selection article.'
        raw=self.proof('raw.txt',b'fixture host result')
        event=self.proof('event.json',{'task_id':'auditor','status':'COMPLETED','article_hash':hashlib.sha256(text.encode()).hexdigest(),
            'origin':'HOST_TASK_RESULT','input_scope':'FROZEN_HANDOFF','raw_result':raw})
        catalog=json.loads((ROOT/'config/writer-external-rules.json').read_text(encoding='utf-8'))
        proof={'article_hash':hashlib.sha256(text.encode()).hexdigest(),
            'independent_review':{'writer_task_id':'writer','auditor_task_id':'auditor','completion_record':event},
            'keywords':[{'keyword':'polycarbonate','status':'COVERED','quote':text,'reason':'Fixture incorrect declaration'}],
            'external_rules':[{'id':r['id'],'quote':text,'decision':'KEEP_JUSTIFIED','reason':'fixture'} for r in catalog['semantic_checks']]}
        with self.assertRaisesRegex(GateError,'does not contain keyword'):
            execution(self.root,proof,text,{'PRIMARY_KEYWORD':'polycarbonate'})

    def test_new_host_review_must_bind_current_policy_and_references(self):
        text='Article.';raw=self.proof('raw.txt',b'fixture host result')
        event=self.proof('event.json',{'task_id':'auditor','status':'COMPLETED','article_hash':hashlib.sha256(text.encode()).hexdigest(),
            'origin':'HOST_TASK_RESULT','input_scope':'FROZEN_HANDOFF','raw_result':raw})
        proof={'article_hash':hashlib.sha256(text.encode()).hexdigest(),
            'independent_review':{'writer_task_id':'writer','auditor_task_id':'auditor','completion_record':event}}
        with self.assertRaisesRegex(GateError,'stale policy/references'):
            execution(self.root,proof,text,{'WRITER_CONTRACT_VERSION':'9.0.0'}, {'content_hash':'new-review'},{'content_hash':'new-reference'})


if __name__=='__main__':unittest.main()
