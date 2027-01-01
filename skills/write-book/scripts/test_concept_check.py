import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from concept_check import audit_topics, audit_readers, ROLES

def thread(**more):
    row={k:'x' for k in ('id','concept','context','source','idea','uses','alt','argument','problem')}
    row.update(id='t',chapter='c1',url='https://example.org/h',
        pages=dict(history=1,lesson=2,diagram=2,proof=3,question=4,solution=5))
    return {**row,**more}
def review(role,**more):
    return {**dict(id='t',role=role,context='run '+role,understood='u',gap='g',answer='a',boundary='b',edit='e',
        revision=2,verdict='READY'),**more}

class Concepts(unittest.TestCase):
    def test_topics(self):
        self.assertEqual(audit_topics([thread()],['c1'],9,['t'],{'t':'c1'}),1)
        for message,rows,extra in [
                ('missing idea',[thread(idea=' ')],()),
                ('duplicate thread',[thread(),thread()],()),
                ('source URL',[thread(url='http://example.org')],()),
                ('source URL',[thread(url='https://me:' + 'pw@example.org')],()),
                ('source URL',[thread(url='javascript:alert(1)')],()),
                ('reading order',[thread(pages=dict(history=1,lesson=4,diagram=2,proof=3,question=4,solution=5))],()),
                ('concept mismatch',[thread()],(['t','u'],))]:
            with self.subTest(message=message),self.assertRaisesRegex(ValueError,message):audit_topics(rows,['c1'],9,*extra)
        with self.assertRaisesRegex(ValueError,'coverage'):audit_topics([thread()],['c1','c2'],9)
    def test_readers(self):
        rows=[review(r) for r in ROLES]
        self.assertEqual(audit_readers(rows,['t'],2),[])
        rows[1]['verdict']='REVISE'
        self.assertEqual(audit_readers(rows,['t'],2),[('t','intermediate')])
        for message,bad in [('reader missing',rows[:2]),('stale',[review('beginner',revision=1)]),
                ('duplicate',[rows[0],rows[0]]),('reused',[review('beginner',context='same'),review('advanced',context='same')]),
                ('verdict',[review('beginner',verdict='OK')])]:
            with self.subTest(message=message),self.assertRaisesRegex(ValueError,message):audit_readers(bad,['t'],2)

if __name__=='__main__':
    unittest.main()
