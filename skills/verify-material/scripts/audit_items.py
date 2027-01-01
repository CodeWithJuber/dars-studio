"""Reconcile an independent inventory with item-level evidence. Pure Python 3.10+."""
from collections import Counter, defaultdict, deque
import hashlib
import json
import sys
from pathlib import Path

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def text(x):
    return isinstance(x,str) and bool(x.strip())

def digest(data):
    data=json.dumps(data, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(',',':'))
    return hashlib.sha256(data.encode('utf8')).hexdigest()

def index(rows, label):
    need(isinstance(rows,list), label+' list required')
    out={}
    for item in rows:
        need(isinstance(item,dict) and text(item.get('id')), 'bad '+label+' ID')
        key=item['id']
        need(key not in out,'duplicate '+label+' ID '+key)
        out[key]=item
    return out

def freeze(expected, items, pages):
    """Page movement is a layout event. Changes in content or prerequisites invalidate evidence."""
    need(type(pages) is int and pages>=1,'bad page count')
    need(isinstance(expected,list) and expected and all(map(text,expected)) and len(set(expected))==len(expected),'supply unique expected IDs')
    rows=index(items,'item')
    need(set(expected)==set(rows),'missing or extra items '+str(sorted(set(expected)^set(rows))[:12]))
    parents=defaultdict(list)
    left={}
    for key,x in rows.items():
        need(all(text(x.get(v)) for v in ('kind','author','prompt')), 'incomplete content '+key)
        need(type(x.get('paired')) is bool,'specify pairing '+key)
        if x['paired']:
            need(text(x.get('solution')),'missing solution '+key)
        routes=x.get('pages')
        need(isinstance(routes,list) and routes and all(type(p)is int and 0<p<=pages for p in routes),'invalid page '+key)
        if x['paired']:
            need(len(routes)>=2 and routes[1]>=routes[0],'answer route '+key)
        deps=x.get('depends',[])
        need(isinstance(deps,list) and all(text(d)and d in rows for d in deps) and len(deps)==len(set(deps)),'bad prerequisite '+key)
        for d in deps:
            parents[d].append(key)
        left[key]=len(deps)
    todo=deque(k for k in rows if not left[k])
    stamps={}
    while todo:
        key=todo.popleft()
        r=rows[key]
        stamps[key]=digest([key,r['kind'],r['author'],r['paired'],r['prompt'],r.get('solution'),r.get('art',[]),[(d,stamps[d]) for d in r.get('depends',[])]])
        for p in parents[key]:
            left[p]-=1
            if left[p]==0:
                todo.append(p)
    need(len(stamps)==len(rows),'circular prerequisites')
    return stamps

def audit(expected,items,pages,receipts,previous=None):
    """A receipt records a person's or agent's verdict. The utility cannot establish its truth."""
    stamps=freeze(expected,items,pages)
    rows=index(items,'item')
    reports=index(receipts,'receipt')
    need(set(reports)<=set(stamps),'receipt outside inventory')
    decisions={};evidence=set()
    for k in expected:
        r=reports.get(k)
        if r is None:
            decisions[k]='unread'
            continue
        role=r.get('reviewer')
        verdict=r.get('status')
        note=' '.join(str(r.get('evidence','')).casefold().split())
        need(text(role) and text(r.get('evidence')) and len(note)>4, 'empty report '+k)
        need(verdict in ('ok','repair','open','rechecked'), 'unknown verdict '+k)
        if r.get('stamp')!=stamps[k]:
            decisions[k]='stale'
        elif verdict in ('repair','open'):
            decisions[k]=verdict
        elif role==rows[k]['author'] or role in rows[k].get('editors',[]) or r.get('independent') is not True:
            decisions[k]='local'
        elif note in evidence:
            decisions[k]='repeated evidence'
        elif not text(r.get('method')):
            decisions[k]='missing method'
        elif previous and previous.get(k)!=stamps[k] and verdict!='rechecked':
            decisions[k]='needs retest'
        else:
            decisions[k]=verdict
        evidence.add(note)
    return {'items':len(rows),'counts':dict(Counter(decisions.values())),'decisions':decisions,
            'record_check':'complete' if all(v in ('ok','rechecked') for v in decisions.values())else 'pending',
            'scope':'Evidence records only. Read the arguments and inspect the exported pages separately.'}

def main():
    import argparse
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('file',type=Path)
    ap.add_argument('--freeze',action='store_true')
    a=ap.parse_args()
    doc=json.loads(a.file.read_text(encoding='utf8'))
    args=[doc[k] for k in ('expected','items','pages')]
    r=freeze(*args) if a.freeze else audit(*args,doc.get('receipts',[]),doc.get('previous'))
    print(json.dumps(r,ensure_ascii=False,indent=2))
    if not a.freeze and r['record_check']!='complete':
        sys.exit(2)

if __name__=='__main__':
    main()
