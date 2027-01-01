"""Dars book renderer. Python 3.10+, stdlib. Use a new output basename."""
from html import escape as e
from pathlib import Path
from datetime import datetime, timezone
from zipfile import ZipFile, ZIP_STORED, ZIP_DEFLATED
from xml.etree import ElementTree as XML
from urllib.parse import urlsplit
import re, sys, json, uuid

ROOT=Path(__file__).resolve().parent
SKILLS=('recall','explain','apply','diagnose','transfer','boundary','create','defend')
FIELDS='toc key chapter back hint solution answer trap check credit practice retry good guided reset theme larger smaller return next help'.split()
def require(ok,msg):
    if not ok: raise ValueError(msg)
def string(t):
    return isinstance(t,str) and bool(t.strip())
def uid(t):
    return bool(re.fullmatch('[a-z][a-z0-9-]{0,71}',t))
def picture(meta):
    require(isinstance(meta,dict) and string(meta.get("alt")),"art needs alt text")
    name=meta["file"]
    require(bool(re.fullmatch(r"[a-zA-Z0-9_-]+\.(?:jpg|png)",name)),"art must be local")
    root=(ROOT.parent/'assets/art').resolve()
    pp=(root/name).resolve()
    require(pp.is_file() and pp.parent==root,"unknown illustration")
    return pp

def valid(d):
    if 'cover' in d:picture(d['cover'])
    if 'preface' in d:
        require(string(d.get('prefaceTitle')) and isinstance(d['preface'],list) and d['preface'] and all(map(string,d['preface'])),'preface')
    if 'answersPerPage' in d:require(type(d['answersPerPage'])==int and d['answersPerPage']>0,'answers per page')
    require(all(string(x) for x in d['ui'].values()),'ui strings')
    require(uid(d['id']) and d['dir'] in ['rtl','ltr'] and re.fullmatch('[a-zA-Z0-9-]+',d['lang']),'metadata')
    for k in ['title','subtitle','author']: require(string(d[k]),k)
    for k in FIELDS: require(string(d['ui'].get(k)),k)
    ids=[c['id'] for c in d['chapters']]
    require(len(ids)==len(set(ids))>0 and all(uid(i) for i in ids),'unique chapter ids')
    total=0
    for c in d['chapters']:
        require(c['kind'] in ('topic','subtopic','reference') and string(c['title']) and c['blocks'],'chapter')
        if 'art' in c: picture(c['art'])
        end=False; skills=set()
        for b in c['blocks']:
            t=b['type']
            if t in ('task','quiz'):
                end=True;total+=1
                for k in 'question hint trap check credit'.split():require(string(b.get(k)),k)
                require(isinstance(b['steps'],list) and len(b['steps'])>=2 and all(map(string,b['steps'])),'incomplete solution')
                if t=='task':
                    require(b['skill'] in SKILLS and all(string(b.get(k)) for k in ['label','answer']),'task')
                    skills.add(b['skill'])
                else:
                    xs=b['choices']
                    require(isinstance(xs,list) and len(set(xs))==len(xs)>=2 and all(map(string,xs)) and type(b['correct']) is int and 0<=b['correct']<len(xs) and string(b['why']),'choices')
                if 'back' in b:require(b['back'] in ids,'unknown recovery path')
            else:
                require(not end,'put exercises last')
                if t in ('p','h','quote','note','source','link','equation'):require(string(b['text']),'missing body')
                if t=='source':
                    a=urlsplit(b['url']);require(a.scheme=='https' and a.hostname and not a.username and not a.password,'source URL')
                elif t=='link':require(b['to'] in ids,'link')
                elif t=='figure':
                    from diagrams import scene
                    require(string(b['alt']) and string(b['caption']),'figure')
                    scene(b)
                elif t=='steps':require(isinstance(b['items'],list) and b['items'] and all(map(string,b['items'])),'steps')
                elif t=='terms':require(b['items'] and all(len(x)==2 and all(map(string,x)) for x in b['items']),'terms')
                else:require(t in ('p','h','note','quote','equation','turn','ornament'),'unknown block')
        if c['kind']!='reference':require(end,'missing subtopic exercise')
        if 'practiceSplit' in c:require(type(c['practiceSplit'])==int and 0<c['practiceSplit']<sum(b['type'] in ('task','quiz') for b in c['blocks']),'practiceSplit')
        if c['kind']=='subtopic':require(sum(b['type'] in ('task','quiz') for b in c['blocks'])>=2 and skills.intersection(SKILLS[3:]),'incomplete subtopic exercises')
        if c['kind']=='topic':require(set(SKILLS)<=skills,'missing deep exercises')
    require(total,'no exercises')
from diagrams import svg
def art(kind,alt):
    return svg({'kind':kind,'alt':alt})
def groups(d):
    for ix,c in enumerate(d['chapters'],1):
        g=[x for x in c['blocks'] if x['type'] in ('quiz','task')]
        yield ix,c,[(f'{ix}.{j}',c['id']+'-'+str(j),b) for j,b in enumerate(g,1)]
def final_answer(b):
    if b['type']=='task':return b['answer']
    return b['choices'][b['correct']]+'. '+b['why']

from base64 import b64encode
def image_url(meta,web):
    path=picture(meta)
    if not web:return 'art/'+path.name
    mime='image/png' if path.suffix=='.png' else 'image/jpeg'
    return 'data:'+mime+';base64,'+b64encode(path.read_bytes()).decode('ascii')

def img(meta,web,cls):
    return '<img class="'+cls+'" src="'+image_url(meta,web)+'" alt="'+e(meta['alt'])+'"/>'

def prose(text):
    return re.sub(r'(\d) (cm|m|mm|kg|g|mL|L)\b',r'\1&#160;\2',e(text))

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

def render(d,web):
    valid(d)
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
    return '<!doctype html><html lang="'+d['lang']+'" dir="'+d['dir']+'"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/><title>'+e(d['title'])+'</title><style>'+style+'</style></head><body>'+bar+front+body+'<script>'+script+'</script></body></html>'

def package(d,base):
    valid(d)
    page,book=Path(str(base)+'.html'),Path(str(base)+'.epub')
    require(not page.exists() and not book.exists(),'choose a fresh output base')
    title=e(d['title']);lang=d['lang'];uid='urn:uuid:'+str(uuid.uuid5(uuid.NAMESPACE_URL,json.dumps(d,sort_keys=True,ensure_ascii=False)))
    ts=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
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
    with ZipFile(book,'x',compression=ZIP_DEFLATED) as z:
        z.writestr('mimetype','application/epub+zip',compress_type=ZIP_STORED)
        for name,txt in files.items():z.writestr(name,txt)
    with page.open('x',encoding='utf8') as stream:stream.write(html)
    print(page,book)
if __name__=='__main__':
    if len(sys.argv)!=3:sys.exit('python3 book.py INPUT.json NEW_OUTPUT_BASE')
    package(json.loads(Path(sys.argv[1]).read_text(encoding='utf8')),sys.argv[2])
