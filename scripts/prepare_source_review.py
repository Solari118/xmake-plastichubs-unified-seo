"""Prepare a content-addressed review for presentation in the enrolled Blog chat."""
import argparse
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from reference_engine.core import child, digest, load, require
from reference_engine.gates import plan_bundle
from reference_engine.execution_integrity import file_proof
from reference_engine.source_presentation import VERSION, CONTRACT_FILE
from reference_engine.source_presentation import contract, displays_packet, feedback_inventory, manuscript_versions, native_messages, packet_location, prepare, render, reviewed_chats


def write_once(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as buffer:
        temp = Path(buffer.name)
        buffer.write(data)
        buffer.flush()
        os.fsync(buffer.fileno())
    try:
        try:
            os.link(temp, path)
        except FileExistsError:
            require(path.read_bytes() == data, "Existing file differs; use a versioned successor.")
    finally:
        temp.unlink(missing_ok=True)


def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--run-dir",type=Path,required=True)
    arg.add_argument("--writer-state",type=Path,required=True)
    arg.add_argument("--phase",choices=("selection","paragraphs"),required=True)
    arg.add_argument("--scaffold",metavar="RUN_RELATIVE_JSON",help="Write a numbered paragraph map template without presenting it.")
    arg.add_argument("--find-presentation",action="store_true",help="Resolve a current packet against original native author messages.")
    arg.add_argument("--enroll",action="store_true",help="Bind the original user request to this native working chat before preparing the packet.")
    arg.add_argument("--previous-feedback",action="append",nargs=2,default=[],metavar=("RUN","FILE"),
                     help="Include an original previous Blog feedback record when scaffolding the paragraph review.")
    opts=arg.parse_args()
    root=opts.run_dir.resolve(strict=True)
    require(opts.writer_state.resolve(strict=True).is_relative_to(root),"Use a state file within this run.")
    state=load(opts.writer_state)
    bundle=load(child(root,state["plan_bundle"]))
    require(Path(bundle["payload"]["run_directory"]).resolve()==root,
            "Use the original run directory for this writer state and Plan.")
    plan_bundle(bundle,state["brand"],state["run_id"])
    require(not opts.previous_feedback or opts.scaffold,"Previous feedback can be registered when scaffolding a paragraph review.")
    if opts.enroll and not child(root,CONTRACT_FILE).exists():
        require(not opts.find_presentation and not opts.scaffold,"Enroll separately from receipt lookup or scaffolding.")
        proof=bundle["payload"].get("research_request")
        if proof:
            request=load(file_proof(root, proof))
            field="research_request"
        else:
            request=(bundle["payload"].get("revision_scope") or {}).get("user_instruction")
            require(isinstance(request,dict),"Use the original native research or scoped revision request.")
            proof={"path":state["plan_bundle"],"sha256":digest(child(root,state["plan_bundle"]).read_bytes())}
            field="revision_scope.user_instruction"
        thread=os.environ.get("CODEX_THREAD_ID")
        matches=[(turn,item) for turn,item,msg in native_messages(thread,kind="UserMessage")
                 if msg.strip()==request["statement"].strip()]
        require(len(matches)==1 and request.get("origin")=="HOST_USER_MESSAGE" and
                request.get("brand",bundle["brand"])==bundle["brand"] and request.get("run_id",bundle["run_id"])==bundle["run_id"],
                "The current chat must contain the original user request for this Blog run.")
        original=matches[0]
        spec={"version":VERSION,"work_thread":thread,"brand":bundle["brand"],"run_id":bundle["run_id"],
              "source_ref":request["source_ref"],"request_proof":proof,"request_field":field,
              "user_event":{"turn_id":original[0],"item_id":original[1]}}
        write_once(child(root,CONTRACT_FILE),(json.dumps(spec,ensure_ascii=False,indent=2)+"\n").encode())
    spec=contract(root,state,bundle)
    require(spec,"Use the original enrolled writer run.")
    if opts.scaffold:
        require(opts.phase=="paragraphs" and not opts.find_presentation,"A paragraph map can be scaffolded for paragraphs only.")
        hashes,units=manuscript_versions(root,state)
        previous={"status":"UNVERIFIED","sources":[]}
        if opts.previous_feedback:
            from reference_engine.source_presentation import POLICY
            previous["status"]="IDENTIFIED"
            for owner,rel in opts.previous_feedback:
                require(Path(owner).name==owner and owner not in (".",".."),"A previous Blog run ID is required.")
                original=child(child(POLICY.parents[1]/"runs",owner),rel)
                previous["sources"].append({"run_id":owner,"file":{"path":rel,"sha256":digest(original.read_bytes())}})
        feedback=feedback_inventory(root,bundle,previous,scaffold=True)
        obj={"run_id":state["run_id"],"brand":state["brand"],**hashes,
             "plan_bundle_hash":bundle["content_hash"],"mapping_origin":"","units":[],
             "previous_article_feedback":previous,
             "feedback_dispositions":[{"id":k,"original_statement":v["statement"],"outcome":"",
                 "positions":[],"application":{"zh":"","en":""}} for k,v in feedback.items()]}
        for u in units:
            obj["units"].append(dict(u,role="",target_quote="",writing_application={"zh":"","en":""},
                                     note_zh="",note_en="",citations=[]))
        target=child(root,opts.scaffold)
        require(target.is_relative_to(child(root,"review")) and target.suffix==".json",
                "Choose a new JSON scaffold path under the run's review directory.")
        write_once(target,(json.dumps(obj,ensure_ascii=False,indent=2)+"\n").encode())
    else:
        data=prepare(root,state,bundle,opts.phase)
        target=packet_location(root,data)
        write_once(target,render(data).encode("utf-8"))
        if opts.find_presentation:
            for thread in reviewed_chats(spec):
                for turn,item,msg in native_messages(thread):
                    if not displays_packet(msg,target,data):
                        continue
                    receipt={k:data[k] for k in ("run_id","brand","phase")}
                    receipt.update(subject_hash=digest(data),thread_id=thread,turn_id=turn,item_id=item)
                    payload=(json.dumps(receipt,ensure_ascii=False,indent=2)+"\n").encode("utf-8")
                    file=target.parent/f"{opts.phase}-readback-{digest(payload)}.json"
                    write_once(file,payload)
                    print(json.dumps({"status":"PRESENTATION_READ_BACK","phase":opts.phase,
                                      "proof":{"path":file.relative_to(root).as_posix(),"sha256":digest(payload)},
                                      "human_approval":"NOT_INFERRED"}))
                    return
            raise ValueError("Awaiting the original completed assistant message presenting this packet.")
    print(json.dumps({"status":"PREPARED_FOR_REVIEW","path":str(target),"sha256":digest(target.read_bytes()),
                      "subject_hash":None if opts.scaffold else digest(data),"presentation":"UNVERIFIED",
                      "human_approval":"NOT_INFERRED"},ensure_ascii=True))


if __name__=="__main__":
    main()
