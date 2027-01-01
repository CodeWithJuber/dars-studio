import unittest
from notation import compare, watch, pairing, reconcile, recurring, check_boundaries

class Notation(unittest.TestCase):
    def test_spacing(self):
        self.assertEqual(compare({1:['x² + 1']},{1:'Proof\nx²+1'}),[])
    def test_repeated(self):
        self.assertTrue(compare({1:['R⁴','R⁴']},{1:'R⁴'}))
    def test_not_compatible(self):
        for x,y in [('x²','x2'),('1/2^k','1/2 k'),('a ≤ b','a < b'),('3−2','3+2'),('e^(−t)','e −t'),('u₁','u1')]:
            self.assertTrue(compare({1:[x]},{1:y}))
    def test_exponents(self):
        for s in ('2 n.','64/2 k,','Ce −t = 2','(1/2) k','(8/9) 8,'):
            self.assertTrue(watch(s))
    def test_answer(self):
        self.assertTrue(pairing('Why does this work?', 'Retry the example.'))
        self.assertTrue(pairing('How far?', 'Measure again.', 'Measure again.'))
        self.assertTrue(pairing('Why is this true?', '3'))
        self.assertFalse(pairing('2 + 2?', '4'))
    def test_pairing(self):
        q=[('c','a',10,'1+1'),('c','b',13,'3+3')]
        a=[('c','b',17,'6'),('c','a',18,'2')]
        self.assertEqual(reconcile(q,a)[0][2],18)
        self.assertRaises(ValueError,reconcile,q,a[:1])
        self.assertRaises(ValueError,reconcile,q,a+a)
        self.assertRaises(ValueError,reconcile,q,[a[0],('d','a',18,'2')])
    def test_related_cases(self):
        pairs=[(('u1','9'),3,9,['retry']),(('u2','9'),4,9,[]),(('u3','9'),5,9,['retry']),(('x4','9'),7,12,[])]
        self.assertEqual(recurring(pairs,lambda s:s[0],2),[('u1','9'),('u2','9'),('u3','9')])
        self.assertEqual(recurring(pairs,lambda s:s[0],3),[])
    def test_answer_leak(self):
        a='count the four pairs once'
        self.assertEqual(len(check_boundaries([('a','six. '+a),('b',a)],4)),1)
        self.assertFalse(check_boundaries([('a','nine'),('b','nine')],4))
    def test_page(self):
        self.assertRaises(ValueError,compare,{1:['x']},{2:'x'})

if __name__=='__main__':
    unittest.main()
