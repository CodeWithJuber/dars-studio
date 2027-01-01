"""Read a Dars manuscript and paginate a 6 × 9 inch Latin-script book. Requires reportlab."""
from pathlib import Path
import json, re, io, sys, unicodedata
from html import escape
ROOT_DIR=str(Path(__file__).resolve().parent)
if ROOT_DIR not in sys.path:sys.path.insert(0,ROOT_DIR)
from book import valid,groups,picture,final_answer,nbsp,load,run_cli,usage,fail,missing,ROOT
from diagrams import scene
try:
    from reportlab.lib.colors import HexColor as col
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_LEFT,TA_CENTER
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas
    from reportlab.platypus import Paragraph
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfbase import pdfmetrics as fm
except ImportError as ex:
    if __name__=='__main__':fail(missing('reportlab'))
    raise ImportError(missing('reportlab'),name=ex.name) from ex
W,H=432,648
TEXT=328;TOP=56;END=593
INK='#202237';NAVY='#192955';RED='#A8341F';MUTED='#4F5668';TEAL='#12645E';GOLD='#ECAE3D'
face={'L':'lora/Lora_400Regular','B':'lora/Lora_700Bold','I':'lora/Lora_400Regular_Italic','D':'dm-sans/DMSans_400Regular','S':'dm-sans/DMSans_700Bold'}
_registered=False
def fonts():
    """Register the bundled faces on first use, once."""
    global _registered
    if _registered:return
    for n,f in face.items():fm.registerFont(TTFont(n,str(ROOT.parent/'assets/fonts'/(f+'.ttf'))))
    fm.registerFontFamily('L',normal='L',bold='B',italic='I',boldItalic='B')
    _registered=True
def rich(text):
    return nbsp(escape(text))
def textblock(t,face='L',z=11.8,ld=17,ink=INK,indent=0,centre=False):
    fonts()
    st=ParagraphStyle('p',fontName=face,fontSize=z,leading=ld,textColor=col(ink),alignment=TA_CENTER if centre else TA_LEFT,
                       firstLineIndent=indent,allowWidows=0,allowOrphans=0,splitLongWords=1,spaceAfter=0)
    return Paragraph(rich(t),st)
class Print:
    def __init__(self,d,prior,output):
        fonts();self.hinted=set()
        self.doc=d;self.u=d['ui'];self.old=prior;self.refs={};self.page=0;self.ch='';self.y=0;self.prev=False
        self.c=canvas.Canvas(output,pagesize=(W,H),pageCompression=1,invariant=1)
        self.c.setTitle(d['title']);self.c.setSubject(d['subtitle']);self.c.setAuthor(d['author'])
        self.c.setCreator('Dars Studio · Book Press')
    def ink(self,x,y,s,f='D',z=10,c=INK,al='left',limit=None):
        sz=fm.stringWidth(s,f,z)
        if limit and sz>limit:raise ValueError('Shorten running title or display label: '+s)
        if al=='right':x-=sz
        if al=='middle':x-=sz/2
        if x<0 or x+sz>W+.01:raise ValueError('Text outside trim: '+s)
        self.c.setFillColor(col(c));self.c.setFont(f,z);self.c.drawString(x,H-y,s)
    def rule(self,x,y,x2,y2,c=INK,t=.7):
        self.c.setStrokeColor(col(c));self.c.setLineWidth(t);self.c.line(x,H-y,x2,H-y2)
    def spot(self,x,y,r,c):
        self.c.setFillColor(col(c));self.c.circle(x,H-y,r,stroke=0,fill=1)
    def mark(self,key,title=''):
        self.c.bookmarkPage(key,fit='Fit');self.refs[key]=self.page
        if title:self.c.addOutlineEntry(title,key,level=0)
    def jump(self,key,x,top,w,h):
        box=(x,H-top-h,x+w,H-top)
        if key.startswith('https://'):self.c.linkURL(key,box,thickness=0)
        else:self.c.linkRect('',key,box,thickness=0)
    def new(self,kind='normal'):
        if self.page:
            if self.y>END+32 and self.page>1:raise ValueError('page exceeds area '+str((self.page,self.y)))
            self.c.showPage()
        self.page+=1;self.y=TOP;self.prev=False;self.x=58 if self.page%2 else 46
        if kind=='front':return
        right=self.page%2
        if kind=='normal':
            run=self.ch if right else self.doc.get('shortTitle',self.doc['title'])
            if fm.stringWidth(run,'I',9.5)>TEXT:raise ValueError('set a shortTitle')
            self.ink(self.x+TEXT/2,32,run,'I',9.5,MUTED,'middle')
        self.ink(self.x+(TEXT if right else 0),H-26,str(self.page),'D',10,NAVY,'right' if right else 'left')
        if self.page>3:
            self.jump('toc',self.x+TEXT-20 if right else self.x-3,H-40,24,24)
    def ensure(self,h):
        if self.y+h>END:self.new()
    def add(self,para,w=TEXT,dx=0,after=0):
        chunks=[para]
        while chunks:
            piece=chunks.pop(0);ht=piece.wrap(w,100000)[1]
            if self.y+ht>END:
                seg=piece.split(w,END-self.y)
                if not seg:
                    if self.y==TOP:raise ValueError('unbreakable paragraph')
                    self.new();chunks.insert(0,piece);continue
                piece=seg[0];ht=piece.wrap(w,100000)[1];chunks=seg[1:]+chunks
            piece.drawOn(self.c,self.x+dx,H-self.y-ht)
            self.y+=ht
            if chunks:self.new()
        self.y+=after
    def P(self,t,f='L',z=11.8,ld=17,ink=INK,indent=0,after=0,centre=False,w=TEXT,dx=0):
        self.add(textblock(t,f,z,ld,ink,indent,centre),w,dx,after)
    def flower(self,y):
        x=self.x+TEXT/2
        for side in [-1,1]:
            self.rule(x+side*10,y,x+side*35,y,RED,.58);self.spot(x+side*40,y,1.3,GOLD)
        path=self.c.beginPath();path.moveTo(x,H-y+6)
        for a,b in [(4,0),(0,6),(-4,0),(0,-6)]:path.lineTo(x+a,H-y-b)
        path.close();self.c.setFillColor(col(RED));self.c.drawPath(path,fill=1,stroke=0)
    def image(self,m,w,h):
        file=ImageReader(str(picture(m)));iw,ih=file.getSize()
        w=min(w,iw*h/ih);h=w*ih/iw
        self.ensure(h)
        self.c.drawImage(file,(W-w)/2,H-self.y-h,width=w,height=h,mask='auto')
        self.y+=h
    def title(self,t,z=24):
        self.P(t,'B',z,z*1.16,NAVY,after=14)
    def head(self,t):
        block=textblock(t,'B',16.6,20.5,NAVY)
        self.ensure(block.wrap(TEXT,9999)[1]+61)
        if self.y>TOP:self.y+=12
        self.add(block,after=9);self.prev=False
    def ref(self,key,t):
        block=textblock(t,'S',10.5,14,TEAL);hh=block.wrap(TEXT,9999)[1]
        self.ensure(hh+9);self.jump(key,self.x,self.y,TEXT,hh);self.add(block,after=6)
    def eq(self,t,width=TEXT):
        self.ensure(65);parts=re.split(r'(\d+/\d+)',t);data=[]
        for p in parts:
            if not p:continue
            if re.fullmatch(r'\d+/\d+',p):
                halves=p.split('/');w=max(fm.stringWidth(a,'B',15.3) for a in halves)+8;data.append((halves,w))
            else:data.append((p,fm.stringWidth(p,'B',16)))
        w=sum(s for _,s in data)
        if w>width:raise ValueError('split equation at operator')
        x=self.x+(width-w)/2;y=self.y+27
        for part,ww in data:
            if isinstance(part,list):
                self.ink(x+ww/2,y-4,part[0],'B',15.3,NAVY,'middle');self.ink(x+ww/2,y+16,part[1],'B',15.3,NAVY,'middle')
                self.rule(x+1,y,x+ww-1,y,NAVY,1)
            else:self.ink(x,y+6,part,'B',16,RED)
            x+=ww
        self.y+=55;self.prev=False
    def diagram(self,b,width=TEXT,caption_size=10.4,leading=13.6,above=9,below=15):
        w,h,sh=scene(b);k=width/w
        cap=textblock(b['caption'],'D',caption_size,leading,MUTED)
        self.ensure(h*k+cap.wrap(width,9999)[1]+above+below+6)
        self.y+=above
        for what,xx,yy,*a in sh:
            x=self.x+k*xx;y=self.y+k*yy
            if what=='text':self.ink(x,y,a[0],'S',k*a[2],a[1],'middle')
            elif what=='circle':self.spot(x,y,a[0]*k,a[1])
            elif what=='line':self.rule(x,y,self.x+a[0]*k,self.y+a[1]*k,a[2],k*a[3])
            elif what=='rect':
                self.c.setLineWidth(1.15*k);self.c.setFillColor(col(a[2]));self.c.setStrokeColor(col(a[3]));self.c.rect(x,H-y-a[1]*k,a[0]*k,a[1]*k,fill=1,stroke=1)
        self.y+=h*k+5;self.add(cap,width,after=below);self.prev=False
    def cover(self):
        d=self.doc;self.new('front');self.mark('cover',d['title'])
        if d.get('cover'):
            obj=ImageReader(str(picture(d['cover'])));iw,ih=obj.getSize()
            if abs(iw/ih-W/H)>.02:raise ValueError('use 2:3 portrait cover')
            self.c.drawImage(obj,0,0,W,H)
        else:
            self.c.setFillColor(col(NAVY));self.c.rect(0,0,W,H,fill=1,stroke=0);self.y=152
            self.P(d['title'],'B',33,39,'#fff9df',after=25,centre=True);self.P(d['subtitle'],'I',15,20,'#fff9df',centre=True)
            self.flower(414);self.Pbottom(d['author'],510,'B',15,'#fff9df')
    def front(self):
        self.cover();d=self.doc
        self.new('front');self.mark('title')
        self.Pbottom(d.get('series','Dars Studio').upper(),75,'S',10,RED);self.y=166
        self.P(d['title'],'B',31,36,NAVY,centre=True,after=19)
        self.P(d['subtitle'],'I',14,20,INK,centre=True,w=TEXT-55,dx=27.5)
        self.flower(max(340,self.y+21))
        self.Pbottom(d['author'],415,'B',15,NAVY)
        self.Pbottom(d.get('edition','Dars Studio'),571,'D',10,MUTED)
        self.new('front');self.mark('toc',self.u['toc']);self.y=76
        self.title(self.u['toc'],26);self.y+=15
        items=[]
        if d.get('preface'):items.append(('','preface',d['prefaceTitle'],''))
        items.extend([(str(i) if c['kind']!='reference' else '', 'c-'+c['id'],c['title'],c.get('summary','')) for i,c,_ in groups(d)])
        items.append(('','answers',self.u['key'],''))
        for n,key,title,sub in items:
            name=textblock(title,'B',13.3,17,NAVY)
            desc=textblock(sub,'D',10.5,14,MUTED)
            ht=name.wrap(TEXT-60,9999)[1]+(desc.wrap(TEXT-60,9999)[1]+4 if sub else 0)+20
            self.ensure(ht);yt=self.y
            self.ink(self.x,yt+13,n,'S',12,RED)
            self.ink(self.x+TEXT,yt+13,str(self.old.get(key,'')),'S',12,RED,'right')
            self.add(name,TEXT-60,27,4)
            if sub:self.add(desc,TEXT-60,27)
            self.jump(key,self.x,yt,TEXT,self.y-yt+4);self.y+=16
        if d.get('preface'):
            self.new('opener');self.mark('preface',d['prefaceTitle']);self.title(d['prefaceTitle'])
            for i,t in enumerate(d['preface']):self.P(t,indent=15 if i else 0,after=6)
            self.y+=15;self.ensure(20);self.flower(self.y)
    def Pbottom(self,t,y,f,z,c):self.ink(self.x+TEXT/2,y,t,f,z,c,'middle',TEXT)
    def section(self,i,c):
        self.ch=c.get('shortTitle',c['title']);self.new('opener');self.mark('c-'+c['id'],c['title'])
        self.prev=False
        if c['kind']!='reference':
            self.P(self.u['chapter'].upper()+'  '+str(i),'S',10.6,13,RED,after=7)
        self.title(c['title'],22 if len(c['title'])>25 else 24)
        if c.get('art'):self.image(c['art'],TEXT+8,175);self.y+=17
        for b in c['blocks']:
            t=b['type'];v=b.get('text','')
            if t in ['quiz','task']:continue
            if t=='p':
                self.P(v,indent=15 if self.prev else 0,after=3.1);self.prev=True
            elif t=='turn':
                if self.y>TOP:self.new()
                self.prev=False
            elif t=='h':self.head(v)
            elif t=='equation':self.eq(v)
            elif t=='figure':self.diagram(b)
            elif t=='ornament':self.ensure(42);self.flower(self.y+20);self.y+=41;self.prev=False
            elif t in ('note','quote'):
                self.ensure(48);self.y+=8;self.P(v,'I',12.4,17.7,TEAL,after=14,w=TEXT-24,dx=12);self.prev=False
            elif t=='terms':
                for lab,body in b['items']:
                    self.ensure(52);self.P(lab,'S',11.2,14,RED,after=1);self.P(body,'L',10.8,14.6,after=8)
            elif t=='steps':
                for j,item in enumerate(b['items'],1):self.P(str(j)+'.  '+item,after=5)
            elif t in ['source','link']:self.ref(b['url'] if t=='source' else 'c-'+b['to'],v)
    def practice(self,c,qs):
        if not qs:return
        if c.get('newPracticePage'):self.new()
        self.head(c.get('practiceTitle',self.u['practice']))
        if c.get('practiceIntro'):self.P(c['practiceIntro'],after=12)
        for j,(num,key,b) in enumerate(qs):
            if j>0 and j==c.get('practiceSplit'):
                self.new();self.head(c.get('practiceNext',self.u['practice']))
            q=textblock(b['question'],'L',11.55,16.35)
            opts=[textblock(chr(65+n)+'.  '+v,'D',11.2,16.4,TEAL) for n,v in enumerate(b.get('choices',[]))]
            need=q.wrap(TEXT,9999)[1]+sum(o.wrap(TEXT-15,9999)[1] for o in opts)+54
            self.ensure(min(need,END-TOP));self.mark('q-'+key);self.y+=9
            lab=b.get('label',self.u['practice']);ans='a-'+key
            dest,room=self.corner(self.u['solution']+'   '+str(self.old.get(ans,'')),72)
            self.ink(self.x,self.y+10.5,num+'    '+lab,'S',11.5,RED,'left',TEXT-room)
            self.ink(self.x+TEXT,self.y+10.5,dest,'S',9.6,TEAL,'right',room)
            self.jump(ans,self.x+TEXT-room-3,self.y-5,room+3,23);self.y+=18
            self.add(q,after=5)
            for o in opts:self.add(o,TEXT-15,15,after=1.2)
            self.y+=8
        if len(qs)==2 and self.y<END-63:
            self.hinted.add(c['id'])
            self.y+=3;self.P(self.u['hint'],'S',10,13,TEAL,after=3)
            for num,_,b in qs:self.P(num+'   '+b['hint'],'I',10.7,14.2,MUTED,after=2)
    def corner(self,label,room):
        """A page reference at the right edge keeps its usual column and widens for longer page numbers."""
        return label,max(room,fm.stringWidth(label,'S',9.6))
    def answers(self):
        self.ch=self.u['key'];self.new('opener');self.mark('answers',self.ch)
        self.title(self.ch)
        intro=self.doc.get('keyIntro')
        if intro:self.P(intro,after=16)
        if self.doc.get('marking'):self.P(self.doc['marking'],after=12)
        pending=[(num,b) for _,c,items in groups(self.doc) if c['id'] not in self.hinted for num,_,b in items]
        if intro or pending:
            self.head(self.u.get('hints',self.u['hint']))
            for num,b in pending:
                self.ensure(32);self.P(num+'   '+b['hint'],'D',10.4,13.8,after=4)
        if intro:self.new()
        count=0
        for i,c,qs in groups(self.doc):
            for num,key,b in qs:
                if count and self.doc.get('answersPerPage') and count%self.doc['answersPerPage']==0:self.new()
                count+=1
                fields=[(self.u['trap'],b['trap']),(self.u['check'],b['check']),(self.u['credit'],b['credit'])]
                label=b.get('label',self.u['practice'])
                lead=textblock(final_answer(b),'B',11.8,16.6,NAVY)
                steps=textblock(' '.join(b['steps']),'L',11.6,16.5)
                notes=[textblock(l+'   ·   '+v,'D',10.5,14.3,TEAL if a==1 else MUTED) for a,(l,v) in enumerate(fields)]
                height=sum(t.wrap(TEXT,9999)[1] for t in [lead,steps]+notes)+64
                self.ensure(min(height,END-TOP));self.mark('a-'+key);yt=self.y
                dest,room=self.corner(self.u['return']+'   '+str(self.old.get('q-'+key,'')),97)
                self.ink(self.x,yt+12,num+'    '+label,'S',12,RED,'left',TEXT-room-3)
                self.ink(self.x+TEXT,yt+12,dest,'S',9.6,TEAL,'right',room)
                self.jump('q-'+key,self.x+TEXT-room-3,yt-4,room+3,24);self.y+=21
                self.add(lead,after=5);self.add(steps,after=7)
                for t in notes:self.add(t,after=3)
                self.y+=23
        if self.doc.get('credits'):
            self.ensure(72);self.flower(self.y+10);self.y+=24
            self.P(self.doc['credits'],'D',9.2,12.3,MUTED,centre=True)
    def run(self):
        self.front()
        for i,c,qs in groups(self.doc):self.section(i,c);self.practice(c,qs)
        self.answers();self.c.save();return self.refs
def printable(d):
    """The shared gate of both PDF compositors: the common contract, then the script limit."""
    d=valid(d);fonts()
    if d['dir']=='rtl' or any(ord(x)>127 and ord(x) not in fm.getFont('L').face.charWidths for x in json.dumps(d,ensure_ascii=False)):
        raise ValueError('Use the reflow editions or a script-specific print compositor for this manuscript.')
    return d
def build(d,dest):
    d=printable(d)
    a=Print(d,{},io.BytesIO()).run();buf=io.BytesIO();b=Print(d,a,buf).run()
    if a!=b:raise ValueError('unstable pagination')
    with open(dest,'xb') as stream:stream.write(buf.getvalue())
    return b
if __name__=='__main__':
    if len(sys.argv)!=3:usage('python3 printbook.py INPUT.json NEW_FILE.pdf')
    run_cli(lambda:print(build(load(sys.argv[1]),sys.argv[2])))
