"""Order, completeness and destination checks for proof-based books. Standard library only."""
def require(ok, error):
    if not ok:
        raise ValueError(error)

def _text(record, fields):
    for key in fields:
        require(isinstance(record.get(key), str) and record[key].strip(), 'empty ' + key)

def _steps(row, key, minimum):
    a = row.get(key)
    require(isinstance(a, (list, tuple)) and len(a) >= minimum, row['id'] + ' needs ' + key)
    require(all(isinstance(t, str) and t.strip() for t in a), 'empty reasoning step')
    require(len({t.casefold().strip() for t in a}) == len(a), row['id'] + ' repeats ' + key)

def audit(chapters, pages, foundations=(), min_problems=2):
    """Check the records in reading order. Returns counts, never a judgement of validity."""
    require(isinstance(pages, int) and pages > 0, 'invalid page count')
    known = set(foundations)
    seen = known.copy()
    numbers, proofs, tasks = [], [], []
    for c in chapters:
        _text(c, ('figure', 'alt', 'investigation'))
        n = c['number']
        require(isinstance(n, int) and n > 0 and (not numbers or n == numbers[-1]+1), 'bad chapter sequence')
        numbers.append(n)
        require(c['results'] and len(c['problems']) >= min_problems, 'incomplete chapter ' + str(n))
        for row in c['results']:
            _text(row, ('id', 'name', 'statement', 'check'))
            key = row['id']
            require(key not in seen, 'duplicate ' + key)
            require(isinstance(row['dependencies'], (tuple, list)) and set(row['dependencies']) <= known, 'missing or circular dependency for ' + key)
            _steps(row, 'steps', 2)
            p = row['page']
            require(isinstance(p,int) and 0 < p <= pages and (not proofs or p >= proofs[-1]), 'proof page ' + key)
            proofs.append(p)
            known.add(key)
            seen.add(key)
        for row in c['problems']:
            _text(row, ('id', 'prompt', 'check', 'credit'))
            key = row['id']
            require(key not in seen, 'duplicate ' + key)
            _steps(row, 'hints', 2)
            _steps(row, 'solution', 2)
            p, a = row['page'], row['answer_page']
            require(all(isinstance(j,int) for j in (p,a)) and proofs[-1] <= p < a <= pages, 'answer route ' + key)
            seen.add(key)
            tasks.append((p, a))
    require(bool(numbers) and bool(tasks), 'empty book')
    require(max(p for p,a in tasks) < min(a for p,a in tasks), 'answers interrupt student material')
    return dict(chapters=len(numbers), proofs=len(proofs), problems=len(tasks))
