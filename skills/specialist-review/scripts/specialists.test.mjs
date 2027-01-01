// Synthetic unit tests. No model, network or review claims.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, readdirSync, mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { spawnSync } from 'node:child_process'
import { roles, prepare, reconcile, runWithHost } from './specialists.mjs'
const sample=fileURLToPath(new URL('../references/example.json',import.meta.url))
const packet=JSON.parse(readFileSync(sample,'utf8'))
const report=j=>({
  id:packet.id,revision:1,role:j.role,taskHash:j.taskHash,
  anchor:'A second jug',finding:'synthetic '+j.role,evidence:'simulated for program test',repair:'illustrative repair only',
  retest:'synthetic transfer question',verdict:'CLEAR',
  references:roles.find(x=>x.id===j.role).sources?
    ['source','alternative'].map(k=>({url:'https://example.invalid/'+k,locator:'test',claim:'test only',openedOn:'2026-01-01'})):[]
})
const ledger=(p=packet)=>({
  runId:'unit',authorSessionId:'writer',usedSessionIds:['prior-review','editor'],
  records:prepare(p).map(j=>({runId:'unit',fresh:true,isolated:true,sessionId:'unit-'+j.role,
    taskHash:j.taskHash,role:j.role,report:report(j)}))
})
test('14 independent jobs plus a requested reflection, no automatic approval',()=>{
  assert.equal(prepare(packet).length,14)
  const p={...packet,quran:true}
  const jobs=prepare(p)
  assert.equal(jobs.length,15)
  assert.equal(new Set(jobs.map(j=>j.system)).size,15)
  assert.equal(new Set(jobs.map(j=>j.taskHash)).size,15)
  for(const j of jobs) assert.deepEqual(JSON.parse(j.user).questions,p.questions)
  assert.equal(reconcile(p,ledger(p)).status,'VERIFY_RECORDS')
})
test('hidden fields, keys, reused probes and impossible dates stop packet release',()=>{
  for(const patch of [{answerKey:'secret'},{prior:'Teacher notes: leaked'},{text:'Answer key: 5'},{quran:'false'},
    {asOf:'2026-02-30'},{id:''},{questions:['Check!',' check? ']},{questions:['A second jug','changed']}])
    assert.throws(()=>prepare({...packet,...patch}))
  assert.throws(()=>prepare(Object.defineProperty({...packet},'prior',{get(){throw new Error('read accessor')}})),/missing field/)
})
test('changed material, source, cutoff, hidden precondition or revision invalidates prior receipts',()=>{
  for(const patch of [{text:'New wording'},{figure:'New frame'},{revision:2},{language:'Urdu'},{asOf:'2026-02-01'},
    {routes:'Repaired child'},{sources:'Changed evidence'},{prior:'Earlier assumption changed'},{quran:true}]){
    assert.throws(()=>reconcile({...packet,...patch},ledger()),/stale/)
  }
})
test('author, earlier session, another reviewer, incorrect run and wrong hash rejected',()=>{
  for(const patch of [{sessionId:'writer'},{sessionId:'editor'},{sessionId:'prior-review'},{sessionId:'unit-visualization'},
    {runId:'another'},{taskHash:'different'},{fresh:false},{isolated:false},{role:'other'},{sessionId:''}]){
    const l=ledger()
    Object.assign(l.records[0],patch)
    assert.throws(()=>reconcile(packet,l))
  }
})
test('copied report, wrong data, missing sources or unrelated anchor stop reconciliation',()=>{
  for(const patch of [{finding:'synthetic visualization'},{role:'teacher'},{anchor:'does not occur here'},{evidence:''},{revision:2},
    {verdict:'APPROVED'},{id:'different'},{secret:'hidden'},{references:[{}]}]){
    const l=ledger()
    Object.assign(l.records[0].report,patch)
    assert.throws(()=>reconcile(packet,l))
  }
  const l=ledger()
  l.records.find(r=>r.role==='history').report.references=[]
  assert.throws(()=>reconcile(packet,l),/source/)
  const q={...packet,quran:true}
  const ql=ledger(q)
  ql.records.find(r=>r.role==='quran').report.references.pop()
  assert.throws(()=>reconcile(q,ql),/source/)
})
test('a missing role and a pending role stay visible alongside an objection',()=>{
  const l=ledger()
  l.records.pop()
  l.records[2].report.verdict='PENDING'
  assert.equal(reconcile(packet,l).status,'REVIEW_PENDING')
  l.records[1].report.verdict='REVISE'
  const r=reconcile(packet,l)
  assert.equal(r.status,'REVISE')
  assert.deepEqual(r.revise,['visualization'])
  assert.deepEqual(r.pending,['doubts','rigor'])
})
function simulated(){
  const open=new Set()
  return {
    authorSessionId:'author',usedSessionIds:['previous'],opened:[],sent:[],open,
    preflight:async (_,ctx)=>({runId:ctx.runId,safeToShare:true,unseen:true}),
    async openSession(role,ctx){
      assert.ok(open.size<3)
      open.add(role)
      this.opened.push([role,ctx.tools])
      return {sessionId:role,fresh:true,isolated:true}
    },
    async runSpecialist(job,{runId,sessionId}){
      assert.ok(open.has(sessionId))
      this.sent.push(job.role)
      return {runId,sessionId,report:report(job)}
    },
    async closeSession(id){open.delete(id)}
  }
}
test('host jobs are bound to unique sessions in limited waves, research tools scoped',async()=>{
  const host=simulated()
  const result=await runWithHost(packet,host,{wave:3})
  assert.equal(result.status,'VERIFY_RECORDS')
  assert.equal(result.reported.length,14)
  assert.equal(host.open.size,0)
  assert.equal(host.opened.find(r=>r[0]==='history')[1],'public-research')
  assert.equal(host.opened.find(r=>r[0]==='intuition')[1],'none')
})
test('host, clearance, session and delivery failures stay pending',async()=>{
  assert.equal((await runWithHost(packet,null)).status,'REVIEW_PENDING')
  let h=simulated()
  h.preflight=async (_,ctx)=>({runId:ctx.runId,safeToShare:false,unseen:true})
  assert.equal((await runWithHost(packet,h)).status,'REVIEW_PENDING')
  assert.equal(h.sent.length,0)
  h=simulated()
  h.openSession=async()=>({sessionId:'author',fresh:true,isolated:true})
  assert.equal((await runWithHost(packet,h)).pending.length,14)
  assert.equal(h.sent.length,0)
  h=simulated()
  h.runSpecialist=async()=>{throw new Error('lost receipt')}
  assert.equal((await runWithHost(packet,h)).pending.length,14)
  assert.equal(h.open.size,0)
})
test('CLI creates separate jobs in a fresh directory and refuses to overwrite it',()=>{
  const d=mkdtempSync(join(tmpdir(),'specialist-fixture-'))
  try{
    const out=join(d,'jobs')
    const args=[fileURLToPath(new URL('./specialists.mjs',import.meta.url)),'prepare',sample,out]
    assert.equal(spawnSync(process.execPath,args).status,0)
    assert.equal(readdirSync(out).length,14)
    assert.notEqual(spawnSync(process.execPath,args).status,0)
  }finally{rmSync(d,{recursive:true,force:true})}
})
