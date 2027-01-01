"""Dars book renderer. Python 3.10+, stdlib. Use a new output basename."""
from html import escape as e
from pathlib import Path
from datetime import date, datetime, timezone
from zipfile import ZipFile, ZipInfo, ZIP_STORED, ZIP_DEFLATED
from xml.etree import ElementTree as XML
from urllib.parse import urlsplit
from base64 import b64encode
from hashlib import sha256
import os, re, sys, json, uuid

ROOT=Path(__file__).resolve().parent
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))  # sibling modules, wherever this is imported from
from diagrams import scene, svg
MAX_BYTES=20*1024*1024
MAX_DEPTH=100
SKILLS=('recall','explain','apply','diagnose','transfer','boundary','create','defend')
FIELDS='toc key chapter back hint solution answer trap check credit practice retry good guided reset theme larger smaller return next help'.split()
def require(ok,msg):
    if not ok: raise ValueError(msg)
def string(t):
    return isinstance(t,str) and bool(t.strip())
def uid(t):
    return bool(re.fullmatch('[a-z][a-z0-9-]{0,71}',t))
def fail(message):
    print('error: '+' '.join(str(message).split()),file=sys.stderr)
    sys.exit(2)
def usage(text):
    print('usage: '+text,file=sys.stderr)
    sys.exit(2)
def run_cli(action):
    """Report bad input, files and missing packages as one line. Programming errors still raise."""
    try:action()
    except (ValueError,OSError,ImportError) as ex:fail(ex)
def missing(package):
    return f'{package} is not installed. Run: python3 -m pip install -r "{ROOT.parent/"requirements.txt"}"'
def load(path):
    """Read one UTF-8 JSON manuscript of at most MAX_BYTES."""
    with open(path,'rb') as stream:raw=stream.read(MAX_BYTES+1)
    require(len(raw)<=MAX_BYTES,f'{path}: input is larger than {MAX_BYTES//1048576} MB')
    try:
        source=raw.decode('utf-8-sig')
        # Counted here because the parser's own limit changes with the Python version and the stack size.
        depth=0
        for mark in re.finditer(r'"(?:[^"\\]|\\.)*"|[][{}]',source):
            depth+={'[':1,'{':1,']':-1,'}':-1}.get(mark[0],0)
            if depth>MAX_DEPTH:break
        else:return json.loads(source)
    except ValueError as ex:raise ValueError(f'{path}: not valid UTF-8 JSON, {ex}') from None
    raise ValueError(f'{path}: JSON is nested too deeply')
def https_url(raw,where):
    """Accept an absolute https link without credentials. Returns it with a lower-case scheme."""
    bad=where+': use a full https:// URL without credentials'
    require(isinstance(raw,str) and not re.search(r'[\s\\<>\x00-\x1f\x7f]',raw),bad)
    try:a=urlsplit(raw);a.port
    except ValueError:raise ValueError(bad) from None
    require(a.scheme=='https' and a.hostname and '@' not in a.netloc,bad)
    return 'https'+raw[len(a.scheme):]

def picture(meta):
    require(isinstance(meta,dict) and string(meta.get("alt")),"art needs alt text")
    name=meta.get("file")
    require(isinstance(name,str) and bool(re.fullmatch(r"[a-zA-Z0-9_-]+\.(?:jpg|png)",name)),"art must be local")
    root=(ROOT.parent/'assets/art').resolve()
    pp=(root/name).resolve()
    require(pp.is_file() and pp.parent==root,"unknown illustration")
    return pp

# The manuscript contract. Every field is listed here. Anything else is an error.
def fields(x,path,required,optional=''):
    require(isinstance(x,dict),(path or 'manuscript')+': must be an object')
    required,optional=required.split(),optional.split()
    at=path+'.' if path else ''
    for k in x:require(k in required or k in optional,f'{at}{k}: unknown field')
    for k in required:require(k in x,f'{at}{k}: missing')
    return at
def plain(t,path):
    require(isinstance(t,str),path+': must be a string')
    require(not re.search('[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]',t),path+': contains a control character')
def text(t,path):
    plain(t,path);require(t.strip(),path+': must not be blank')
def array(x,path,least=1):
    require(isinstance(x,list) and len(x)>=least,f'{path}: must be a list with at least {least} item(s)')
    return enumerate(x)
def texts(x,path,least=1):
    for i,t in array(x,path,least):text(t,f'{path}[{i}]')
def whole(n,path,least):
    require(type(n) is int and n>=least,f'{path}: must be a whole number of at least {least}')
def checked_picture(meta,path):
    at=fields(meta,path,'file alt')
    for k in meta:text(meta[k],at+k)
    try:picture(meta)
    except ValueError as ex:raise ValueError(f'{path}: {ex}') from None

EXERCISE='type question hint steps trap check credit'
BLOCKS={'p':('type text',''),'h':('type text',''),'note':('type text',''),'quote':('type text',''),'equation':('type text',''),
    'turn':('type',''),'ornament':('type',''),'steps':('type items',''),'terms':('type items',''),
    'source':('type text url',''),'link':('type text to',''),'figure':('type kind alt caption','rows'),
    'task':(EXERCISE+' skill label answer','back'),'quiz':(EXERCISE+' choices correct why','back label')}
EXTRA_UI='hints focus font keyLabel more nightOff normal page prior resume returnLabel rules start'
def block(b,at,ids):
    require(isinstance(b,dict),at+': must be an object')
    require('type' in b,at+'.type: missing')
    t=b['type']
    require(isinstance(t,str) and t in BLOCKS,at+'.type: unknown block')
    pre=fields(b,at,*BLOCKS[t])
    if t in ('task','quiz'):
        for k in 'question hint trap check credit'.split():text(b[k],pre+k)
        texts(b['steps'],pre+'steps',2)
        if t=='task':
            require(b['skill'] in SKILLS,pre+'skill: must be one of '+', '.join(SKILLS))
            for k in ('label','answer'):text(b[k],pre+k)
        else:
            if 'label' in b:plain(b['label'],pre+'label')
            text(b['why'],pre+'why');texts(b['choices'],pre+'choices',2)
            require(len(set(b['choices']))==len(b['choices']),pre+'choices: must be distinct')
            require(type(b['correct']) is int and 0<=b['correct']<len(b['choices']),pre+'correct: must be a zero-based choice number')
        if 'back' in b:require(b['back'] in ids,pre+'back: unknown chapter id')
    if 'text' in b:text(b['text'],pre+'text')
    if t=='source':b['url']=https_url(b['url'],pre+'url')
    elif t=='link':require(b['to'] in ids,pre+'to: unknown chapter id')
    elif t=='figure':
        for k in ('kind','alt','caption'):text(b[k],pre+k)
        require(b['kind']=='bars' or 'rows' not in b,pre+'rows: only the bars figure takes rows')
        try:scene(b)
        except ValueError as ex:raise ValueError(f'{at}: {ex}') from None
    elif t=='steps':texts(b['items'],pre+'items')
    elif t=='terms':
        for i,pair in array(b['items'],pre+'items'):
            texts(pair,f'{pre}items[{i}]',2)
            require(len(pair)==2,f'{pre}items[{i}]: needs a term and a definition')

def valid(d):
    """Check a manuscript and return a normalised copy. All three renderers start here."""
    fields(d,'','id title subtitle author lang dir ui chapters',
        'series edition shortTitle date cover colophon preface prefaceTitle keyIntro marking credits answersPerPage')
    d=json.loads(json.dumps(d))
    for k in ('title','subtitle','author'):text(d[k],k)
    for k in 'series edition shortTitle colophon keyIntro marking credits prefaceTitle'.split():
        if k in d:plain(d[k],k)
    require(isinstance(d['id'],str) and uid(d['id']),'id: use lower-case letters, digits and hyphens, starting with a letter')
    require(d['dir'] in ['rtl','ltr'],'dir: must be ltr or rtl')
    require(isinstance(d['lang'],str) and re.fullmatch('[a-zA-Z0-9-]+',d['lang']),'lang: must be a BCP 47 tag')
    if 'date' in d:
        bad='date: must be YYYY-MM-DD, from 1980 to 2107'
        require(isinstance(d['date'],str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}',d['date']),bad)
        try:day=date.fromisoformat(d['date'])
        except ValueError:raise ValueError(bad) from None
        require(1980<=day.year<=2107,bad)
    if 'cover' in d:checked_picture(d['cover'],'cover')
    if 'preface' in d:
        require('prefaceTitle' in d,'prefaceTitle: missing')
        text(d['prefaceTitle'],'prefaceTitle');texts(d['preface'],'preface')
    if 'answersPerPage' in d:whole(d['answersPerPage'],'answersPerPage',1)
    at=fields(d['ui'],'ui',' '.join(FIELDS),EXTRA_UI)
    for k,v in d['ui'].items():text(v,at+k)
    ids=[]
    for i,c in array(d['chapters'],'chapters'):
        pre=fields(c,f'chapters[{i}]','id title kind blocks',
            'art summary shortTitle practiceTitle practiceIntro practiceNext practiceSplit newPracticePage')
        require(isinstance(c['id'],str) and uid(c['id']),pre+'id: use lower-case letters, digits and hyphens, starting with a letter')
        require(c['id'] not in ids,pre+'id: duplicate chapter id')
        ids.append(c['id'])
    total=0
    for i,c in enumerate(d['chapters']):
        at=f'chapters[{i}]'
        require(c['kind'] in ('topic','subtopic','reference'),at+'.kind: must be topic, subtopic or reference')
        text(c['title'],at+'.title')
        for k in 'summary shortTitle practiceTitle practiceIntro practiceNext'.split():
            if k in c:plain(c[k],at+'.'+k)
        if 'newPracticePage' in c:require(type(c['newPracticePage']) is bool,at+'.newPracticePage: must be true or false')
        if 'art' in c:checked_picture(c['art'],at+'.art')
        count=0;skills=set()
        for j,b in array(c['blocks'],at+'.blocks'):
            here=f'{at}.blocks[{j}]'
            block(b,here,ids)
            if b['type'] in ('task','quiz'):
                count+=1
                if b['type']=='task':skills.add(b['skill'])
            else:require(not count,here+': put exercises last')
        total+=count
        if c['kind']!='reference':require(count,at+': missing subtopic exercise')
        if 'practiceSplit' in c:
            whole(c['practiceSplit'],at+'.practiceSplit',1)
            require(c['practiceSplit']<count,at+'.practiceSplit: must be less than the number of exercises')
        if c['kind']=='subtopic':require(count>=2 and skills.intersection(SKILLS[3:]),at+': incomplete subtopic exercises')
        if c['kind']=='topic':require(set(SKILLS)<=skills,at+': missing deep exercises')
    require(total,'chapters: no exercises')
    return d
def art(kind,alt):
    return svg({'kind':kind,'alt':alt})
def groups(d):
    for ix,c in enumerate(d['chapters'],1):
        g=[x for x in c['blocks'] if x['type'] in ('quiz','task')]
        yield ix,c,[(f'{ix}.{j}',c['id']+'-'+str(j),b) for j,b in enumerate(g,1)]
def final_answer(b):
    if b['type']=='task':return b['answer']
    return b['choices'][b['correct']]+'. '+b['why']

def image_url(meta,web):
    path=picture(meta)
    if not web:return 'art/'+path.name
    mime='image/png' if path.suffix=='.png' else 'image/jpeg'
    return 'data:'+mime+';base64,'+b64encode(path.read_bytes()).decode('ascii')

def img(meta,web,cls):
    return '<img class="'+cls+'" src="'+image_url(meta,web)+'" alt="'+e(meta['alt'])+'"/>'

def nbsp(escaped):
    return re.sub(r'(\d) (cm|mL|mm|m|kg|g|L)\b',r'\1&#160;\2',escaped)
def prose(text):
    return nbsp(e(text))

def display(text,web):
    if not web:return '<p dir="ltr" class="math">'+prose(text)+'</p>'
    s=re.sub(r'(\d+)/(\d+)',r'<span class="frac"><span>\1</span><span>\2</span></span>',prose(text))
    return '<div class="math" dir="ltr" role="math" aria-label="'+e(text)+'"><span aria-hidden="true">'+s+'</span></div>'

def font_css():
    css=[]
    for family,folder,prefix,weight,style in [('Lora','lora','Lora',400,'normal'),('Lora','lora','Lora',700,'normal'),('Lora','lora','Lora',400,'italic'),('DM','dm-sans','DMSans',400,'normal'),('DM','dm-sans','DMSans',700,'normal')]:
        filename=prefix+'_'+('400Regular' if weight==400 else '700Bold')+('_Italic' if style=='italic' else '')+'.ttf'
        raw=(ROOT.parent/'assets/fonts'/folder/filename).read_bytes()
        css.append('@font-face{font-family:'+family+';font-weight:'+str(weight)+';font-style:'+style+';font-display:swap;src:url(data:font/ttf;base64,'+b64encode(raw).decode('ascii')+') format("truetype")}')
    for folder in ('lora','dm-sans'):
        lic=(ROOT.parent/'assets/fonts'/folder/'OFL.txt').read_text('utf8')
        css.append('/* '+lic.replace('*/','* /')+' */')
    return '\n'.join(css)

def index_entries(d):
    if d.get('preface'):yield 'preface','',d['prefaceTitle'],''
    for ix,c,qs in groups(d):
        yield 'c-'+c['id'],(str(ix) if c['kind']!='reference' else ''),c['title'],c.get('summary','')
    yield 'answers','',d['ui']['key'],''

def csp_hash(source):
    return "'sha256-"+b64encode(sha256(source.encode('utf-8')).digest()).decode('ascii')+"'"

def policy(style,script):
    """No network, plugins, forms or inline handlers. Only this page's own style and script run."""
    return ("default-src 'none'; script-src "+csp_hash(script)+"; style-src "+csp_hash(style)+
        "; img-src data:; font-src data:; base-uri 'none'; form-action 'none'")

def render(d,web):
    d=valid(d)
    u={k:e(v) for k,v in d['ui'].items()};cs=d['chapters']
    names={c['id']:e(c['title']) for c in cs}
    def link(ref,text,cls='back'):
        return f'<a class="{cls}" href="#{ref}">{text}</a>'
    def listing(xs,cls=''):
        return '<ol class="'+cls+'">'+''.join('<li>'+prose(x)+'</li>' for x in xs)+'</ol>'
    def foot(nextid='',n=''):
        if not web:return ''
        tail=link(nextid,u['next']+' · '+n) if nextid else ''
        return '<footer>'+link('contents',u['back'])+' '+tail+'</footer>'
    front='<div class="front" id="top">'
    if web and 'cover' in d:front+='<a class="jacket" href="#contents">'+img(d['cover'],web,'cover')+'</a>'
    front+='<div class="fronttext"><header class="titlepage"><p class="kicker">'+e(d.get('series','Dars Studio'))+'</p><h1>'+e(d['title'])+'</h1><p class="subtitle">'+e(d['subtitle'])+'</p><p class="by">'+e(d['author'])+'</p>'
    if d.get('edition'):front+='<p class="edition">'+e(d['edition'])+'</p>'
    front+='</header><nav id="contents" aria-label="'+u['toc']+'"><h2>'+u['toc']+'</h2><ol>'
    for anchor,n,name,sub in index_entries(d):
        front+='<li>'+link(anchor,('<span class="no">'+n+'</span> ' if n else '')+e(name),'index')+'</li>'
    front+='</ol></nav></div></div>'
    body='<main>'
    if d.get('preface'):
        body+='<section id="preface"><h2>'+e(d['prefaceTitle'])+'</h2>'+''.join('<p class="prose">'+prose(t)+'</p>' for t in d['preface'])+foot('c-'+cs[0]['id'],names[cs[0]['id']])+'</section>'
    answers=''
    for ix,c,qs in groups(d):
        body+=f'<section id="c-{c["id"]}">'
        if c['kind']!='reference':body+=f'<div class="kicker">{u["chapter"]} {ix}</div>'
        body+='<h2>'+names[c['id']]+'</h2>'
        if c.get('art'):body+=img(c['art'],web,'opener')
        for b in c['blocks']:
            t=b['type'];v=prose(b.get('text',''))
            if t=='p':body+=f'<p class="prose">{v}</p>'
            elif t=='h':body+=f'<h3>{v}</h3>'
            elif t in ('note','quote'):body+=f'<p class="{t}">{v}</p>'
            elif t=='equation':body+=display(b['text'],web)
            elif t=='ornament':body+='<div class="ornament" aria-hidden="true">• &#160; • &#160; •</div>'
            elif t=='link':body+=link('c-'+b['to'],v)
            elif t=='source':body+=f'<p class="source"><a href="{e(b["url"])}">{v}</a></p>'
            elif t=='steps':body+=listing(b['items'])
            elif t=='figure':body+='<figure>'+svg(b)+'<figcaption>'+prose(b['caption'])+'</figcaption></figure>'
            elif t=='terms':body+='<dl>'+''.join('<dt>'+e(x)+'</dt><dd>'+prose(y)+'</dd>' for x,y in b['items'])+'</dl>'
        if qs:
            body+='<div class="practice"><h3>'+e(c.get('practiceTitle',d['ui']['practice']))+'</h3>'
            if c.get('practiceIntro'):body+='<p>'+prose(c['practiceIntro'])+'</p>'
        for j,(code,ref,b) in enumerate(qs):
            q='q-'+ref;a='a-'+ref
            if j and j==c.get('practiceSplit'):body+='<h3>'+e(c.get('practiceNext',d['ui']['practice']))+'</h3>'
            tag=e(b.get('label',d['ui']['practice']));quiz=web and b['type']=='quiz'
            data=(f' data-correct="{b["correct"]}" data-why="{e(b["why"])}"'+''.join(f' data-{k}="{u[k]}"' for k in ['good','guided','retry'])) if quiz else ''
            body+=f'<div id="{q}" class="{"quiz" if quiz else "exercise"}"{data}><h4>{code} &#160; {tag}</h4><p>{prose(b["question"])}</p>'
            if quiz:
                body+=''.join(f'<button type="button" class="choice"><span>{chr(65+i)}.</span> {prose(x)}</button>' for i,x in enumerate(b['choices']))
                body+=f'<p role="status" aria-live="polite"></p><p class="tip" id="h-{ref}" hidden="hidden">{prose(b["hint"])}</p><div class="controls"><button class="hint" aria-controls="h-{ref}" aria-expanded="false">{u["hint"]}</button><button class="reset">{u["reset"]}</button>'+link(a,u['solution']+' '+code,'sol')+'</div>'
            else:
                if b['type']=='quiz':body+=listing(b['choices'],'choices')
                if web:body+='<details><summary>'+u['hint']+'</summary><p>'+prose(b['hint'])+'</p></details>'
                else:body+=link('h-'+ref,u['hint'])+' &#160; '
                body+=link(a,u['solution']+' '+code,'sol')
            body+='</div>'
            answers+=f'<div class="worked" id="{a}"><h3>{code} &#160; {tag}</h3><p class="question">{prose(b["question"])}</p><p class="answer"><strong>{prose(final_answer(b))}</strong></p>'+listing(b['steps'])
            for key in ('trap','check','credit'):
                answers+=f'<p class="audit"><strong>{u[key]}</strong> &#160; {prose(b[key])}</p>'
            answers+='<p class="links">'+link(q,u['return']+' '+code)
            if 'back' in b:answers+=' &#160; '+link('c-'+b['back'],u['help']+' · '+names[b['back']])
            answers+='</p></div>'
        if qs:body+='</div>'
        if ix<len(cs):body+=foot('c-'+cs[ix]['id'],names[cs[ix]['id']])
        else:body+=foot('answers',u['key'])
        body+='</section>'
    body+='<section id="answers"><h2>'+u['key']+'</h2>'
    for k in ['keyIntro','marking']:
        if d.get(k):body+='<p class="prose">'+prose(d[k])+'</p>'
    if not web:
        body+='<h3>'+u.get('hints',u['hint'])+'</h3>'
        for _,_,qs in groups(d):
            for n,ref,b in qs:
                body+='<p class="audit" id="h-'+ref+'">'+link('q-'+ref,n)+' &#160; '+prose(b['hint'])+'</p>'
    body+=answers+foot()+'</section>'
    if d.get('credits'):body+='<div class="credits">'+e(d['credits'])+'</div>'
    body+='</main>'
    if not web:return front+body
    style=font_css()+(ROOT/'theme.css').read_text(encoding='utf8')
    script=(ROOT/'reader.js').read_text(encoding='utf8')
    bar='<div class="bar">'+link('contents',u['back'])+f'<div><button id="smaller" aria-label="{u["smaller"]}">A−</button><button id="larger" aria-label="{u["larger"]}">A+</button><button id="theme" aria-pressed="false">{u["theme"]}</button></div></div>'
    return '<!doctype html><html lang="'+d['lang']+'" dir="'+d['dir']+'"><head><meta charset="utf-8"/><meta http-equiv="Content-Security-Policy" content="'+policy(style,script)+'"/><meta name="viewport" content="width=device-width,initial-scale=1"/><title>'+e(d['title'])+'</title><style>'+style+'</style></head><body>'+bar+front+body+'<script>'+script+'</script></body></html>'

def modified(d):
    """SOURCE_DATE_EPOCH, else the manuscript date, else 1980-01-01. Never the clock."""
    epoch=os.environ.get('SOURCE_DATE_EPOCH')
    if epoch:
        require(re.fullmatch('[0-9]{1,10}',epoch),'SOURCE_DATE_EPOCH must be a whole number of seconds')
        return datetime.fromtimestamp(int(epoch),timezone.utc)
    return datetime.fromisoformat(d.get('date','1980-01-01')).replace(tzinfo=timezone.utc)

def package(d,base):
    d=valid(d)
    page,book=Path(str(base)+'.html'),Path(str(base)+'.epub')
    require(not page.exists() and not book.exists(),'choose a fresh output base')
    title=e(d['title']);lang=d['lang'];uid='urn:uuid:'+str(uuid.uuid5(uuid.NAMESPACE_URL,json.dumps(d,sort_keys=True,ensure_ascii=False)))
    when=modified(d);ts=when.strftime('%Y-%m-%dT%H:%M:%SZ')
    def wrap(body):
        return f'<?xml version="1.0" encoding="utf-8"?><html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="{lang}" xml:lang="{lang}" dir="{d["dir"]}"><head><meta charset="utf-8"/><title>{title}</title><link rel="stylesheet" type="text/css" href="style.css"/></head><body>{body}</body></html>'
    nav='<nav epub:type="toc" id="toc"><h1>'+e(d['ui']['toc'])+'</h1><ol>'+''.join('<li><a href="text.xhtml#'+key+'">'+e(title_)+'</a></li>' for key,_,title_,_ in index_entries(d))+'</ol></nav>'
    files={'META-INF/container.xml':'<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/></rootfiles></container>',
      'EPUB/nav.xhtml':wrap(nav),'EPUB/text.xhtml':wrap(render(d,False)),
      'EPUB/style.css':(ROOT/'reflow.css').read_text('utf8')}
    extras='';spine='';svgs=' properties="svg"' if '<svg ' in files['EPUB/text.xhtml'] else ''
    images={}
    if 'cover'in d:
        images[d['cover']['file']]=d['cover']
        files['EPUB/cover.xhtml']=wrap('<div epub:type="cover" class="jacket">'+img(d['cover'],False,'cover')+'</div>')
        extras+='<item id="jacket" href="cover.xhtml" media-type="application/xhtml+xml"/>'
        spine='<itemref idref="jacket"/>'
    for c in d['chapters']:
        if 'art'in c:images[c['art']['file']]=c['art']
    for i,(name,mag) in enumerate(images.items()):
        prop=' properties="cover-image"' if name==d.get('cover',{}).get('file') else ''
        mime='png' if name.endswith('.png') else 'jpeg'
        extras+=f'<item id="ill{i}" href="art/{name}" media-type="image/{mime}"{prop}/>'
        files['EPUB/art/'+name]=picture(mag).read_bytes()
    files['EPUB/package.opf']=f'''<?xml version="1.0" encoding="utf-8"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="pub">
      <metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="pub">{uid}</dc:identifier><dc:title>{title}</dc:title><dc:language>{lang}</dc:language><dc:creator>{e(d["author"])}</dc:creator><meta property="dcterms:modified">{ts}</meta></metadata>
      <manifest><item id="nav" href="nav.xhtml" properties="nav" media-type="application/xhtml+xml"/><item id="book" href="text.xhtml" media-type="application/xhtml+xml"{svgs}/><item id="style" href="style.css" media-type="text/css"/>{extras}</manifest>
      <spine page-progression-direction="{d['dir']}">{spine}<itemref idref="book"/></spine></package>'''
    for name,txt in files.items():
        if name.endswith(('.xml','.opf','.xhtml')):XML.fromstring(txt)
    html=render(d,True)
    stamp=min(max(when.timetuple()[:6],(1980,1,1,0,0,0)),(2107,12,31,23,59,58))
    def member(name,kind=ZIP_DEFLATED):
        info=ZipInfo(name,date_time=stamp)
        info.compress_type=kind;info.create_system=3;info.external_attr=0o644<<16
        return info
    with ZipFile(book,'x') as z:
        z.writestr(member('mimetype',ZIP_STORED),'application/epub+zip')
        for name,txt in files.items():z.writestr(member(name),txt)
    with page.open('x',encoding='utf8',newline='\n') as stream:stream.write(html)
    print(page,book)
if __name__=='__main__':
    if len(sys.argv)!=3:usage('python3 book.py INPUT.json NEW_OUTPUT_BASE')
    run_cli(lambda:package(load(sys.argv[1]),sys.argv[2]))
