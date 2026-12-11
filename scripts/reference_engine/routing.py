"""Artifact-driven subroute called only by the canonical route_task router."""
from pathlib import Path
import json,sqlite3
from .blog_word_count import assess_blog_word_count
from .core import GateError,approve,child,connection,load,require
from .gates import application,article_hash,originality,plan_bundle,release,score
from .profiles import audit_profile


def next_writer_step(state,root,*,observe=None):
    root=Path(root)
    def observed(step, state, *proof):
        if observe is not None:
            observe(step, state, *proof)
    def stop(stage,status,detail=None):return {'current_stage':stage,'stages':[stage],'terminal_state':status,'detail':detail or {}}
    def artifact(key):return load(child(root,state[key])) if state.get(key) else None
    stage='plan'
    try:
        brand=state['brand'];run_id=state['run_id']
        if state.get('mode')=='corpus_ingest':
            jobs=state.get('sources',[])
            require(jobs,'source ingestion inventory required')
            for job in jobs:
                if not job.get('snapshot'):return stop('reference-intelligence','PHASE_READY',{'source':job.get('source'),'action':'parse'})
                if not job.get('profile'):return stop('reference-intelligence','PHASE_READY',{'source':job.get('source'),'action':'analyze fixed profile'})
                if not job.get('review'):return stop('reference-profile-audit','PHASE_READY',{'action':'blind independent review'})
                if not job.get('review_completion'):return stop('reference-profile-audit','PHASE_READY',{'action':'complete isolated host review and retain raw result'})
                stage='reference-profile-audit'
                source={key:load(child(root,job[key])) for key in ('snapshot','profile','review')}
                from .execution_integrity import validate_profile_completion
                source['review_completion']=job['review_completion']
                validate_profile_completion(root,source)
                receipt=audit_profile(source['snapshot'],source['profile'],source['review'])
                require(receipt['payload']['status']=='PASS','profile admission review failed')
                stage='reference-intelligence'
                if not job.get('admission'):return stop('reference-intelligence','PHASE_READY',{'action':'persist reviewed profile and patterns'})
                admission=load(child(root,job['admission']))
                require(admission.get('status')=='ADMITTED','admission not complete')
                db=connection(state.get('library_path',''))
                try:
                    row=db.execute('SELECT brand,payload FROM profiles WHERE id=?',(admission.get('profile_id'),)).fetchone()
                    require(row and row[0]==brand,'admission not found in actual brand library')
                    stored=json.loads(row[1])
                    require(stored['snapshot']['content_hash']==load(child(root,job['snapshot']))['content_hash'],'admitted snapshot mismatch')
                    require(stored['profile']['content_hash']==load(child(root,job['profile']))['content_hash'],'admitted profile mismatch')
                finally:db.close()
            return stop('reference-intelligence','PHASE_COMPLETED',{'scope':'corpus ingestion; no article publication'})
        from .research_consumption import enabled
        if state.get('wechat_reference'):
            from .research_consumption import validate_research_consumption
            validate_research_consumption('plan', state=state, root=root)
        from topic_opportunity import next_step
        bundle=artifact('plan_bundle')
        revision=bundle.get('payload',{}).get('revision_scope') if bundle else None
        topic_choice = None
        if revision is not None:
            from .core import digest
            from .marketing import revision_scope
            revision_scope(revision, root, brand)
            require(state.get('revision_scope_hash') == digest(revision), 'revision scope not bound to run')
        else:
            require(isinstance(state.get('upstream'),dict),'v8 upstream state required; writer cannot bypass topic/CTA approvals')
            upstream=next_step(state['upstream'],root)
            if observe is not None:
                observe.upstream(state['upstream'], upstream)
            if upstream.get('current_stage')!='plan' or upstream.get('terminal_state')!='PHASE_READY':return upstream
            topic_choice = upstream.get('detail', {}).get('topic_choice_receipt')
        if bundle is None:
            detail = {'action':'reference intelligence, admission, retrieval and composite synthesis',
                      'writer_contract_version':'9.0.0'}
            if topic_choice is not None:
                detail['topic_choice_receipt'] = topic_choice
            return stop('plan','PHASE_READY',detail)
        from .core import verify
        candidate=verify(bundle,'WriterPlanBundle',brand)
        if any(not source.get('review_completion') for source in candidate.get('references', [])):
            return stop('reference-profile-audit','PHASE_READY',{'action':'complete isolated host review and retain raw result'})
        body=plan_bundle(bundle,brand,run_id)
        from .research_consumption import validate_research_consumption
        validate_research_consumption('plan', state=state, bundle=bundle, root=root)
        from topic_opportunity import digest as upstream_digest
        # CTA has already bound the accepted topic via the v8 validator.
        if revision is None:
            require(body['upstream_cta_hash']==upstream_digest(state['upstream']['cta']),'writer CTA dependency changed')
            require(body['upstream_topic_hash']==state['upstream']['cta']['topic_hash'],'writer topic dependency changed')
        if body.get('references'):
            observed('reference-profile-audit', 'REFERENCE_REVIEWS_ACCEPTED', bundle['content_hash'])
        observed('plan-v9', 'WRITER_PLAN_ACCEPTED', bundle['content_hash'])
        if state.get('wechat_reference'):
            observed('wechat-research', 'WECHAT_PLAN_CONSUMPTION_ACCEPTED', state.get('research_request'),
                     state.get('research_obligations'), bundle['content_hash'])
        from .reader_orientation import orientation_required,validate_orientation,validate_comprehension
        reader_choice=state.get('reader_orientation')
        rewriting=bool(state.get('info_rewrite_requested'))
        needs_reader_choice=orientation_required(bundle,article_present=bool(state.get('article')) and not rewriting) or bool(reader_choice)
        if needs_reader_choice and not reader_choice:
            return stop('reader-orientation','WAITING_FOR_READER_ORIENTATION',{
                'question':'这篇 Blog 的读者偏向请选择：①偏向科普文；②偏向无专业知识的大众。 / For this Blog, choose: (1) technical popularization or (2) a general audience with no specialist knowledge.',
                'independent_of':['funnel','search_intent','SERP_audience','topic','CTA'],
            })
        if reader_choice:
            validate_orientation(reader_choice,brand,run_id)
            observed('reader-orientation', 'READER_CHOICE_ACCEPTED', reader_choice)
        from .source_presentation import checkpoint as presentation_checkpoint
        presented, missing = presentation_checkpoint(root, state, bundle, 'selection')
        if missing:
            return stop('plan', 'WAITING_FOR_SOURCE_PRESENTATION', missing)
        if presented:
            observed('source-selection-presentation', 'SOURCE_SELECTION_PRESENTED', presented)
        if rewriting:return stop('info','PHASE_READY',{'action':'write a versioned successor; preserve the audited predecessor'})
        if not state.get('article'):return stop('info','PHASE_READY')
        stage='audit'
        source=child(root,state['article']).read_bytes().decode('utf-8')
        plan_brief=artifact('plan_brief')
        word_count=assess_blog_word_count(source, plan_brief)
        if word_count['status'] != 'PASS':
            return stop('info','REVISION_REQUIRED',{
                'error':word_count['error'], 'word_count':word_count,
                'action':'expand the English article body before independent Audit or user review',
            })
        text=source.replace('\r\n','\n').replace('\r','\n')
        quality=artifact('quality');applied=artifact('application');original=artifact('originality')
        if any(x is None for x in [quality,applied,original]):return stop('audit','PHASE_READY')
        from .execution_integrity import execution,assets,delivery
        proof=artifact('execution_evidence')
        if proof is None:return stop('audit','REVISION_REQUIRED',{'error':'file-backed independent review and rule/keyword evidence required'})
        execution(root,proof,text,plan_brief,quality,bundle,applied,state)
        q=score(quality,text,brand,run_id)
        reading=None
        if needs_reader_choice:
            reading_review=artifact('reader_comprehension_review')
            if reading_review is None:return stop('audit','PHASE_READY',{'action':'independent 0-4 reader-comprehension review on current article'})
            reading=validate_comprehension(reading_review,text,reader_choice,quality,brand,run_id)
            if reading['status']!='PASS':return stop('audit','REVISION_REQUIRED',{'reader_comprehension':reading})
        application(applied,bundle,text,brand,run_id);originality(original,text,brand,run_id)
        if q['hard_fail']:return stop('audit','REVISION_REQUIRED',q)
        if q['verdict']!='GREEN':
            if not state.get('soft_override'):return stop('audit','USER_OVERRIDE_REQUIRED',q)
            approve(artifact('soft_override'),'soft_quality_override',quality['content_hash'],brand,run_id=run_id)
        presented, missing = presentation_checkpoint(root, state, bundle, 'paragraphs')
        if presented:
            observed('paragraph-source-presentation', 'PARAGRAPH_SOURCES_PRESENTED', presented)
        if missing:
            return stop('audit', 'WAITING_FOR_SOURCE_PRESENTATION', missing)
        text_hash = article_hash(text)
        observed('info', 'WRITER_APPLICATION_AND_ORIGINALITY_ACCEPTED', text_hash, applied['content_hash'])
        observed('audit', 'AUDIT_GREEN' if q['verdict']=='GREEN' else 'AUDIT_APPROVED_SOFT_OVERRIDE',
                 text_hash, quality['content_hash'], state.get('soft_override'))
        if state.get('wechat_reference'):
            observed('wechat-research-application', 'WECHAT_ARTICLE_APPLICATION_ACCEPTED',
                     text_hash, applied['content_hash'], state.get('research_request'))
        if not state.get('content_approval'):return stop('audit','WAITING_FOR_CONTENT_APPROVAL',{'article_hash':text_hash,'score':q,'word_count':word_count})
        content_approval=artifact('content_approval')
        approve(content_approval,'content',text_hash,brand,run_id=run_id)
        observed('content-approval', 'CONTENT_APPROVAL_VALIDATED', text_hash, content_approval)
        stage='b2b-image'
        if not state.get('image_manifest'):return stop('b2b-image','PHASE_READY')
        artifact('image_manifest')
        stage='wordpress-image-metadata'
        if not state.get('metadata_manifest'):return stop('wordpress-image-metadata','PHASE_READY')
        assets(root,state['image_manifest'],state['metadata_manifest'])
        if observe is not None:
            observe.assets(root, state)
        stage='final-output'
        if not state.get('delivery'):return stop('final-output','PHASE_READY')
        delivery(root,artifact('delivery_files') or {},[state['image_manifest'],state['metadata_manifest'],state['article']],artifact('plan_brief'))
        receipt=release(bundle,quality,applied,original,text,brand,run_id,artifact('content_approval'),mode=state.get('delivery_mode','PACKAGE'),assets=artifact('delivery'),override=artifact('soft_override'),reader_orientation=reader_choice,reader_review=artifact('reader_comprehension_review'))
        final=artifact('final_release')
        if not final:return stop('final-output','PHASE_READY',{'action':'run unified legacy plus v9 final release validator'})
        from .corpus_scope import verify_final_corpus
        verify_final_corpus(root, child(root,state['article']), final, brand, run_id, original, proof)
        require(final.get('final_blog_release_gate')=='PASS','unified final gate failed')
        v9=final.get('writer_v9_release') or {}
        require(v9.get('payload',{}).get('article_hash')==article_hash(text) and v9.get('dependencies')==receipt['dependencies'],'final receipt stale')
        scope = state.get('delivery_mode', 'PACKAGE')
        detail = {'scope': scope, 'performance_verified': False}
        if scope == 'LIVE':
            from hashlib import sha256
            from .performance_review import publication_plan
            reference = state.get('publication_receipt')
            if reference is None:
                existing = root / 'live' / 'publication-completion.json'
                if existing.is_file():
                    reference = {'path': 'live/publication-completion.json',
                                 'sha256': sha256(existing.read_bytes()).hexdigest()}
            try:
                detail['performance_checkpoint_plan'] = publication_plan(
                    root, reference, run_id=run_id, brand=brand,
                    article=state['article'], final_gate=state['final_release'])
            except (ValueError, TypeError, KeyError, AttributeError, OSError) as exc:
                detail['performance_handoff'] = {'status': 'WAITING_FOR_PUBLICATION_EVIDENCE',
                                                 'reason': str(exc)}
        return stop('final-output', 'COMPLETED', detail)
    except (ValueError,TypeError,KeyError,OSError,AttributeError,sqlite3.Error) as exc:
        return stop(stage,'BLOCKED',{'error':str(exc),'scope':'writer v9 dependencies/gates'})
