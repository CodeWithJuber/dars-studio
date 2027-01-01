import copy, sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from series_check import check_companion, check_sequence, check_learning_set

def companion():
    rows=lambda tag,n,width=2:[tuple([f'{tag} {i}']+['k']*(width-1)) for i in range(n)]
    book=dict(audience='a',scope='s',route='r',exit='e',notation='n',next='x',project='p',map=['one','two'],pages=10,
        foundation=rows('f',2,3),readiness=rows('r',2,3))
    chapter=dict(number=3,pages=(1,4),visual_a='table',visual_b='figure',alt_b='a',gate='g',recovery='r',
        routine=rows('ro',2),practice=rows('pr',2,4),fluency=rows('fl',2))
    return book,[chapter],[('word','meaning',2)],rows('mix',2),8

class Series(unittest.TestCase):
    def test_companion(self):
        self.assertEqual(check_companion(*companion()),dict(chapters=1,terms=1,questions=8,teaching_pages=4))
        for message,break_it in [
                ('scope is missing',lambda b,c,t,m:b.pop('scope')),
                ('no teaching chapters',lambda b,c,t,m:c.clear()),
                ('page range',lambda b,c,t,m:c[0].update(pages=(4,11))),
                ('duplicate prompt',lambda b,c,t,m:m.__setitem__(0,('RO  0','k'))),
                ('needs work',lambda b,c,t,m:c[0].update(practice=[('x','k'),('y','k')])),
                ('term outside',lambda b,c,t,m:t.__setitem__(0,('word','meaning',9)))]:
            args=copy.deepcopy(companion());break_it(*args[:4])
            with self.subTest(message=message),self.assertRaisesRegex(ValueError,message):check_companion(*args)
        with self.assertRaisesRegex(ValueError,'reconcile'):check_companion(*companion()[:4],9)
    def test_sequence(self):
        self.assertEqual(check_sequence([(5,8),(9,9)]),9)
        for bad in ([],[(0,2)],[(1,3),(3,4)],[(1,3),(5,6)],[(3,1)]):
            with self.assertRaises(ValueError):check_sequence(bad)
    def test_learning_set(self):
        rows=lambda tag,n:[(f'{tag} {i}','k') for i in range(n)]
        ch=dict(quick=rows('q',2),practice=rows('p',2),drills=rows('d',8),completion='c',stretch=[('p 0','first','second')])
        tally=dict(quick=2,practice=2,drills=8,mixed=2,exit=10)
        args=({1:ch},rows('m',2),rows('e',10),[('t','r','m',1)],tally)
        self.assertEqual(check_learning_set(*args),24)
        with self.assertRaisesRegex(ValueError,'printed count'):check_learning_set(*args[:4],{**tally,'exit':11})
        with self.assertRaisesRegex(ValueError,'repeat in'):check_learning_set({1:ch,2:ch},*args[1:])
        with self.assertRaisesRegex(ValueError,'hint progression'):
            check_learning_set({1:{**ch,'stretch':[('p 0','same','same')]}},*args[1:])

if __name__=='__main__':
    unittest.main()
