import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {spawnSync} from 'node:child_process'
import {fileURLToPath} from 'node:url'
import {compile,jobs,report} from './course.mjs'
import {fullGuide,walk} from '../../map-prerequisites/references/walk.mjs'
const get=(file='course')=>JSON.parse(readFileSync(new URL('../references/'+file+'.json',import.meta.url)))
const o={today:'2026-12-29'}
test('independent inventory catches a whole missing concept or hidden child',()=>{
 for(const i of [0,1]){const c=get();c.lessons.splice(i,1);assert.throws(()=>compile(c,o),/lacks a lesson/)}
 const c=get();c.lessons[0].needs=[];c.lessons[0].foundation='Unconnected';assert.throws(()=>compile(c,o),/Unreached/)
})
test('child needs the same historical, visual, rigorous and transfer work as its parent',()=>{
 const expected={historySource:/History source missing/,reasoning:/Missing .*reasoning/,sources:/Missing .*sources/}
 for(const i of [0,1]) for(const field of ['historySource','history','visual','readout','intervention','misconception','loss','decision','transferAnswer','frontier','reasoning','sources']){
   const c=get();delete c.lessons[i][field]
   assert.throws(()=>compile(c,o),expected[field]??RegExp(c.lessons[i].id+' needs '+field+'$'),field)
 }
})
test('no blank parent result, repeated visual, unknown first use or missing argument',()=>{
 for(const [edit,message] of [[l=>l.needs[0].changed='',/needs changed/],[l=>l.alt=l.visual,/repeated evidence in .* explanation/],
   [l=>l.needs[0].before='later',/Unknown first use later/],[l=>l.reasoning.splice(1),/Missing intermediate step/],
   [l=>l.history='TODO',/needs history/],[l=>l.loss='Same as above',/needs loss/],[l=>l.loss='???',/needs loss/],
   [l=>l.loss='a\u2028b',/needs loss/],[l=>l.probes[0]=l.question,/repeated evidence in .* assessment/]]){
  const c=get();edit(c.lessons[0]);assert.throws(()=>compile(c,o),message)
 }
})
test('construction before the first contested move, link back and answers at the end',()=>{
 const c=get(),{guide}=compile(c,o),md=fullGuide(guide),p=c.lessons[0],edge=p.needs[0]
 assert.ok(md.indexOf(edge.resume)<md.indexOf(p.intervention))
 assert.ok(md.indexOf(p.intervention)<md.indexOf(p.model))
 assert.ok(md.includes('(#resume-log-count-1)'))
 assert.ok(md.indexOf(p.answer)>md.indexOf(c.lessons[1].transfer))
 assert.ok(!md.includes(p.probes[0]))
 const first=walk(guide,{lane:'book'})
 assert.deepEqual(first.window.map(x=>x.key),['study:double','retry:log-count:double','study:log-count'])
 assert.equal(first.window[1].question,edge.resume)
})
test('15 specialist jobs plus 3 readers, no hidden answers or private metadata',()=>{
 const c=get()
 c.learner='private name'
 const pack=jobs(c,'log-count',o)
 assert.equal(pack.status,'prepared-only')
 assert.equal(pack.readerJobs.length,3)
 assert.equal(pack.specialistJobs.length,15)
 for(const assignment of [...pack.readerJobs,...pack.specialistJobs]){
  for(const l of c.lessons){
   assert.ok(assignment.user.includes(l.title))
   for(const x of [l.answer,l.transferAnswer,c.learner])assert.ok(!assignment.user.includes(x))
  }
 }
 const rev=pack.revisionKey
 c.lessons[1].visual+=' Count once.'
 assert.notEqual(jobs(c,'log-count',o).revisionKey,rev)
})
test('a photo interpretation needs no mathematics and can omit religious reflection',()=>{
 const c=get('photograph')
 const p=jobs(c,c.root,o)
 assert.equal(p.specialistJobs.length,14)
 assert.ok(!p.specialistJobs.some(j=>j.role==='quran'))
 assert.equal(report(c,o).structuralCoverage,1)
 assert.ok(fullGuide(compile(c,o).guide).includes('shutters'))
})
test('future and impossible dates fail, missing evidence is visible even in a full draft',()=>{
 const c=get()
 for(const today of ['2026-12-28','2026-02-29'])assert.throws(()=>compile(c,{today}),/calendar/)
 const a=report(c,o)
 assert.equal(a.status,'draft-only')
 assert.equal(a.unfinished.learning,'unassessed')
 assert.deepEqual(a.sourceRecords.map(x=>x.status),['pending','pending'])
 c.research={'double':{units:[{id:'not-this'}]}}
 assert.equal(report(c,o).sourceRecords[1].status,'invalid')
})
test('exposed probes and copied answer text stay out of blind dispatch',()=>{
 const c=get()
 c.lessons[1].alt=c.lessons[0].probes[1]
 assert.throws(()=>jobs(c,c.root,o),/Support repeats a key or probe/)
 const e=get()
 e.lessons[0].prior=e.lessons[0].answer
 assert.throws(()=>jobs(e,e.root,o),/Key or probe appears in teaching text/)
})

test('a report reads the clock once, so midnight cannot split the course from its research',()=>{
 const c=get(),research=JSON.parse(readFileSync(new URL('../../research-topic/references/example.json',import.meta.url)))
 c.asOf='2026-12-29'
 research.units.push({id:'double',question:'How?',at:'start'})
 c.research={double:research}
 // Each further reading would be a day later.
 let reads=0
 const clock=()=>new Date(2026,11,29+reads++,23,59,59)
 const late=report(c,{clock})
 assert.equal(reads,1)
 assert.deepEqual(late,report(c,{today:'2026-12-29'}))
})
test('CLI takes standard input, keeps Markdown for read and reports bad input in one line',()=>{
 const script=fileURLToPath(new URL('./course.mjs',import.meta.url)),input=JSON.stringify(get())
 const run=(args,stdin=input)=>spawnSync(process.execPath,[script,...args],{encoding:'utf8',input:stdin})
 assert.equal(JSON.parse(run(['check','-','-',o.today]).stdout).status,'draft-only')
 assert.match(run(['read','-','-',o.today]).stdout,/^# [^\n]+#lesson-log-count/)
 assert.equal(JSON.parse(run(['jobs','-','log-count',o.today]).stdout).specialistJobs.length,15)
 for(const [args,stdin,message] of [[[],'',/Usage/],[['check','-','-','soon'],input,/calendar/],[['check','-'],'[',/not valid JSON/],
  [['jobs','-','nope',o.today],input,/Choose a concept/]]){
  const r=run(args,stdin)
  assert.equal(r.status,2)
  assert.equal(r.stdout,'')
  assert.match(r.stderr,message)
  assert.match(r.stderr,/^error: [^\n]+\n$/)
 }
})
