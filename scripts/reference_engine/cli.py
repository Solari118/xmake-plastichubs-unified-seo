"""Small CLI around shared reference functions; no hidden network/model calls."""
import argparse,json,sys,sqlite3
from pathlib import Path
from .core import GateError,atomic,child,connection,load,require,seal
from .features import extract,parse
from .profiles import analysis_request,profile,audit_profile
from .library import admit,retrieve
from .gates import plan_bundle,release,repair


def execute(args):
    cmd=args.command
    if cmd=='init-library':
        db=connection(args.library,create=True);db.close();return {'status':'INITIALIZED','library':str(args.library)}
    if cmd=='parse':return parse(args.input,args.source_url,args.brand,args.run_id,args.language)
    if cmd=='metrics':return extract(load(args.input))
    if cmd=='diagnostics':
        from .external import diagnose
        return diagnose(args.input.read_text(encoding='utf-8'),args.brand,args.run_id)
    if cmd=='compare':
        from .similarity import compare
        source=load(args.input)
        return compare(args.article.read_text(encoding='utf-8'),source['references'],source['corpus'],args.brand)
    if cmd=='compare-style':
        from .linguistics import burrows_delta
        source=load(args.input)
        return burrows_delta(source['target'],source['reference'],source['background'])
    if cmd=='analysis-request':return analysis_request(load(args.input),args.context_id)
    if cmd=='profile':return profile(load(args.input),load(args.semantic),args.context_id)
    if cmd=='audit-profile':return audit_profile(load(args.input),load(args.profile),load(args.review))
    if cmd=='admit':return admit(args.library,load(args.input),load(args.profile),load(args.review),load(args.patterns),user_curated=args.user_curated,evaluation_only=args.evaluation_only)
    if cmd=='retrieve':return retrieve(args.library,args.brand,args.run_id,args.query,args.intent,args.article_type,args.top_k,load(args.semantic_review) if args.semantic_review else None)
    if cmd=='plan-gate':
        b=load(args.input);plan_bundle(b,args.brand,args.run_id)
        return seal('WriterPlanGateReceipt',{'status':'PASS','bundle_hash':b['content_hash']},brand=args.brand,run_id=args.run_id,producer='manufacturing-content-pipeline',dependencies={'plan_bundle':b['content_hash']})
    if cmd=='release':
        data=load(args.input)
        runtime=data.get('runtime_evidence', {})
        require(all(runtime.get(key) for key in ('plan_brief','section_audit','corpus','image_manifest','metadata_manifest','execution_evidence','delivery_files')),
                'release requires current runtime evidence and the complete final Blog gate; phase status strings are insufficient')
        require(isinstance(runtime['corpus'], list), 'release corpus must be a path list')
        root=args.article.resolve().parent.parent
        plan=load(child(root,runtime['plan_brief']))
        require(str(plan.get('WRITER_CONTRACT_VERSION','')).startswith('9') and plan.get('RUN_ID')==args.run_id,
                'release requires the current v9 Plan and run ID')
        from validate_final_blog_release import validate_release
        result=validate_release(child(root,runtime['plan_brief']),args.article,
            child(root,runtime['section_audit']),args.brand,
            [child(root,path) for path in runtime['corpus']],
            child(root,runtime['heading_change_record']) if runtime.get('heading_change_record') else None,args.input)
        require(result['final_blog_release_gate']=='PASS', 'final Blog gate: '+'; '.join(result.get('errors', [])))
        require(result.get('writer_v9_release'), 'complete Writer release receipt missing')
        return result['writer_v9_release']
    if cmd=='repair':return repair(load(args.input),event_id=args.event_id,changed_hashes=args.changed_hash,reason=args.reason)
    if cmd=='seal':return seal(args.kind,load(args.input),brand=args.brand,run_id=args.run_id,producer=args.producer)
    raise GateError('unknown command')


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['init-library','parse','metrics','diagnostics','compare','compare-style','analysis-request','profile','audit-profile','admit','retrieve','plan-gate','release','repair','seal'])
    p.add_argument('--input',type=Path);p.add_argument('--output',required=True,type=Path)
    p.add_argument('--library',type=Path);p.add_argument('--source-url');p.add_argument('--brand',choices=['XMAKE','PlasticHubs'])
    p.add_argument('--run-id');p.add_argument('--language',default='en');p.add_argument('--context-id')
    for key in ['semantic','profile','review','patterns','semantic-review','article']:p.add_argument('--'+key,type=Path)
    for key in ['query','intent','article-type','event-id','reason','kind','producer']:p.add_argument('--'+key)
    p.add_argument('--top-k',type=int,default=8);p.add_argument('--changed-hash',nargs='+')
    p.add_argument('--user-curated',action='store_true');p.add_argument('--evaluation-only',action='store_true')
    a=p.parse_args(argv)
    try:
        result=execute(a);atomic(a.output,result)
        status=result.get('payload',result).get('status')
        print(json.dumps({'status':status or 'WRITTEN','output':str(a.output)},ensure_ascii=False))
        return 2 if status in {'FAIL','SEMANTIC_RETRIEVAL_REQUIRED'} else 0
    except (GateError,ValueError,TypeError,KeyError,OSError,AttributeError,sqlite3.Error) as exc:
        result={'status':'BLOCKED','error':str(exc),'command':a.command};atomic(a.output,result)
        print(json.dumps(result,ensure_ascii=False));return 2


if __name__=='__main__':sys.exit(main())
