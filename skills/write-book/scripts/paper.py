"""Compact, continuous-reading PDF by default. Pass --print for fixed 6 × 9 in pages."""
from dataclasses import dataclass
from pathlib import Path
import json,io,sys
from printbook import Print,W,H,INK,NAVY,RED,MUTED,TEAL,textblock,fm,ImageReader
from printbook import build as printed
from book import valid,picture,groups,final_answer,index_entries
from diagrams import scene

SIDE=24
WIDTH=W-2*SIDE
TOP=20
FOOT=33
BODY=13
LEAD=17.2
MAX=655    # live height in points, before a short running footer
@dataclass
class Piece:
    height:float
    before:float
    draw:object
    keep:bool=False
    cost:int=0

def pages(items):
    """Balance breaks at paragraph boundaries without splitting an illustration or exercise."""
    n=len(items)
    best=[(float('inf'),None)]*n+[(0,None)]
    for a in range(n-1,-1,-1):
        h=0
        for j in range(a,n):
            b=items[j];h+=b.height+(b.before if j>a else 0)
            if h>MAX and j>a and any(not b.keep for b in items[a:j]):break
            if j<n-1 and b.keep:continue
            score=(MAX-h)**2+best[j+1][0]+(b.cost if j<n-1 else 0)
            if score<best[a][0]:best[a]=(score,j+1)
    k=0
    while k<n:
        end=best[k][1]
        if end is None:raise ValueError('Group is too long. Split the opening or shorten a kept paragraph.')
        yield items[k:end];k=end

class Compact(Print):
    def __init__(self,d,prior,out):
        super().__init__(d,prior,out);self.buffer=[];self.real_h=H
    def jump(self,key,x,top,w,h):
        box=(x,self.real_h-top-h,x+w,self.real_h-top)
        if key.startswith('https://'):self.c.linkURL(key,box,thickness=0,relative=0)
        else:self.c.linkRect('',key,box,thickness=0,relative=0)
    def ensure(self,h):
        if self.y+h>self.real_h+.1:raise ValueError('unplanned content overflow')
    def new(self,kind='front',height=H):
        if self.page:self.c.showPage()
        self.page+=1;self.real_h=height;self.x=SIDE;self.y=TOP
        self.c.setPageSize((W,height));self.c.translate(0,height-H)
    def add(self,p,w=WIDTH,dx=0,after=0):
        h=p.wrap(w,100000)[1]
        p.drawOn(self.c,self.x+dx,H-self.y-h);self.y+=h+after
    def put(self,h,g,fn,keep=False,cost=0):
        self.buffer.append(Piece(h,g,fn,keep,cost))
    def flush(self,section):
        for group in pages(self.buffer):
            live=sum(b.height+b.before for b in group)-group[0].before
            self.new(height=TOP+live+FOOT)
            for j,p in enumerate(group):
                if j:self.y+=p.before
                start=self.y;p.draw()
                if abs(self.y-start-p.height)>.03:raise ValueError('layout drift in '+section)
            if self.y>self.real_h-FOOT+.05:raise ValueError('content overlaps footer')
            self.ink(SIDE,self.real_h-11,self.u['back'],'S',9.6,TEAL,limit=WIDTH-48)
            self.ink(SIDE+WIDTH,self.real_h-11,str(self.page),'D',10,NAVY,'right')
            self.jump('toc',SIDE-3,self.real_h-26,80,25)
        self.buffer=[]
    def para(self,t,f='L',z=BODY,ld=LEAD,ink=INK,gap=2.4,ind=0,keep=False,anchor=None,cost=0,url=None):
        p=textblock(t,f,z,ld,ink,ind);h=p.wrap(WIDTH,99999)[1]
        if h>MAX*.62 and not keep:
            pieces=p.split(WIDTH,ld*12+.01)
            if len(pieces)>1:
                for j,tiny in enumerate(pieces):self.slot(tiny,gap if not j else 0,False,anchor if not j else None,0,url)
                return
        self.slot(p,gap,keep,anchor,cost,url)
    def slot(self,p,gap,keep,anchor,cost,url):
        h=p.wrap(WIDTH,99999)[1]
        def paint():
            if anchor:self.mark(*anchor)
            if url:self.jump(url,self.x,self.y,WIDTH,h)
            self.add(p)
        self.put(h,gap,paint,keep,cost)
    def header(self,t,ref=None,z=17):
        self.para(t,'B',z,z*1.2,NAVY,12,keep=True,anchor=ref)
    def entry(self,key,num,name,desc):
        p=textblock(name,'B',13.2,16.6,NAVY);q=textblock(desc,'D',11.2,14.3,MUTED)
        h=p.wrap(WIDTH-50,9999)[1]+(q.wrap(WIDTH-50,9999)[1]+1 if desc else 0)
        def paint():
            self.jump(key,SIDE,self.y-2,WIDTH,h+4)
            self.ink(SIDE,self.y+12,num,'S',12,RED)
            self.ink(W-SIDE,self.y+12,str(self.old.get(key,'')),'S',12,RED,'right')
            self.add(p,WIDTH-50,23)
            if desc:self.y+=1;self.add(q,WIDTH-50,23)
        self.put(h,6,paint)
    def front(self):
        self.cover();d=self.doc
        self.para(d.get('series','Dars Studio').upper(),'S',10.5,13,RED,keep=True,anchor=('title',))
        self.para(d['title'],'B',23,28,NAVY,4,keep=True)
        self.para(d['subtitle'],'I',12.8,16.4,INK,3,keep=True)
        self.para('   ·   '.join(x for x in [d['author'],d.get('edition')] if x),'D',10.7,14,MUTED,4)
        self.header(self.u['toc'],('toc',self.u['toc']))
        for key,num,name,desc in index_entries(d):self.entry(key,num,name,desc)
        if d.get('preface'):
            self.header(d['prefaceTitle'],('preface',d['prefaceTitle']))
            for j,s in enumerate(d['preface']):self.para(s,ind=14 if j else 0,gap=3.5)
        self.flush('contents')
    def visual(self,b):
        w,h,_=scene(b);caption=textblock(b['caption'],'D',11.45,14.4,MUTED)
        total=h*WIDTH/w+caption.wrap(WIDTH,9999)[1]+5
        self.put(total,6,lambda:self.diagram(b,WIDTH,11.45,14.4,0,0),cost=16000)
    def opener(self,m):
        iw,ih=ImageReader(str(picture(m))).getSize()
        h=min(166,WIDTH*ih/iw)
        self.put(h,6,lambda:self.image(m,WIDTH,h),keep=True)
    def chapter(self,i,c,qs):
        if c['kind']!='reference':
            self.para(self.u['chapter'].upper()+'  '+str(i),'S',10.8,13.5,RED,keep=True)
        self.para(c['title'],'B',22,26.5,NAVY,3,keep=True,anchor=('c-'+c['id'],c['title']))
        if c.get('art'):self.opener(c['art'])
        prev=''
        for b in c['blocks']:
            v=b.get('text','');t=b['type']
            if t=='turn':continue
            if t=='p':self.para(v,gap=2.6 if prev=='p' else 6,ind=15 if prev=='p' else 0)
            elif t=='h':self.header(v)
            elif t=='figure':self.visual(b)
            elif t=='equation':self.put(55,1,lambda v=v:self.eq(v,WIDTH),keep=True)
            elif t=='ornament':self.put(18,2,self.ornament,True)
            elif t in ('note','quote'):self.para(v,'I',13,17.5,TEAL,7)
            elif t=='terms':
                for lab,body in b['items']:
                    self.para(lab,'S',12.6,15.5,RED,7,keep=True)
                    self.para(body,'L',12.55,16.55,INK,1.2)
            elif t=='steps':
                for j,item in enumerate(b['items'],1):self.para(str(j)+'.  '+item,gap=4)
            elif t in ('link','source'):self.para(v,'S',11.6,15,TEAL,5,url=b['url'] if t=='source' else 'c-'+b['to'])
            prev=t
        if qs:
            self.header(c.get('practiceTitle',self.u['practice']))
            if c.get('practiceIntro'):self.para(c['practiceIntro'],gap=5,cost=25000)
        for j,(num,key,b) in enumerate(qs):
            if j and c.get('practiceSplit')==j:self.header(c.get('practiceNext',self.u['practice']))
            self.problem(num,key,b,False)
        if len(qs)==2:
            self.para(self.u['hint'],'S',11.4,14,TEAL,8,keep=True)
            for j,(num,key,b) in enumerate(qs):self.para(num+'    '+b['hint'],'I',11.7,15.5,MUTED,2,keep=j==0)
        self.flush(c['id'])
    def ornament(self):
        self.flower(self.y+9);self.y+=18
    def problem(self,num,key,b,solution):
        first='a-' if solution else 'q-';other='q-' if solution else 'a-'
        target=other+key;lab=b.get('label',self.u['practice'])
        dest=self.u['return' if solution else 'solution']+'  '+str(self.old.get(target,''))
        def heading():
            self.mark(first+key)
            self.ink(SIDE,self.y+12,num+'   '+lab,'S',12.55,RED,limit=WIDTH-108)
            self.ink(W-SIDE,self.y+12,dest,'S',11,TEAL,'right',104)
            self.jump(target,W-SIDE-100,self.y-5,100,21);self.y+=16
        self.put(16,12 if solution else 10,heading,True)
        if solution:
            self.para(final_answer(b),'B',12.6,16.3,NAVY,3,keep=True)
            self.para(' '.join(b['steps']),'L',12.5,16.45,INK,3,keep=True)
            for tag in ['trap','check','credit']:
                self.para(self.u[tag]+'  ·  '+b[tag],'D',11.55,14.4,TEAL if tag=='check' else MUTED,2.4,keep=tag!='credit')
        else:
            self.para(b['question'],gap=3,keep=bool(b.get('choices')))
            opts=b.get('choices',[])
            for j,choice in enumerate(opts):
                self.para(chr(65+j)+'.   '+choice,'D',12.4,16,TEAL,1.6,keep=j<len(opts)-1)
    def answers(self):
        title=self.u['key'];self.header(title,('answers',title),22)
        for k in ['keyIntro','marking']:
            if self.doc.get(k):self.para(self.doc[k],gap=6)
        if any(q for _,_,q in groups(self.doc) if len(q)!=2):
            self.header(self.u.get('hints',self.u['hint']))
            for _,_,items in groups(self.doc):
                if len(items)!=2:
                    for num,_,b in items:self.para(num+'    '+b['hint'],'D',11.9,15.8,INK,3)
        for _,_,items in groups(self.doc):
            for num,key,b in items:self.problem(num,key,b,True)
        if self.doc.get('credits'):
            self.put(18,5,self.ornament,True)
            self.para(self.doc['credits'],'D',10.5,13.5,MUTED,4)
        self.flush('answers')
    def run(self):
        self.front()
        for i,c,qs in groups(self.doc):self.chapter(i,c,qs)
        self.answers();self.c.save();return self.refs

def build(d,dest,mode='compact'):
    if mode=='print':return printed(d,dest)
    if mode!='compact':raise ValueError('unknown PDF format')
    valid(d)
    if d['dir']=='rtl' or any(ord(x)>127 and ord(x) not in fm.getFont('L').face.charWidths for x in json.dumps(d,ensure_ascii=False)):
        raise ValueError('Use the reflow editions or a script-specific print compositor for this manuscript.')
    a=Compact(d,{},io.BytesIO()).run();buf=io.BytesIO();b=Compact(d,a,buf).run()
    if a!=b:raise ValueError('unstable pagination')
    with open(dest,'xb') as stream:stream.write(buf.getvalue())
    return b
if __name__=='__main__':
    if len(sys.argv) not in (3,4) or (len(sys.argv)==4 and sys.argv[3]!='--print'):
        sys.exit('python3 paper.py INPUT.json NEW_FILE.pdf [--print]')
    print(build(json.loads(Path(sys.argv[1]).read_text(encoding='utf8')),sys.argv[2],'print' if len(sys.argv)==4 else 'compact'))
