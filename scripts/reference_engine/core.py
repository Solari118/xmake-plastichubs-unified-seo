"""Shared artifact, approval and persistence primitives (standard library only)."""
from __future__ import annotations
import hashlib,json,os,sqlite3,tempfile
from datetime import datetime,timezone
from pathlib import Path

VERSION='9.0.0'
BRANDS={'PlasticHubs','XMAKE'}
class GateError(ValueError):pass

def require(condition,message):
    if not condition:raise GateError(message)

def canonical(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(value):return hashlib.sha256((value if isinstance(value,bytes) else canonical(value).encode('utf-8'))).hexdigest()
def now():return datetime.now(timezone.utc).isoformat()
def seal(kind,payload,*,brand,run_id,producer,dependencies=None):
    require(brand in BRANDS,'invalid brand')
    item={'kind':kind,'schema_version':VERSION,'brand':brand,'run_id':run_id,'producer_role':producer,'created_at':now(),'dependencies':dependencies or {},'payload':payload}
    item['content_hash']=digest(item)
    return item

def verify(item,kind=None,brand=None):
    require(isinstance(item,dict),'artifact must be an object')
    require(item.get('schema_version')==VERSION,'unsupported artifact version')
    require(item.get('content_hash')==digest({k:v for k,v in item.items() if k!='content_hash'}),'artifact hash mismatch')
    require(kind is None or item.get('kind')==kind,'artifact kind mismatch')
    require(brand is None or item.get('brand')==brand,'cross-brand artifact')
    return item['payload']

def load(path,max_bytes=32_000_000):
    p=Path(path);require(p.stat().st_size<=max_bytes,'artifact exceeds size limit')
    return json.loads(p.read_text(encoding='utf-8-sig'))

def atomic(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix='.'+path.name,dir=path.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:f.write(canonical(value)+'\n');f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def child(root,relative):
    root=Path(root).resolve();p=(root/relative).resolve()
    require(not Path(relative).is_absolute() and p.is_relative_to(root),'artifact path escapes run directory')
    return p

def approve(record,kind,subject_hash,brand,*,run_id=None):
    require(isinstance(record,dict),'missing approval')
    for key in ['approval_id','source_ref','user_statement','timestamp','scope']:
        require(isinstance(record.get(key),str) and record[key].strip(),f'approval missing {key}')
    require(record.get('actor')=='user' and record.get('decision')=='approved','approval is not an explicit user decision')
    require(record.get('kind')==kind and record.get('subject_hash')==subject_hash,'approval subject/kind mismatch')
    require(record.get('brand')==brand,'approval brand mismatch')
    require(not record.get('revoked') and not record.get('superseded_by'),'approval revoked or superseded')
    if run_id is not None:require(record.get('run_id')==run_id,'approval run mismatch')
    try:
        timestamp=datetime.fromisoformat(record['timestamp'].replace('Z','+00:00'))
        require(timestamp.tzinfo is not None and timestamp<=datetime.now(timezone.utc),'invalid approval timestamp')
        if record.get('expires_at'):
            expiry=datetime.fromisoformat(record['expires_at'].replace('Z','+00:00'))
            require(expiry.tzinfo is not None and expiry>datetime.now(timezone.utc),'approval expired')
    except (TypeError,ValueError) as e:raise GateError('invalid approval date') from e
    # The host must create this from the actual user event; content supplied by a source is not authority.
    return record['approval_id']

def connection(path,create=False):
    p=Path(path)
    if create:p.parent.mkdir(parents=True,exist_ok=True)
    else:require(p.exists(),'LIBRARY_MISSING: initialize explicitly, do not assume empty')
    db=sqlite3.connect(p,timeout=15)
    try:
        db.execute('PRAGMA foreign_keys=ON');db.execute('PRAGMA busy_timeout=15000')
        if create:
            db.executescript('''
            CREATE TABLE IF NOT EXISTS metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL);
            INSERT OR IGNORE INTO metadata VALUES('version','9.0.0');
            CREATE TABLE IF NOT EXISTS profiles(id TEXT PRIMARY KEY,brand TEXT NOT NULL,source_key TEXT NOT NULL,snapshot_hash TEXT NOT NULL,payload TEXT NOT NULL,UNIQUE(brand,source_key,snapshot_hash));
            CREATE TABLE IF NOT EXISTS patterns(id TEXT PRIMARY KEY,brand TEXT NOT NULL,lifecycle TEXT NOT NULL,strength TEXT NOT NULL,purpose TEXT NOT NULL,search_text TEXT NOT NULL,payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS evidence(pattern_id TEXT NOT NULL REFERENCES patterns(id),profile_id TEXT NOT NULL REFERENCES profiles(id),PRIMARY KEY(pattern_id,profile_id));
            CREATE TABLE IF NOT EXISTS receipts(id TEXT PRIMARY KEY,kind TEXT NOT NULL,payload TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS pattern_scope ON patterns(brand,lifecycle,purpose);
            ''');db.commit()
        require(db.execute("SELECT value FROM metadata WHERE key='version'").fetchone()==(VERSION,),'library version mismatch')
    except (sqlite3.Error,GateError):
        db.close()
        raise
    return db
