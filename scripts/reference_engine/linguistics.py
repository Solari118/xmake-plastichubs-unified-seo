"""Pinned local linguistic backends; no downloads or network at task runtime."""
import importlib,sys
from collections import Counter
from functools import lru_cache
from pathlib import Path
from .core import require

RUNTIME=Path(__file__).resolve().parents[2]/'.runtime'/'writer-nlp'


@lru_cache(maxsize=1)
def backend():
    require(RUNTIME.is_dir(),'linguistic runtime unavailable')
    if str(RUNTIME) not in sys.path:sys.path.insert(0,str(RUNTIME))
    import spacy
    require(spacy.__version__=='3.8.7','spaCy version mismatch')
    import en_core_web_sm
    require(en_core_web_sm.__version__=='3.8.0','language model version mismatch')
    return en_core_web_sm.load(disable=['ner'])


def analyze(text,language):
    if language!='en':return {'status':'UNAVAILABLE','reason':'English backend is not validated for this language'}
    if len(text)>500_000:return {'status':'UNAVAILABLE','reason':'linguistic text size limit; segment with preserved boundaries before analysis'}
    try:
        nlp=backend();doc=nlp(text);words=[t for t in doc if not t.is_space and not t.is_punct]
        pos=Counter(t.pos_ for t in words);dep=Counter(t.dep_ for t in words)
        lengths=[len([t for t in sent if not t.is_punct and not t.is_space]) for sent in doc.sents]
        distances=[abs(t.i-t.head.i) for t in words if t.head!=t]
        relations=[{'token':t.text,'start':t.idx,'end':t.idx+len(t.text),'pos':t.pos_,'dependency':t.dep_,'head_start':t.head.idx} for t in words]
        from .features import describe
        result={'status':'AVAILABLE','backend':'spacy3.8.7/en_core_web_sm3.8.0','token_count':len(words),'pos_counts':dict(pos),'dependency_counts':dict(dep),'sentence_lengths':describe(lengths),'dependency_distance':describe(distances),'subordinate_clause_count':sum(dep[x] for x in ['advcl','ccomp','xcomp','relcl']),'passive_subject_count':dep['nsubjpass'],'noun_ratio':(pos['NOUN']+pos['PROPN'])/len(words) if words else None,'token_evidence':relations,'rst':{'status':'SEMANTIC_REVIEW_REQUIRED','reason':'No validated RSTFinder model installed. Source-bound discourse function review is separate from a statistical RST parse.'},'limitations':['General English model; manufacturing-domain parse accuracy has not been calibrated.','No dense semantic vectors in this small model; do not use doc.similarity as a semantic search score.']}
        try:
            import textstat
            # Pinned 0.7.10 otherwise calls nltk.download on syllable access.
            # Select its existing Pyphen fallback explicitly, with no mutation of upstream files.
            module=importlib.import_module('textstat.backend.counts._count_syllables')
            module.get_cmudict=lambda lang:None
            textstat.set_lang('en_US')
            result['readability']={'status':'AVAILABLE','backend':'textstat0.7.10/Pyphen-fallback','syllables':textstat.syllable_count(text),'flesch_reading_ease':textstat.flesch_reading_ease(text),'flesch_kincaid_grade':textstat.flesch_kincaid_grade(text),'smog_index':textstat.smog_index(text) if len(lengths)>=30 else None,'limitations':'Syllable estimates use offline Pyphen, not CMU; short-sample SMOG is null. Grades are diagnostics, not quality gates.'}
        except (ImportError,LookupError,ValueError) as exc:result['readability']={'status':'UNAVAILABLE','reason':str(exc)}
        try:
            from lexical_diversity import lex_div
            lemmas=[t.lemma_.lower() for t in words]
            result['external_lexical']={'status':'AVAILABLE','backend':'lexical-diversity0.1.1','tokenization':'spaCy lemmas; not external flemmatizer','mattr':lex_div.mattr(lemmas) if len(lemmas)>=50 else None,'hdd':lex_div.hdd(lemmas) if len(lemmas)>=42 else None,'mtld':lex_div.mtld(lemmas) if len(lemmas)>=50 else None,'note':'Separate measurement series from regex metrics; never average unlike tokenization results.'}
        except (ImportError,IndexError,ValueError) as exc:result['external_lexical']={'status':'UNAVAILABLE','reason':str(exc)}
        return result
    except (ImportError,OSError,ValueError) as exc:return {'status':'UNAVAILABLE','reason':str(exc)}


def burrows_delta(target,reference,background):
    """Independent implementation; no stylo R code copied. Comparable corpora only."""
    import statistics
    require(len(background)>=3,'at least three comparable background profiles required')
    dimensions=sorted(set(target)&set(reference)&set.intersection(*(set(x) for x in background)))
    distances=[];used=[]
    for key in dimensions:
        values=[x[key] for x in background]
        sd=statistics.pstdev(values)
        if sd:
            distances.append(abs(target[key]-reference[key])/sd);used.append(key)
    require(used,'no nonconstant comparable stylistic dimensions')
    return {'distance':statistics.mean(distances),'dimensions':used,'method':'mean absolute standardized feature distance','quality_score':None,'limitations':'Requires comparable language, genre, tokenization and sample size; not authorship probability or a ranking factor.'}
