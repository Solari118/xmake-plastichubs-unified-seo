"""Read-only external-style diagnostics. One writer reconciles any mutations.

Catalog phrases are distilled from reviewed sources with their retained notices.
No author impersonation, fact creation, detector-evasion score or auto-updates.
"""
import json,re
from pathlib import Path
from .core import digest,require,seal,verify

CATALOG=Path(__file__).resolve().parents[2]/'config'/'writer-external-rules.json'


def diagnose(text,brand,run_id):
    rules=json.loads(CATALOG.read_text(encoding='utf-8'))
    findings=[]
    for rule in rules['rules']:
        for phrase in rule.get('phrases',[]):
            for match in re.finditer(r'(?<!\w)'+re.escape(phrase)+r'(?!\w)',text,re.I):
                finding={'rule_id':rule['id'],'source':rule['source'],'start':match.start(),'end':match.end(),'quote':match[0],'action':'CONTEXT_REVIEW','reason':rule['reason']}
                finding['finding_id']=digest(finding)[:24];findings.append(finding)
    return seal('StyleDiagnostics',{'article_hash':digest(text.encode('utf-8')),'catalog_hash':digest(rules),'findings':findings,'semantic_checks':rules['semantic_checks'],'ai_authorship_probability':None,'automatic_rewrite':False},brand=brand,run_id=run_id,producer='manufacturing-blog-writer')


def reconcile(text,diagnostics,judgment):
    d=verify(diagnostics,'StyleDiagnostics')
    require(d['article_hash']==digest(text.encode('utf-8')),'diagnostic input changed')
    require(judgment.get('diagnostic_hash')==diagnostics['content_hash'],'style adjudication receipt missing')
    items=judgment.get('findings',[])
    require(len(items)==len(d['findings']) and {x.get('finding_id') for x in items}=={x['finding_id'] for x in d['findings']},'unadjudicated style finding')
    for item in items:require(item.get('decision')=='KEEP_JUSTIFIED' and item.get('reason'),'remaining style issue requires shared repair, not another independent rewrite loop')
    require({x.get('id') for x in judgment.get('semantic_checks',[])}=={x['id'] for x in d['semantic_checks']},'complementary semantic checks omitted')
    for check in judgment['semantic_checks']:require(check.get('verdict')=='PASS' and check.get('reason') and check.get('evidence_ref'),'unresolved semantic style diagnostic')
    return True
