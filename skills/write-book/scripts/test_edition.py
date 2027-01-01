"""edition.py: completeness checks (standard library) and PDF tagging (ReportLab and pypdf)."""
import copy, sys, tempfile, unittest
from importlib.util import find_spec
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edition import check_volume, check_course, Structure

META=dict(title='T',audience='A',edition='1',credit='C',mode='print',diagnostic='d',route='r',glossary='g',close='c')
def chapter(i):
    return dict(id=i,goal='g',visual='v',alt='a',words='w',takeaway='t',drills=[(f'q{n}','k') for n in range(4)],application=('p','k'))
def item(i,c,**more):
    return dict(id=i,chapter=c,title='t',level='core',prompt='p '+i,hint='h',work='w '+i,trap='x',check='c',credit='m',**more)
def volume():
    chapters=[chapter('one'),chapter('two')]
    items=[item(f'{c}{n}',c,final=n<6) for c in ('one','two') for n in range(8)]
    for q in items:
        if not q['final']:q['final']=True;q['optional']=True;q['level']='stretch'
    reviews=[dict(after='two',topics=['one','two'],questions=[(f'm{n}','k') for n in range(12)])]
    return META,chapters,items,reviews

class Volume(unittest.TestCase):
    def test_complete(self):
        self.assertEqual(check_volume(*volume()),16)
    def test_incomplete(self):
        for message,break_it in [
                ('book missing title',lambda m,c,i,r:m.pop('title')),
                ('choose a primary edition',lambda m,c,i,r:m.update(mode='both')),
                ('duplicate chapter',lambda m,c,i,r:c.append(c[0])),
                ('routine practice',lambda m,c,i,r:c[0].update(drills=c[0]['drills'][:3])),
                ('duplicate task',lambda m,c,i,r:i.append(i[0])),
                ('unknown chapter',lambda m,c,i,r:i[0].update(chapter='nine')),
                ('incomplete chapter set',lambda m,c,i,r:i.pop()),
                ('never revisited',lambda m,c,i,r:r.clear())]:
            args=copy.deepcopy(volume());break_it(*args)
            with self.subTest(message=message),self.assertRaisesRegex(ValueError,message):check_volume(*args)

def course():
    _,_,items,_=volume()
    for q in items:
        q['nudge']='look again'
    rows=[(f'mix {n}',f'key {n}') for n in range(12)]
    for n,(p,w) in enumerate(rows):
        items.append(item(f'mx{n}','one',mixed_after='two'));items[-1].update(prompt=p,work=w)
    chapters=[dict(id='one',entry_pair=[('a','1'),('b','2')],ready='r',drill_pages=(1,2),test_page=3,
        drills=[(f'd{n}','k') for n in range(12)],retry=[(f'r{n}','k') for n in range(12)])]
    return chapters,items,[dict(after='two',questions=rows)],[1,2,3],5

class Course(unittest.TestCase):
    def test_complete(self):
        self.assertEqual(check_course(*course()),dict(tasks=52,labelled=28,drills=24,core=3,entry=2))
    def test_incomplete(self):
        for message,break_it in [
                ('invalid core route',lambda c,i,r,p:p.append(9)),
                ('practise twice',lambda c,i,r,p:c[0].update(test_page=1)),
                ('practice bank too short',lambda c,i,r,p:c[0]['retry'].pop()),
                ('duplicate drill',lambda c,i,r,p:c[0]['retry'].__setitem__(0,('d0','k'))),
                ('separate first nudge',lambda c,i,r,p:[q.update(nudge=q['hint']) for q in i]),
                ('reconcile mixed',lambda c,i,r,p:r[0]['questions'].__setitem__(0,('other','k')))]:
            chapters,items,reviews,core,count=course();break_it(chapters,items,reviews,core)
            with self.subTest(message=message),self.assertRaisesRegex(ValueError,message):check_course(chapters,items,reviews,core,count)

@unittest.skipUnless(find_spec('reportlab') and find_spec('pypdf'),
    'reportlab and pypdf are needed (python3 -m pip install -r skills/write-book/requirements.txt)')
class Tagging(unittest.TestCase):
    def draw(self,path):
        from reportlab.pdfgen import canvas
        c=canvas.Canvas(str(path));tags=Structure(c)
        with tags.block('H1'):c.drawString(72,720,'Heading here')
        with tags.group('L'),tags.group('LI'):
            with tags.block('LBody'):c.drawString(72,690,'An item')
        c.save();return tags
    def test_tags_are_attached_to_a_new_file_only(self):
        from pypdf import PdfReader
        with tempfile.TemporaryDirectory() as tmp:
            plain,out=Path(tmp)/'plain.pdf',Path(tmp)/'tagged.pdf'
            tags=self.draw(plain);tags.finish(plain,out,'en')
            pdf=PdfReader(out);root=pdf.trailer['/Root']
            self.assertEqual((len(pdf.pages),str(root['/Lang'])),(1,'en'))
            self.assertIn('/StructTreeRoot',root)
            self.assertIn('Heading here',pdf.pages[0].extract_text())
            out.write_bytes(b'keep me')
            with self.assertRaises(FileExistsError):tags.finish(plain,out)
            self.assertEqual(out.read_bytes(),b'keep me')
            with self.assertRaisesRegex(ValueError,'separate source'):tags.finish(plain,plain)
    def test_bad_structure(self):
        from io import BytesIO
        from reportlab.pdfgen import canvas
        tags=Structure(canvas.Canvas(BytesIO()))
        for message,args in [('unknown role',('Blink',)),('text alternative',('Figure',)),('cell outside row',('TD',))]:
            with self.assertRaisesRegex(ValueError,message),tags.block(*args):pass

if __name__=='__main__':
    unittest.main()
