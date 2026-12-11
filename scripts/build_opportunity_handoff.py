"""Build v8 Plan handoff fields only from a currently eligible opportunity state."""
import argparse
import json
from pathlib import Path
from topic_opportunity import digest, load, next_step, persist_run


def build(state, root):
    result=next_step(state,root)
    if result["current_stage"]!="plan" or result["terminal_state"]!="PHASE_READY":
        raise ValueError("upstream decisions are incomplete: "+result["terminal_state"])
    topic=state.get("adopted_input") or state["candidate"]
    if not topic.get("brand") or not topic.get("primary_keyword"):
        raise ValueError("adopted input requires brand and primary keyword")
    persist_run(root,state,result)
    decision=state["cta_approval"]
    return {"CONTRACT_VERSION":"8","BRAND":topic["brand"],"PRIMARY_KEYWORD":topic["primary_keyword"],"CTA_MODE":state["cta"]["mode"],"CTA_APPROVAL":{"actor":"user","decision":"APPROVED","mode":state["cta"]["mode"],"brand":topic["brand"],"primary_keyword":topic["primary_keyword"],"timestamp":decision["timestamp"],"user_statement":decision["user_statement"]},"OPPORTUNITY_HANDOFF":{"run_id":state["run_id"],"state_hash":digest(state),"topic_hash":digest(topic),"cta_hash":digest(state["cta"]),"ledger_path":str((root/"decision-ledger.json").resolve()),"status":"PHASE_READY"}}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("state",type=Path)
    p.add_argument("--run-dir",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    payload=build(load(a.state),a.run_dir)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(str(a.output.resolve()))
