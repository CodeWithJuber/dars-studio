// All activity below is synthetic. These checks do not measure any person.
import test from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { planGuide } from './routes.mjs'
import { walk,fullGuide,reopenEvent } from './walk.mjs'

const path = name=>fileURLToPath(new URL(name,import.meta.url))
const example = (name='walk-example.json') => JSON.parse(readFileSync(path(name),'utf8'))
const evt = (t,action='observed',extra={}) => ({
  key:t.key,ticket:t.ticket,action,evidence:'test: original '+t.key,
  ...(action==='observed'||action==='worked'?{changed:'test: transfer '+t.key}:{}),...extra
})
const advance = (g,s,n=1) => walk(g,{ state:s.state,lane:s.lane,
  events:s.window.slice(0,n).map(t=>evt(t,s.lane==='book'?'worked':'observed')) })
const complete = (g,lane='learner',state) => advance(g,walk(g,{lane,limit:1000,state}),1000)
const once = (g,s,action,extra) => walk(g,{state:s.state,lane:s.lane,events:[evt(s.next,action,extra)]})

test('0.10 maps with interrupted steps walk in both lanes without mutating sources',()=>{
  for(const file of ['map-example.json','meaning-example.json']) {
    const raw=example(file), before=JSON.stringify(raw)
    const book=complete(raw,'book')
    assert.equal(book.remaining,0)
    assert.ok(book.counts.learner.remaining>0)
    assert.equal(book.assessment,'unassessed')
    assert.equal(JSON.stringify(raw),before)
  }
})
test('one visible task at a time, deepest first, exact return after shared and nested lessons',()=>{
  const g=example()
  const legacy=structuredClone(g)
  delete legacy.aliases
  legacy.concepts[1].links[0].to='double'
  assert.equal(planGuide(legacy).requiredMapped,false)
  const start=walk(g,{limit:1})
  const full=fullGuide(g)
  assert.deepEqual(start.paused.map(r=>r.parent),['power','log'])
  assert.deepEqual(start.optional,['between'])
  assert.equal((full.match(/id="lesson-double"/g)??[]).length,1)
  assert.ok(full.includes('id="lesson-between"'))
  assert.ok(!full.includes('Required route unfinished'))
  const order=[]
  let current=start
  while(current.next){
    const t=current.next
    order.push(t.key)
    assert.equal(current.window.length,1)
    assert.ok(!('answer' in t) && !('transferAnswer' in t))
    assert.ok(full.includes('id="'+t.anchor.slice(1)+'"'))
    if(t.kind==='retry'){
      assert.ok(full.includes(']('+t.anchor+')'))
      assert.ok(full.includes(t.question))
      assert.equal(g.concepts.find(c=>c.id===t.id).steps[t.step-1],t.interruptedStep)
    }
    current=walk(g,{state:JSON.parse(JSON.stringify(current.state)),events:[evt(t)],limit:1})
  }
  assert.deepEqual(order,['study:double','retry:power:double','study:power','retry:log:power',
    'retry:undo:double','study:undo','retry:log:undo','study:log'])
  assert.equal(current.counts.learner.recorded,8)
  assert.equal(current.assessment,'unassessed')
  assert.equal(current.counts.book.remaining,8)
})

test('a failed return teaches the source differently then retries the precise interrupted question',()=>{
  const g=example()
  const s=advance(g,walk(g),4)
  assert.equal(s.next.key,'retry:undo:double')
  let r=once(g,s,'miss',{evidence:'mistook four pairs for four cards'})
  assert.equal(r.next.kind,'repair')
  assert.equal(r.next.id,'double')
  assert.equal(r.next.resume.question,s.next.question)
  assert.equal(r.window.length,1)
  assert.throws(()=>once(g,r,'observed'),/different demonstration/)
  assert.throws(()=>once(g,r,'retaught',{method:'draw',evidence:r.next.example}),/different demonstration/)
  const note={method:'pair socks',evidence:'group six socks into three matched pairs'}
  r=once(g,r,'retaught',note)
  assert.equal(r.next.key,s.next.key)
  assert.equal(r.next.question,s.next.question)
  assert.equal(r.next.anchor,s.next.anchor)
  assert.throws(()=>walk(g,{state:r.state,events:[evt(s.next)]}),/stale/)
  r=once(g,r,'miss')
  assert.equal(r.next.attempts,2)
  assert.throws(()=>once(g,r,'retaught',note),/change method/)
  r=once(g,r,'retaught',{method:'move tokens',evidence:'place ten tokens into five two-place trays'})
  r=once(g,r,'observed')
  assert.equal(r.next.id,'undo')
  assert.equal(r.counts.learner.repairOpen,false)
  assert.equal(r.state.learner.receipts[4].method,'move tokens')
})

test('a skipped lesson stays visible and can be reopened without borrowing manuscript evidence',()=>{
  const g=example()
  const s=once(g,walk(g),'skip',{evidence:'preferred reading'})
  const result=complete(g,'learner',s.state)
  assert.equal(result.remaining,0)
  assert.equal(result.counts.learner.skipped,1)
  assert.equal(result.counts.learner.recorded,7)
  assert.equal(result.assessment,'unassessed')
  const reopened=walk(g,{state:result.state,events:[{ ...reopenEvent(g,result.state,'learner',
    result.skipped[0].key,'try copying now') }]})
  assert.equal(reopened.next.key,'study:double')
  assert.equal(reopened.remaining,8)
  const book=walk(g,{lane:'book'})
  assert.throws(()=>once(g,book,'skip'),/invalid action/)
  assert.throws(()=>once(g,book,'observed'),/invalid action/)
  assert.throws(()=>once(g,walk(g),'worked'),/invalid action/)
  assert.throws(()=>walk(g,{lane:'learner',events:[evt(book.next)]}),/wrong-lane/)
  assert.throws(()=>once(g,walk(g),'observed',{changed:''}),/changed case/)
})

test('editing a shared source without bumping its revision invalidates both arms in both lanes',()=>{
  const g=example()
  const prior=complete(g,'learner',complete(g,'book').state)
  g.concepts[3].sources[0].locator='Recount the three rows after correction.'
  const changed=walk(g,{state:prior.state})
  assert.equal(changed.invalidated.length,16)
  assert.deepEqual(changed.counts.learner,changed.counts.book)
  assert.equal(changed.next.key,'study:double')
  assert.equal(changed.remaining,8)
  const original=example()
  const altered=structuredClone(original)
  altered.concepts[2].version=2
  const branch=walk(altered,{state:prior.state})
  assert.equal(branch.remaining,4)
  assert.equal(branch.next.key,'retry:undo:double')
  assert.deepEqual(branch.state.learner.receipts.map(r=>r.key),
    ['study:double','retry:power:double','study:power','retry:log:power'])
  const stale=walk(original,{state:advance(original,walk(original),4).state}).next
  assert.throws(()=>walk(altered,{state:branch.state,events:[evt(stale)]}),/stale/)
})

test('unknown steps, absent support, blank retry, alias cycles and repeated targets stay blocked',()=>{
  for (const [edit,re] of [
    [g=>delete g.concepts[0].links[0].step,/missing step/],
    [g=>g.concepts[0].links[0].resume=' ',/resume/],
    [g=>g.concepts.pop(),/missing concept/],
    [g=>g.aliases.twice='missing',/missing alias target/],
    [g=>g.aliases.log='power',/shadows/],
    [g=>g.aliases={twice:'copy',copy:'twice'},/alias cycle: twice -> copy -> twice/],
    [g=>g.aliases.twice='log',/required cycle: log -> power -> log/],
    [g=>g.concepts[3].links.push({...g.concepts[2].links[0],to:'power'}),/required cycle: power -> double -> power/],
    [g=>g.concepts[2].links.push({...g.concepts[1].links[0]}),/duplicate link/],
    [g=>g.concepts[2].sources=[],/source/]
  ]){
    const g=example()
    edit(g)
    assert.throws(()=>walk(g,{limit:1}),re)
    assert.throws(()=>fullGuide(g),re)
  }
  const g=example()
  delete g.concepts[3].answer
  const b=walk(g,{lane:'book'})
  assert.deepEqual(b.next.missingAnswers,['answer'])
  assert.throws(()=>once(g,b,'worked'),/supply answer/)
})

test('out-of-order events and structurally incomplete saved records cannot bypass the route',()=>{
  const g=example()
  assert.throws(()=>walk(g,{events:[evt(walk(g).window[2])]}),/wrong next/)
  assert.throws(()=>walk(g,{events:[evt(walk(g).next,'observed',{evidence:' '})]}),/missing evidence/)
  assert.throws(()=>walk(g,{state:{format:1,mastered:true}}),/checkpoint/)
  assert.throws(()=>walk(g,{limit:0}),/positive limit/)
  const s=complete(g).state
  s.learner.receipts.splice(1,1)
  assert.throws(()=>walk(g,{state:s}),/missing prior retry/)
})

test('a long chain keeps every interrupted question without recursive calls',()=>{
  const n=12000, g=example(), seed=g.concepts[3], edge=g.concepts[2].links[0]
  const route={root:'n0',concepts:Array.from({length:n},(_,j)=>({
    ...seed,id:'n'+j,links:j===n-1?[]:[{...edge,to:'n'+(j+1)}]
  }))}
  const s=walk(route,{limit:2})
  assert.equal(s.lessons,n)
  assert.equal(s.returns,n-1)
  assert.equal(s.paused.length,n-1)
  assert.equal(s.next.id,'n11999')
  assert.equal(s.window[1].anchor,'#resume-n11998-1')
  const r=advance(route,s,2)
  assert.equal(r.next.id,'n11998')
  assert.equal(r.remaining,23997)
})

test('CLI handles the fixture, full guide, saved state, reading errors and wrong flags',t=>{
  const script=path('walk.mjs'), file=path('walk-example.json')
  const run=(args,input)=>spawnSync(process.execPath,[script,file,...args],{encoding:'utf8',input})
  const first=run(['--lane','book','--limit','2'])
  assert.equal(first.status,0)
  const s=JSON.parse(first.stdout)
  assert.equal(s.window.length,2)
  const prior=run(['--state','-'],first.stdout)
  assert.equal(JSON.parse(prior.stdout).lane,'book')
  const worked=run(['--lane','book','--events','-'],JSON.stringify([evt(s.next,'worked')]))
  assert.equal(JSON.parse(worked.stdout).next.key,'retry:power:double')
  const stateFile=join(mkdtempSync(join(tmpdir(),'walk-')),'after.json')
  t.after(()=>rmSync(dirname(stateFile),{recursive:true,force:true}))
  writeFileSync(stateFile,worked.stdout)
  const again=run(['--state','-','--reopen','study:double','--reason','new check'],worked.stdout)
  assert.equal(JSON.parse(again.stdout).next.key,'study:double')
  const words='The learner wrote: "$(why)"\nand `stopped`.\n'
  const quoted=run(['--state',stateFile,'--reopen','study:double','--reason-file','-'],words)
  assert.equal(JSON.parse(quoted.stdout).next.key,'study:double')
  for(const [args,input,message] of [[['--state','-'],'{',/not valid JSON/],[['--mastery'],'',/unknown option --mastery/],
    [['--state','-','--events','-'],first.stdout,/only one input/],[['--state','-'],'null',/checkpoint must be an object/],
    [['--state','-','--reopen','study:double'],worked.stdout,/--reason-file/],
    [['--state','-','--reopen','study:double','--reason','a','--reason-file',file],worked.stdout,/one of --reason/]]){
    const r=run(args,input)
    assert.equal(r.status,1)
    assert.match(r.stderr,message)
    assert.match(r.stderr,/^error: [^\n]+\n$/)
  }
  assert.match(run(['--guide']).stdout,/id="lesson-log"/)
})

test('reopening a deeper lesson while repairing a miss parks the original question for return',()=>{
  const g=example()
  const interrupted=advance(g,walk(g),3)
  const miss=once(g,interrupted,'miss',{evidence:'confused the exponent with the count'})
  const reopened=walk(g,{state:miss.state,events:[
    reopenEvent(g,miss.state,'learner','study:double','copying is still unclear')
  ]})
  assert.equal(reopened.next.key,'study:double')
  assert.equal(reopened.state.learner.parked[0].key,interrupted.next.key)
  const deeperMiss=once(g,reopened,'miss',{evidence:'added just one card'})
  const retaught=once(g,deeperMiss,'retaught',{method:'matching',evidence:'four cards paired with four counterparts'})
  const back=advance(g,retaught,3)
  assert.equal(back.next.kind,'repair')
  assert.equal(back.next.resume.question,interrupted.next.question)
  assert.equal(back.state.learner.parked.length,0)
  assert.equal(back.counts.learner.repairOpen,true)
})
