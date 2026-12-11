"""Import an authorized local CSV/JSON export as immutable run evidence. No network or secrets."""
import argparse
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def ingest(source: Path, root: Path, provider: str, scope: str, lineage: str) -> dict:
    raw = source.read_bytes()
    decoded = raw.decode("utf-8-sig")
    if source.suffix.lower() == ".csv":
        reader = csv.DictReader(decoded.splitlines())
        fields = reader.fieldnames or []
        rows = list(reader)
    elif source.suffix.lower() == ".json":
        rows = json.loads(decoded)
        if isinstance(rows, dict):
            rows = [rows]
        if not isinstance(rows, list) or any(not isinstance(r,dict) for r in rows):
            raise ValueError("JSON export must contain objects")
        fields = sorted({k for row in rows for k in row})
    else:
        raise ValueError("use an authorized UTF-8 CSV or JSON export")
    if not fields:
        raise ValueError("export has no observable fields")
    sha = hashlib.sha256(raw).hexdigest()
    relative = Path("evidence") / f"{sha}{source.suffix.lower()}"
    dest = root / relative
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        dest.write_bytes(raw)
    return {"source":provider,"access":"AVAILABLE","quality":"UNKNOWN", "captured_at":datetime.now(timezone.utc).isoformat(),"site_or_market":scope,"lineage":lineage,"available_fields":fields,"row_count":len(rows),"receipt":{"path":relative.as_posix(),"sha256":sha},"limitation":"Import time is not metric freshness. Validate export date range, units, filters and adequacy before marking CURRENT."}


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("export",type=Path)
    p.add_argument("--run-dir",type=Path,required=True)
    p.add_argument("--provider",required=True)
    p.add_argument("--scope",required=True)
    p.add_argument("--lineage",required=True)
    a=p.parse_args()
    print(json.dumps(ingest(a.export,a.run_dir,a.provider,a.scope,a.lineage),ensure_ascii=False,indent=2))
