"""Checks for series editions. Works on in-memory records. No external dependencies."""
def require(ok, message):
    if not ok:
        raise ValueError(message)

def pairs(rows, label, minimum=1):
    rows=list(rows)
    require(len(rows)>=minimum,label+' needs more entries')
    for row in rows:
        require(len(row)>=2 and all(str(t or '').strip() for t in row),label+' incomplete')
    return len(rows)

def check_companion(book, chapters, terms, mixed, expected):
    """Use numbered chapter dictionaries, (term, definition, page), and keyed cumulative prompts."""
    for key in ('audience','scope','route','exit','notation','next','project'):
        require(str(book.get(key,'')).strip(),key+' is missing')
    require(len(set(book['map']))>=2,'series map needs two faces')
    for level in ('foundation','readiness'):
        pairs(book[level],level,2)
        require(all(len(r)>=3 for r in book[level]),'supply a recovery route')
    chapters=list(chapters)
    require(bool(chapters),'no teaching chapters')
    numbers=[c['number'] for c in chapters]
    require(numbers==list(range(numbers[0],numbers[0]+len(numbers))),'chapter sequence broken')
    teach=set()
    prompts=set()
    def count(rows,key,minimum):
        pairs(rows,key,minimum)
        for row in rows:
            q=' '.join(row[0].lower().split())
            require(q not in prompts,'duplicate prompt '+q)
            prompts.add(q)
    for c in chapters:
        n=str(c['number'])
        a,b=c['pages']
        require(0<a<=b<=book['pages'] and not teach.intersection(range(a,b+1)),n+' page range invalid')
        teach.update(range(a,b+1))
        require(c['visual_a'] in ('table','figure') and c['visual_b']=='figure',n+' visual types missing')
        require(c['alt_b'].strip() and c['gate'].strip() and c['recovery'].strip(),n+' missing handoff')
        count(c['routine'],n+' routine',2)
        count(c['practice'],n+' practice',2)
        count(c['fluency'],n+' fluency',2)
        require(all(len(q)>=4 for q in c['practice']),n+' needs work, trap and credit')
    terms=list(terms)
    pairs(terms,'definitions',book.get('minimum_terms',len(chapters)))
    require(len({s.casefold().strip() for s,_,_ in terms})==len(terms),'duplicate headword')
    require(all(p in teach for _,_,p in terms),'term outside chapter range')
    count(mixed,'cumulative review',2)
    require(len(prompts)==expected,'reconcile exercise count with cover')
    return dict(chapters=len(chapters),terms=len(terms),questions=len(prompts),teaching_pages=len(teach))

def check_sequence(ranges):
    """Ranges may start after a separately issued earlier book."""
    prev=None
    for lo,hi in ranges:
        require(0<lo<=hi and (prev is None or lo==prev+1),'overlap or gap in chapter numbering')
        prev=hi
    require(prev is not None,'no books')
    return prev

def check_learning_set(chapters, mixed, exit_items, words, printed, min_drills=8):
    """Validate an expanded set and return its item ledger. Checks and projects outside the ledger stay separate.
    Chapters map a chapter number to dicts with drills (prompt, key), quick, practice and stretch.
    A stretch record is (prompt, first clue, second clue). Words are (term, reading, meaning, page).
    Mixed and exit records have at least a prompt and an answer.
    """
    names=set()
    tally=dict(quick=0,practice=0,drills=0,mixed=0,exit=0)
    def add(key,rows,n):
        tally[key]+=pairs(rows,key,n)
        for row in rows:
            name=' '.join(row[0].casefold().split())
            require(name not in names, 'repeat in '+key+' '+name)
            names.add(name)
    for number,ch in chapters.items():
        add('quick',ch['quick'],2)
        add('practice',ch['practice'],2)
        add('drills',ch['drills'],min_drills)
        require(ch.get('completion'),'missing completion example')
        practice={row[0] for row in ch['practice']}
        pairs(ch['stretch'],'stretch',1)
        for prompt,first,second in ch['stretch']:
            require(prompt in practice and first.strip()!=second.strip(),'bad hint progression')
    add('mixed',mixed,2)
    add('exit',exit_items,10)
    pairs(words,'pronounced entries',1)
    require(all(len(row)==4 for row in words),'check glossary readings and destinations')
    require(tally==printed,'printed count mismatch '+str(tally))
    return sum(tally.values())
