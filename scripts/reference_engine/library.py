"""Transactional source-owned profiles/patterns with group-shared retrieval and observable lexical retrieval."""
import json,re
from .core import canonical,connection,digest,require,seal,verify
from .profiles import ONTOLOGY,audit_profile

def admit(db_path,snapshot,profile,review,patterns,*,user_curated=False,evaluation_only=False):
    receipt=audit_profile(snapshot,profile,review)
    require(receipt['payload']['status']=='PASS','profile admission failed: '+str(receipt['payload']['errors']))
    p=verify(profile,'ArticleProfile');source=verify(snapshot,'ArticleSnapshot');brand=profile['brand']
    profile_id='article-'+digest([brand,p['source_key'],source['text_hash']])[:24]
    payload={'profile':profile,'snapshot':snapshot,'review':review,'audit':receipt,'user_curated':bool(user_curated),'evaluation_only':bool(evaluation_only)}
    records=[]
    for pattern in patterns:
        require(all(pattern.get(k) for k in ['name','function','topic_tags','intent','article_type','transfer_limits','anti_copy_guard','evidence_spans']),'incomplete pattern')
        from .features import span_valid
        require(all(span_valid(snapshot,s) for s in pattern['evidence_spans']),'pattern evidence mismatch')
        require(pattern['intent'] in ONTOLOGY['search_intent'],'invalid pattern intent')
        pid='pattern-'+digest([brand,pattern['function'],sorted(pattern['topic_tags']),pattern['intent'],pattern['article_type']])[:24]
        record={**pattern,'source_brand':brand,'pattern_id':pid,'profile_ids':[profile_id],'lifecycle':'VALIDATED','evidence_strength':'EXPERIMENTAL','purpose':'EDITORIAL','generalized_performance_claim':False,'evaluation_only':bool(evaluation_only),'user_curated':bool(user_curated)}
        records.append(record)
    db=connection(db_path,create=True)
    try:
        with db:
            db.execute('INSERT OR IGNORE INTO profiles VALUES(?,?,?,?,?)',(profile_id,brand,p['source_key'],source['text_hash'],canonical(payload)))
            for record in records:
                pid=record['pattern_id'];old=db.execute('SELECT payload FROM patterns WHERE id=?',(pid,)).fetchone()
                if old:
                    previous=json.loads(old[0]);require(previous['lifecycle'] not in {'REJECTED','RETIRED'},'retired pattern requires explicit re-admission review')
                    require(previous.get('evaluation_only')==bool(evaluation_only),'evaluation corpus cannot merge into production')
                    record['profile_ids']=sorted(set(previous.get('profile_ids',[])+[profile_id]))
                    record['user_curated']=previous.get('user_curated',False) or bool(user_curated)
                    # More sources do not automatically promote evidence strength.
                    record['evidence_strength']=previous.get('evidence_strength','EXPERIMENTAL')
                search=' '.join([record['name'],record['function'],*record['topic_tags'],record['article_type']])
                db.execute('INSERT INTO patterns VALUES(?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET lifecycle=excluded.lifecycle,strength=excluded.strength,purpose=excluded.purpose,search_text=excluded.search_text,payload=excluded.payload',(pid,brand,record['lifecycle'],record['evidence_strength'],'EDITORIAL',search,canonical(record)))
                db.execute('INSERT OR IGNORE INTO evidence VALUES(?,?)',(pid,profile_id))
            db.execute('INSERT OR IGNORE INTO receipts VALUES(?,?,?)',(receipt['content_hash'],'profile-audit',canonical(receipt)))
    finally:db.close()
    return {'profile_id':profile_id,'pattern_ids':[r['pattern_id'] for r in records],'audit_receipt':receipt,'status':'ADMITTED','terminal_state':'PHASE_COMPLETED'}

def words(text):
    english=re.findall(r'[a-z0-9]+',text.lower());han=re.findall(r'[\u4e00-\u9fff]+',text)
    return set(english+[chunk[i:i+2] for chunk in han for i in range(max(1,len(chunk)-1))])

def retrieve(db_path,brand,run_id,query,intent,article_type,top_k=8,semantic_review=None,*,share_group=True):
    require(query.strip() and 1<=top_k<=20,'query/top_k required')
    db=connection(db_path)
    try:
        scopes = ('PlasticHubs','XMAKE') if share_group else (brand,)
        placeholders = ','.join('?' for _ in scopes)
        rows=db.execute(f"SELECT id,payload,search_text FROM patterns WHERE brand IN ({placeholders}) AND lifecycle='VALIDATED' AND purpose='EDITORIAL'",scopes).fetchall()
        total=db.execute(f'SELECT COUNT(*) FROM patterns WHERE brand IN ({placeholders})',scopes).fetchone()[0]
        corpus_revision=digest(db.execute(f'SELECT id,payload FROM patterns WHERE brand IN ({placeholders}) ORDER BY id',scopes).fetchall())
    finally:db.close()
    candidates=[];rejected=[];eligible=0;terms=words(query)
    for pid,raw,search in rows:
        value=json.loads(raw)
        if value.get('evaluation_only'):rejected.append({'id':pid,'reason':'held-out evaluation record'});continue
        if value.get('intent') not in {intent,'MIXED'}:rejected.append({'id':pid,'reason':'intent mismatch'});continue
        eligible+=1;match=len(terms&words(search))/len(terms) if terms else 0
        if not match:rejected.append({'id':pid,'reason':'no lexical match; semantic search not claimed'});continue
        candidates.append({'pattern_id':pid,'match_score':match,'article_type_match':value['article_type']==article_type,'user_curated':value.get('user_curated',False),'pattern':value})
    candidates.sort(key=lambda x:(-x['match_score'],-x['article_type_match'],-x['user_curated'],x['pattern_id']))
    selected=candidates[:top_k]
    status='LIBRARY_EMPTY' if total==0 else 'MATCHED' if selected else 'SEMANTIC_RETRIEVAL_REQUIRED'
    semantic_ids=[]
    if semantic_review is not None:
        sr=verify(semantic_review,'SemanticRetrievalReview',brand)
        require(sr.get('index_version')==corpus_revision and sr.get('query')==query and sr.get('intent')==intent and sr.get('article_type')==article_type,'semantic retrieval scope changed')
        eligible_rows={pid:json.loads(raw) for pid,raw,_ in rows if not json.loads(raw).get('evaluation_only') and json.loads(raw).get('intent') in {intent,'MIXED'}}
        decisions=sr.get('decisions',[])
        require(len(decisions)==len(eligible_rows) and {x.get('pattern_id') for x in decisions}==set(eligible_rows),'semantic fallback must examine the actual eligible inventory')
        for decision in decisions:
            require(decision.get('reason') and decision.get('verdict') in {'MATCH','NO_MATCH'},'semantic retrieval justification missing')
            if decision['verdict']=='MATCH':
                pid=decision['pattern_id'];semantic_ids.append(pid)
                if pid not in {x['pattern_id'] for x in selected}:selected.append({'pattern_id':pid,'match_score':None,'method':'evidence-reviewed semantic function match','reason':decision['reason'],'pattern':eligible_rows[pid]})
        selected=selected[:top_k]
        status='LIBRARY_EMPTY' if total==0 else 'MATCHED' if selected else 'NO_SUITABLE_MATCH'
    receipt=seal('RetrievalReceipt',{'retrieval_scopes':list(scopes),'status':status,'query':query,'intent':intent,'article_type':article_type,'index_version':corpus_revision,'method':'lexical candidates plus explicit semantic inventory review; no embedding claim','total_patterns':total,'actual_rows_examined':len(rows),'eligible_count':eligible,'top_k':top_k,'selected':selected,'semantic_review_hash':semantic_review['content_hash'] if semantic_review else None,'semantic_matches':semantic_ids,'semantic_review_candidates':[{'pattern_id':pid,'pattern':json.loads(raw)} for pid,raw,_ in rows if not json.loads(raw).get('evaluation_only') and json.loads(raw).get('intent') in {intent,'MIXED'}] if status=='SEMANTIC_RETRIEVAL_REQUIRED' else [],'rejected':[x for x in rejected if x['id'] not in semantic_ids]+[{'id':x['pattern_id'],'reason':'below top_k'} for x in candidates[top_k:]],'limitations':['Lexical candidates are descriptive. An empty lexical result cannot prove absence of semantic matches.']},brand=brand,run_id=run_id,producer='reference-intelligence')
    db=connection(db_path)
    try:
        with db:db.execute('INSERT INTO receipts VALUES(?,?,?)',(receipt['content_hash'],'retrieval',canonical(receipt)))
    finally:db.close()
    return receipt

def retire(db_path,pattern_id,reason):
    require(reason.strip(),'retirement reason required');db=connection(db_path)
    try:
        with db:
            row=db.execute('SELECT payload FROM patterns WHERE id=?',(pattern_id,)).fetchone();require(row,'unknown pattern')
            payload=json.loads(row[0]);payload.update(lifecycle='RETIRED',retirement_reason=reason)
            db.execute("UPDATE patterns SET lifecycle='RETIRED',payload=? WHERE id=?",(canonical(payload),pattern_id))
    finally:db.close()
