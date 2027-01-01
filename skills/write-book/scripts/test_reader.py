"""reader.js and the Content-Security-Policy in a real browser. Needs node and an installed playwright Chromium."""
import json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import book

def unavailable():
    if not shutil.which('node'):return 'node is not installed'
    probe="require('playwright').chromium.launch().then(b=>b.close()).catch(()=>process.exit(1))"
    if subprocess.run(['node','-e',probe],capture_output=True).returncode:return 'playwright with Chromium is not available to node'
REASON=unavailable()

BROWSER=r"""
const {chromium}=require('playwright'), url=require('url').pathToFileURL(process.argv[1]).href;
(async()=>{
  const browser=await chromium.launch(), page=await browser.newPage(), problems=[], requests=[];
  page.on('console',m=>{if(['error','warning'].includes(m.type()))problems.push(m.text())});
  page.on('pageerror',e=>problems.push(String(e)));
  page.on('request',r=>{if(!/^(file|data):/.test(r.url()))requests.push(r.url())});
  await page.addInitScript(()=>{window.violations=[];document.addEventListener('securitypolicyviolation',e=>window.violations.push(e.violatedDirective))});
  await page.goto(url); await page.evaluate(()=>document.fonts.ready);
  const out={};
  const look=()=>page.evaluate(()=>({
    fonts:[...document.fonts].filter(f=>f.status==='loaded').length,
    images:[...document.images].every(i=>i.complete&&i.naturalWidth>0),
    styled:[...document.styleSheets].some(s=>s.cssRules.length>5)}));
  await page.click('#larger'); out.size=await page.evaluate(()=>document.documentElement.style.fontSize);
  await page.click('#theme'); out.night=await page.evaluate(()=>document.documentElement.classList.contains('night'));
  const quiz=page.locator('.quiz').first();
  await quiz.locator('.hint').click(); out.tip=await quiz.locator('.tip').isVisible();
  const right=Number(await quiz.getAttribute('data-correct'));
  await quiz.locator('.choice').nth(right).click();
  out.result=await quiz.locator('.choice').nth(right).getAttribute('data-result');
  out.message=(await quiz.locator('[role=status]').textContent()).startsWith(await quiz.getAttribute('data-guided'));
  await quiz.locator('.reset').click(); out.reset=await quiz.locator('[role=status]').textContent();
  Object.assign(out,await look(),{violations:await page.evaluate(()=>window.violations),problems:[...problems],requests:[...requests]});
  // The policy must bite: an inline handler and a network call are both refused.
  out.blocked=await page.evaluate(async()=>{
    const b=document.createElement('button'); b.setAttribute('onclick','window.pwned=1'); document.body.append(b); b.click();
    const s=document.createElement('script'); s.textContent='window.pwned=2'; document.body.append(s);
    let net=false; try{await fetch('https://example.invalid/')}catch{net=true}
    return {handler:!window.pwned,net};
  });
  console.log(JSON.stringify(out)); await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
"""

@unittest.skipIf(REASON,REASON)
class Reader(unittest.TestCase):
    def test_controls_work_under_the_policy(self):
        d=json.loads((HERE.parent/'references/example.json').read_text('utf8'))
        with tempfile.TemporaryDirectory() as tmp:
            page=Path(tmp)/'reader.html';page.write_text(book.render(d,True),'utf8')
            out=subprocess.run(['node','-e',BROWSER,str(page)],capture_output=True,text=True,timeout=120)
            self.assertEqual(out.returncode,0,out.stderr)
        got=json.loads(out.stdout)
        self.assertEqual((got['size'],got['night'],got['tip'],got['result'],got['message'],got['reset']),('110%',True,True,'yes',True,''))
        self.assertGreater(got['fonts'],0)
        self.assertTrue(got['images'] and got['styled'])
        self.assertEqual((got['violations'],got['problems'],got['requests']),([],[],[]))
        self.assertEqual(got['blocked'],{'handler':True,'net':True})

if __name__=='__main__':
    unittest.main()
