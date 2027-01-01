// Synthetic unit tests. No model, network or review claims.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, readdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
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
  for(const [patch,message] of [[{answerKey:'secret'},/unknown field record.answerKey/],[{prior:'Teacher notes: leaked'},/hidden answer or private note/],
    [{text:'Answer key: 5'},/hidden answer or private note/],[{quran:'false'},/bad unit, date or revision/],
    [{asOf:'2026-02-30'},/bad unit, date or revision/],[{id:''},/bad unit, date or revision/],
    [{questions:['Check!',' check? ']},/reused probe/],[{questions:['A second jug','changed']},/reused probe/]])
    assert.throws(()=>prepare({...packet,...patch}),message)
  assert.throws(()=>prepare(Object.defineProperty({...packet},'prior',{get(){throw new Error('read accessor')}})),/missing field/)
})
test('changed material, source, cutoff, hidden precondition or revision invalidates prior receipts',()=>{
  for(const patch of [{text:'New wording'},{figure:'New frame'},{revision:2},{language:'Urdu'},{asOf:'2026-02-01'},
    {routes:'Repaired child'},{sources:'Changed evidence'},{prior:'Earlier assumption changed'},{quran:true}]){
    assert.throws(()=>reconcile({...packet,...patch},ledger()),/stale/)
  }
})
test('author, earlier session, another reviewer, incorrect run and wrong hash rejected',()=>{
  for(const [message,...patches] of [
    [/session reused or unconfirmed/,{sessionId:'writer'},{sessionId:'editor'},{sessionId:'prior-review'},{fresh:false},{isolated:false},{sessionId:''}],
    [/stale or misbound task/,{runId:'another'},{taskHash:'different'}],
    [/unknown or duplicate role/,{role:'other'}]
  ])for(const patch of patches){
    const l=ledger()
    Object.assign(l.records[0],patch)
    assert.throws(()=>reconcile(packet,l),message)
  }
  // The first record takes the second reviewer's session, so the second one is refused.
  const l=ledger()
  l.records[0].sessionId='unit-visualization'
  assert.throws(()=>reconcile(packet,l),/session reused/)
})
test('copied report, wrong data, missing sources or unrelated anchor stop reconciliation',()=>{
  for(const [patch,message] of [[{finding:'synthetic visualization'},/copied report observations/],[{role:'teacher'},/mismatched report/],
    [{anchor:'does not occur here'},/unknown lesson anchor/],[{evidence:''},/invalid report fields/],[{revision:2},/mismatched report/],
    [{verdict:'APPROVED'},/invalid report fields/],[{id:'different'},/mismatched report/],[{hidden:'note'},/unknown field record.hidden/],
    [{references:[{}]},/missing field url/]]){
    const l=ledger()
    Object.assign(l.records[0].report,patch)
    // The same wording from a second reviewer is a copy even when the roles differ.
    if(patch.finding)for(const k of ['evidence','repair','retest'])l.records[0].report[k]=l.records[1].report[k]
    assert.throws(()=>reconcile(packet,l),message)
  }
  for(const url of ['http://example.invalid/a','https://user:' + 'pw@example.invalid/a','file:///a']){
    const l=ledger()
    l.records.find(r=>r.role==='history').report.references[0].url=url
    assert.throws(()=>reconcile(packet,l),/absolute https URL/)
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
    const again=spawnSync(process.execPath,args,{encoding:'utf8'})
    assert.equal(again.status,1)
    assert.match(again.stderr,/^error: EEXIST[^\n]*\n$/)
  }finally{rmSync(d,{recursive:true,force:true})}
})

const some=['doubts','intuition']
test('a chosen subset runs in panel order with unchanged briefs and never reads as the full panel',()=>{
  const full=prepare(packet),jobs=prepare(packet,{roles:some})
  assert.deepEqual(jobs,full.filter(j=>some.includes(j.role)))
  const l=ledger()
  l.records=l.records.filter(r=>some.includes(r.role))
  const r=reconcile(packet,l,{roles:some})
  assert.equal(r.status,'VERIFY_RECORDS')
  assert.equal(r.scope,'selected')
  assert.deepEqual(r.roles,['intuition','doubts'])
  assert.match(r.limits,/not the full panel/)
  // The same ledger without the selection is an unfinished full panel.
  const whole=reconcile(packet,l)
  assert.equal(whole.scope,'full')
  assert.equal(whole.status,'REVIEW_PENDING')
  assert.equal(whole.pending.length,12)
  assert.throws(()=>reconcile(packet,ledger(),{roles:some}),/unknown or duplicate role/)
  assert.equal(reconcile(packet,ledger(),{roles:full.map(j=>j.role)}).scope,'full')
})
test('unknown, repeated, empty and mistyped selections fail',()=>{
  for(const [roles,message] of [[['oracle'],/unknown role oracle/],[['doubts','doubts'],/duplicate role/],[[],/nonempty list/],
    ['doubts',/nonempty list/],[[1],/nonempty list/],[null,/nonempty list/]])
    assert.throws(()=>prepare(packet,{roles}),message)
})
test('the packet flag alone decides the Quranic review',()=>{
  assert.throws(()=>prepare(packet,{roles:['quran']}),/unknown role quran for this packet. Its own flag controls it/)
  const on={...packet,quran:true}
  assert.deepEqual(prepare(on,{roles:['doubts']}).map(j=>j.role),['doubts','quran'])
  assert.deepEqual(prepare(on,{roles:['quran','doubts']}).map(j=>j.role),['doubts','quran'])
})
test('a host runs only the chosen roles and the result names them',async()=>{
  const host=simulated()
  const r=await runWithHost(packet,host,{roles:some})
  assert.deepEqual(host.sent,['intuition','doubts'])
  assert.deepEqual([r.status,r.scope,r.roles],['VERIFY_RECORDS','selected',['intuition','doubts']])
  const none=await runWithHost(packet,null,{roles:some})
  assert.deepEqual([none.status,none.scope,none.pending],['REVIEW_PENDING','selected',['intuition','doubts']])
  await assert.rejects(runWithHost(packet,host,{roles:['oracle']}),/unknown role/)
})
test('CLI selects roles for both commands',()=>{
  const d=mkdtempSync(join(tmpdir(),'specialist-fixture-'))
  try{
    const run=(args,input)=>spawnSync(process.execPath,[fileURLToPath(new URL('./specialists.mjs',import.meta.url)),...args],{encoding:'utf8',input})
    const made=run(['prepare','-',join(d,'jobs'),'--roles','intuition,doubts'],JSON.stringify(packet))
    assert.deepEqual(JSON.parse(made.stdout),{prepared:['intuition','doubts'],scope:'selected',status:'REVIEW_PENDING'})
    assert.deepEqual(readdirSync(join(d,'jobs')).sort(),['doubts.json','intuition.json'])
    const l=ledger(),file=join(d,'ledger.json')
    l.records=l.records.filter(r=>some.includes(r.role))
    writeFileSync(file,JSON.stringify(l))
    const done=run(['reconcile',sample,file,'--roles','intuition,doubts'])
    assert.equal(done.status,0)
    assert.equal(JSON.parse(done.stdout).scope,'selected')
    assert.equal(run(['reconcile',sample,file]).status,2)
    const bad=run(['reconcile',sample,file,'--roles','oracle'])
    assert.equal(bad.status,1)
    assert.match(bad.stderr,/^error: unknown role oracle\n$/)
  }finally{rmSync(d,{recursive:true,force:true})}
})
