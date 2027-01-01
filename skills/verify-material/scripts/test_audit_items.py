import copy
import unittest
from audit_items import freeze, audit

class Audit(unittest.TestCase):
    def setUp(self):
        self.exp=['c','p']
        self.src=[dict(id='c',kind='definition',author='a',prompt='a length',paired=False,pages=[1]),
                  dict(id='p',kind='exercise',author='a',prompt='double 2 m',paired=True,solution='4 m',pages=[2,5],depends=['c'])]
        self.stamps=freeze(self.exp,self.src,5)
        self.notes=[dict(id=i,reviewer='r',independent=True,stamp=self.stamps[i],method='derivation',
                    status='ok',evidence=v)for i,v in zip(self.exp,('fixed distance unit','two pieces of 2 metres'))]
    def results(self):
        return audit(self.exp,self.src,5,self.notes,self.stamps)
    def test_positive(self):
        self.assertEqual(self.results()['record_check'],'complete')
    def test_missing(self):
        self.src.pop()
        self.assertRaises(ValueError,self.results)
    def test_duplicate(self):
        self.notes.append(self.notes[0])
        self.assertRaises(ValueError,self.results)
    def test_bad_route(self):
        for p in [0,1,6,False]:
            self.src[1]['pages'][1]=p
            self.assertRaises(ValueError,self.results)
    def test_cycle(self):
        self.src[0]['depends']=['p']
        self.assertRaises(ValueError,self.results)
    def test_key(self):
        self.src[1]['solution']=''
        self.assertRaises(ValueError,self.results)
    def test_no_evidence(self):
        self.notes.pop()
        self.assertEqual(self.results()['counts']['unread'],1)
    def test_self(self):
        self.notes[0]['reviewer']='a'
        self.assertEqual(self.results()['decisions']['c'],'local')
    def test_repeat(self):
        self.notes[1]['evidence']=self.notes[0]['evidence']
        self.assertEqual(self.results()['counts']['repeated evidence'],1)
    def test_repair(self):
        self.notes[1]['status']='repair'
        self.assertEqual(self.results()['record_check'],'pending')
    def test_retest(self):
        self.src[0]['prompt']='a length in metres'
        self.assertEqual(self.results()['counts'],{'stale':2})
        stamps=freeze(self.exp,self.src,5)
        for r in self.notes:
            r['stamp']=stamps[r['id']]
        self.assertEqual(self.results()['counts'],{'needs retest':2})
        for r in self.notes:
            r.update(status='rechecked',reviewer='fresh')
        self.assertEqual(self.results()['record_check'],'complete')
    def test_diagram(self):
        self.src[0]['art']=['new diagram']
        self.assertEqual(self.results()['counts']['stale'],2)
    def test_repagination(self):
        self.src[1]['pages']=[3,4]
        self.assertEqual(self.results()['record_check'],'complete')

if __name__=='__main__':
    unittest.main()
