"""Publication checks for a course with an optional arithmetic supplement.

Consumes final page IDs and actual exercise records. All dimensions are in PDF
points. A computed proof is only a sample until matched to a printer template.
"""
from fractions import Fraction
from random import Random
from math import isfinite
from pathlib import Path
import sys
ROOT_DIR=str(Path(__file__).resolve().parent)
if ROOT_DIR not in sys.path:sys.path.insert(0,ROOT_DIR)
from edition import need


def fact_sets(limit=12, seed=43):
    """Balanced shuffled rounds. Each ordered pair occurs once per operation."""
    need(type(limit) is int and 1 <= limit <= 30, 'choose an operand limit from 1 to 30')
    r=Random(seed)
    result={}
    for op in ['+', '×']:
        n=limit+1
        x=list(range(n))
        y=x[:]
        r.shuffle(x)
        r.shuffle(y)
        rounds=[]
        for k in range(n):
            pairs=[(x[i],y[(i+k)%n]) for i in range(n)]
            r.shuffle(pairs)
            rounds.append([(a,b,a+b if op=='+' else a*b) for a,b in pairs])
        r.shuffle(rounds)
        need(len({(a,b) for row in rounds for a,b,v in row})==n*n, 'missing fact')
        result[op]=rounds
    return result


def equivalents(values):
    """Produce reduced fractions and exact decimals. Reject rounded equalities."""
    def dec(x):
        n,d=x.numerator,x.denominator
        a,b=divmod(abs(n),d)
        text=('-' if n<0 else '')+str(a)
        if not b:
            return text
        text+='.'
        remainders={}
        while b:
            if b in remainders:
                i=remainders[b]
                return text+text[i:]+'…'
            need(len(remainders)<64,'long period needs separate teaching')
            remainders[b]=len(text)
            digit,b=divmod(10*b,d)
            text+=str(digit)
        return text
    for n,d in values:
        q=Fraction(n,d)
        yield str(q), dec(q), dec(q*100)+'%'


def cover_size(width,height,spine,bleed):
    """Outside spread with equal bleed along all four edges."""
    need(all(isfinite(v) and v>0 for v in (width,height,spine,bleed)), 'invalid wrap dimensions')
    return (width*2+spine+2*bleed,height+2*bleed)


def release_check(totals, core, required, optional, rows, companion_ids=None):
    """Run after check_course. Rows are (key,page,printed tier,link description).
    expected count is for labelled items alone. Drill keys are checked separately.
    """
    core=set(core)
    required=set(required)
    optional=set(optional)
    need(len(core)==totals['core'] and required<=core, 'recalculate core route')
    need(not optional.intersection(core),'optional-only page on core route')
    ids=set()
    links=set()
    for key,p,tier,alt in rows:
        need(key and key not in ids, 'missing or duplicate printed task')
        ids.add(key)
        need(tier and (tier.casefold().strip()!='core' or p in core), 'core task outside route '+key)
        need(isinstance(alt,str) and alt.strip() and alt not in links,'use distinct contextual link labels')
        links.add(alt)
    need(len(ids)==totals['labelled'], 'labelled count differs')
    if companion_ids is not None:
        actual=list(companion_ids)
        need(len(actual)==len(ids) and set(actual)==ids, 'companion out of sync')
    return len(ids)
