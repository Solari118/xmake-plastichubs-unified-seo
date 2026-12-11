"""File-backed review packets and native author-message readback for enrolled Blog runs."""
from __future__ import annotations

import json
import os
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from urllib.parse import unquote
from uuid import UUID

from .core import child, digest, load, require, verify
from .execution_integrity import file_proof

VERSION = "BLOG_SOURCE_PRESENTATION_V1"
CONTRACT_FILE = "intake/source-presentation-contract.json"
POLICY = Path(__file__).resolve().parents[2] / "config/blog-source-presentation.json"
PHASES = ("selection", "paragraphs")


def contract(root, state, bundle):
    """Only explicitly enrolled scopes are evaluated. Historical replays keep their original requirements."""
    run_id, brand = bundle["run_id"], bundle["brand"]
    policy=load(POLICY)
    pinned = policy["enrollments"].get(run_id)
    body = bundle["payload"]
    request_ref = body.get("research_request")
    instruction=(body.get("revision_scope") or {}).get("user_instruction") or {}
    request = load(file_proof(root, request_ref)) if isinstance(request_ref, dict) else instruction
    path = child(root, CONTRACT_FILE)
    declared = request.get("source_presentation_contract")
    if not (pinned or declared or path.is_file()):
        # The normal original writer route is a full article only when no scoped revision is active.
        # Existing managed run identities retain their old envelopes; a new managed full run must enroll.
        canonical=(Path(root).resolve()==(POLICY.parents[1]/"runs"/run_id).resolve() and Path(root).name==run_id)
        original=child(root,"task-envelope.json")
        intake=load(original) if canonical and original.is_file() else {}
        full_scope=intake.get("run_id")==run_id and intake.get("task_mode") in {"full_pipeline","FULL_SEO_PIPELINE"}
        full_plan=(body.get("revision_scope") is None and
                   body.get("reference_selection",{}).get("contract")=="BEST_FIVE_FROM_ELIGIBLE_TEN_V1")
        managed=canonical and (full_scope or full_plan)
        if managed:
            legacy=policy.get("historical_runs",{}).get(run_id)
            if not legacy:
                raise ValueError("source review: new full Blog run requires the source-presentation intake contract; bind the original working chat")
            file_proof(root,legacy)
        return None
    if pinned:
        require(pinned["brand"] == brand and pinned["run_id"] == run_id, "source review: enrollment scope changed")
        spec = pinned
    else:
        require(path.is_file(),"source review: register the original working chat with scripts/prepare_source_review.py --enroll")
        if declared:
            require(isinstance(declared,dict) and declared.get("path")==CONTRACT_FILE,
                    "source review: invalid contract binding in the original research request")
            spec=load(file_proof(root, declared))
        else:
            spec=load(path)
            require(isinstance(spec.get("request_proof"),dict) and
                    isinstance(spec.get("user_event"),dict),"source review: original research request and host event binding required")
            # Intake identifies the writing chat for the life of this run, including later revisions.
            # The original Plan validation independently checks the current revision's research request.
            request=load(file_proof(root,spec["request_proof"]))
            if spec.get("request_field")=="revision_scope.user_instruction":
                original_body=verify(request,"WriterPlanBundle",brand)
                require(request["run_id"]==run_id,"source review: revision request belongs to another run")
                request=original_body["revision_scope"]["user_instruction"]
        origin=spec.get("user_event") or {}
        require(isinstance(origin,dict) and (not origin or (origin.get("turn_id") and origin.get("item_id"))),
                "source review: incomplete original user event identity")
        originals=[msg for _,_,msg in native_messages(spec["work_thread"],turn=origin.get("turn_id"),
                   item_id=origin.get("item_id") or request.get("machine_message_id"),kind="UserMessage")
                   if msg.strip()==request.get("statement","").strip() and msg.strip()]
        require(len(originals)==1,"source review: original research request did not match the registered working chat")
        require(spec.get("brand") == brand and spec.get("run_id") == run_id and
                request.get("brand",brand) == brand and request.get("run_id",run_id) == run_id and
                request.get("origin") == "HOST_USER_MESSAGE" and
                request.get("source_ref") == spec.get("source_ref") and spec.get("source_ref"),
                "source review: contract and original user request disagree")
    require(spec.get("version") == VERSION and UUID(spec["work_thread"]).version == 7,
            "source review: invalid source-presentation contract")
    require(state.get("brand") == brand and state.get("run_id") == run_id,
            "source review: writer state scope changed")
    require(Path(body["run_directory"]).resolve()==Path(root).resolve(),
            "source review: Plan belongs to a different run directory")
    return spec


def manuscript_units(text):
    """Index prose blocks, individual list items, tables and fenced blocks in reading order."""
    units, pending, fence = [], [], ""
    def flush():
        if pending:
            value = "\n".join(pending).strip()
            units.append({"id": len(units) + 1, "text": value, "sha256": digest(value.encode("utf-8"))})
            pending.clear()
    for line in text.splitlines():
        stripped = line.strip()
        if fence:
            pending.append(line)
            if stripped.startswith(fence):
                flush()
                fence = ""
            continue
        if stripped.startswith(("```", "~~~")):
            flush()
            fence = stripped[:3]
            pending.append(line)
        elif not stripped or re.match(r"^#{1,6}\s+", stripped):
            flush()
        else:
            if re.match(r"^([-*+] |\d+[.)]\s)", stripped):
                flush()
            pending.append(line)
    flush()
    require(units, "source review: article contains no reviewable text")
    return units


def manuscript_versions(root,state):
    english=child(root,state["article"])
    hashes={"article_sha256":digest(english.read_bytes())}
    units=manuscript_units(english.read_text(encoding="utf-8-sig"))
    if state.get("article_zh"):
        chinese=child(root,state["article_zh"])
        hashes["article_zh_sha256"]=digest(chinese.read_bytes())
        for row in manuscript_units(chinese.read_text(encoding="utf-8-sig")):
            units.append(dict(row,id="zh-"+str(row["id"])))
    return hashes,units


def source_inventory(root, bundle):
    """Use the original ordered SERP/selection and original versioned article snapshots."""
    body = verify(bundle, "WriterPlanBundle", bundle["brand"])
    selected = {s["snapshot"]["payload"]["source_key"]:s["snapshot"] for s in body.get("references", [])}
    if body.get("revision_scope") is not None:
        rows = []
        for url in body["revision_scope"]["reference_urls"]:
            snap = selected[url]
            title = next((b["text"] for b in snap["payload"]["blocks"] if b["kind"]=="h1"), url)
            rows.append({"url":url, "title":title, "rank":None, "selected":True,
                         "reason":"用户指定的修订来源 / User-supplied revision source"})
        return rows, selected
    pack = body["serp"]
    capture = file_proof(root, pack["source_ref"])
    raw=load(capture)
    captured_rows=next((raw[k] for k in ("rows","scanned_results","results") if isinstance(raw.get(k),list)),None)
    require(captured_rows is not None,"source review: original ranked capture rows required")
    captured={(r.get("absolute_serp_rank",r.get("position")),r.get("url")) for r in captured_rows}
    decisions = {c["url"]:c for c in body["reference_selection"]["candidates"]}
    rows, snapshots = [], dict(selected)
    for item in pack["scanned_results"]:
        url = item["url"]
        require((item["absolute_serp_rank"],url) in captured,"source review: rank and URL must match the original search capture")
        decision = decisions.get(url)
        reason = decision["reason"] if decision else item.get("exclusion_reason")
        if reason is None:
            reason = "超出本次合格候选范围 / Outside the eligible benchmark"
        rows.append({"url":url, "title":item["title"], "rank":item["absolute_serp_rank"],
                     "selected":bool(decision and decision["selected"]), "reason":reason,
                     "benchmark_index":decision.get("benchmark_index") if decision else None,
                     "compared":decision is not None, "style_value":decision.get("style_value") if decision else None,
                     "transfer_limits":decision.get("transfer_limits") if decision else None})
        if item.get("body_capture_ref"):
            snapshot = load(file_proof(root,item["body_capture_ref"]))
            payload = verify(snapshot,"ArticleSnapshot",bundle["brand"])
            require(snapshot["run_id"] == bundle["run_id"] and payload["source_key"] == url,
                    "source review: captured article belongs to another run or URL")
            if url in selected:
                require(selected[url]["content_hash"] == snapshot["content_hash"], "source review: selected snapshot changed")
            snapshots[url] = snapshot
    seen={(r["rank"],r["url"]) for r in rows}
    for item in captured_rows:
        rank=item.get("absolute_serp_rank",item.get("position"))
        url=item.get("url")
        if isinstance(rank,int) and isinstance(url,str) and (rank,url) not in seen:
            rows.append({"url":url,"title":item.get("title") or url,"rank":rank,"selected":False,
                         "compared":False,"benchmark_index":None,
                         "reason":"原始抓取有记录；未进入本轮候选比较。 / Captured outside the candidates evaluated in this Plan."})
            seen.add((rank,url))
    rows.sort(key=lambda r:r["rank"])
    return rows, snapshots


def translated(record, key):
    value=record.get(key)
    require(isinstance(value,dict) and all(isinstance(value.get(k),str) and value[k].strip()
                                          for k in ("zh","en")), "source review: bilingual "+key+" required")
    return {"zh":value["zh"].strip(),"en":value["en"].strip()}


def evidence_ref(root, run_id, brand, citation, snapshots):
    require(isinstance(citation,dict) and isinstance(citation.get("url"),str) and citation["url"].strip(),
            "source review: original source URL and snapshot span required")
    url = citation.get("url")
    snapshot = snapshots.get(url)
    if snapshot is None:
        snapshot = load(file_proof(root, citation.get("snapshot")))
        payload = verify(snapshot,"ArticleSnapshot",brand)
        require(snapshot["run_id"] == run_id and payload["source_key"] == url,
                "source review: supplementary snapshot scope changed")
    block = next((b for b in snapshot["payload"]["blocks"] if b["span_id"] == citation.get("span_id")), None)
    require(block and block["text"].strip() and citation.get("snapshot_hash") == snapshot["content_hash"],
            "source review: source span absent or its snapshot changed")
    excerpt=citation.get("source_excerpt")
    require(isinstance(excerpt,str) and excerpt.strip() and excerpt in block["text"],
            "source review: original excerpt must occur in the verified source span")
    technique=translated(citation,"source_technique")
    decision=citation.get("writing_decision")
    require(decision in {"ADOPT","ADAPT","OMIT","UNVERIFIED"},
            "source review: identify how the source treatment was used or set aside")
    return {"url":url, "span_id":block["span_id"], "snapshot_hash":snapshot["content_hash"],
            "source_excerpt":excerpt, "source_technique":technique, "writing_decision":decision}


def feedback_inventory(root, bundle, previous, *, scaffold=False, coverage=None):
    """Read the Plan's own writing-authority chain and separately identified previous Blog evidence."""
    require(isinstance(previous,dict) and previous.get("status") in
            {"NO_PREDECESSOR_IDENTIFIED","UNVERIFIED","IDENTIFIED"},
            "source review: identify the previous Blog feedback or record its evidence gap")
    prior=previous.get("sources",[])
    require(isinstance(prior,list) and bool(prior)==(previous["status"]=="IDENTIFIED"),
            "source review: previous Blog source records and status disagree")
    corpus={}
    known_previous=[]
    scope_required=False
    composites=set()
    visited=set()
    def read_event(folder, proof, owner, scope, mandatory, basis):
        nonlocal scope_required
        path=file_proof(folder,proof)
        if path in visited:
            return
        visited.add(path)
        event=load(path)
        raw=event.get("statement") or event.get("user_statement")
        individual=event.get("events",[])
        authored=(event.get("origin")=="HOST_USER_MESSAGE" or event.get("actor")=="user")
        if not (authored and ((isinstance(raw,str) and raw.strip()) or individual) and event.get("source_ref")):
            require(not mandatory,"source review: missing original editorial feedback text and source")
            return
        require(event.get("brand")==bundle["brand"] and event.get("run_id")==owner,
                "source review: prior editorial feedback scope mismatch")
        common={"scope":scope,"applicability_basis":basis,"run_id":owner,"file":proof,
                "original_path":str(path),"source_ref":event["source_ref"]}
        if individual:
            require(isinstance(individual,list) and all(isinstance(x,dict) and isinstance(x.get("statement"),str)
                    and x["statement"].strip() for x in individual),"source review: malformed feedback events")
            composite=" ".join(" ".join(x["statement"].split()) for x in individual)
            composites.add((owner,composite))
            for i,sub in enumerate(individual):
                message_id=sub.get("machine_message_id") or sub.get("id")
                key=digest([owner,proof["sha256"],i,message_id,sub["statement"]])
                corpus[key]=dict(common,id=key,statement=sub["statement"],event_index=i,event_id=message_id)
        elif (owner," ".join(raw.split())) not in composites:
            key=digest([owner,raw])
            corpus.setdefault(key,dict(common,id=key,statement=raw))
        if scope=="CURRENT_ARTICLE":
            known_previous.extend(event.get("previous_article_feedback_sources",[]))
            scope_required=scope_required or event.get("previous_article_feedback_required") is True
        for nxt in event.get("source_events",[]):
            read_event(folder,nxt,owner,scope,False,basis)
    authority=(bundle["payload"].get("writing_contract") or {}).get("approval_ref")
    if authority:
        read_event(root,authority,bundle["run_id"],"CURRENT_ARTICLE",True,"CURRENT_WRITING_AUTHORITY")
    request_ref=bundle["payload"].get("research_request")
    if request_ref:
        request=load(file_proof(root,request_ref))
        known_previous.extend(request.get("previous_article_feedback_sources",[]))
        scope_required=scope_required or request.get("previous_article_feedback_required") is True
    registered=load(POLICY).get("enrollments",{}).get(bundle["run_id"],{})
    known_previous.extend(registered.get("previous_article_feedback_sources",[]))
    scope_required=scope_required or registered.get("previous_article_feedback_required") is True
    if known_previous:
        if scaffold:
            previous["status"]="IDENTIFIED"
            for ref in known_previous:
                if ref not in prior:
                    prior.append(ref)
        require(previous["status"]=="IDENTIFIED" and all(ref in prior for ref in known_previous),
                "source review: original intake or prior writing authority requires inherited feedback")
    for source in prior:
        owner=source.get("run_id")
        require(isinstance(owner,str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*",owner) and owner!=bundle["run_id"],
                "source review: bind a distinct original Blog run for inherited feedback")
        folder=child(POLICY.parents[1]/"runs",owner)
        basis="BOUND_BY_CURRENT_SCOPE" if source in known_previous else "PROPOSED_FOR_REVIEW"
        read_event(folder,source.get("file"),owner,"PREVIOUS_ARTICLE",True,basis)
    if coverage is not None:
        coverage["previous_required"]=bool(known_previous) or scope_required
        coverage["previous_scope_bound"]=bool(known_previous)
    return {key:item for key,item in corpus.items() if "event_index" in item or
            (item["run_id"]," ".join(item["statement"].split())) not in composites}


def feedback_review(root,bundle,record,units):
    previous=record.get("previous_article_feedback")
    coverage={}
    corpus=feedback_inventory(root,bundle,previous,coverage=coverage)
    decisions=record.get("feedback_dispositions")
    require(isinstance(decisions,list) and len(decisions)==len(corpus) and
            {s.get("id") for s in decisions if isinstance(s,dict)}==set(corpus),
            "source review: address every original editorial feedback item exactly once")
    lookup={unit["id"]:unit["text"] for unit in units}
    results=[]
    for dec in decisions:
        item=corpus[dec["id"]]
        outcome=dec.get("outcome")
        require(outcome in {"APPLIED","PARTLY_APPLIED","NOT_APPLICABLE","UNVERIFIED"},
                "source review: feedback application decision required")
        positions=dec.get("positions")
        require(isinstance(positions,list) and (positions or outcome in {"NOT_APPLICABLE","UNVERIFIED"}),
                "source review: applied feedback needs a current paragraph location")
        for pos in positions:
            require(isinstance(pos,dict) and pos.get("id") in lookup and isinstance(pos.get("quote"),str) and
                    pos["quote"].strip() and pos["quote"] in lookup[pos["id"]],
                    "source review: original feedback must point to exact current manuscript text")
        results.append(dict(item,outcome=outcome,positions=positions,application=translated(dec,"application")))
    return {"previous_article_status":previous["status"],**coverage,"items":results}


def prepare(root, state, bundle, phase):
    require(phase in PHASES, "source review: unknown phase")
    root = Path(root)
    brand,run_id = bundle["brand"],bundle["run_id"]
    rows, snapshots = source_inventory(root,bundle)
    selected = {r["url"] for r in rows if r["selected"]}
    data = {"version":VERSION,"run_id":run_id,"brand":brand,"phase":phase}
    if phase == "selection":
        data["rows"] = rows
        data["selected_evidence"] = {url:snapshots[url]["content_hash"] for url in sorted(selected)}
        if bundle["payload"].get("serp"):
            s=bundle["payload"]["serp"]
            data.update(query=s["query"],capture=s["source_ref"],captured_at=s["captured_at"])
        return data
    hashes,units=manuscript_versions(root,state)
    record=load(file_proof(root,state.get("paragraph_source_map")))
    require(record.get("run_id")==run_id and record.get("brand")==brand and
            record.get("article_sha256")==hashes["article_sha256"] and record.get("article_zh_sha256")==hashes.get("article_zh_sha256") and
            record.get("plan_bundle_hash")==bundle["content_hash"],
            "source review: paragraph map must bind the current article, run and Plan")
    mapped=record.get("units")
    require(isinstance(mapped,list) and len(mapped)==len(units),"source review: every paragraph and list item needs a row")
    require(record.get("mapping_origin") in {"WRITER_DECLARATION","RETROSPECTIVE_REVIEW"},
            "source review: distinguish the original writer declaration from retrospective mapping")
    data.update(**hashes,plan_bundle_hash=bundle["content_hash"],
                mapping_origin=record["mapping_origin"],feedback=feedback_review(root,bundle,record,units),rows=[])
    for original,row in zip(units,mapped):
        require(isinstance(row,dict) and row.get("id")==original["id"] and row.get("sha256")==original["sha256"],
                "source review: paragraph identifier, order or current text changed")
        role=row.get("role")
        require(role in {"SOURCED","MIXED","AUTHOR_EXAMPLE","INTERNAL","UNVERIFIED"},
                "source review: paragraph role missing")
        anchor=row.get("target_quote")
        require(isinstance(anchor,str) and anchor.strip() and anchor in original["text"],
                "source review: current writing decision needs its exact paragraph anchor")
        application=translated(row,"writing_application")
        require(all(isinstance(row.get(k),str) and row[k].strip() for k in ("note_zh","note_en")),
                "source review: explain support, exceptions and limitations in both languages")
        citations=row.get("citations")
        require(isinstance(citations,list) and bool(citations)==(role in {"SOURCED","MIXED"}),
                "source review: reconcile cited sources with the paragraph decision")
        evidence=[evidence_ref(root,run_id,brand,c,snapshots) for c in citations]
        for item in evidence:
            item["scope"]="SELECTED" if item["url"] in selected else "SUPPLEMENTARY_SNAPSHOT_ONLY"
        data["rows"].append(dict(original,role=role,target_quote=anchor,writing_application=application,
                                 note_zh=row["note_zh"],note_en=row["note_en"],citations=evidence))
    return data


def render(data):
    phase=data["phase"]
    heading = "参考文章筛选 / Reference selection" if phase=="selection" else "逐段来源 / Paragraph sources"
    out=[f"# {heading}", "", f'{data["brand"]} · `{data["run_id"]}`', ""]
    if phase=="selection":
        if "query" in data:
            out.extend([f'查询 / Query · {data["query"]} · {data["captured_at"]}',""])
        for row in data["rows"]:
            rank=f'#{row["rank"]}' if row["rank"] is not None else "用户指定 / Supplied"
            choice="入选 / Selected" if row["selected"] else "未入选 / Excluded"
            out += [f'## {rank} · {choice}',f'{row["title"]}',f'{row["reason"]}',row["url"],""]
            if row.get("compared"):
                out.append(f'候选比较序号 / Benchmark position · {row.get("benchmark_index")}')
            if row.get("style_value"):
                out.append(f'写法参考价值 / Writing value · {row["style_value"]}')
            if row.get("transfer_limits"):
                out.append(f'借鉴边界 / Transfer limits · {row["transfer_limits"]}')
            out.append("")
    else:
        out.extend([f'稿件 / Manuscript SHA-256 · `{data["article_sha256"]}`',""])
        if "article_zh_sha256" in data:
            out.extend([f'中文稿 / Chinese manuscript SHA-256 · `{data["article_zh_sha256"]}`',""])
        origin = ("事后核对 / Retrospective review" if data["mapping_origin"]=="RETROSPECTIVE_REVIEW"
                  else "原作者申报 / Writer declaration")
        out.extend([origin, "补充快照的段号只定位文本。各项主张与来源是否相符由原独立审稿判定。 / Supplemental span IDs locate the text. The original independent audit assesses whether each claim is supported.",""])
        for row in data["rows"]:
            language="中文 / Chinese" if str(row["id"]).startswith("zh-") else "英文 / English"
            out.extend([f'## {row["id"]} · {language} · {row["role"]}',row["text"],"",row["note_zh"],row["note_en"]])
            use=row["writing_application"]
            out.extend([f'本段落点 / Current text · {row["target_quote"]}',
                        f'本段采用、舍弃或原创 / Writing decision · {use["zh"]} / {use["en"]}'])
            for c in row["citations"]:
                how=c["source_technique"]
                out.extend([f'{c["scope"]} · [来源 / Source]({c["url"]}) · {c["span_id"]} · {c["snapshot_hash"]}',
                            f'原文 / Source text · {c["source_excerpt"]}',
                            f'原文写法 / Source technique · {how["zh"]} / {how["en"]} · {c["writing_decision"]}'])
            out.append("")
        feedback=data["feedback"]
        out.extend(["## 编辑反馈在本稿的落点 / Editorial feedback in this version",
                    f'上一篇文章的反馈 / Previous article feedback · {feedback["previous_article_status"]}',""])
        for f in feedback["items"]:
            out.extend([f'{f["scope"]} · {f["applicability_basis"]} · {f["outcome"]} · {f["run_id"]}',
                        f'原反馈 / Original feedback · {f["statement"]}',
                        f'[原反馈记录 / Original record](<{Path(f["original_path"]).as_posix()}>) · {f["file"]["sha256"]}',
                        f'{f["application"]["zh"]} / {f["application"]["en"]}'])
            if "event_index" in f:
                out.append(f'原回执位置 / Original receipt · events[{f["event_index"]}] · {f["event_id"] or f["id"]}')
            for pos in f["positions"]:
                out.append(f'第 {pos["id"]} 段 / Paragraph {pos["id"]} · {pos["quote"]}')
            out.append("")
    out.append("此件供审核。呈送、收到和批准分别记录。 / This packet is for review. Presentation, receipt and approval are recorded separately.")
    return "\n".join(out)+"\n"


def packet_location(root,data):
    return child(root, f'review/source-presentation/{data["phase"]}-{digest(data)}.md')


def native_messages(thread, *, turn=None, item_id=None, kind="AgentMessage"):
    """Read completed messages of the requested original role from the registered target thread."""
    require(isinstance(thread,str) and str(UUID(thread))==thread,"source review: invalid native thread")
    home=Path(os.environ.get("CODEX_HOME") or Path.home()/".codex").resolve()
    db=home/"state_5.sqlite"
    with closing(sqlite3.connect(db.as_uri()+"?mode=ro",uri=True)) as conn:
        row=conn.execute("SELECT rollout_path FROM threads WHERE id=?",(thread,)).fetchone()
    require(row,"source review: target chat has no native readback")
    native_path=row[0]
    if os.name=="nt" and native_path.startswith("\\\\?\\") and re.match(r"^[A-Za-z]:",native_path[4:]):
        native_path=native_path[4:]
    path=Path(native_path).resolve(strict=True)
    require(path.is_relative_to((home/"sessions").resolve()) and path.name.endswith(thread+".jsonl"),
            "source review: target chat rollout does not match its native session")
    with path.open(encoding="utf-8-sig") as stream:
        first=json.loads(stream.readline())
        require(first.get("type")=="session_meta" and first["payload"]["id"]==thread,"source review: native session mismatch")
        for line in stream:
            if (item_id and item_id not in line) or "item_completed" not in line:
                continue
            raw=json.loads(line)
            event=raw.get("payload",{})
            item=event.get("item",{})
            if (raw.get("type")=="event_msg" and event.get("type")=="item_completed" and
                    (not turn or event.get("turn_id")==turn) and event.get("thread_id")==thread and
                    (not item_id or item.get("id")==item_id) and item.get("id") and event.get("turn_id") and
                    item.get("type")==kind and (kind=="UserMessage" or item.get("phase") in {"commentary","final_answer","final"})):
                # The native host uses lowercase text for completed user messages.
                text_types = {"Text", "text"} if kind == "UserMessage" else {"Text"}
                content = (part["text"] for part in item.get("content",[]) if part.get("type") in text_types)
                yield event["turn_id"], item["id"], "".join(content)


def reviewed_chats(spec):
    allowed=[spec["work_thread"]]
    local=os.environ.get("LOCALAPPDATA")
    if local:
        dispatch=Path(local)/"AgentIntegration/supervisor-dispatch/dispatch.json"
        if dispatch.is_file():
            target=load(dispatch).get("destination")
            if target and target not in allowed:
                allowed.append(target)
    return allowed


def displays_packet(msg,path,data):
    visible=unquote(msg).replace("\\","/")
    links=re.findall(r"\[[^\]]+\]\(<?([^)>\n]+)>?\)",visible)
    content=render(data)
    if path.as_posix().casefold() in {link.strip().casefold() for link in links} or content.strip() in msg:
        return True
    # A legacy file name can be reused when the original message binds the whole file's bytes.
    if digest(content.encode("utf-8")) not in msg:
        return False
    root=path.parents[2].resolve()
    for link in links:
        candidate=Path(link.strip())
        if not candidate.is_absolute() or candidate.drive.casefold()!=root.drive.casefold():
            continue
        candidate=candidate.resolve()
        if candidate.is_relative_to(root) and candidate.is_file() and candidate.read_bytes()==content.encode("utf-8"):
            return True
    return False


def check(root,state,bundle,phase):
    spec=contract(root,state,bundle)
    if spec is None:
        return None
    data=prepare(root,state,bundle,phase)
    path=packet_location(root,data)
    require(path.is_file() and path.read_bytes()==render(data).encode("utf-8"),
            f"source review: generate the current {phase} review with scripts/prepare_source_review.py")
    proofs=state.get("source_presentations",{})
    require(isinstance(proofs,dict),"source review: phase-specific file evidence required")
    receipt=load(file_proof(root,proofs.get(phase)))
    require(receipt.get("subject_hash")==digest(data) and receipt.get("phase")==phase and
            receipt.get("run_id")==bundle["run_id"] and receipt.get("brand")==bundle["brand"],
            "source review: presentation receipt is for another packet or run")
    require(receipt.get("thread_id") in reviewed_chats(spec),"source review: message belongs to a different chat")
    turn,item_id=receipt.get("turn_id"),receipt.get("item_id")
    require(isinstance(turn,str) and str(UUID(turn))==turn and item_id,"source review: exact turn and item required")
    matched=list(native_messages(receipt["thread_id"],turn=turn,item_id=item_id))
    require(len(matched)==1 and displays_packet(matched[0][2],path,data),
            "source review: original assistant message did not present this exact review packet or its full text")
    unresolved=[]
    if phase=="paragraphs":
        unresolved.extend(f'paragraph:{r["id"]}' for r in data["rows"]
                          if r["role"]=="UNVERIFIED" or any(c["writing_decision"]=="UNVERIFIED" for c in r["citations"]))
        unresolved.extend(f'feedback:{f["id"]}' for f in data["feedback"]["items"] if f["outcome"] in {"PARTLY_APPLIED","UNVERIFIED"})
        if data["feedback"]["previous_required"] and (data["feedback"]["previous_article_status"]!="IDENTIFIED" or
                                                      not data["feedback"]["previous_scope_bound"]):
            unresolved.append("previous_article_feedback")
    return {"phase":phase,"packet":path.relative_to(root).as_posix(),"subject_hash":digest(data),
            "native_item":receipt["item_id"],"thread_id":receipt["thread_id"],"turn_id":turn,"open_evidence":unresolved,
            "previous_article_feedback":data.get("feedback",{}).get("previous_article_status"),
            "independent_audit":"NOT_INFERRED","human_approval":"NOT_INFERRED"}


def checkpoint(root,state,bundle,phase):
    """Return a recoverable presentation action, including the packet when it can already be rendered."""
    try:
        receipt=check(root,state,bundle,phase)
        if receipt and receipt.get("open_evidence"):
            return receipt,{"phase":phase,"presentation_status":"PRESENTED","evidence_status":"UNVERIFIED",
                "open_evidence":receipt["open_evidence"],"packet":receipt["packet"],
                "repair":"保留本次呈送记录，补核所列原文或编辑反馈，再交审修订材料。 / Keep this presentation and reconcile the identified source or editorial evidence in a versioned successor.",
                "entry":"scripts/prepare_source_review.py","human_approval":"NOT_INFERRED"}
    except (ValueError,TypeError,KeyError,OSError,sqlite3.Error) as exc:
        action=("使用已验证的 Plan 生成候选和取舍清单，并在原聊天向用户呈送。"
                if phase=="selection" else "按当前冻结稿补齐每段与列表项的来源、作者设例或待核项，生成并呈送逐段审阅件。")
        english=("Prepare and present the original source selection in the working chat."
                 if phase=="selection" else "Prepare and present every paragraph and list item, with its sources, author example or explicit evidence gap.")
        detail={"phase":phase,"error":str(exc),"repair":action+" / "+english,
                "entry":"scripts/prepare_source_review.py","human_approval":"NOT_INFERRED"}
        try:
            data=prepare(root,state,bundle,phase)
            path=packet_location(root,data)
            if path.is_file() and path.read_bytes()==render(data).encode("utf-8"):
                detail.update(packet=str(path),subject_hash=digest(data),
                              next_action="Present this packet or reconcile the existing assistant message in the original target chat.")
        except (ValueError,TypeError,KeyError,OSError,sqlite3.Error):
            pass
        return None, detail
    return receipt,None
