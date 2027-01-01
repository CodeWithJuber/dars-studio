import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {spawnSync} from 'node:child_process'
import {fileURLToPath} from 'node:url'
import {gate,plan,refresh,assess,roles} from './core.mjs'
import {reviewChapter} from '../../review-lesson/references/review.mjs'
import {runPanel} from '../../review-lesson/references/bridge.mjs'
import {prepareReaderJobs,reviewIndependent} from '../../review-lesson/references/independent.mjs'
import {renderGuide,planGuide} from '../../map-prerequisites/references/routes.mjs'
const draft={id:'balance',revision:1,objective:'Distinguish a step from a change',language:'English',prior:'Compare marks',text:'Moving between identical marks leaves the mark unchanged.',questions:['Count changes in A A B A.','Can a move leave the mark unchanged?']}
const fake=role=>({role,id:'balance',revision:1,understood:'ok',gap:'ok',answer:'ok',boundary:'ok',edit:'ok',verdict:'READY'})
const nodes=[{id:'x',needs:['y'],version:1},{id:'y',needs:['z'],version:1},{id:'z',needs:[],version:1}]
test('a bare mode cannot clear duplicate reviews',()=>{
 assert.equal(gate({draft,reports:roles.map(fake),mode:'separate',verified:true,blocker:false}),'REVIEW_PENDING')
})
test('legacy callers can still gather critique, without certifying isolation',async()=>{
 const r=await runPanel(draft,{generate:async j=>fake(j.role),verify:async()=>({verified:true,blocker:false}),revise:async()=>{throw Error('unexpected')},isolated:true})
 assert.equal(r.status,'REVIEW_PENDING')
 assert.equal(r.history[0].reports.length,3)
})
test('the independent path rejects repeated probes and discloses no key',async()=>{
 assert.throws(()=>prepareReaderJobs({...draft,questions:['Why?','WHY']}),/distinct unseen probes/)
 assert.throws(()=>prepareReaderJobs({...draft,questions:['Why?','Why.']}),/distinct unseen probes/)
 const jobs=prepareReaderJobs({...draft,solution:'restricted',learner:'private',comments:'not shown'})
 assert.equal(new Set(jobs.map(j=>j.user)).size,1)
 for(const job of jobs) assert.doesNotMatch(job.user,/restricted|private|not shown/)
 assert.equal((await reviewIndependent(draft)).status,'REVIEW_PENDING')
})
test('a skip and an AI report confer no learning evidence',()=>{
 assert.deepEqual(plan({nodes,goal:'x',skip:['z']}).bypass,['z'])
 assert.equal(assess([{kind:'reader',type:'apply',correct:true,version:1}],1),'open')
 assert.equal(assess([{kind:'learner',type:'skip',version:1,day:1}],1),'skipped')
})
test('one helped item does not count as an independent application',()=>{
 const ev=(type,item,helped,day=1)=>({type,item,helped,kind:'learner',version:1,fresh:true,correct:true,day})
 const events=[ev('explain','a',false),ev('apply','b',true)]
 assert.equal(assess(events,1),'practiced')
 events.push(ev('apply','c',false))
 assert.equal(assess(events,1),'demonstrated')
 events.push(ev('recall','d',false,2))
 assert.equal(assess(events,1),'retained')
})
test('repair at Z reopens dependent work at Y and X',()=>{
 const after=structuredClone(nodes);after[2].version++
 assert.deepEqual(refresh(nodes,after,nodes.map(n=>({...n,status:'demonstrated'}))),[])
})
for(const type of ['map','meaning']) test(type+' sample has answer coverage and working routes',()=>{
 const data=JSON.parse(readFileSync(new URL('../../map-prerequisites/references/'+type+'-example.json',import.meta.url)))
 const out=renderGuide(data),p=planGuide(data)
 assert.ok(p.requiredMapped)
 assert.equal(p.order.at(-1),data.root)
 assert.equal(p.order.length,data.concepts.length)
 for(const c of data.concepts)assert.ok(c.answer&&c.transferAnswer)
 for(const [,t] of out.matchAll(/\]\(#([a-z0-9-]+)\)/g)) assert.ok(out.includes('id="'+t+'"'))
})
test('the shipped map lesson states the results its own function gives',()=>{
 const data=JSON.parse(readFileSync(new URL('../../map-prerequisites/references/map-example.json',import.meta.url)))
 const lesson=id=>data.concepts.find(c=>c.id===id)
 // Take the function from the lesson text, so an edit to either side shows up here.
 const [,name,step]=lesson('return').steps.join(' ').match(/function addOne\((\w+)\) \{ return \w+ \+ (\d+) \}/)
 assert.ok(name)
 const addOne=x=>x+Number(step)
 const lists=s=>[...s.matchAll(/\[(\d+(?:, \d+)*)\]/g)].map(m=>m[1].split(', ').map(Number))
 const numbers=s=>s.match(/\d+/g).map(Number)
 const map=lesson('map'),[start]=lists(map.question),original=[...start]
 const result=start.map(addOne)
 assert.deepEqual(lists(map.steps.at(-1)),[result])
 assert.deepEqual(start,original)
 const [from,to]=lists(map.example)
 assert.deepEqual(from.map(addOne),to)
 assert.deepEqual(lists(map.answer),[lists(map.check)[0].map(addOne)])
 assert.deepEqual(numbers(map.transferAnswer),numbers(map.transfer).map(addOne))
 const unit=lesson('return')
 assert.equal(numbers(unit.answer).at(-1),addOne(numbers(unit.check)[0]))
})

test('learner confusion outranks a retained result, old work and reviewer verdicts',()=>{
 const e=(type,item,day)=>({kind:'learner',version:1,day,type,item,correct:true,helped:false,fresh:true})
 const work=[e('explain','a',1),e('apply','b',1),e('recall','c',2)]
 assert.equal(assess(work,1),'retained')
 work.push({kind:'learner',type:'confused',day:2,version:1})
 assert.equal(assess(work,1),'revisit')
 work.push(e('explain','a',2),e('apply','b',2),{kind:'reader',type:'apply',day:2,version:1})
 assert.equal(assess(work,1),'revisit')
 work.push(e('explain','d',2),e('apply','e',2))
 assert.equal(assess(work,1),'demonstrated')
})

test('complete plan keeps deep foundations, bounded preview never consumes the parent',()=>{
 const n=12000,chain=Array.from({length:n},(_,k)=>({id:'l'+k,version:1,needs:k===n-1?[]:['l'+(k+1)]}))
 const complete=plan({nodes:chain,goal:'l0'})
 assert.equal(complete.order.length,n)
 assert.equal(complete.order[0],'l11999')
 const part=plan({nodes:chain,goal:'l0',maxDepth:2})
 assert.deepEqual(part.frontier,[{id:'l3',returnTo:['l2','l1','l0']}])
 assert.deepEqual(part.order,[])
 const updated=structuredClone(chain);updated.at(-1).version++
 assert.deepEqual(refresh(chain,updated,chain),[])
})
test('cycles even beyond a preview are diagnosed',()=>{
 assert.throws(()=>plan({nodes:[{id:'a',version:1,needs:['b']},{id:'b',version:1,needs:['a']}],goal:'a',maxDepth:0}),/cycle: a -> b -> a/)
})

test('a capped preview examines every link and reports each one it leaves out',()=>{
 const n=(id,...needs)=>({id,needs,version:1})
 const wide=[n('x','a','b','c'),n('a'),n('b','d'),n('c'),n('d')]
 const p=plan({nodes:wide,goal:'x',maxNodes:2})
 assert.deepEqual(p.frontier,[{id:'b',returnTo:['x']},{id:'c',returnTo:['x']}])
 assert.deepEqual(p.order,['a'])
 assert.equal(p.planned,false)
 // The sibling after a depth stop is still planned. Its parent waits.
 const d=plan({nodes:wide,goal:'x',maxDepth:1})
 assert.deepEqual(d.frontier,[{id:'d',returnTo:['b','x']}])
 assert.deepEqual(d.order,['a','c'])
 // One missing lesson needed twice has two exact returns, as in planGuide.
 const shared=[n('x','a','b'),n('a','s'),n('b','s'),n('s')]
 assert.deepEqual(plan({nodes:shared,goal:'x',maxDepth:1}).frontier,[{id:'s',returnTo:['a','x']},{id:'s',returnTo:['b','x']}])
})
test('a shortcut to a shared lesson cannot hide its longer route, in either link order',()=>{
 for(const needs of [['z','y'],['y','z']]){
  const p=plan({nodes:[{id:'x',needs,version:1},...nodes.slice(1)],goal:'x',maxDepth:1})
  assert.deepEqual(new Set(p.frontier.map(f=>f.returnTo[0])),new Set(['x','y']))
  assert.ok(p.frontier.every(f=>f.id==='z'))
  assert.deepEqual(p.order,[])
 }
})
test('known and skipped lessons beyond a cap are settled, not left out',()=>{
 const records=[{id:'y',version:1,status:'demonstrated'}]
 assert.deepEqual(plan({nodes,goal:'x',maxDepth:0,records}),{order:['x'],bypass:[],known:['y'],frontier:[],planned:true})
 assert.deepEqual(plan({nodes,goal:'x',maxNodes:1,skip:['y']}),{order:['x'],bypass:['y'],known:[],frontier:[],planned:true})
})
test('the two planners leave out the same links under a depth limit',()=>{
 const g=JSON.parse(readFileSync(new URL('../../map-prerequisites/references/map-example.json',import.meta.url)))
 const flat=g.concepts.map(c=>({id:c.id,version:1,needs:c.links.filter(l=>l.kind==='required').map(l=>l.to)}))
 for(const depth of [0,1,2,3]){
  const a=planGuide({...g,limits:{depth}}).frontier.filter(f=>f.blocksRoot).map(f=>f.from+'>'+f.to).sort()
  const b=plan({nodes:flat,goal:g.root,maxDepth:depth}).frontier.map(f=>f.returnTo[0]+'>'+f.id).sort()
  assert.deepEqual(b,a,'depth '+depth)
 }
})
test('malformed planner and review input names the problem',()=>{
 assert.throws(()=>plan({nodes:[null],goal:'x'}),/invalid or duplicate node/)
 assert.throws(()=>plan({nodes,goal:'x',records:[null]}),/invalid records/)
 assert.throws(()=>gate({draft:null}),/incomplete draft/)
 assert.throws(()=>assess([null],1),/malformed event/)
})

// A callback that never settles. Mock time moves only once the callback is waiting, so no test races a real clock.
const hang=(t,ms,seen)=>(...args)=>new Promise(()=>{
 args.at(-1).signal.addEventListener('abort',()=>seen.push('aborted'))
 queueMicrotask(()=>t.mock.timers.tick(ms))
})
const ready={generate:async j=>fake(j.role),verify:async()=>({verified:true,blocker:true}),revise:async()=>{throw Error('unexpected')}}
test('a hung verifier or reviser is aborted and leaves the review unfinished',async t=>{
 t.mock.timers.enable({apis:['setTimeout']})
 const seen=[]
 const v=await runPanel(draft,{...ready,verify:hang(t,5000,seen),timeoutMs:5000})
 assert.deepEqual(seen,['aborted'])
 assert.equal(v.status,'VERIFICATION_PENDING')
 assert.equal(v.history[0].verificationError,'timeout')
 const r=await runPanel(draft,{...ready,revise:hang(t,5000,seen),timeoutMs:5000})
 assert.deepEqual(seen,['aborted','aborted'])
 assert.equal(r.status,'REVISE')
 assert.equal(r.history[0].revisionError,'timeout')
 assert.equal(r.draft.revision,1)
})
test('an objection survives a hung verifier, and a real callback error still reaches the host',async t=>{
 t.mock.timers.enable({apis:['setTimeout']})
 const seen=[]
 const r=await reviewChapter(draft,{runReader:async p=>({...fake(p.role),verdict:'REVISE'}),verify:hang(t,9000,seen),
  revise:hang(t,9000,seen),timeoutMs:9000})
 assert.equal(r.status,'REVISE')
 assert.deepEqual([r.history[0].verificationError,r.history[0].revisionError],['timeout','timeout'])
 await assert.rejects(runPanel(draft,{...ready,verify:async()=>{throw Error('key file missing')}}),/key file missing/)
 await assert.rejects(runPanel(draft,{...ready,timeoutMs:0}),/timeout/)
})
test('every review timer is cleared once its callback settles',async t=>{
 const set=t.mock.method(globalThis,'setTimeout'),clear=t.mock.method(globalThis,'clearTimeout')
 const next={...draft,revision:2,text:'Compare the marks before and after one move.'}
 const r=await runPanel(draft,{generate:async j=>({...fake(j.role),revision:JSON.parse(j.user).revision}),
  verify:async d=>({verified:true,blocker:d.revision===1}),revise:async()=>next})
 assert.equal(r.status,'REVIEW_PENDING')
 const started=set.mock.calls.map(c=>c.result),stopped=new Set(clear.mock.calls.map(c=>c.arguments[0]))
 assert.equal(started.length,9)
 assert.ok(started.every(x=>stopped.has(x)))
})
test('core CLI reads a file or standard input and explains bad input without a stack trace',()=>{
 const script=fileURLToPath(new URL('./core.mjs',import.meta.url))
 const run=(args,input)=>spawnSync(process.execPath,[script,...args],{encoding:'utf8',input})
 const ok=run(['plan','-'],JSON.stringify({nodes,goal:'x'}))
 assert.equal(ok.status,0)
 assert.deepEqual(JSON.parse(ok.stdout).order,['z','y','x'])
 assert.equal(JSON.parse(run(['gate','-'],JSON.stringify({draft})).stdout),'VERIFICATION_PENDING')
 for(const [args,input,message] of [[[],'',/Usage/],[['toString','-'],'{}',/Usage/],[['plan','-'],'{',/not valid JSON/],
  [['plan','-'],'null',/JSON object/],[['plan','-'],JSON.stringify({nodes,goal:'q'}),/bad goal/],[['plan','/no/such.json'],'',/cannot read/]]){
  const r=run(args,input)
  assert.equal(r.status,2)
  assert.equal(r.stdout,'')
  assert.match(r.stderr,message)
  assert.match(r.stderr,/^error: [^\n]+\n$/)
 }
})
