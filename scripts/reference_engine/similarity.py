"""Reproducible overlap evidence, never an automatic plagiarism verdict."""
import re
from .core import digest,require,verify
from .features import TOKEN


def ngrams(text,width):
    ts=list(TOKEN.finditer(text));require(len(ts)<=100_000,'similarity token limit')
    index={}
    for i in range(max(0,len(ts)-width+1)):
        key=tuple(t[0].lower() for t in ts[i:i+width])
        index.setdefault(key,[]).append((i,ts[i].start(),ts[i+width-1].end()))
    return ts,index


def compare(text,sources,corpus,brand,width=8):
    require(3<=width<=20,'invalid ngram width')
    ts,target=ngrams(text,width);pairs=[];unique={}
    for role,items in [('reference',sources),('same_brand_corpus',corpus)]:
        for snapshot in items:
            body=verify(snapshot,'ArticleSnapshot',brand)
            key=(role,body['text_hash'])
            if key in unique:
                unique[key]['source_keys'].append(body['source_key']);continue
            _,index=ngrams(body['text'],width);matches=sorted(set(target)&set(index))
            covered=set();examples=[]
            for match in matches:
                for i,start,end in target[match]:covered.update(range(i,i+width))
                if len(examples)<12:
                    _,start,end=target[match][0];_,sstart,send=index[match][0]
                    examples.append({'article_start':start,'article_end':end,'article_quote':text[start:end],'source_start':sstart,'source_end':send,'source_quote':body['text'][sstart:send]})
            record={'role':role,'source_hash':body['text_hash'],'source_keys':[body['source_key']],'shared_unique_ngrams':len(matches),'target_token_coverage':len(covered)/len(ts) if ts else None,'examples':examples,'adjudication':'REQUIRED: technical terms, facts, quotations and distinctive expression must be distinguished'}
            unique[key]=record;pairs.append(record)
    return {'method':f'normalized-word-{width}-gram-v1','article_hash':digest(text.encode('utf-8')),'article_token_count':len(ts),'pairs':pairs,'source_inventory_hash':digest([(p['role'],p['source_hash'],p['source_keys']) for p in pairs]),'plagiarism_probability':None,'limitations':['Surface overlap misses paraphrase and shared structure; independent semantic, structural, source-concentration and query-ownership review remains mandatory.','Per-source coverage overlaps; do not sum it or call it the proportion copied.']}
