"""Locate candidate uses in an actual edition. No network or automatic approval."""
import argparse, json, re, unicodedata
from pathlib import Path

def normal(text):
    return ' '.join(unicodedata.normalize('NFKC', text).casefold().split())

def pages(path):
    if path.suffix.lower()=='.pdf':
        try:
            import pymupdf
        except ImportError:
            raise SystemExit("Supply UTF-8 text with form-feed page breaks, or use PyMuPDF for PDF input.")
        with pymupdf.open(path) as pdf:
            for pg in pdf:
                yield pg.get_text()
        return
    with path.open(encoding='utf-8') as src:
        if path.suffix.lower()=='.jsonl':
            for row in src:yield json.loads(row)['text']
            return
        tail=''
        while chunk:=src.read(65536):
            *complete,tail=(tail+chunk).split('\f')
            yield from complete
        if tail:yield tail

def scan(records, source, emit=None, offset=0):
    if not isinstance(records,list) or not records or type(offset)!=int or offset<0:
        raise ValueError("Provide a nonempty list and nonnegative page offset.")
    compiled={}
    for row in records:
        name=row['id']
        if not re.fullmatch(r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*',name) or name in compiled:
            raise ValueError("Duplicate or invalid ID")
        if not isinstance(row.get('aliases'),list) or not row['aliases']:
            raise ValueError('List the observed spellings for '+name)
        alts=[]
        for s in row['aliases']:
            if not isinstance(s,str) or not normal(s):raise ValueError('Empty alias')
            value=normal(s)
            loose=row.get('substring',False)
            left=r'(?<!\w)' if not loose and value[0].isalnum() else ''
            right=r'(?!\w)' if not loose and value[-1].isalnum() else ''
            alts.append(left+re.escape(value)+right)
        compiled[name]=re.compile('|'.join(alts))
    stats={k:{'pagesWithCandidates':0,'first':None,'last':None} for k in compiled}
    unread=[]
    blank=n=0
    for n,page in enumerate(source,1):
        t=normal(page)
        p=offset+n
        if not t:
            blank+=1
            if len(unread)<10:unread.append(p)
            continue
        for k,pat in compiled.items():
            match=pat.search(t)
            if not match:continue
            item=stats[k]
            item['pagesWithCandidates']+=1
            sample={'page':p,'match':match.group(),'around':t[max(0,match.start()-40):match.end()+62]}
            if emit is not None:emit({'id':k,**sample})
            if item['first'] is None:item['first']=sample
            item['last']=p
    if not n:raise ValueError('Empty input')
    return {'pages':n,'offset':offset,'noText':blank,'firstNoText':unread,'concepts':stats,
            'status':'candidate uses only','manualChecks':['sense and homonyms','definitions and proof destinations','diagrams and outlined text','implicit steps and returns']}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('inventory',type=Path)
    p.add_argument('edition',type=Path)
    p.add_argument('--offset',type=int,default=0)
    p.add_argument('--hits',type=Path,help='New private JSONL output, one context per matching concept and page.')
    a=p.parse_args()
    inventory=json.loads(a.inventory.read_text(encoding='utf-8'))
    if a.hits:
        with a.hits.open('x',encoding='utf-8') as f:
            out=scan(inventory,pages(a.edition),lambda x:print(json.dumps(x,ensure_ascii=False),file=f),a.offset)
    else:out=scan(inventory,pages(a.edition),offset=a.offset)
    print(json.dumps(out,indent=2,ensure_ascii=False))
