"""Validate links between concept records, printed pages and independent reviews."""
from pathlib import Path
import sys
ROOT_DIR=str(Path(__file__).resolve().parent)
if ROOT_DIR not in sys.path:sys.path.insert(0,ROOT_DIR)
from book import https_url

ROLES = ('beginner','intermediate','advanced')
PAGES = ('history','lesson','diagram','proof','question','solution')

def need(ok,why):
    if not ok:
        raise ValueError(why)

def words(row, names):
    for k in names:
        need(isinstance(row.get(k),str) and bool(row[k].strip()), 'missing '+k)

def audit_topics(rows, chapters, pages, expected_ids=None, expected_chapters=None):
    seen,covered=set(),set()
    places={}
    chapters=set(chapters)
    need(chapters and type(pages) is int and pages>0,'bad book')
    for r in rows:
        words(r,('id','concept','context','source','url','idea','uses','alt','argument','problem'))
        need(r['id'] not in seen and r['chapter'] in chapters, 'unexpected or duplicate thread')
        seen.add(r['id'])
        covered.add(r['chapter'])
        places[r['id']]=r['chapter']
        https_url(r['url'],'check source URL '+r['id'])
        p=r['pages']
        need(all(type(p.get(k)) is int and 1<=p[k]<=pages for k in PAGES),'bad page')
        need(p['lesson']<=p['proof']<=p['question']<p['solution'],'check reading order')
        need(p['diagram']<=p['question'] and p['history']<=p['question'],'late support')
    need(chapters==covered,'chapter coverage incomplete')
    if expected_chapters is not None:
        need(expected_ids is not None and isinstance(expected_chapters,dict),'supply expected IDs and chapter mapping')
        need(set(expected_chapters)==seen,'unexpected or missing chapter assignments')
        need(all(expected_chapters[k]==places[k] for k in seen),'concept in wrong chapter')
    if expected_ids is not None:
        expected=list(expected_ids)
        need(expected and all(isinstance(k,str) and k.strip() for k in expected),'bad concept inventory')
        need(len(set(expected))==len(expected),'duplicate expected concept')
        need(seen==set(expected),'concept mismatch, missing '+str(sorted(set(expected)-seen))+' extra '+str(sorted(seen-set(expected))))
    return len(seen)

def audit_readers(rows, ids, revision):
    ids=set(ids)
    need(ids and type(revision) is int and revision>0,'empty review or bad revision')
    expected={(key,r) for key in ids for r in ROLES}
    contexts={}
    need_fix=[]
    for r in rows:
        words(r, ('context','role','understood','gap','answer','boundary','edit'))
        key=(r['id'],r['role'])
        need(key in expected,'duplicate or unassigned review')
        expected.remove(key)
        need(r['revision']==revision,'stale revision')
        need(r['verdict'] in ('READY','REVISE'),'missing verdict')
        need(contexts.setdefault(r['context'],r['role'])==r['role'],'reader identity reused across roles')
        if r['verdict']=='REVISE':
            need_fix.append(key)
    need(not expected,'reader missing')
    return need_fix
