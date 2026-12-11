"""Bounded local capture parsing and versioned, reproducible descriptive metrics."""
from __future__ import annotations
import math,re,statistics,zipfile
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit,urlunsplit
from xml.etree import ElementTree as ET
from .core import GateError,digest,require,seal

PARSER_VERSION='bounded-blocks-1'
METRIC_VERSION='english-regex-descriptive-1'
TOKEN=re.compile(r"[A-Za-z]+(?:['’-][A-Za-z]+)*|\d+(?:\.\d+)?|[\u4e00-\u9fff]")
FAMILIES=['document','rhythm','punctuation','lexical_diversity','lexical_sophistication','syntax','cohesion','discourse','claim_evidence','register_dna','seo_reader_task','experimental_dynamics']
MODULES=['document_structure','information_architecture','language_style','reader_experience','intent','depth','evidence','performance','transferability']

class Blocks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.rows=[];self.buf=[];self.kind='paragraph';self.skip=[];self.links=[]
    def flush(self):
        text=' '.join(''.join(self.buf).split());self.buf=[]
        if text:self.rows.append((self.kind,text))
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag in {'script','style','nav','footer','noscript','svg'}:self.skip.append(tag);return
        if self.skip:return
        if tag in {'h1','h2','h3','h4','h5','h6','p','li','td','th','blockquote','figcaption'}:self.flush();self.kind=tag
        if tag=='br':self.buf.append('\n')
        if tag=='a' and a.get('href'):self.links.append(a['href'])
        if tag=='img' and a.get('alt'):self.flush();self.rows.append(('image_alt',a['alt']))
    def handle_endtag(self,tag):
        if self.skip:
            if tag==self.skip[-1]:self.skip.pop()
            return
        if tag in {'h1','h2','h3','h4','h5','h6','p','li','td','th','blockquote','figcaption','article','main'}:self.flush();self.kind='paragraph'
    def handle_data(self,data):
        if not self.skip:self.buf.append(data)

def identity(source,path):
    if source:
        u=urlsplit(source);require(u.scheme in {'https','http'} and u.hostname and not u.username,'invalid source URL')
        return urlunsplit((u.scheme.lower(),u.netloc.lower(),u.path or '/',u.query,''))
    return 'local:'+str(Path(path).resolve())

def parse(path,source,brand,run_id,language='en',capture=None):
    path=Path(path);require(path.is_file() and path.stat().st_size<=20_000_000,'missing or oversized input')
    raw=path.read_bytes();ext=path.suffix.lower();rows=[];links=[];limits=[]
    if ext in {'.html','.htm'}:
        parser=Blocks();parser.feed(raw.decode('utf-8-sig',errors='replace'));parser.flush();rows=parser.rows;links=parser.links
        limits.append('HTML boilerplate removal is structural; auditor must verify main-content completeness.')
    elif ext=='.docx':
        with zipfile.ZipFile(path) as z:
            require(sum(x.file_size for x in z.infolist())<=80_000_000,'DOCX expansion limit')
            require(not any('vbaproject' in n.lower() for n in z.namelist()),'macro payload not accepted')
            tree=ET.fromstring(z.read('word/document.xml'));ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
            for para in tree.findall('.//w:p',ns):
                tx=''.join(x.text or '' for x in para.findall('.//w:t',ns));sty=para.find('./w:pPr/w:pStyle',ns)
                val=sty.get('{'+ns['w']+'}val','') if sty is not None else ''
                kind='h'+val[-1] if re.fullmatch('Heading[1-6]',val) else 'paragraph'
                if tx.strip():rows.append((kind,tx.strip()))
            for table in tree.findall('.//w:tbl',ns):
                rows.append(('table_marker','[table: see paragraph/cell provenance in DOCX]'))
        limits.append('DOCX table text is preserved in document order; original cell geometry requires source audit.')
    elif ext=='.pdf':
        try:from pypdf import PdfReader
        except ImportError as e:raise GateError('PDF_BACKEND_UNAVAILABLE: install the declared optional parser') from e
        pdf=PdfReader(path);require(not pdf.is_encrypted,'encrypted PDF requires a readable authorized export')
        for i,page in enumerate(pdf.pages):
            txt=page.extract_text() or ''
            require(len(txt.strip())>20,f'OCR_REQUIRED: page {i+1} has insufficient extractable text')
            rows.extend((f'pdf_page_{i+1}',b.strip()) for b in txt.split('\n\n') if b.strip())
        limits.append('PDF reading order/tables require source visual verification; OCR has not run.')
    elif ext in {'.txt','.md','.markdown'}:
        for block in re.split(r'\n\s*\n',raw.decode('utf-8-sig')):
            for part in re.split(r'(?m)(?=^#{1,6} )',block):
                tx=part.strip()
                if not tx:continue
                m=re.match(r'^(#{1,6})\s+(.*)',tx)
                if m:
                    first,*rest=tx.splitlines();rows.append(('h'+str(len(m[1])),first[len(m[1]):].strip()))
                    if rest and '\n'.join(rest).strip():rows.append(('paragraph','\n'.join(rest).strip()))
                else:rows.append(('table_row' if tx.startswith('|') else 'list' if re.match(r'^(?:[-*+] |\d+\. )',tx) else 'paragraph',tx))
        links=re.findall(r'\]\((https?://[^\s)]+)\)',raw.decode('utf-8-sig'))
    else:raise GateError('unsupported capture format')
    require(rows,'empty parsed body')
    blocks=[];cursor=0
    for i,(kind,tx) in enumerate(rows):
        blocks.append({'span_id':f'b{i+1:05}','kind':kind,'start':cursor,'end':cursor+len(tx),'text':tx});cursor+=len(tx)+2
    text='\n\n'.join(b['text'] for b in blocks)
    body={'source_key':identity(source,path),'source_file_sha256':digest(raw),'parser_version':PARSER_VERSION,'language':language,'text':text,'text_hash':digest(text),'blocks':blocks,'links':links,'limitations':limits,'capture':capture or {'status':'LOCAL_INPUT','method':'user-provided capture'}}
    return seal('ArticleSnapshot',body,brand=brand,run_id=run_id,producer='reference-intelligence')

def tokens(text):return [x.lower() for x in TOKEN.findall(text)]
def sentences(text):
    # Freeze this approximation; do not call it a full linguistic sentence parser.
    text=re.sub(r'\b(?:e\.g|i\.e|Mr|Dr|vs)\.',lambda m:m[0].replace('.','·'),text,flags=re.I)
    return [s.strip() for s in re.split(r'(?<=[.!?。！？])\s+|\n\n',text) if s.strip()]
def describe(values):
    if not values:return {k:None for k in ['mean','median','std','cv','max','p10','p25','p50','p75','p90']}
    vals=sorted(values);mean=statistics.mean(vals);sd=statistics.pstdev(vals)
    def quantile(q):
        ix=(len(vals)-1)*q;lo=int(ix);hi=min(lo+1,len(vals)-1);return vals[lo]+(vals[hi]-vals[lo])*(ix-lo)
    return {'mean':mean,'median':statistics.median(vals),'std':sd,'cv':sd/mean if mean else None,'max':max(vals),**{f'p{q}':quantile(q/100) for q in [10,25,50,75,90]}}

def mtld(words,threshold=.72):
    if len(words)<50:return None
    def one(seq):
        types=set();n=0;factors=0.
        for w in seq:
            n+=1;types.add(w)
            if len(types)/n<=threshold:factors+=1;types=set();n=0
        if n:factors+=(1-len(types)/n)/(1-threshold)
        return len(seq)/factors if factors else None
    a,b=one(words),one(list(reversed(words)))
    return (a+b)/2 if a is not None and b is not None else None

def lexical(words,window=50,sample=42):
    n=len(words);counts=Counter(words)
    mattr=statistics.mean(len(set(words[i:i+window]))/window for i in range(n-window+1)) if n>=window else None
    hdd=sum(1-(math.comb(n-c,sample)/math.comb(n,sample) if n-c>=sample else 0) for c in counts.values())/sample if n>=sample else None
    return {'ttr_diagnostic':len(counts)/n if n else None,'mattr':mattr,'mattr_window':window,'mtld':mtld(words),'mtld_threshold':.72,'hdd':hdd,'hdd_sample':sample,'minimum_sample_policy':'null when insufficient; never infer zero quality'}

def extract(snapshot):
    from .core import verify
    b=verify(snapshot,'ArticleSnapshot');text=b['text'];ws=tokens(text);ss=sentences(text);paragraphs=[x['text'] for x in b['blocks'] if not x['kind'].startswith('h') and x['kind']!='table_marker']
    counts=Counter(x['kind'] for x in b['blocks']);punct=Counter(c for c in text if c in ',;:!?—()。！？；：')
    overlaps=[]
    for a,z in zip(paragraphs,paragraphs[1:]):
        x,y=set(tokens(a)),set(tokens(z));overlaps.append(len(x&y)/len(x|y) if x|y else 0)
    result={'metric_version':METRIC_VERSION,'word_token_count':len(ws),'sentence_count':len(ss),'paragraph_count':len(paragraphs),'block_kind_counts':dict(counts),'sentence_length':describe([len(tokens(s)) for s in ss]),'paragraph_length':describe([len(tokens(s)) for s in paragraphs]),'one_sentence_paragraph_ratio':sum(len(sentences(x))==1 for x in paragraphs)/len(paragraphs) if paragraphs else None,'punctuation_per_1000_tokens':{k:v*1000/len(ws) for k,v in punct.items()} if ws else {},'lexical_diversity':lexical(ws) if b['language']=='en' else {'status':'UNAVAILABLE','reason':'English metric tokenizer not validated for this language'},'adjacent_paragraph_lexical_jaccard':describe(overlaps),'function_word_counts':{w:ws.count(w) for w in ['the','a','an','and','but','if','because','we','our','you','your','it','they']},'pos_dependency_rst':{'status':'UNAVAILABLE','reason':'requires a separately verified linguistic backend; no guessed parse'},'experimentals':{'status':'DISABLED','ranking_weight':0}}
    result['families']={name:('AVAILABLE' if name in {'document','rhythm','punctuation','lexical_diversity'} else 'PARTIAL' if name=='cohesion' else 'DISABLED' if name=='experimental_dynamics' else 'REQUIRES_EVIDENCE_REVIEW') for name in FAMILIES}
    from .linguistics import analyze
    result['linguistics']=analyze(text,b['language'])
    result['pos_dependency_rst']={'status':'PARTIAL' if result['linguistics']['status']=='AVAILABLE' else 'UNAVAILABLE','reason':'See linguistics for actual parser metrics and separately labelled RST status.'}
    if result['linguistics']['status']=='AVAILABLE':result['families']['syntax']='AVAILABLE'
    if b['language']!='en':result['families']['lexical_diversity']='UNAVAILABLE'
    return result

def span_valid(snapshot,evidence):
    if not isinstance(evidence,dict):return False
    b=next((x for x in snapshot['payload']['blocks'] if x['span_id']==evidence.get('span_id')),None)
    return b is not None and isinstance(evidence.get('quote'),str) and bool(evidence['quote'].strip()) and evidence['quote'] in b['text']
