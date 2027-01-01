import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from publishing import fact_sets, equivalents, cover_size, release_check

class Publishing(unittest.TestCase):
    def test_fact_sets_cover_each_pair_once(self):
        sets=fact_sets(3)
        for op,rounds in sets.items():
            facts=[x for r in rounds for x in r]
            self.assertEqual(sorted((a,b) for a,b,v in facts),[(a,b) for a in range(4) for b in range(4)])
            self.assertTrue(all(v==(a+b if op=='+' else a*b) for a,b,v in facts))
        self.assertEqual(sets,fact_sets(3))
        for bad in (0,31,2.5,True):
            with self.assertRaises(ValueError):fact_sets(bad)
    def test_equivalents_are_exact(self):
        self.assertEqual(list(equivalents([(2,8),(1,3),(-3,2),(1,6)])),
            [('1/4','0.25','25%'),('1/3','0.33…','33.33…%'),('-3/2','-1.5','-150%'),('1/6','0.166…','16.66…%')])
        with self.assertRaisesRegex(ValueError,'long period'):list(equivalents([(1,97)]))
        with self.assertRaises(ZeroDivisionError):list(equivalents([(1,0)]))
    def test_cover(self):
        self.assertEqual(cover_size(432,648,20,9),(902,666))
        for bad in ((0,648,20,9),(432,648,float('nan'),9),(432,648,20,-1)):
            with self.assertRaisesRegex(ValueError,'wrap dimensions'):cover_size(*bad)
    def test_release(self):
        totals=dict(core=2,labelled=2)
        rows=[('a',1,'Core','task a on 1'),('b',3,'Stretch','task b on 3')]
        self.assertEqual(release_check(totals,[1,2],[1],[3],rows,['b','a']),2)
        for message,args in [
                ('recalculate core',(totals,[1],[1],[3],rows)),
                ('optional-only',(totals,[1,2],[1],[2],rows)),
                ('duplicate printed',(totals,[1,2],[1],[3],rows[:1]*2)),
                ('outside route',(totals,[1,2],[1],[3],[('a',3,'Core','x'),rows[1]])),
                ('distinct contextual',(totals,[1,2],[1],[3],[rows[0],('b',3,'Stretch','task a on 1')])),
                ('labelled count',(totals,[1,2],[1],[3],rows[:1])),
                ('out of sync',(totals,[1,2],[1],[3],rows,['a','a']))]:
            with self.subTest(message=message),self.assertRaisesRegex(ValueError,message):release_check(*args)

if __name__=='__main__':
    unittest.main()
