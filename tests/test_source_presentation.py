import json
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from reference_engine import source_presentation as review
from reference_engine.core import GateError,digest,seal
from prepare_source_review import write_once

THREAD="01a22a1d-b92c-73a2-b22c-b13653ca6e7a"
TURN="01a22b20-e5cd-7bf1-b835-84e3fd9200a9"


class SourcePresentationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve()
        self.home=self.root/"codex"
        self.home.mkdir()
        self.brand,self.run="PlasticHubs","sample"
        self.state={"run_id":self.run,"brand":self.brand}
        self.policy=self.root/"policy.json"
        self.spec=dict(self.state,version=review.VERSION,work_thread=THREAD)
        self.policy.write_text(json.dumps({"enrollments":{self.run:self.spec}}))
        mocked=patch.object(review,"POLICY",self.policy)
        mocked.start()
        self.addCleanup(mocked.stop)
        env=patch.dict(os.environ,{"CODEX_HOME":str(self.home),"LOCALAPPDATA":str(self.home)})
        env.start()
        self.addCleanup(env.stop)
        self.a="https://one.example/article"
        self.b="https://two.example/article"
        self.sa=self.snapshot(self.a)
        self.sb=self.snapshot(self.b)
        self.capture={"rows":[{"position":1,"url":self.a},{"position":2,"url":self.b}]}
        cp=self.save("capture.json",self.capture)
        sa=self.save("source-a.json",self.sa)
        sb=self.save("source-b.json",self.sb)
        pack={"query":"sample","source_ref":cp,"captured_at":"2026-11-30T08:00:00Z",
              "scanned_results":[{"url":self.a,"title":"A","absolute_serp_rank":1,"body_capture_ref":sa},
                                 {"url":self.b,"title":"B","absolute_serp_rank":2,"body_capture_ref":sb}]}
        body={"run_directory":str(self.root),"references":[{"snapshot":self.sa}],"serp":pack,
              "reference_selection":{"candidates":[{"url":self.a,"reason":"use mechanism","selected":True},
                                                   {"url":self.b,"reason":"narrower coverage","selected":False}]}}
        self.bundle=seal("WriterPlanBundle",body,brand=self.brand,run_id=self.run,producer="plan")
        self.article=self.root/"article.md"
        self.article.write_text("# Header\n\nFirst.\n\n- One.\n- Two.\n",encoding="utf-8")
        self.state["article"]=self.article.name
        self.units=review.manuscript_units(self.article.read_text())
        self.mapping=dict(self.state,article_sha256=digest(self.article.read_bytes()),
                          plan_bundle_hash=self.bundle["content_hash"],mapping_origin="RETROSPECTIVE_REVIEW",
                          previous_article_feedback={"status":"UNVERIFIED","sources":[]},feedback_dispositions=[],
                          units=[dict(u,role="AUTHOR_EXAMPLE",citations=[],note_zh="作者设例",note_en="Teaching example",
                                      target_quote=u["text"],writing_application={"zh":"以例说明","en":"Introduce an example."}) for u in self.units])
        self.bind_map()
        self.rollout=self.home/"sessions"/("rollout-"+THREAD+".jsonl")
        self.rollout.parent.mkdir()
        self.rollout.write_text(json.dumps({"type":"session_meta","payload":{"id":THREAD}})+"\n",encoding="utf8")
        db=sqlite3.connect(self.home/"state_5.sqlite")
        db.execute("create table threads(id,rollout_path)")
        db.execute("insert into threads values (?,?)",(THREAD,str(self.rollout)))
        db.commit()
        db.close()

    def snapshot(self,url):
        return seal("ArticleSnapshot",{"source_key":url,"blocks":[{"span_id":"b00001","kind":"p","text":"Captured evidence."}]},
                    brand=self.brand,run_id=self.run,producer="source")

    def save(self,name,obj):
        target=self.root/name
        target.write_text(json.dumps(obj,ensure_ascii=False),encoding="utf8")
        return {"path":name,"sha256":digest(target.read_bytes())}

    def bind_map(self):
        self.state["paragraph_source_map"]=self.save("map.json",self.mapping)

    def packet(self,phase):
        data=review.prepare(self.root,self.state,self.bundle,phase)
        p=review.packet_location(self.root,data)
        write_once(p,review.render(data).encode("utf8"))
        return data,p

    def receipt(self,phase,item="i1"):
        data,p=self.packet(phase)
        proof=self.save("receipt-"+phase+".json",dict(run_id=self.run,brand=self.brand,phase=phase,subject_hash=digest(data),
                                                   thread_id=THREAD,turn_id=TURN,item_id=item))
        self.state.setdefault("source_presentations",{})[phase]=proof
        return p

    def message(self,path,kind="AgentMessage",item="i1"):
        data={"type":"event_msg","payload":{"type":"item_completed","thread_id":THREAD,"turn_id":TURN,
              "item":{"id":item,"type":kind,"phase":"final_answer","content":[{"type":"Text","text":f"[Review](<{path.as_posix()}>)"}]}}}
        with self.rollout.open("a",encoding="utf8") as stream:
            stream.write(json.dumps(data)+"\n")

    def test_original_native_user_message_accepts_lowercase_text(self):
        message = "Use this title and continue."
        event = {"type": "event_msg", "payload": {"type": "item_completed", "thread_id": THREAD,
                 "turn_id": TURN, "item": {"id": "original", "type": "UserMessage",
                 "content": [{"type": "text", "text": message}]}}}
        with self.rollout.open("a", encoding="utf8") as stream:
            stream.write(json.dumps(event) + "\n")

        originals = list(review.native_messages(THREAD, turn=TURN, item_id="original", kind="UserMessage"))
        self.assertEqual(originals, [(TURN, "original", message)])
        self.assertEqual(list(review.native_messages(THREAD, turn=TURN, item_id="original")), [])

    def test_presentation_requires_matching_native_author_and_current_packet(self):
        path=self.receipt("selection")
        self.message(path,"UserMessage")
        self.assertIsNotNone(review.checkpoint(self.root,self.state,self.bundle,"selection")[1])
        self.message(path)
        result=review.check(self.root,self.state,self.bundle,"selection")
        self.assertEqual(result["native_item"],"i1")
        self.assertEqual(result["human_approval"],"NOT_INFERRED")
        path.write_text("stale",encoding="utf8")
        with self.assertRaises(GateError):
            review.check(self.root,self.state,self.bundle,"selection")

    def test_duplicate_native_event_and_other_chat_fail(self):
        path=self.receipt("selection")
        self.message(path);self.message(path)
        self.assertIsNotNone(review.checkpoint(self.root,self.state,self.bundle,"selection")[1])
        receipt=json.loads((self.root/"receipt-selection.json").read_text())
        receipt["thread_id"]="01a22aa5-205a-7c72-abae-00f4246f9a3a"
        self.state["source_presentations"]["selection"]=self.save("receipt-selection.json",receipt)
        with self.assertRaisesRegex(GateError,"different chat"):
            review.check(self.root,self.state,self.bundle,"selection")

    def test_every_list_item_is_frozen_and_new_draft_needs_its_own_map(self):
        data,path=self.packet("paragraphs")
        self.assertEqual(len(data["rows"]),3)
        self.receipt("paragraphs");self.message(path)
        self.assertEqual(review.check(self.root,self.state,self.bundle,"paragraphs")["phase"],"paragraphs")
        self.mapping["units"].pop();self.bind_map()
        with self.assertRaisesRegex(GateError,"every paragraph"):
            review.prepare(self.root,self.state,self.bundle,"paragraphs")
        self.article.write_text("Changed.",encoding="utf8")
        with self.assertRaisesRegex(GateError,"current article"):
            review.prepare(self.root,self.state,self.bundle,"paragraphs")

    def test_non_selected_factual_source_and_author_example_are_separate(self):
        unit=self.mapping["units"][0]
        unit.update(role="MIXED",citations=[{"url":self.b,"span_id":"b00001","snapshot_hash":self.sb["content_hash"],
                    "source_excerpt":"Captured evidence.","source_technique":{"zh":"先展示观察","en":"Observation first."},
                    "writing_decision":"ADAPT"}])
        self.bind_map()
        data=review.prepare(self.root,self.state,self.bundle,"paragraphs")
        self.assertEqual(data["rows"][0]["citations"][0]["scope"],"SUPPLEMENTARY_SNAPSHOT_ONLY")
        unit["citations"][0]["span_id"]="fake"
        self.bind_map()
        with self.assertRaisesRegex(GateError,"span absent"):
            review.prepare(self.root,self.state,self.bundle,"paragraphs")

    def test_changed_capture_and_boolean_receipt_fail(self):
        (self.root/"capture.json").write_text("{}")
        with self.assertRaisesRegex(GateError,"changed evidence"):
            self.packet("selection")
        self.save("capture.json",self.capture)
        self.packet("selection")
        self.state["source_presentations"]={"selection":True}
        with self.assertRaisesRegex(GateError,"file evidence"):
            review.check(self.root,self.state,self.bundle,"selection")

    def test_legacy_run_not_enrolled_and_wrong_request_cannot_enable(self):
        self.policy.write_text('{"enrollments":{}}')
        self.assertIsNone(review.check(self.root,self.state,self.bundle,"selection"))
        dest=self.root/review.CONTRACT_FILE
        dest.parent.mkdir()
        dest.write_text(json.dumps(self.spec))
        with self.assertRaisesRegex(GateError,"original research request"):
            review.contract(self.root,self.state,self.bundle)

    def test_normal_new_canonical_full_run_requires_contract_legacy_exact_intake_replays(self):
        policy=self.root/"project"/"config"/"policy.json"
        policy.parent.mkdir(parents=True)
        run=policy.parents[1]/"runs"/self.run
        run.mkdir(parents=True)
        policy.write_text('{"enrollments":{}}')
        body=self.bundle["payload"]
        body["reference_selection"]["contract"]="BEST_FIVE_FROM_ELIGIBLE_TEN_V1"
        with patch.object(review,"POLICY",policy):
            with self.assertRaisesRegex(ValueError,"new full Blog"):
                review.contract(run,self.state,self.bundle)
            (run/"task-envelope.json").write_text(json.dumps({"run_id":self.run,"task_mode":"full_pipeline"}))
            body["revision_scope"]={"user_instruction":{"statement":"Revise the examples."}}
            with self.assertRaisesRegex(ValueError,"new full Blog"):
                review.contract(run,self.state,self.bundle)
            del body["revision_scope"]
            p=run/"intake.json"
            p.write_text("legacy")
            policy.write_text(json.dumps({"enrollments":{},"historical_runs":{
                self.run:{"path":"intake.json","sha256":digest(p.read_bytes())}}}))
            self.assertIsNone(review.contract(run,self.state,self.bundle))
            p.write_text("changed")
            with self.assertRaisesRegex(GateError,"changed evidence"):
                review.contract(run,self.state,self.bundle)

    def test_preparation_creates_no_receipt_and_parallel_write_is_idempotent(self):
        data,p=self.packet("selection")
        write_once(p,review.render(data).encode())
        with self.assertRaises(GateError):
            write_once(p,b"different")
        _,pending=review.checkpoint(self.root,self.state,self.bundle,"selection")
        self.assertEqual(pending["packet"],str(p))
        self.assertEqual(pending["human_approval"],"NOT_INFERRED")

    def test_editorial_technique_and_application_require_locatable_originals(self):
        row=self.mapping["units"][0]
        ref={"url":self.a,"span_id":"b00001","snapshot_hash":self.sa["content_hash"]}
        row.update(role="SOURCED",citations=[ref])
        self.bind_map()
        with self.assertRaisesRegex(GateError,"original excerpt"):
            self.packet("paragraphs")
        ref.update(source_excerpt="Captured evidence.",writing_decision="ADOPT")
        self.bind_map()
        with self.assertRaisesRegex(GateError,"source_technique"):
            self.packet("paragraphs")
        ref["source_technique"]={"zh":"观察在先","en":"Observation first"}
        row["target_quote"]="other paragraph"
        self.bind_map()
        with self.assertRaisesRegex(GateError,"paragraph anchor"):
            self.packet("paragraphs")
        row["target_quote"]="First."
        self.bind_map()
        _,path=self.packet("paragraphs")
        self.assertIn("Observation first",path.read_text(encoding="utf8"))
        self.assertIn("Captured evidence.",path.read_text(encoding="utf8"))

    def test_prior_article_feedback_is_reread_and_mapped_to_current_sentence(self):
        base=self.root/"project"
        policy=base/"config"/"policy.json"
        policy.parent.mkdir(parents=True)
        policy.write_bytes(self.policy.read_bytes())
        folder=base/"runs"/"previous"
        folder.mkdir(parents=True)
        path=folder/"comment.json"
        feedback="Open with the actual process."
        path.write_text(json.dumps({"run_id":"previous","brand":self.brand,"origin":"HOST_USER_MESSAGE",
                                    "statement":feedback,"source_ref":"original-user-1"}))
        proof={"path":"comment.json","sha256":digest(path.read_bytes())}
        self.mapping["previous_article_feedback"]={"status":"IDENTIFIED","sources":[{"run_id":"previous","file":proof}]}
        self.bind_map()
        with patch.object(review,"POLICY",policy):
            with self.assertRaisesRegex(GateError,"every original editorial feedback"):
                self.packet("paragraphs")
            self.mapping["feedback_dispositions"]=[{"id":digest(["previous",feedback]),"outcome":"APPLIED",
              "positions":[{"id":1,"quote":"First."}],"application":{"zh":"以实际流程开头","en":"Open at the process."}}]
            self.bind_map()
            data,packet=self.packet("paragraphs")
            self.assertEqual(data["feedback"]["items"][0]["scope"],"PREVIOUS_ARTICLE")
            self.assertIn(feedback,packet.read_text(encoding="utf8"))
            self.mapping["feedback_dispositions"][0]["positions"][0]["quote"]="wrong"
            self.bind_map()
            with self.assertRaisesRegex(GateError,"exact current manuscript"):
                self.packet("paragraphs")
            path.write_text("old file replaced")
            with self.assertRaisesRegex(GateError,"changed evidence"):
                self.packet("paragraphs")

    def test_author_cannot_omit_inherited_feedback_bound_by_original_intake(self):
        proof={"run_id":"previous","file":{"path":"note.json","sha256":"1"*64}}
        self.bundle["payload"]["research_request"]=self.save("request.json",{"previous_article_feedback_sources":[proof]})
        with self.assertRaisesRegex(GateError,"requires inherited feedback"):
            review.feedback_inventory(self.root,self.bundle,{"status":"UNVERIFIED","sources":[]})

    def test_unverified_coverage_can_be_presented_and_stays_open_for_review(self):
        self.mapping["units"][0]["role"]="UNVERIFIED"
        self.bind_map()
        path=self.receipt("paragraphs")
        self.message(path)
        receipt,open_items=review.checkpoint(self.root,self.state,self.bundle,"paragraphs")
        self.assertEqual(receipt["native_item"],"i1")
        self.assertEqual(open_items["presentation_status"],"PRESENTED")
        self.assertEqual(open_items["open_evidence"],["paragraph:1"])
        self.assertEqual(receipt["independent_audit"],"NOT_INFERRED")

    def test_complete_prior_author_presentation_can_reuse_a_legacy_named_file(self):
        data,path=self.packet("selection")
        legacy=self.root/"review"/"original-selection.md"
        legacy.write_bytes(path.read_bytes())
        visible=f"[Original selection](<{legacy.as_posix()}>)"
        self.assertFalse(review.displays_packet(visible,path,data))
        self.assertTrue(review.displays_packet(visible+" "+digest(legacy.read_bytes()),path,data))
        legacy.write_text("Partial feedback")
        self.assertFalse(review.displays_packet(visible+" "+digest(legacy.read_bytes()),path,data))

    def test_predeclared_contract_binds_the_working_chat_to_its_user_message(self):
        self.policy.write_text('{"enrollments":{}}')
        (self.root/"intake").mkdir()
        spec=dict(self.spec,source_ref="original-one")
        declared=self.save(review.CONTRACT_FILE,spec)
        path=self.root/"original-request"
        statement=f"[Review](<{path.as_posix()}>)"
        request=dict(self.state,origin="HOST_USER_MESSAGE",source_ref="original-one",statement=statement,
                     source_presentation_contract=declared)
        self.bundle["payload"]["research_request"]=self.save("request.json",request)
        self.message(path,kind="AgentMessage")
        with self.assertRaisesRegex(GateError,"did not match"):
            review.contract(self.root,self.state,self.bundle)
        self.message(path,kind="UserMessage",item="u1")
        self.assertEqual(review.contract(self.root,self.state,self.bundle)["work_thread"],THREAD)

    def test_chinese_translation_has_independent_rows_and_invalidates_the_prior_receipt(self):
        zh=self.root/"article-zh.md"
        zh.write_text("第一段。\n\n- 第二段。",encoding="utf8")
        self.state["article_zh"]=zh.name
        with self.assertRaisesRegex(GateError,"current article"):
            self.packet("paragraphs")
        hashes,units=review.manuscript_versions(self.root,self.state)
        self.mapping.update(hashes)
        self.mapping["units"].extend(dict(self.mapping["units"][0],**u,target_quote=u["text"]) for u in units[3:])
        self.bind_map()
        packet=self.receipt("paragraphs")
        self.message(packet)
        self.assertEqual(review.check(self.root,self.state,self.bundle,"paragraphs")["native_item"],"i1")
        self.assertIn("zh-2",packet.read_text(encoding="utf8"))
        zh.write_text("仅译文变化。",encoding="utf8")
        self.assertIsNotNone(review.checkpoint(self.root,self.state,self.bundle,"paragraphs")[1])

    def test_required_previous_feedback_gap_survives_presentation(self):
        self.spec["previous_article_feedback_required"]=True
        self.policy.write_text(json.dumps({"enrollments":{self.run:self.spec}}))
        packet=self.receipt("paragraphs")
        self.message(packet)
        receipt,gaps=review.checkpoint(self.root,self.state,self.bundle,"paragraphs")
        self.assertEqual(receipt["turn_id"],TURN)
        self.assertEqual(gaps["open_evidence"],["previous_article_feedback"])

    def test_multiple_original_messages_get_distinct_ids_and_dispositions(self):
        common=dict(run_id=self.run,brand=self.brand,origin="HOST_USER_MESSAGE",source_ref="combined")
        parts=self.save("messages.json",dict(common,events=[{"order":1,"statement":"First direction"},
                                                           {"order":2,"statement":"Next direction"}]))
        authority=self.save("authority.json",dict(common,statement="First direction\n\nNext direction",source_events=[parts]))
        self.bundle["payload"]["writing_contract"]={"approval_ref":authority}
        previous={"status":"UNVERIFIED","sources":[]}
        inventory=review.feedback_inventory(self.root,self.bundle,previous)
        self.assertEqual([r["event_index"] for r in inventory.values()],[0,1])
        self.assertEqual(len(set(inventory)),2)
        decision={"id":next(iter(inventory)),"outcome":"APPLIED","positions":[{"id":1,"quote":"First."}],
                  "application":{"zh":"首段改写","en":"Changed the opening."}}
        with self.assertRaisesRegex(GateError,"every original editorial feedback"):
            review.feedback_review(self.root,self.bundle,{"previous_article_feedback":previous,
                                   "feedback_dispositions":[decision]},self.units)
