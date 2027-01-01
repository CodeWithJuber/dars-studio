"""Full-volume editorial checks and PDF structure for a custom ReportLab compositor.
Read references/volume.md before using. No network or external commands.
"""
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path

def need(condition, message):
    if not condition:
        raise ValueError(message)

def check_volume(meta, chapters, items, reviews):
    """Validate records from the manuscript, not a checklist filled in independently."""
    def fields(obj, names, label):
        for k in names.split():
            need(obj.get(k) and str(obj[k]).strip(), f'{label} missing {k}')
    fields(meta,'title audience edition credit mode diagnostic route glossary close','book')
    need(meta['mode'] in ('screen','print'),'choose a primary edition')
    need(chapters, 'no chapters')
    seen=set()
    for c in chapters:
        fields(c,'id goal visual alt words takeaway drills application','chapter '+str(c.get('id')))
        need(c['id'] not in seen,'duplicate chapter')
        seen.add(c['id'])
        need(len(c['drills']) >= 4 and all(x and y for x,y in c['drills']), 'include routine practice with keys')
        need(len(c['application'])==2 and all(c['application']),'include a solved application')
    queued=set()
    topic={k:0 for k in seen}
    for q in items:
        fields(q,'id chapter title level prompt hint work trap check credit',str(q.get('id')))
        need(q['id'] not in queued, 'duplicate task '+str(q['id']))
        queued.add(q['id'])
        need(q['chapter'] in seen or q.get('extra'), 'unknown chapter')
        need(q['level'] in ('core','stretch','proof'), 'missing difficulty')
        if q.get('final'):
            topic[q['chapter']]+=1
            if topic[q['chapter']]>6:
                need(q.get('optional') and q['level']!='core','mark advanced tasks optional')
    need(all(n>=8 for n in topic.values()), 'incomplete chapter set')
    covered=set()
    for r in reviews:
        fields(r,'after topics questions','mixed review')
        need(r['after'] in seen and len(set(r['topics']))>=2 and set(r['topics'])<=seen,'invalid mixed review')
        need(all(x and y for x,y in r['questions']),'missing review key')
        covered.update(r['topics'])
    if len(seen)>1:
        need(seen<=covered,'some chapters never revisited')
    return len(queued)

def check_course(chapters, items, reviews, core_pages, page_count):
    """Additional check for an arithmetic textbook. Run after pagination and check_volume.
    entry_pair holds two (prompt, key) pairs. retry mirrors drills. Pass one-based
    drill_pages and test_page. mixed_after identifies mixed items in items.
    """
    real=lambda p: isinstance(p,int) and 1<=p<=page_count
    core=set(core_pages)
    need(core and all(real(p) for p in core),'invalid core route')
    count=0
    for c in chapters:
        pairs=c['entry_pair']
        need(len(pairs)==2 and all(x and y for x,y in pairs) and pairs[0][0]!=pairs[1][0], 'entry check needs two cases')
        need(str(c.get('ready','')).strip(), 'missing readiness goal')
        a,b=c['drill_pages']
        need(all(real(p) for p in (a,b,c['test_page'])) and a<b<c['test_page'], 'practise twice before the test')
        prompts=set()
        for bank in (c['drills'],c['retry']):
            need(len(bank)>=12,'practice bank too short')
            for x,y in bank:
                key=' '.join(x.split()).casefold()
                need(key and y and key not in prompts, 'duplicate drill or missing key in chapter '+str(c['id']))
                prompts.add(key)
        count+=len(prompts)
    need(len({q['id'] for q in items})==len(items),'duplicate task id')
    for q in items:
        if q['level']!='core':
            nudge=q.get('nudge','').strip()
            need(nudge and nudge.casefold()!=q['hint'].strip().casefold(),'separate first nudge for '+q['id'])
        if q.get('depth'):
            need(q.get('optional') and q['level']!='core','label enrichment')
    for r in reviews:
        rows=r['questions']
        need(12<=len(rows)<=16 and len({x for x,y in rows})==len(rows),'mixed review size or duplicates')
        printed=[(q['prompt'],q['work']) for q in items if q.get('mixed_after')==r['after']]
        need(sorted(printed)==sorted(rows),'reconcile mixed items')
    return dict(tasks=count+len(items), labelled=len(items), drills=count, core=len(core), entry=2*len(chapters))

class Structure:
    """Mark each logical block in reading order. Draw links in annotation order."""
    def __init__(self, canvas):
        self.c=canvas
        self.pages={}
        self.stack=[]
        self.serial=0
        self.paths={}
        self.active=False

    @contextmanager
    def group(self, role):
        """Structural container. Only its leaves have marked content IDs."""
        need(not self.active and role in ('Table','TR','L','LI','Sect'), 'bad group')
        page=self.c.getPageNumber()
        parent=self.stack[-1][1] if self.stack else None
        need(role not in ('TR','LI') or parent=={'TR':'Table','LI':'L'}[role], 'wrong group parent')
        self.serial+=1
        self.stack.append((self.serial,role))
        try:
            yield
        finally:
            self.stack.pop()
            need(page==self.c.getPageNumber(),'close group before page break')

    @contextmanager
    def block(self, role='P', alt='', text='', scope=''):
        parent=self.stack[-1][1] if self.stack else None
        if role in ('TH','TD'):
            need(parent=='TR','cell outside row')
        if role in ('Lbl','LBody'):
            need(parent=='LI','list content outside item')
        need((role=='TH' and scope in ('Row','Column','Both')) or (role!='TH' and not scope), 'check header scope')
        need(not self.active,'nested blocks require separate structure handling')
        need(role in 'H1 H2 H3 H4 TH TD Lbl LBody P Caption Figure Formula Note Link Artifact'.split(),'unknown role')
        if role in ('Figure','Formula','Link'):
            need(alt.strip(),role+' needs a text alternative or link description')
        page=self.pages.setdefault(self.c.getPageNumber(),[])
        if role=='Artifact':
            self.c.addLiteral('/Artifact BMC')
        else:
            self.c.addLiteral(f'/{role} <</MCID {len(page)}>> BDC')
            self.paths[(self.c.getPageNumber(),len(page))]=(tuple(self.stack),scope)
            page.append((role,alt,text))
        self.active=True
        try:
            yield
        finally:
            self.c.addLiteral('EMC')
            self.active=False

    def finish(self, source, dest, lang='en'):
        """Attach structure after Canvas.save. Pass a different, new output path."""
        try:
            from pypdf import PdfWriter
            from pypdf.generic import (NameObject as N, DictionaryObject as D,
                NumberObject as I, TextStringObject as S, ArrayObject as A, BooleanObject as B)
        except ImportError as ex:
            requirements=Path(__file__).resolve().parent.parent/'requirements.txt'
            raise ImportError(f'pypdf is not installed. Run: python3 -m pip install -r "{requirements}"',name=ex.name) from ex
        def obj(**kw):
            return D({N('/'+k):v for k,v in kw.items()})
        def ref(**kw):
            return w._add_object(obj(**kw))
        need(Path(source).resolve()!=Path(dest).resolve(),'use separate source and destination')
        w=PdfWriter(clone_from=source)
        # Tagged PDF with document structure and structured link annotations.
        w.pdf_header="%PDF-1.7"
        need(len(w.pages)==len(self.pages),'unmarked page')
        root=ref(Type=N('/StructTreeRoot'))
        doc=ref(Type=N('/StructElem'),S=N('/Document'),P=root,K=A())
        parents={}
        cursor=len(w.pages)
        for i,pg in enumerate(w.pages):
            seq=self.pages[i+1]
            need(seq,'blank or unmarked page '+str(i+1))
            pg.update(obj(StructParents=I(i),Tabs=N('/S')))
            idx=A()
            parents[i]=idx
            links=[a for a in pg.get('/Annots',[]) if a.get_object()['/Subtype']=='/Link']
            need(len(links)==sum(r=='Link' for r,_,_ in seq),'link mismatch on '+str(i+1))
            part=ref(Type=N('/StructElem'),S=N('/Sect'),P=doc,Pg=pg.indirect_reference,K=A())
            doc.get_object()['/K'].append(part)
            containers={}
            for j,(r,alt,text) in enumerate(seq):
                parent=part
                path,scope=self.paths[(i+1,j)]
                for ident,role in path:
                    if ident not in containers:
                        group=ref(Type=N('/StructElem'),S=N('/'+role),P=parent,Pg=pg.indirect_reference,K=A())
                        parent.get_object()['/K'].append(group)
                        containers[ident]=group
                    parent=containers[ident]
                el=ref(Type=N('/StructElem'),S=N('/'+r),P=parent,Pg=pg.indirect_reference,K=I(j))
                if scope:
                    el.get_object()[N('/A')]=obj(O=N('/Table'),Scope=N('/'+scope))
                elem=el.get_object()
                if alt:
                    elem[N('/Alt')]=S(alt)
                if text:
                    elem[N('/ActualText')]=S(text)
                if r=='Link':
                    a=links.pop(0)
                    a.get_object().update(obj(StructParent=I(cursor),Contents=S(alt)))
                    parents[cursor]=el
                    cursor+=1
                    elem[N('/K')]=A([I(j),obj(Type=N('/OBJR'),Obj=a,Pg=pg.indirect_reference)])
                idx.append(el)
                parent.get_object()['/K'].append(el)
        nums=A()
        for k in sorted(parents):
            nums.extend([I(k),parents[k]])
        root.get_object().update(obj(K=doc,ParentTree=ref(Nums=nums),ParentTreeNextKey=I(cursor)))
        w.root_object.update(obj(Lang=S(lang),MarkInfo=obj(Marked=B(True)),StructTreeRoot=root))
        buf=BytesIO()
        w.write(buf)
        with open(dest,'xb') as stream:
            stream.write(buf.getvalue())
