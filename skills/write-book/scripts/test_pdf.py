"""paper.py and printbook.py. Real renders need ReportLab, and pypdf to read them back."""
import json, os, subprocess, sys, tempfile, unittest
from importlib.util import find_spec
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
REFERENCES=HERE.parent/'references'
REPORTLAB=find_spec('reportlab') is not None
PYPDF=find_spec('pypdf') is not None
def source(name):
    return json.loads((REFERENCES/(name+'.json')).read_text('utf8'))
def python(args,cwd,**env):
    return subprocess.run([sys.executable,'-B',*map(str,args)],cwd=cwd,capture_output=True,text=True,env={**os.environ,**env})

class MissingPackage(unittest.TestCase):
    """Runs with or without ReportLab: a stand-in package makes the import fail."""
    def test_one_line_with_the_pip_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp)/'reportlab').mkdir()
            (Path(tmp)/'reportlab/__init__.py').write_text('raise ModuleNotFoundError("blocked",name="reportlab")')
            for script in ('paper.py','printbook.py'):
                out=python([HERE/script,REFERENCES/'writing.json','x.pdf'],tmp,PYTHONPATH=tmp)
                self.assertEqual(out.returncode,2,out.stderr)
                self.assertEqual(out.stderr.count('\n'),1,out.stderr)
                self.assertTrue(out.stderr.startswith('error: reportlab is not installed. Run: python3 -m pip install -r '),out.stderr)
                self.assertIn('requirements.txt',out.stderr)
            out=python(['-c','import sys;sys.path.insert(0,sys.argv[1]);import book,edition\ntry:\n import paper\nexcept ImportError as ex:\n print(ex)',HERE],tmp,PYTHONPATH=tmp)
            self.assertIn('pip install',out.stdout,out.stderr)

@unittest.skipUnless(REPORTLAB,'reportlab is not installed (python3 -m pip install -r skills/write-book/requirements.txt)')
class Fonts(unittest.TestCase):
    def test_registered_on_first_use_and_once(self):
        code=('import sys;sys.path.insert(0,sys.argv[1])\n'
              'import printbook\n'
              'from reportlab.pdfbase import pdfmetrics as fm\n'
              'assert "L" not in fm.getRegisteredFontNames()\n'
              'calls=[];real=fm.registerFont\n'
              'fm.registerFont=lambda f:(calls.append(f.fontName),real(f))\n'
              'printbook.textblock("a");printbook.textblock("b");printbook.fonts()\n'
              'assert calls==list(printbook.face),calls\n')
        with tempfile.TemporaryDirectory() as tmp:
            out=python(['-c',code,HERE],tmp)
            self.assertEqual(out.returncode,0,out.stderr)

@unittest.skipUnless(REPORTLAB and PYPDF,'reportlab and pypdf are needed (python3 -m pip install -r skills/write-book/requirements.txt)')
class Render(unittest.TestCase):
    def read(self,path):
        from pypdf import PdfReader
        pdf=PdfReader(path)
        return pdf,' '.join(' '.join(p.extract_text() for p in pdf.pages).split())
    def test_documented_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ('example','writing'):
                for script,flags in [('paper.py',[]),('paper.py',['--print']),('printbook.py',[])]:
                    dest=Path(tmp)/f'{name}{len(list(Path(tmp).iterdir()))}.pdf'
                    out=python([HERE/script,REFERENCES/(name+'.json'),dest,*flags],tmp)
                    self.assertEqual(out.returncode,0,out.stderr)
                    pdf,text=self.read(dest)
                    self.assertGreater(len(pdf.pages),0)
                    d=source(name)
                    self.assertIn(d['chapters'][0]['title'].split()[0],text)
                    self.assertIn(d['author'],text)
                    self.assertTrue(pdf.outline)
    def test_every_hint_reaches_paper_and_print(self):
        # writing.json has no keyIntro and eight tasks in one chapter. Print used to drop all hints.
        import paper, printbook
        d=source('writing')
        hints=[b['hint'] for c in d['chapters'] for b in c['blocks'] if b['type']=='task']
        with tempfile.TemporaryDirectory() as tmp:
            for i,build in enumerate((paper.build,printbook.build)):
                dest=Path(tmp)/f'{i}.pdf';build(d,dest)
                text=self.read(dest)[1]
                for hint in hints:self.assertIn(hint,text)
    def test_same_gate_for_both_compositors(self):
        import paper, printbook
        rtl={**source('writing'),'dir':'rtl'}
        script=source('writing');script['title']='कहानी'
        unknown={**source('writing'),'extra':1}
        with tempfile.TemporaryDirectory() as tmp:
            for d,message in [(rtl,'script-specific'),(script,'script-specific'),(unknown,'extra: unknown field')]:
                for build in (paper.build,printbook.build):
                    with self.assertRaisesRegex(ValueError,message):build(d,Path(tmp)/'x.pdf')
            self.assertEqual(os.listdir(tmp),[])
    def test_source_link_scheme_is_normalised(self):
        import paper, printbook
        d=source('writing')
        d['chapters'][0]['blocks'].insert(0,{'type':'source','text':'Guide','url':'HTTPS://example.org/g'})
        with tempfile.TemporaryDirectory() as tmp:
            for i,build in enumerate((paper.build,printbook.build)):
                dest=Path(tmp)/f'{i}.pdf';build(d,dest)
                uris=[a.get_object().get('/A',{}).get('/URI') for p in self.read(dest)[0].pages for a in p.get('/Annots',[])]
                self.assertIn('https://example.org/g',uris)
    def test_deterministic_and_never_overwrites(self):
        import paper, printbook
        with tempfile.TemporaryDirectory() as tmp:
            for i,build in enumerate((paper.build,printbook.build)):
                a,b=Path(tmp)/f'a{i}.pdf',Path(tmp)/f'b{i}.pdf'
                build(source('writing'),a);build(source('writing'),b)
                self.assertEqual(a.read_bytes(),b.read_bytes())
                with self.assertRaises(FileExistsError):build(source('writing'),a)
                self.assertEqual(a.read_bytes(),b.read_bytes())
            out=python([HERE/'paper.py',REFERENCES/'writing.json','a0.pdf'],tmp)
            self.assertEqual((out.returncode,out.stderr.startswith('error: ')),(2,True),out.stderr)
            out=python([HERE/'paper.py','x','y','--prnt'],tmp)
            self.assertEqual((out.returncode,out.stderr.startswith('usage: ')),(2,True),out.stderr)

if __name__=='__main__':
    unittest.main()
