"""Find candidate lost powers and detect broken literal math after composition."""
import re, unicodedata
from collections import Counter

# Preserve superscripts, subscripts, decimal points, signs and inequality direction.
# NFKC would turn mathematical superscript two into an ordinary 2.
def compact(x):
    return ''.join(unicodedata.normalize('NFC',x).split())

def compare(source,rendered):
    """Check all supplied literal spans per page. Inspect rendered figures separately."""
    if not source or set(source)!=set(rendered):
        raise ValueError('page sets differ or are empty')
    differences=[]
    for p,spans in source.items():
        if not isinstance(spans,list) or not spans or not all(isinstance(s,str) and compact(s) for s in spans):
            raise ValueError('supply nonempty text spans for each page')
        flat=compact(rendered[p])
        for s,n in Counter(map(compact,spans)).items():
            if flat.count(s)<n:
                differences.append((p,s[:110],n,flat.count(s)))
    return differences

_PATTERNS = [
    ('detached exponent',r'(?:\d+|\)|[A-Za-z]?e)\s+(?:−|-)?[njktm](?:\s*[+−-]\s*\d+)?(?=[.,\s)]|$)'),
    ('detached numeral',r'(?:\)|\b[a-z]e?)\s+[−-]?[1-9]\d*(?=[.,\s)]|$)'),
    ('division scope',r'[0-9a-zA-Z)]\s*/\s*[0-9a-zA-Z]+[a-zA-Z]\b'),
    ('ambiguous grouping',r'\b(?:sum|difference|product|plus|minus)\b.{0,55}\b(?:divided by|over)\b'),
    ('lost character',r'[\uFFFD\u0000\u25A1]'),
]
def watch(text):
    """Candidate spans for a human or model. Units and ordinary prose can trigger matches."""
    return [(key,m.start(),m.group()) for key,pattern in _PATTERNS for m in re.finditer(pattern,text)]

def pairing(question, answer, hint=''):
    """Look for procedural reminders labelled as worked answers. Always inspect the steps."""
    if not isinstance(question,str) or not question.strip():
        return ['empty question']
    if not isinstance(answer,str) or not answer.strip():
        return ['empty answer']
    notices=[]
    normalized=lambda s:compact(s).casefold()
    if normalized(answer)==normalized(question):
        notices.append('repeats prompt')
    if hint and normalized(hint)==normalized(answer):
        notices.append('repeats hint')
    if re.search(r'\b(?:retry|try again|have another go|revisit the lesson|before retrying)\b',answer,re.I):
        notices.append('check for a missing answer after coaching')
    if re.search(r'\b(?:explain|why|prove|justify|show that)\b',question,re.I) and len(answer.split())<4:
        notices.append('check for a missing reason')
    return notices


def reconcile(prompts, answers):
    """Join question and solution records without relying on sort order.

    Both streams use (section, printed label, page, text). Align split parts before
    the call, keeping the first page and all the text. Allows a separate key.
    """
    def collect(rows):
        d={}
        for chapter,label,p,text in rows:
            if not all(isinstance(x,str)and x.strip() for x in (chapter,label,text)) or type(p)is not int or p<1:
                raise ValueError('invalid task or page')
            key=chapter.strip(),label.strip()
            if key in d:
                raise ValueError('duplicate task '+str(key))
            d[key]=p,text
        return d
    q=collect(prompts)
    a=collect(answers)
    if not q or set(q)!=set(a):
        raise ValueError('unpaired questions or answers '+str(sorted(set(q)^set(a))[:12]))
    return [(key,q[key][0],a[key][0],pairing(q[key][1],a[key][1])) for key in q]


def recurring(joins, family, threshold=3):
    """When a slot repeatedly contains coaching text, inspect every sibling in that slot."""
    from collections import defaultdict
    if type(threshold) is not int or threshold<2:
        raise ValueError('use at least two sections')
    groups=defaultdict(set)
    for (section,label),_,_,flags in joins:
        if flags:
            groups[family(section),label].add(section)
    return [(section,label) for (section,label),_,_,_ in joins
            if len(groups[family(section),label])>=threshold]


def check_boundaries(answers, minimum=14):
    """Find long shared runs across adjacent answer blocks in reading order."""
    if type(minimum) is not int or minimum<4:
        raise ValueError('use a window of at least four words')
    last=None
    previous=set()
    hits=[]
    for label,answer in answers:
        words=answer.casefold().split()
        windows={tuple(words[i:i+minimum]) for i in range(len(words)-minimum+1)}
        shared=previous & windows
        if shared:
            hits.append((last,label,' '.join(min(shared))))
        previous=windows
        last=label
    return hits
