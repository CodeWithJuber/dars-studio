import test from 'node:test'
import assert from 'node:assert/strict'
import {mkdtempSync,readFileSync,rmSync,writeFileSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import {spawnSync} from 'node:child_process'
import {fileURLToPath} from 'node:url'
import {audit, hostDate, day} from './audit.mjs'
import {plan} from './plan.mjs'

const path=x=>fileURLToPath(new URL(x,import.meta.url))
const sample=JSON.parse(readFileSync(path('../references/example.json'),'utf8'))
const date=sample.cutoff, opts={today:date}
const check=(fn,settings=opts)=>{
  const r=structuredClone(sample)
  // Synthetic positive control, never written back into the real source ledger.
  r.sources=r.sources.filter(x=>x.access!=='blocked')
  r.sources.push({id:'test-film',title:'Test case only',issuer:'Fictional school',kind:'video',edition:'Synthetic A',
    origin:'mock',published:date,checked:date,access:'observed',url:'https://example.org/demo'})
  const video=r.searches.find(q=>q.channel==='video')
  video.hits=['test-film']
  video.decision='Synthetic segment 00:01 to 00:08, fixture for a positive test.'
  r.searches.find(q=>q.channel==='frontier').hits=['diffraction']
  fn?.(r)
  return audit(r,settings)
}
const expect=(fn,status,reason)=>{
  const result=check(fn)
  assert.equal(result.status,status)
  assert.ok(result.issues.some(i=>i.reason.includes(reason)),JSON.stringify(result.issues))
}

test('actual research record remains partial when two leads cannot be opened',()=>{
  const r=audit(sample,opts)
  assert.equal(r.status,'partial')
  assert.deepEqual(r.coverage[0].missing,[])
  assert.equal(r.issues.filter(i=>i.reason.includes('No readable content')).length,2)
  assert.ok(r.issues.some(i=>i.reason.includes('No inspected teaching resource')))
})
test('a complete synthetic record only establishes structural readiness',()=>{
  const r=check()
  assert.equal(r.status,'structurally-ready')
  assert.match(r.limits,/No online retrieval/)
})
test('incomplete source, changed edition or unlabelled abstract cannot count',()=>{
  expect(r=>{delete r.claims[0].evidence[0].fit},'invalid','concrete value')
  expect(r=>{r.sources[0].edition='new version'},'partial','Edition changed')
  expect(r=>{r.claims[2].status='supported'},'partial','abstract alone')
})
test('an unexamined chapter and a missing search channel remain open',()=>{
  expect(r=>r.units.push({id:'lost',question:'How?',at:'end'}),'partial','Reopen history')
  expect(r=>r.searches.splice(2,1),'partial','Missing counter search')
})
test('one origin cannot count as independent and a thread is not a theorem',()=>{
  expect(r=>{const c=r.claims[2]; c.independent=true; c.evidence.push(r.claims[3].evidence[0])},'partial','Mirrors')
  expect(r=>{r.claims[1].evidence=r.claims[4].evidence},'partial','discussion')
})
test('transcripts cannot show motion',()=>{
  expect(r=>{
    r.sources.at(-1).access='transcript'
    r.claims[4].evidence=[{source:'test-film',edition:'Synthetic A',locator:'00:01',fit:'Shows an action',visual:true}]
  },'partial','transcript alone')
})
test('source age, unknown dates and the requested historical cutoff are explicit',()=>{
  expect(r=>{r.sources[0].checked='2026-11-01'},'partial','review window')
  expect(r=>{r.sources[0].published=null;delete r.sources[0].updated;r.sources[0].dateNote='Uncertain year'},'partial','Check the time')
  const r=check(x=>{x.cutoff='2023-06-20'},{today:date,asOf:'2023-06-20'})
  assert.equal(r.status,'partial')
  assert.ok(r.issues.some(i=>i.reason.includes('postdates the cutoff')))
  assert.ok(r.issues.some(i=>i.reason.includes('precision straddles')))
})
test('future access, impossible dates, wrong order and bad references fail',()=>{
  expect(r=>{r.sources[0].checked='2027-01-01'},'invalid','future access')
  expect(r=>{r.sources[0].published='2024-02-30'},'invalid','explicit null')
  expect(r=>{r.sources[0].updated='2001-03'},'invalid','predates')
  expect(r=>{r.searches[2].hits=['missing']},'invalid','Unknown source ID')
  expect(r=>{r.units.push(r.units[0])},'invalid','Duplicate')
  for(const url of ['file:///missing','http://example.org/a','https://user:' + 'pw@example.org/a','https:example.org'])
    expect(r=>{r.sources[0].url=url},'invalid','public https')
})
test('open or contested claims stay visible',()=>{
  expect(r=>{Object.assign(r.claims[1],{status:'contested',next:'Check the publication.',alternative:'Alternate definition'})},'partial','Qualify')
  expect(r=>{Object.assign(r.claims[0],{status:'open',next:'Open archive.',evidence:[]})},'partial','No usable evidence')
})
test('an old saved cutoff cannot silently serve as current',()=>{
  assert.equal(check(undefined,{today:'2027-01-02'}).status,'partial')
  assert.equal(check(undefined,{today:'2027-01-02',asOf:date}).status,'structurally-ready')
  assert.equal(check(undefined,{today:date,asOf:'2029-01-01'}).status,'partial')
})
test('offline controls and malformed inputs remain unverified',()=>{
  expect(r=>{r.sources=[];r.claims=[];r.searches=[]},'partial','No records')
  assert.equal(audit(null).status,'invalid')
  assert.equal(audit(sample,{today:date,maxAgeDays:-1}).status,'invalid')
  assert.ok(day(hostDate()))
  assert.equal(hostDate(new Date(2024,1,29,23,59,59)),'2024-02-29')
  assert.equal(audit(sample,{clock:()=>new Date(2026,11,29,12)}).today,date)
})
test('dynamic plans work for unknown subjects and historical requests',()=>{
  let reads=0
  const clock=()=>new Date(2031,4,6+reads++,23,59,59)
  assert.equal(plan('workshop practice',{clock}).cutoff,'2031-05-06')
  assert.equal(reads,1)
  const prev=plan('कविता',{today:'2029-01-01',asOf:'2013-04-12'})
  assert.equal(prev.status,'planned')
  assert.equal(prev.assignments.length,7)
  assert.deepEqual(prev.assignments.find(x=>x.channel==='frontier').initialWindow,['2012-01-01','2013-04-12'])
  assert.equal(plan('song history',{today:date,asOf:'2030-03-12'}).cutoff,date)
  assert.throws(()=>plan('topic',{today:'2026-13-02'}),/YYYY-MM-DD/)
  assert.throws(()=>plan(' '),/Provide a topic/)
})
test('both CLIs handle normal, partial and invalid states',()=>{
  const run=(name,...args)=>spawnSync(process.execPath,[path(name),...args],{encoding:'utf8'})
  assert.equal(run('./plan.mjs','why clay cracks','--today',date).status,0)
  assert.equal(run('./plan.mjs','topic','--today','bad').status,2)
  assert.equal(run('./audit.mjs',path('../references/example.json'),'--today',date).status,2)
  assert.equal(run('./audit.mjs',path('../references/example.json'),'--max-age-days','bad').status,1)
})

test('a topic can arrive by file or standard input, away from the shell',()=>{
  const topic='Why does `x` cost "$(5)"?\n'
  const run=(args,input)=>spawnSync(process.execPath,[path('./plan.mjs'),...args,'--today',date],{encoding:'utf8',input})
  const d=mkdtempSync(join(tmpdir(),'topic-')),file=join(d,'topic.txt')
  try{
    writeFileSync(file,topic)
    const expected=plan(topic.trim(),opts)
    for(const r of [run(['-'],topic),run(['--topic-file',file]),run(['--topic-file','-'],topic),run([topic.trim()])]){
      assert.equal(r.status,0,r.stderr)
      assert.deepEqual(JSON.parse(r.stdout),expected)
    }
    for(const args of [[],['topic','--topic-file',file]]){
      const r=run(args)
      assert.equal(r.status,2)
      assert.match(r.stderr,/^error: Usage/)
    }
    assert.match(run(['-'],' \n').stderr,/^error: Provide a topic/)
  }finally{rmSync(d,{recursive:true,force:true})}
})
test('audit CLI reads standard input and keeps its published exit codes',()=>{
  const run=(args,input)=>spawnSync(process.execPath,[path('./audit.mjs'),...args],{encoding:'utf8',input})
  assert.equal(run(['-','--today',date],JSON.stringify(sample)).status,2)
  for(const [args,input,message] of [[[],'',/Usage/],[['-'],'{',/not valid JSON/],[['-','--today'],'{}',/missing value for --today/],
    [['-','--today',date,'--today',date],'{}',/repeated option/],[['-','--now','x'],'{}',/unknown option --now/]]){
    const r=run(args,input)
    assert.equal(r.status,1)
    assert.equal(r.stdout,'')
    assert.match(r.stderr,message)
  }
})
