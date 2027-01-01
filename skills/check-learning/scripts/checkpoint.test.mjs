// Synthetic records only. These tests do not measure any person or any review schedule.
import test from 'node:test'
import assert from 'node:assert/strict'
import {mkdtempSync,rmSync,writeFileSync} from 'node:fs'
import {spawnSync} from 'node:child_process'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import {fileURLToPath} from 'node:url'
import {add,create,defaultIntervals,due,parse,record} from './checkpoint.mjs'

const d0='2026-01-01'
const item=(id,extra={})=>({id,idea:'Idea '+id,state:'practice',lastShown:d0,nextDue:'2026-01-02',seed:1,interval:1,...extra})
const state=(...items)=>({version:1,items})
const only=s=>s.items[0]
const go=(s,outcome,date,options)=>record(s,{id:only(s).id,outcome},{date,...options})

test('an idea starts as practice and the first check is due the next day',()=>{
  const s=add(create(),{id:'equal-groups',idea:'Equal groups keep a ratio',group:'ratios'},{date:d0})
  assert.deepEqual(s,state({id:'equal-groups',idea:'Equal groups keep a ratio',state:'practice',lastShown:d0,
    nextDue:'2026-01-02',seed:1,interval:1,group:'ratios'}))
  assert.throws(()=>add(s,{id:'equal-groups',idea:'Again'},{date:d0}),/duplicate item equal-groups/)
  assert.throws(()=>add(s,{id:'b',idea:'B',name:'someone'},{date:d0}),/unknown field item.name/)
})
test('delayed unaided successes move demonstrated to retained along expanding intervals',()=>{
  let s=go(state(item('a')),'unaided',d0)
  assert.deepEqual([only(s).state,only(s).interval,only(s).nextDue],['demonstrated',1,'2026-01-02'])
  const seen=[]
  for(let i=0;i<5;i++){
    s=go(s,'unaided',only(s).nextDue)
    assert.equal(only(s).state,'retained')
    seen.push(only(s).interval)
  }
  assert.deepEqual(seen,[3,7,21,60,60])
  assert.deepEqual(defaultIntervals,[1,3,7,21,60])
})
test('a success on the same day or before the due day changes neither evidence nor schedule',()=>{
  const s=state(item('a',{state:'demonstrated',interval:7,nextDue:'2026-01-08'}))
  for(const date of [d0,'2026-01-07']){
    const r=only(go(s,'unaided',date))
    assert.deepEqual([r.state,r.interval,r.nextDue,r.lastShown,r.seed],['demonstrated',7,'2026-01-08',date,2])
  }
  assert.equal(only(go(s,'unaided','2026-01-08')).state,'retained')
  assert.equal(only(go(s,'unaided','2026-02-20')).state,'retained')
})
test('help or a miss shortens the interval and never upgrades the evidence',()=>{
  for(const from of ['practice','helped','demonstrated','retained'])for(const date of [d0,'2026-03-01']){
    const s=state(item('a',{state:from,interval:21,nextDue:'2026-01-22'}))
    const helped=only(go(s,'helped',date)),missed=only(go(s,'missed',date))
    assert.deepEqual([helped.state,helped.interval],['helped',7])
    assert.deepEqual([missed.state,missed.interval],['practice',1])
    assert.ok(helped.nextDue>date&&missed.nextDue>date)
  }
  assert.equal(only(go(state(item('a')),'helped',d0)).interval,1)
  // After help, one success shows the idea again. Retention needs another delayed check.
  const back=go(go(state(item('a',{state:'retained'})),'helped','2026-01-02'),'unaided','2026-01-03')
  assert.equal(only(back).state,'demonstrated')
})
test('every attempt changes the seed and leaves the input and other items alone',()=>{
  const s=state(item('a'),item('b')),before=JSON.stringify(s)
  for(const outcome of ['unaided','helped','missed']){
    const r=go(s,outcome,d0)
    assert.equal(r.items[0].seed,2)
    assert.deepEqual(r.items[1],s.items[1])
  }
  assert.equal(JSON.stringify(s),before)
})
test('intervals can be replaced and must rise',()=>{
  const s=state(item('a',{state:'demonstrated'}))
  assert.equal(only(go(s,'unaided','2026-01-02',{intervals:[2,5]})).interval,2)
  for(const intervals of [[],[3,1],[1,1],[0,2],[1.5],['1'],[1,9999],'1,3'])
    assert.throws(()=>go(s,'unaided','2026-01-02',{intervals}),/intervals must be rising/)
})
test('unknown ids and outcomes, impossible dates and a clock running backwards fail',()=>{
  const s=state(item('a'))
  for(const [attempt,date,message] of [[{id:'z',outcome:'unaided'},d0,/unknown item z/],[{id:'a',outcome:'passed'},d0,/outcome must be one of/],
    [{id:'a',outcome:'helped',score:9},d0,/unknown field attempt.score/],[{id:'a'},d0,/missing field outcome/],
    [{id:'a',outcome:'missed'},'2025-12-31',/last shown on 2026-01-01/],[{id:'a',outcome:'missed'},'2026-02-30',/real day/],
    [{id:'a',outcome:'missed'},null,/real day/]])
    assert.throws(()=>record(s,attempt,{date}),message)
})
test('a state is checked field by field, without running getters',()=>{
  for(const [patch,message] of [[{id:'A b'},/items\[0\].id/],[{idea:' '},/one line/],[{idea:'a\nb'},/one line/],[{idea:'x'.repeat(201)},/at most 200/],
    [{state:'mastered'},/state must be one of/],[{lastShown:'yesterday'},/real days/],[{nextDue:d0},/nextDue must be after lastShown/],
    [{seed:0},/seed/],[{interval:0},/interval/],[{interval:4000},/interval/],[{group:''},/group/],[{email:'x'},/unknown field items\[0\].email/]])
    assert.throws(()=>parse(state(item('a',patch))),message)
  const {seed,...partial}=item('a')
  assert.throws(()=>parse(state(partial)),/missing field seed/)
  assert.throws(()=>parse(state(Object.defineProperty(item('a'),'idea',{get(){throw Error('ran')}}))),/missing field idea/)
  assert.throws(()=>parse(state(item('a'),item('a'))),/duplicate item a/)
  assert.throws(()=>parse({version:1,items:[,]}),/unexpected shape for items\[0\]/)
  for(const [raw,message] of [[null,/unexpected shape/],[[],/unexpected shape/],[{version:2,items:[]},/version must be 1/],
    [{version:1,items:{}},/must be an array/],[{version:1,items:[],learner:'x'},/unknown field checkpoint.learner/]])
    assert.throws(()=>parse(raw),message)
})
test('due lists only what is due, longest overdue first',()=>{
  const s=state(item('late',{nextDue:'2026-01-05'}),item('b'),item('a'),item('future',{nextDue:'2026-01-11'}))
  assert.deepEqual(due(s,{date:'2026-01-10'}).map(x=>x.id),['a','b','late'])
  assert.deepEqual(due(s,{date:d0}),[])
})
test('neighbours share a group only when no order can avoid it',()=>{
  const clashes=list=>list.filter((x,i)=>i&&x.group!==undefined&&x.group===list[i-1].group).length
  // Try every mix of up to three groups and some ungrouped items. Compare with the exact lower bound.
  for(let a=0;a<6;a++)for(let b=0;b<5;b++)for(let c=0;c<4;c++)for(let free=0;free<3;free++){
    const groups=[...Array(a).fill('a'),...Array(b).fill('b'),...Array(c).fill('c'),...Array(free).fill(undefined)]
    const s=state(...groups.map((group,i)=>item('i'+i,{nextDue:'2026-01-'+String(2+i%5).padStart(2,'0'),...(group?{group}:{})})))
    const out=due(s,{date:'2026-02-01'}),n=groups.length
    assert.equal(new Set(out.map(x=>x.id)).size,n)
    assert.equal(clashes(out),Math.max(0,2*Math.max(a,b,c)-n-1),[a,b,c,free].join())
  }
})
test('CLI carries a checkpoint through a whole cycle and never needs learner words in the shell',t=>{
  const dir=mkdtempSync(join(tmpdir(),'checkpoint-')),file=join(dir,'s.json'),idea=join(dir,'idea.txt')
  t.after(()=>rmSync(dir,{recursive:true,force:true}))
  const run=(args,input)=>spawnSync(process.execPath,[fileURLToPath(new URL('./checkpoint.mjs',import.meta.url)),...args],{encoding:'utf8',input})
  const next=(args,input)=>{
    const r=run(args,input)
    assert.equal(r.status,0,r.stderr)
    return r.stdout
  }
  writeFileSync(file,next(['new']))
  writeFileSync(idea,'Equal groups keep "$(the ratio)"\n')
  let s=next(['add',file,'--id','groups','--idea-file',idea,'--group','ratios','--date',d0])
  assert.equal(JSON.parse(s).items[0].idea,'Equal groups keep "$(the ratio)"')
  s=next(['record','-','--id','groups','--outcome','unaided','--date',d0],s)
  const listed=JSON.parse(next(['due','-','--date','2026-01-02'],s))
  assert.deepEqual([listed.date,listed.due.length,listed.due[0].seed],['2026-01-02',1,2])
  s=next(['record','-','--id','groups','--outcome','unaided','--date','2026-01-02','--intervals','1,4'],s)
  assert.deepEqual([only(JSON.parse(s)).state,only(JSON.parse(s)).nextDue],['retained','2026-01-06'])
  assert.equal(JSON.parse(next(['add','-','--id','b','--idea','Fixed text'],s)).items.length,2)
  for(const [args,message] of [[[],/Usage/],[['new','x'],/Usage/],[['forget','-'],/Usage/],[['record','-','--outcome','helped'],/--id is required/],
    [['record','-','--id','groups'],/--outcome is required/],[['add','-','--id','c'],/--idea-file or --idea/],
    [['add','-','--id','c','--idea-file','-'],/only one input/],[['due','-','--date','soon'],/real day/],[['due','-','--id','a'],/unknown option --id/]]){
    const r=run(args,s)
    assert.equal(r.status,2)
    assert.equal(r.stdout,'')
    assert.match(r.stderr,message)
    assert.match(r.stderr,/^error: [^\n]+\n$/)
  }
})
