"""Local subprocess smoke matrix with synthetic approvals; never live SEO evidence."""
import argparse
import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
from topic_opportunity import digest
from validate_plan_gate import sample

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    out=parser.parse_args().output.resolve()
    out.mkdir(parents=True,exist_ok=True)
    checks=[]
    def save(name,data):
        p=out/name
        p.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
        return p
    def run(name,args,expected=0,status=None):
        p=subprocess.run([sys.executable,*map(str,args)],cwd=ROOT,capture_output=True,text=True,encoding="utf-8",errors="replace")
        (out/(name+".txt")).write_text(p.stdout+p.stderr,encoding="utf-8")
        passed=p.returncode==expected
        if status:
            try:
                result=json.loads(p.stdout)
                passed=passed and (result.get("terminal_state",result.get("status",result.get("plan_gate_status")))==status)
            except ValueError:
                passed=False
        checks.append({"name":name,"pass":passed,"expected_exit":expected,"actual_exit":p.returncode})
        return p
    def approve(kind,subject):
        return {"actor":"user","kind":kind,"decision":"APPROVED","subject_hash":digest(subject),"timestamp":datetime.now(timezone.utc).isoformat(),"user_statement":"SYNTHETIC SMOKE FIXTURE ONLY; NOT REAL USER AUTHORIZATION"}
    run("health",["extensions/agentic-seo/scripts/validate_extension.py","--project-root",ROOT])
    run("project",["scripts/validate_project.py"])
    run("mirrors",["scripts/sync_mirrors.py"])
    run("regression",["-m","unittest","discover","-s","tests","-p","test_*.py"])
    state={"run_id":"synthetic-smoke","mode":"full_pipeline"}
    statepath=save("state.json",state)
    route=["scripts/route_task.py","--state",statepath,"--run-dir",out/"run","--persist"]
    run("missing-data",route,2,"TOPIC_RESEARCH_REQUIRED")
    run("repeat-missing-data",route,2,"TOPIC_RESEARCH_REQUIRED")
    ledger=json.loads((out/"run/decision-ledger.json").read_text(encoding="utf-8"))
    checks.append({"name":"retry-deduplication","pass":len(ledger["events"])==1})
    topic={"brand":"PlasticHubs","topic":"SYNTHETIC acrylic fixture","primary_keyword":"acrylic machining"}
    state["adopted_input"]=topic
    save("state.json",state)
    run("topic-approval-missing",route,2,"WAITING_FOR_TOPIC_KEYWORD_APPROVAL")
    state["topic_approval"]=approve("topic",topic)
    save("state.json",state)
    run("cta-approval-missing",route,2,"WAITING_FOR_CTA_APPROVAL")
    faq="# Synthetic test article\n\n## Frequently Asked Questions\n"+"".join(f"\n### Fixture question {i}?\n\nThis synthetic answer explains a specific manufacturing condition and gives the reader enough information to understand its practical limits.\n" for i in range(3))
    for mode in ("FULL","LIGHT","NONE"):
        state["cta"]={"mode":mode,"topic_hash":digest(topic)}
        state["cta_approval"]=approve("cta",state["cta"])
        save("state.json",state)
        run(mode+"-route",route,0,"PHASE_READY")
        handoff=out/(mode+"-handoff.json")
        run(mode+"-handoff",["scripts/build_opportunity_handoff.py",statepath,"--run-dir",out/"run","--output",handoff])
        plan=sample(False)
        plan.update(json.loads(handoff.read_text(encoding="utf-8")))
        article=faq
        if mode=="NONE":
            plan["CTA"]={}
            plan["MANDATORY_MODULES"]=["FAQ"]
            plan["SECTION_REFERENCE_MAP"]=[r for r in plan["SECTION_REFERENCE_MAP"] if r["section_kind"]!="cta"]
        elif mode=="LIGHT":
            plan["CTA"]={"placement":"inline at end","destination_url":"https://plastichubs.com/contact-us/","same_brand_url_status":"verified","public_text":"Discuss your acrylic project with PlasticHubs."}
            plan["SECTION_REFERENCE_MAP"]=[r for r in plan["SECTION_REFERENCE_MAP"] if r["section_kind"]!="cta"]
            article+="\n[Discuss your acrylic project with PlasticHubs.](https://plastichubs.com/contact-us/)\n"
        else:
            article+="\n## Review Your Acrylic Machining Project\n\nSend PlasticHubs your CAD file, material grade, drawing and quantity for a [manufacturability review](https://plastichubs.com/contact-us/) to identify production risks.\n"
        planpath=save(mode+"-plan.json",plan)
        articlepath=out/(mode+"-article.md")
        articlepath.write_text(article,encoding="utf-8")
        run(mode+"-plan-gate",["scripts/validate_plan_gate.py",planpath],0,"PASS")
        run(mode+"-conversion",["scripts/validate_blog_conversion_modules.py",articlepath,"--brand","PlasticHubs","--plan",planpath],0,"PASS")
        if mode=="NONE":
            articlepath.write_text(article+"\n[Contact us](https://plastichubs.com/contact-us/)",encoding="utf-8")
            run("NONE-unapproved-cta",["scripts/validate_blog_conversion_modules.py",articlepath,"--brand","PlasticHubs","--plan",planpath],1,"FAIL")
    state["cta"]["mode"]="FULL"
    save("state.json",state)
    run("mutated-cta-rejected",route,2,"WAITING_FOR_CTA_APPROVAL")
    run("blocked-handoff",["scripts/build_opportunity_handoff.py",statepath,"--run-dir",out/"run","--output",out/"blocked-handoff.json"],1)
    checks.append({"name":"no-blocked-artifact","pass":not (out/"blocked-handoff.json").exists()})
    result={"scope":"offline synthetic CLI and contract smoke; no live platform or full article production", "passed":sum(c["pass"] for c in checks),"total":len(checks),"checks":checks}
    save("results.json",result)
    report=f"# 冒烟测试 / Smoke test\n\n通过 / Passed: {result['passed']}/{result['total']}\n\n范围：本地 CLI、路由、批准、Plan 交接、CTA 和失败恢复。使用合成样例；未验证真实平台、完整文章质量、图片生成或发布。\n\nScope: local CLI, routing, approvals, Plan handoff, CTA and failure recovery. Synthetic fixtures; live platforms, full article quality, image generation and publishing are not verified.\n\n"+"\n".join(f"- {'PASS' if c['pass'] else 'FAIL'}: {c['name']}" for c in checks)+"\n"
    (out/"REPORT.md").write_text(report,encoding="utf-8")
    print(json.dumps(result,indent=2))
    return int(result["passed"]!=result["total"])


if __name__=="__main__":
    raise SystemExit(main())
