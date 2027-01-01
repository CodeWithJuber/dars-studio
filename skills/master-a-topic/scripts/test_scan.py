import unittest, json, sys
from pathlib import Path
from scan import scan
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'write-book'/'scripts'))
from concept_check import audit_topics
class Cases(unittest.TestCase):
    def test_math(self):
        terms=json.loads((Path(__file__).parent.parent/'references'/'math-watch.json').read_text(encoding='utf-8'))
        r=scan(terms,['√2, √3','Circle circumference C = πd','ln and log₂','base e and 2.71828'])
        self.assertEqual([r['concepts'][k]['first']['page']for k in ['square-root','circle-ratio','logarithm','natural-base']],[1,2,3,4])
    def test_language(self):
        q=scan([dict(id='inference',aliases=['inference','निष्कर्ष'])],['','Inference from a photograph.','निष्कर्ष क्या है?'],offset=100)
        self.assertEqual(q['concepts']['inference']['pagesWithCandidates'],2)
        self.assertEqual(q['firstNoText'],[101])
        self.assertEqual(q['concepts']['inference']['last'],103)
    def test_tabular(self):
        r=scan([dict(id='pi',aliases=['pi'])],['pilot','pit','pi'])
        self.assertEqual(r['concepts']['pi']['pagesWithCandidates'],1)
    def test_chapter_gap(self):
        a={'chapter':1,'id':'pi','url':'https://mathshistory.st-andrews.ac.uk/HistTopics/Pi_through_the_ages/',
          'pages':dict(history=1,lesson=2,diagram=2,proof=3,question=4,solution=5)}
        for k in ['context','idea','uses','alt','argument','problem','concept','source']:a[k]='test '+k
        self.assertEqual(audit_topics([a],[1],5),1)
        with self.assertRaisesRegex(ValueError,'missing.*root'):audit_topics([a],[1],5,['pi','root'])
        with self.assertRaisesRegex(ValueError,'wrong chapter'):audit_topics([a],[1],5,['pi'],{'pi':2})
        self.assertEqual(audit_topics([a],[1],5,['pi'],{'pi':1}),1)
if __name__=='__main__':unittest.main()
