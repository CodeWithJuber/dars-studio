"""book.py: the manuscript contract, HTML, EPUB and the command line. Standard library only."""
import base64, copy, hashlib, json, os, posixpath, re, subprocess, sys, tempfile, unittest, zipfile
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock
from xml.etree import ElementTree as XML

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import book

REFERENCES=HERE.parent/'references'
def source(name):
    return json.loads((REFERENCES/(name+'.json')).read_text('utf8'))
def run(script,*args,cwd,**env):
    return subprocess.run([sys.executable,'-B',str(HERE/script),*map(str,args)],cwd=cwd,capture_output=True,text=True,
        env={**os.environ,**env})

class Page(HTMLParser):
    def __init__(self,text):
        super().__init__();self.tags=[];self.ids=[];self.hrefs=[];self.data={};self.open=None
        self.feed(text)
    def handle_starttag(self,tag,attrs):
        a=dict(attrs);self.tags.append((tag,a));self.open=tag
        if 'id' in a:self.ids.append(a['id'])
        if 'href' in a:self.hrefs.append(a['href'])
    def handle_data(self,data):
        if self.open in ('title','script','style') and not (self.open=='title' and any(t=='svg' for t,a in self.tags)):self.data[self.open]=self.data.get(self.open,'')+data
    def handle_endtag(self,tag):
        self.open=None

class Contract(unittest.TestCase):
    def setUp(self):
        self.d=source('example')
    def refuses(self,message,d=None):
        with self.assertRaises(ValueError) as caught:book.valid(self.d if d is None else d)
        self.assertIn(message,str(caught.exception))
    def find(self,kind):
        for i,c in enumerate(self.d['chapters']):
            for j,b in enumerate(c['blocks']):
                if b['type']==kind:return b,f'chapters[{i}].blocks[{j}]'
        self.fail('the example has no '+kind)
    def test_examples_pass_and_are_not_mutated(self):
        for name in ('example','writing'):
            d=source(name);before=copy.deepcopy(d)
            self.assertEqual(book.valid(d),before)
            self.assertEqual(d,before)
    def test_missing_fields_are_named(self):
        for key in ('id','title','subtitle','author','lang','dir','ui','chapters'):
            d=source('example');del d[key]
            self.refuses(key+': missing',d)
        del self.d['ui']['toc'];self.refuses('ui.toc: missing')
    def test_every_required_block_field(self):
        seen=set()
        for name in ('example','writing'):
            for i,c in enumerate(source(name)['chapters']):
                for j,b in enumerate(c['blocks']):
                    for key in book.BLOCKS[b['type']][0].split():
                        if (b['type'],key) in seen:continue
                        seen.add((b['type'],key))
                        d=source(name);del d['chapters'][i]['blocks'][j][key]
                        self.refuses(f'chapters[{i}].blocks[{j}].{key}: missing',d)
        self.assertIn(('quiz','correct'),seen)
    def test_chapter_fields(self):
        for key in ('id','title','kind','blocks'):
            d=source('example');del d['chapters'][1][key]
            self.refuses(f'chapters[1].{key}: missing',d)
    def test_unknown_fields(self):
        self.d['autor']='x';self.refuses('autor: unknown field')
        self.d=source('example');self.d['ui']['tco']='x';self.refuses('ui.tco: unknown field')
        self.d=source('example');self.d['chapters'][0]['sumary']='x';self.refuses('chapters[0].sumary: unknown field')
        self.d=source('example');self.d['cover']['path']='x';self.refuses('cover.path: unknown field')
        self.d=source('example');b,at=self.find('task');b['hnit']='x';self.refuses(at+'.hnit: unknown field')
        self.d=source('example');b,at=self.find('turn');b['text']='x';self.refuses(at+'.text: unknown field')
    def test_wrong_types(self):
        for path,value in [('title',3),('ui',[]),('chapters',{}),('lang',None),('answersPerPage',True),('series',[]),('preface','x')]:
            d=source('example');d[path]=value
            self.refuses(path,d)
        self.d['chapters'][0]='x';self.refuses('chapters[0]: must be an object')
        self.d=source('example');self.d['chapters'][0]['blocks'][0]=5;self.refuses('chapters[0].blocks[0]: must be an object')
        for kind,key,value in [('quiz','correct','1'),('quiz','correct',9),('quiz','choices','abc'),('task','steps','ab'),
                ('task','skill','sing'),('terms','items',[['a']]),('figure','kind',[]),('source','url',7),('task','back','nowhere'),('p','text','a\x00b')]:
            self.d=source('example');b,at=self.find(kind);b[key]=value
            self.refuses(at+'.'+key)
        self.refuses('manuscript: must be an object',[])
    def test_exercise_rules_still_hold(self):
        self.d['chapters'][0]['blocks'].append({'type':'p','text':'late'});self.refuses('put exercises last')
    def test_date(self):
        self.d['date']='2026-05-04';book.valid(self.d)
        for bad in ('04-05-2026','2026-13-01','1901-01-01',2026):
            self.d['date']=bad;self.refuses('date:')
    def test_url_policy(self):
        b,at=self.find('source')
        for bad in ('http://example.org/a','javascript:alert(1)','data:text/html,x','https://user:' + 'pw@example.org/',
                'https://user@example.org/','https://@example.org/','https:///path','//example.org','https://exa mple.org',
                'https://example.org:port/','java\tscript:alert(1)','https://[bad/'):
            b['url']=bad;self.refuses(at+'.url')
        b['url']='HTTPS://example.org/a?b=1#c'
        d=book.valid(self.d)
        self.assertIn('https://example.org/a?b=1#c',[x.get('url') for c in d['chapters'] for x in c['blocks']])
        self.assertIn('href="https://example.org/a?b=1#c"',book.render(self.d,True))

class Input(unittest.TestCase):
    def test_limit_and_decoding(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'in.json'
            path.write_bytes(b'{}'+b' '*(book.MAX_BYTES-2));self.assertEqual(book.load(path),{})
            # Brackets inside text do not count, and the limit itself is allowed.
            path.write_bytes(json.dumps({'a':'\\"'+'['*500}).encode());self.assertEqual(book.load(path),{'a':'\\"'+'['*500})
            path.write_bytes(b'['*book.MAX_DEPTH+b']'*book.MAX_DEPTH);self.assertEqual(len(book.load(path)),1)
            for raw,message in [(b' '*(book.MAX_BYTES+1),'larger than 20 MB'),(b'{"a":','not valid UTF-8 JSON'),
                    (b'\xff\xfe{','not valid UTF-8 JSON'),(b'['*100000,'nested too deeply'),
                    (b'['*(book.MAX_DEPTH+1)+b']'*(book.MAX_DEPTH+1),'nested too deeply')]:
                path.write_bytes(raw)
                with self.assertRaisesRegex(ValueError,message):book.load(path)

class Web(unittest.TestCase):
    def test_reference_books(self):
        for name in ('example','writing'):
            d=source(name);text=book.render(d,True);page=Page(text)
            self.assertEqual(page.data['title'],d['title'])
            self.assertEqual(len(page.ids),len(set(page.ids)))
            internal=[h[1:] for h in page.hrefs if h.startswith('#')]
            self.assertTrue(internal)
            self.assertEqual(set(internal)-set(page.ids),set())
            self.assertTrue(all(h.startswith(('#','https://')) for h in page.hrefs))
    def test_policy_hashes_match_the_embedded_code(self):
        page=Page(book.render(source('writing'),True))
        csp=[a['content'] for t,a in page.tags if a.get('http-equiv')=='Content-Security-Policy']
        self.assertEqual(len(csp),1)
        rules=dict((r.split()[0],r.split()[1:]) for r in csp[0].split(';'))
        self.assertEqual(rules['default-src'],["'none'"])
        self.assertNotIn('unsafe',csp[0])
        for tag in ('script','style'):
            digest=base64.b64encode(hashlib.sha256(page.data[tag].encode()).digest()).decode()
            self.assertEqual(rules[tag+'-src'],[f"'sha256-{digest}'"])
        names={k for t,a in page.tags for k in a}
        self.assertFalse([k for k in names if k.startswith('on') or k=='style'])
    def test_script_injection_is_escaped(self):
        d=source('writing');evil='</title><script>alert("x")</script><img src=x onerror=y>'
        d['title']=d['author']=d['ui']['toc']=d['chapters'][0]['title']=evil
        for b in d['chapters'][0]['blocks']:
            for key in ('text','question','hint','label'):
                if key in b:b[key]=evil
        page=Page(book.render(d,True))
        self.assertEqual([t for t,a in page.tags].count('script'),1)
        self.assertNotIn('img',[t for t,a in page.tags])
        self.assertEqual(page.data['title'],evil)

class Epub(unittest.TestCase):
    NS={'c':'urn:oasis:names:tc:opendocument:xmlns:container','o':'http://www.idpf.org/2007/opf'}
    def build(self,tmp,d,base,**env):
        with mock.patch.dict(os.environ,env), mock.patch('builtins.print'):
            book.package(d,Path(tmp)/base)
        return Path(tmp)/(base+'.epub'),Path(tmp)/(base+'.html')
    def check(self,path):
        with zipfile.ZipFile(path) as z:
            first=z.infolist()[0]
            self.assertEqual((first.filename,first.compress_type,z.read(first)),('mimetype',zipfile.ZIP_STORED,b'application/epub+zip'))
            self.assertIsNone(z.testzip())
            root=XML.fromstring(z.read('META-INF/container.xml')).find('.//c:rootfile',self.NS).get('full-path')
            opf=XML.fromstring(z.read(root));base=posixpath.dirname(root)
            hrefs=[i.get('href') for i in opf.findall('.//o:manifest/o:item',self.NS)]
            names=set(z.namelist())
            self.assertEqual({posixpath.join(base,h) for h in hrefs},names-{'mimetype','META-INF/container.xml',root})
            ids={i.get('id') for i in opf.findall('.//o:manifest/o:item',self.NS)}
            self.assertTrue({i.get('idref') for i in opf.findall('.//o:spine/o:itemref',self.NS)}<=ids)
            docs={n:XML.fromstring(z.read(n)) for n in names if n.endswith('.xhtml')}
            anchors={n:{x.get('id') for x in doc.iter() if x.get('id')} for n,doc in docs.items()}
            links=0
            for name,doc in docs.items():
                for node in doc.iter():
                    for ref in (node.get('href'),node.get('src')):
                        if not ref or ref.startswith('https://'):continue
                        target,_,part=ref.partition('#')
                        target=posixpath.join(posixpath.dirname(name),target) if target else name
                        self.assertIn(target,names,ref)
                        if part:self.assertIn(part,anchors[target],ref);links+=1
            self.assertGreater(links,0)
            return opf
    def test_reference_books(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ('example','writing'):
                epub,page=self.build(tmp,source(name),name)
                opf=self.check(epub)
                self.assertEqual(opf.find('.//{http://purl.org/dc/elements/1.1/}title').text,source(name)['title'])
                self.assertIn(b'<!doctype html>',page.read_bytes()[:20])
    def stamp(self,epub):
        with zipfile.ZipFile(epub) as z:
            text=z.read('EPUB/package.opf').decode()
        return re.search('dcterms:modified">([^<]+)<',text)[1]
    def test_same_source_same_bytes(self):
        d=source('writing')
        with tempfile.TemporaryDirectory() as tmp:
            a=self.build(tmp,d,'a',SOURCE_DATE_EPOCH='')
            with mock.patch('time.time',return_value=2_000_000_000):b=self.build(tmp,d,'b',SOURCE_DATE_EPOCH='')
            self.assertEqual([p.read_bytes() for p in a],[p.read_bytes() for p in b])
            self.assertEqual(self.stamp(a[0]),'1980-01-01T00:00:00Z')
            dated={**d,'date':'2026-05-04'}
            self.assertEqual(self.stamp(self.build(tmp,dated,'c',SOURCE_DATE_EPOCH='')[0]),'2026-05-04T00:00:00Z')
            self.assertEqual(self.stamp(self.build(tmp,dated,'e',SOURCE_DATE_EPOCH='86400')[0]),'1970-01-02T00:00:00Z')
            with self.assertRaisesRegex(ValueError,'SOURCE_DATE_EPOCH'):self.build(tmp,d,'f',SOURCE_DATE_EPOCH='soon')
            self.assertFalse((Path(tmp)/'f.epub').exists())
    def test_refuses_existing_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp)/'x.html').write_text('mine')
            with self.assertRaisesRegex(ValueError,'fresh output base'):self.build(tmp,source('writing'),'x')
            self.assertEqual((Path(tmp)/'x.html').read_text(),'mine')
            self.assertFalse((Path(tmp)/'x.epub').exists())

class CommandLine(unittest.TestCase):
    def test_documented_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=run('book.py',REFERENCES/'writing.json','copy',cwd=tmp)
            self.assertEqual((out.returncode,out.stderr),(0,''))
            self.assertTrue((Path(tmp)/'copy.epub').is_file() and (Path(tmp)/'copy.html').is_file())
    def test_usage_and_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=run('book.py',cwd=tmp)
            self.assertEqual((out.returncode,out.stderr.startswith('usage: python3 book.py')),(2,True))
            d=source('writing');del d['ui']['toc']
            (Path(tmp)/'bad.json').write_text(json.dumps(d))
            (Path(tmp)/'broken.json').write_text('{')
            (Path(tmp)/'list.json').write_text('[]')
            for name,message in [('bad.json','ui.toc: missing'),('broken.json','not valid UTF-8 JSON'),
                    ('list.json','must be an object'),('absent.json','absent.json'),('.','error:')]:
                out=run('book.py',name,'out',cwd=tmp)
                self.assertEqual(out.returncode,2,out.stderr)
                self.assertTrue(out.stderr.startswith('error: ') and out.stderr.count('\n')==1,out.stderr)
                self.assertIn(message,out.stderr)
            out=run('book.py',REFERENCES/'writing.json','no/such/dir/x',cwd=tmp)
            self.assertEqual((out.returncode,out.stderr.startswith('error: ')),(2,True))
    def test_imports_from_elsewhere(self):
        code=('import importlib.util,sys\n'
              'for name in ("publishing","concept_check","diagrams","book"):\n'
              '    spec=importlib.util.spec_from_file_location("loaded_"+name,sys.argv[1]+"/"+name+".py")\n'
              '    spec.loader.exec_module(importlib.util.module_from_spec(spec))\n'
              'sys.path.insert(0,sys.argv[2])\n'
              'import scripts.book,scripts.publishing,scripts.concept_check\n')
        with tempfile.TemporaryDirectory() as tmp:
            out=subprocess.run([sys.executable,'-B','-c',code,str(HERE),str(HERE.parent)],cwd=tmp,capture_output=True,text=True)
            self.assertEqual(out.returncode,0,out.stderr)

if __name__=='__main__':
    unittest.main()
