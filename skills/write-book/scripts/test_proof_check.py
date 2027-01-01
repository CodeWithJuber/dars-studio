import copy, sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proof_check import audit

def chapters():
    result=dict(id='t1',name='n',statement='s',check='c',dependencies=['axiom'],steps=['one','two'],page=2)
    problem=lambda i:dict(id=i,prompt='p',check='c',credit='m',hints=['a','b'],solution=['c','d'],page=3,answer_page=8)
    return [dict(number=1,figure='f',alt='a',investigation='i',results=[result],problems=[problem('q1'),problem('q2')])]

class Proofs(unittest.TestCase):
    def test_complete(self):
        self.assertEqual(audit(chapters(),10,['axiom']),dict(chapters=1,proofs=1,problems=2))
    def test_refused(self):
        for message,break_it in [
                ('empty figure',lambda c:c[0].update(figure=' ')),
                ('incomplete chapter',lambda c:c[0]['problems'].pop()),
                ('circular dependency',lambda c:c[0]['results'][0].update(dependencies=['t1'])),
                ('needs steps',lambda c:c[0]['results'][0].update(steps=['one'])),
                ('repeats hints',lambda c:c[0]['problems'][0].update(hints=['a','A'])),
                ('proof page',lambda c:c[0]['results'][0].update(page=11)),
                ('answer route',lambda c:c[0]['problems'][0].update(answer_page=3)),
                ('duplicate q1',lambda c:c[0]['problems'][1].update(id='q1')),
                ('interrupt',lambda c:c[0]['problems'][1].update(page=8,answer_page=9))]:
            data=copy.deepcopy(chapters());break_it(data)
            with self.subTest(message=message),self.assertRaisesRegex(ValueError,message):audit(data,10,['axiom'])
        with self.assertRaisesRegex(ValueError,'invalid page count'):audit(chapters(),0,['axiom'])
        with self.assertRaisesRegex(ValueError,'empty book'):audit([],10)

if __name__=='__main__':
    unittest.main()
