"""Evidence-grounded analysis contracts and independent admission audit."""
import math

from .core import VERSION,GateError,digest,require,seal,verify
from .features import MODULES,extract,span_valid

ONTOLOGY={
 'opening_type':['ANSWER_FIRST','PROBLEM_FIRST','CASE_LED','CONTEXT_FIRST','COMPARISON_FIRST','OTHER'],
 'primary_architecture':['ENGINEERING_BRIEF','DECISION_GUIDE','TECHNICAL_REFERENCE','TROUBLESHOOTING','EXECUTIVE_EXPLAINER','NEWS_ANALYSIS','CASE_LED','OTHER'],
 'search_intent':['INFORMATIONAL','COMMERCIAL_INVESTIGATION','TRANSACTIONAL','NAVIGATIONAL','MIXED'],
 'technical_depth':['INTRODUCTORY','INTERMEDIATE','ADVANCED','MIXED'],
 'reader_relationship':['ENGINEER_PEER','BUYER_ADVISOR','TEACHER','EXECUTIVE','GENERAL','OTHER'],
 'commercial_intensity':['NONE','SOFT','EXPLICIT'],
 'transferability':['HIGH','MEDIUM','LOW','REJECT'],
 'decision_aid_function':['EXPLAIN','COMPARE','SELECT','DIAGNOSE','VERIFY','ACT','NONE','OTHER']}


def _metrics_equal(left, right):
    """Compare deterministic metrics while tolerating only float round-off.

    External numerical libraries can return the same calculation with a
    last-bit IEEE-754 difference across processes.  Structure, strings,
    integers, booleans and nulls remain exact; floats receive a tight
    numerical tolerance that is far below any meaningful metric change.
    """
    if isinstance(left, float) and isinstance(right, float):
        return math.isclose(left, right, rel_tol=1e-12, abs_tol=1e-12)
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(
            _metrics_equal(left[key], right[key]) for key in left
        )
    if isinstance(left, list):
        return len(left) == len(right) and all(
            _metrics_equal(a, b) for a, b in zip(left, right)
        )
    return left == right

def semantic_errors(snapshot,semantic):
    errors=[]
    if not isinstance(semantic,dict):return ['semantic analysis missing']
    labels=semantic.get('labels',{})
    for name,allowed in ONTOLOGY.items():
        field=labels.get(name,{})
        if not isinstance(field,dict) or field.get('value') not in allowed:errors.append(f'invalid ontology label: {name}');continue
        if not field.get('evidence') or not all(span_valid(snapshot,x) for x in field['evidence']):errors.append(f'untraceable label: {name}')
        if not field.get('reason'):errors.append(f'label justification missing: {name}')
    modules=semantic.get('modules',{})
    for name in MODULES:
        module=modules.get(name,{})
        if not isinstance(module,dict):errors.append(f'invalid module: {name}');continue
        status=module.get('status')
        if status not in {'OBSERVED','INFERRED','UNAVAILABLE','NOT_APPLICABLE'}:errors.append(f'module status: {name}')
        if status in {'OBSERVED','INFERRED'}:
            if not module.get('evidence') or not all(span_valid(snapshot,e) for e in module['evidence']):errors.append(f'module evidence: {name}')
            if module.get('value') is None:errors.append(f'module value: {name}')
        elif module.get('value') is not None or not module.get('reason'):errors.append(f'missing-data semantics: {name}')
    if semantic.get('performance_claim_type') not in {'NO_CAUSAL_CLAIM','ASSOCIATION_ONLY','EXPLICITLY_UNTESTED_HYPOTHESIS'}:errors.append('unsupported performance attribution')
    if semantic.get('confidence_probability') is not None:errors.append('uncalibrated probability must be null')
    card=semantic.get('style_card',{})
    for field in ['answer_timing','section_functions','technical_explanation','evidence_presentation','reader_relationship','commercial_intensity','limits']:
        if not card.get(field):errors.append('style card missing '+field)
    if not card.get('rules'):errors.append('at least one actionable style function rule required')
    for rule in card.get('rules',[]):
        if not all(rule.get(k) for k in ['observed_form','reader_function','best_use','failure_conditions','adaptation','source_expression_prohibited']):errors.append('incomplete style function rule')
        if not rule.get('evidence') or not all(span_valid(snapshot,e) for e in rule['evidence']):errors.append('untraceable style rule')
    return errors

def analysis_request(snapshot,context_id):
    verify(snapshot,'ArticleSnapshot')
    return {'schema_version':VERSION,'snapshot_hash':snapshot['content_hash'],'context_id':context_id,'required_labels':ONTOLOGY,'required_modules':MODULES,'metric_version':extract(snapshot)['metric_version'],'status':'SEMANTIC_ANALYSIS_REQUIRED','instructions':'Analyze supplied spans using fixed labels, nine modules and actionable style card; unavailable evidence stays null. Do not infer traffic causality.'}

def profile(snapshot,semantic,context_id):
    verify(snapshot,'ArticleSnapshot');require(context_id,'analysis context is required')
    errors=semantic_errors(snapshot,semantic);require(not errors,'; '.join(errors))
    return seal('ArticleProfile',{'snapshot_hash':snapshot['content_hash'],'source_key':snapshot['payload']['source_key'],'context_id':context_id,'metrics':extract(snapshot),'semantic':semantic},brand=snapshot['brand'],run_id=snapshot['run_id'],producer='reference-intelligence',dependencies={'snapshot':snapshot['content_hash']})

def audit_profile(snapshot,analysis,review):
    source=verify(snapshot,'ArticleSnapshot');a=verify(analysis,'ArticleProfile',snapshot['brand']);r=verify(review,'ProfileReview',snapshot['brand'])
    errors=semantic_errors(snapshot,a.get('semantic'))
    if a.get('snapshot_hash')!=snapshot['content_hash']:errors.append('profile snapshot mismatch')
    if not _metrics_equal(a.get('metrics'),extract(snapshot)):errors.append('deterministic metrics mismatch')
    if review.get('producer_role')!='reference-profile-audit':errors.append('independent reviewer role required')
    if review.get('run_id')!=snapshot.get('run_id') or analysis.get('run_id')!=snapshot.get('run_id'):errors.append('profile review run mismatch')
    if r.get('snapshot_hash')!=snapshot['content_hash']:errors.append('review snapshot mismatch')
    if not r.get('context_id') or r['context_id']==a.get('context_id'):errors.append('independent review context required')
    if r.get('blind_input_scope')!='SNAPSHOT_ONLY':errors.append('blind review must precede analysis comparison')
    blind=r.get('labels',{})
    for key in ONTOLOGY:
        judgment=blind.get(key,{})
        if judgment.get('value')!=a.get('semantic',{}).get('labels',{}).get(key,{}).get('value'):errors.append('SEMANTIC_DISAGREEMENT: '+key)
        if not judgment.get('evidence') or not all(span_valid(snapshot,e) for e in judgment['evidence']):errors.append('review evidence missing: '+key)
    for check in ['body_complete','critical_values_checked','provenance_valid','transfer_limits_valid','no_unsupported_causality','no_copied_expression']:
        item=r.get('checks',{}).get(check,{})
        if item.get('verdict')!='PASS' or not item.get('reason') or not item.get('evidence'):errors.append('review check failed: '+check)
        elif not all(span_valid(snapshot,e) for e in item['evidence']):errors.append('untraceable review check: '+check)
    if r.get('unresolved_findings'):errors.append('unresolved profile findings')
    return seal('ProfileAuditReceipt',{'status':'FAIL' if errors else 'PASS','errors':errors,'profile_hash':analysis['content_hash'],'snapshot_hash':snapshot['content_hash'],'review_hash':review['content_hash'],'confidence_probability':None,'calibration_status':'UNVALIDATED','scope':r.get('scope','EDITORIAL_ONLY')},brand=snapshot['brand'],run_id=snapshot['run_id'],producer='reference-profile-audit',dependencies={'snapshot':snapshot['content_hash'],'profile':analysis['content_hash'],'review':review['content_hash']})
