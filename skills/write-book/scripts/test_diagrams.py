import sys, unittest
from pathlib import Path
from xml.etree import ElementTree as XML
sys.path.insert(0,str(Path(__file__).resolve().parent))
from diagrams import scene, svg

def bars(rows,alt='two bars'):
    return {'kind':'bars','rows':rows,'alt':alt}

class Diagrams(unittest.TestCase):
    def test_bars_share_one_scale(self):
        w,h,shapes=scene(bars([['X',[2,4]],['Y',[3,3,6]]]))
        rects=[s for s in shapes if s[0]=='rect']
        self.assertEqual((w,h,len(rects)),(480,144,5))
        self.assertEqual([r[3] for r in rects],[60,120,90,90,180])
    def test_presets_are_well_formed_and_escaped(self):
        for kind in ('unequal','shares','changed','line','equiv'):
            root=XML.fromstring(svg({'kind':kind,'alt':'<a & "b">'}))
            self.assertEqual(root.find('{http://www.w3.org/2000/svg}title').text,'<a & "b">')
    def test_refused(self):
        for block in [{'kind':'pie','alt':'x'},{'alt':'x'},bars(None),bars([]),bars([['X',[1]]]*6),bars([5]),bars([['X']]),
                bars([['toolong',[1]]]),bars([['X',[]]]),bars([['X',[-1]]]),bars([['X',[float('inf')]]]),bars([['X',[True]]]),
                bars([['X',[1,100]]])]:
            with self.subTest(block=block),self.assertRaises(ValueError):scene(block)
        with self.assertRaisesRegex(ValueError,'alt'):svg({'kind':'line'})

if __name__=='__main__':
    unittest.main()
