"""Bind the legacy all-pairs scorer to the independently reviewed v9 corpus."""

from hashlib import sha256
from math import comb
from pathlib import Path

from .core import GateError, child, digest, load, require, verify
from .execution_integrity import file_proof


_PINS = Path(__file__).resolve().parents[2] / "config/blog-corpus-pins.json"


def _sha(path):
    return sha256(path.read_bytes()).hexdigest()


def declared_corpus(root, brand, run_id, originality, execution):
    """Read the scoped inventory retained by the existing independent host review."""
    event = load(file_proof(root, execution["independent_review"]["completion_record"]))
    review_file = file_proof(root, event["raw_result"])
    try:
        result = load(review_file)
    except (UnicodeError, ValueError) as error:
        raise GateError("CORPUS_SCOPE: the independent review needs a structured originality reference") from error
    require(isinstance(result, dict) and isinstance(result.get("originality"), dict),
            "CORPUS_SCOPE: missing independently reviewed originality reference")
    original_proof = result["originality"]
    require(load(file_proof(root, original_proof)) == originality,
            "CORPUS_SCOPE: release originality differs from the independent review")
    body = verify(originality, "OriginalityReview", brand)
    require(originality.get("run_id") == run_id and originality.get("producer_role") == "seo-geo-content-auditor",
            "CORPUS_SCOPE: originality owner or run differs")
    declared = []
    for snapshot in body.get("corpus_snapshots", []):
        entry = verify(snapshot, "ArticleSnapshot", brand)
        require(entry["text_hash"] == digest(entry["text"]),
                "CORPUS_SCOPE: declared snapshot text hash differs")
        declared.append((entry["source_key"], entry["source_file_sha256"], entry["text_hash"]))
    identities = [row[0] for row in declared]
    digests = [row[1] for row in declared]
    require(declared and len(set(identities)) == len(declared) and len(set(digests)) == len(declared)
            and set(body["same_brand_corpus_hashes"]) == {row[2] for row in declared},
            "CORPUS_SCOPE: missing, duplicate or unreviewed comparison sources")
    pins = load(_PINS)
    root_id = Path(root).resolve().name
    require(root_id not in pins or root_id == run_id,
            "CORPUS_SCOPE: a registered run cannot change corpus identity")
    pinned = pins.get(run_id)
    pinned_paths = None
    if pinned is not None:
        require(pinned["brand"] == brand, "CORPUS_SCOPE: pinned brand differs")
        records = load(file_proof(root, pinned["manifest"]))
        expected = [("local:" + row["original"], row["sha256"]) for row in records]
        require(expected == [(source, content_sha) for source, content_sha, _ in declared],
                "CORPUS_SCOPE: the original declared inventory cannot be replaced or shortened")
        pinned_paths = [file_proof(root, {"path": row["relative_copy"], "sha256": row["sha256"]})
                        for row in records]
    return declared, pinned_paths


def run_corpus(root, article, peers, declared, brand, run_id):
    from validate_blog_corpus_similarity import validate
    from .features import parse

    base = Path(root).resolve()
    article = article.resolve()
    files = [path.resolve() for path in peers]
    require(article.is_relative_to(base) and all(path.is_relative_to(base) for path in files),
            "CORPUS_SCOPE: all frozen inputs must belong to the current run")
    require(len(set(files)) == len(files) and article not in files
            and len(files) == len(declared), "CORPUS_SCOPE: incomplete or duplicate comparison input")
    actual = [_sha(path) for path in files]
    require(actual == [row[1] for row in declared], "CORPUS_SCOPE: ordered comparison inputs differ from Audit")
    normalized = [parse(path, None, brand, run_id)["payload"]["text_hash"] for path in files]
    require(normalized == [row[2] for row in declared], "CORPUS_SCOPE: normalized snapshot text differs from the files")
    article_sha256 = _sha(article)
    require(article_sha256 not in actual, "CORPUS_SCOPE: current article duplicated as a comparison")
    report = validate([article, *files])
    require(_sha(article) == article_sha256 and [_sha(path) for path in files] == actual,
            "CORPUS_SCOPE: a frozen input changed during the all-pairs check")
    require(len(report["pairs"]) == comb(1 + len(files), 2),
            "CORPUS_SCOPE: incomplete all-pairs execution")
    binding = {
        "method": "DECLARED_ALL_PAIRS",
        "article_sha256": article_sha256,
        "members": [
            {"source": source, "sha256": content_sha, "path": path.relative_to(base).as_posix()}
            for (source, content_sha, _), path in zip(declared, files, strict=True)
        ],
        "pair_count": len(report["pairs"]),
        "failed_pair_count": report["failed_pair_count"],
        "status": report["status"],
    }
    return binding, report


def verify_final_corpus(root, article, final, brand, run_id, originality, execution):
    declared, pinned_paths = declared_corpus(root, brand, run_id, originality, execution)
    saved = final.get("corpus_scope")
    if pinned_paths is None:
        require(isinstance(saved, dict), "CORPUS_SCOPE: final receipt lacks the complete independently reviewed corpus")
        peers = [child(root, row["path"]) for row in saved["members"]]
    else:
        peers = pinned_paths
    current, _ = run_corpus(root, article, peers, declared, brand, run_id)
    require(current["status"] == "PASS",
            f'CORPUS_SCOPE: original all-pairs gate failed ({current["failed_pair_count"]}/{current["pair_count"]})')
    require(saved == current, "CORPUS_SCOPE: final receipt does not bind the original full-corpus result")
