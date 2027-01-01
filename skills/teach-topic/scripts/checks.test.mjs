import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {gate,plan,refresh,assess,roles} from './core.mjs'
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
 assert.throws(()=>prepareReaderJobs({...draft,questions:['Why?','WHY']}))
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
test('the dense-array example works and leaves the original intact',()=>{
 function addOne(x){return x+1}
 const a=[3,7]
 assert.deepEqual(a.map(addOne),[4,8])
 assert.deepEqual(a,[3,7])
 assert.deepEqual([4,4].map(addOne),[5,5])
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
