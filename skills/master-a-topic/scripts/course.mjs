// Compile lessons once for the route and both panels. No network or grading.
import {digest as sig,hostDate,isConcrete,isDay as date,isLine,isPositive,need,norm,runCLI} from '../../teach-topic/scripts/shared.mjs'
import {walk, fullGuide} from '../../map-prerequisites/references/walk.mjs'
import {prepareReaderJobs} from '../../review-lesson/references/independent.mjs'
import {prepare} from '../../specialist-review/scripts/specialists.mjs'
import {audit} from '../../research-topic/scripts/audit.mjs'
const fail=m=>need(false,m)
// A lesson may not fill a field with an evasion that a research ledger could honestly record.
const evasions=['none','pending','placeholder','same as above','see above','ok','yes']
const text=s=>isLine(s)&&isConcrete(s,{also:evasions})
const arr=(a,k)=>Array.isArray(a)&&a.length?a:fail('Missing '+k)
function fields(o,names,where){
 for(const k of names.split(' '))if(!text(o?.[k]))fail(where+' needs '+k)
}
function unique(xs,where){
 if(xs.some(x=>!text(x))||new Set(xs.map(norm)).size!==xs.length)fail('Empty or repeated evidence in '+where)
}
function index(items,name){
 const result=new Map()
 for(const row of arr(items,name)){
   if(!text(row?.id)||result.has(row.id))fail(name+' has duplicate or invalid id '+row?.id)
   result.set(row.id,row)
 }
 return result
}
export function compile(course,{clock,today=hostDate(clock?.())}={}){
 fields(course,'scope language root asOf','course')
 if(!date(course.asOf)||!date(today)||course.asOf>today)fail('Use an actual calendar cutoff no later than today')
 if(typeof course.quran!=='boolean')fail('Set quran from the requested teaching context')
 const inv=index(course.inventory,'inventory'),lessons=index(course.lessons,'lessons')
 const holes=[],noted=new Set(), concepts=[]
 for(const [id,item] of inv){
   fields(item,'need firstUse origin','inventory '+id)
   if(!lessons.has(id))holes.push(id+' lacks a lesson at '+item.firstUse)
 }
 for(const id of lessons.keys())if(!inv.has(id))holes.push(id+' is outside the frozen inventory')
 if(holes.length)fail(holes.join(' | '))
 if(!lessons.has(course.root))fail('Missing root')
 const probes=new Set()
 for(const [id,l] of lessons){
   fields(l,'title question prior scene workaround loss history change misconception intervention visual alt readout model limit use example decision check answer transfer transferAnswer frontier',id)
   if(!isPositive(l.version))fail('Missing revision '+id)
   if(!['proof','demonstration','evidence','interpretation'].includes(l.mode))fail('Name support mode for '+id)
   unique([l.scene,l.workaround,l.loss,l.history,l.change,l.misconception,l.intervention,l.visual,l.alt,l.readout,l.model,l.limit,l.use,l.example,l.decision,l.frontier],id+' explanation')
   unique([l.question,l.check,l.answer,l.transfer,l.transferAnswer,...arr(l.probes,'probes')],id+' assessment')
   if(l.probes.length!==2)fail('Require two fresh probes for '+id)
   for(const q of l.probes){if(probes.has(norm(q)))fail('Probe reused across concepts');probes.add(norm(q))}
   const lines=arr(l.reasoning,id+' reasoning')
   if(lines.length<2)fail('Missing intermediate step for '+id)
   unique(lines.flatMap((p,i)=>{fields(p,'move why',id+' step '+(i+1));return [p.move,p.why]}),id+' argument')
   const sources=arr(l.sources,id+' sources')
   for(const x of sources)fields(x,'type title locator',id+' source')
   if(!Number.isSafeInteger(l.historySource)||!sources[l.historySource-1])fail('History source missing '+id)
   if(!Array.isArray(l.needs))fail('Explicit needs required for '+id)
   if(!l.needs.length)fields(l,'foundation',id+' starting act')
   const ordered=[l.scene,l.workaround,l.loss,l.history+' ['+l.historySource+']',l.change,l.misconception,l.intervention,l.visual,l.alt,l.readout,l.model]
   if(l.foundation)ordered.unshift(l.foundation)
   const offset=ordered.length
   const links=l.needs.map(e=>{
     fields(e,'to why resume apply changed',id+' return')
     if(!lessons.has(e.to)||!isPositive(e.at)||e.at>lines.length)fail('Missing child or step '+id+' → '+e.to)
     unique([e.why,e.resume,e.apply,e.changed],id+' return')
     const early=['scene','workaround','loss','history','change','misconception','intervention','visual','alt','readout','model']
     if('before' in e && !early.includes(e.before))fail('Unknown first use '+e.before)
     const step=e.before?early.indexOf(e.before)+1:offset+e.at
     return {kind:'required',to:e.to,step,why:e.why,resume:e.resume}
   })
   for(let i=0;i<lines.length;i++){
     const prefix=l.needs.filter(e=>e.at===i+1).map(e=>e.apply+' '+e.changed).join(' ')
     ordered.push((prefix?prefix+' ':'')+lines[i].move+' '+lines[i].why)
   }
   ordered.push(l.limit,l.use,l.example,l.decision,l.frontier)
   const signature=sig(ordered.slice(1))
   if(noted.has(signature))fail('Duplicated explanation '+id)
   noted.add(signature)
   const publicText=[l.title,l.question,l.prior,...ordered,l.check,l.transfer].map(norm).join(' ')
   if([l.answer,l.transferAnswer,...l.probes].some(x=>publicText.includes(norm(x))))fail('Key or probe appears in teaching text '+id)
   concepts.push({id,title:l.title,question:l.question,version:l.version,steps:ordered.slice(0,-3),
    example:[l.example,l.decision,l.frontier].join(' '),check:l.check,answer:l.answer,transfer:l.transfer,transferAnswer:l.transferAnswer,sources,links})
 }
 const guide={root:course.root,concepts,...(course.labels?{labels:course.labels}:{})}
 const route=walk(guide,{lane:'book',limit:1})
 const covered=new Set([course.root])
 for(const key of covered)for(const e of lessons.get(key).needs)covered.add(e.to)
 const isolated=[...inv.keys()].filter(k=>!covered.has(k))
 if(isolated.length||route.lessons!==inv.size)fail('Unreached inventory item(s) '+isolated.join(', ')+' — assign a root per route')
 return {guide,route,lessons,inv}
}
export function jobs(course,id,opts={}){
 const {guide,lessons,inv}=compile(course,opts)
 const map=new Map(guide.concepts.map(c=>[c.id,c]))
 if(!map.has(id))fail('Choose a concept from the inventory')
 const c=map.get(id), l=lessons.get(id), seen=new Set([id]),support=[],routes=[],sources=[]
 for(const key of seen){
   const n=map.get(key)
   for(const e of n.links){
     seen.add(e.to)
     routes.push(key+' step '+e.step+' → '+e.to+' → '+e.resume)
   }
   for(const s of n.sources)sources.push([key,s.title,s.locator,s.url].filter(Boolean).join(' · '))
   const material=n.steps.flatMap((s,i)=>[...n.links.filter(e=>e.step===i+1).map(e=>e.resume+' ['+e.to+'] '+e.why),s])
   support.push([n.title,n.question,...material,n.example,n.check,n.transfer].join('\n'))
 }
 const draft={id,revision:l.version,objective:inv.get(id).need,language:course.language,prior:l.prior,
   text:[...support,...routes,...sources].join('\n\n'),figure:[l.visual,l.alt,l.readout].join(' '),questions:l.probes}
 for(const key of seen){
   const u=lessons.get(key)
   if([u.answer,u.transferAnswer,...l.probes].some(x=>norm(draft.text).includes(norm(x))))fail('Support repeats a key or probe in '+id)
 }
 const specialistPacket={...draft,asOf:course.asOf,scope:course.scope,quran:course.quran,
   routes:routes.join('\n')||l.foundation, sources:sources.join('\n')}
 const readerJobs=prepareReaderJobs(draft), specialistJobs=prepare(specialistPacket)
 return {status:'prepared-only',revisionKey:sig(specialistPacket),readerJobs,specialistJobs,specialistPacket}
}
export function report(course,{clock,today=hostDate(clock?.())}={}){
 // One reading of the clock for the course and every research record.
 const {guide,route}=compile(course,{today})
 const audits=[]
 for(const c of guide.concepts){
   const rec=Object.hasOwn(course.research??{},c.id)?course.research[c.id]:null
   if(!rec){audits.push({id:c.id,status:'pending'});continue}
   if(!Array.isArray(rec.units)||!rec.units.some(u=>u?.id===c.id)){
     audits.push({id:c.id,status:'invalid',reason:'Research record covers a different unit'});continue
   }
   const res=audit(rec,{asOf:course.asOf,today})
   audits.push({id:c.id,status:res.status,issues:res.issues})
 }
 return {status:'draft-only',scope:course.scope,through:course.asOf,structuralCoverage:route.lessons,
   exactReturns:route.returns,manifest:sig(course),sourceRecords:audits,firstAction:route.next,
   unfinished:{bookActions:route.remaining,subjectVerification:'pending',review:'pending',learning:'unassessed',finalFormat:'unchecked'}}
}
runCLI(import.meta.url,([op,file,id,today,...rest],io)=>{
 if(!file||rest.length||!['check','guide','read','jobs'].includes(op))fail('Usage: node course.mjs check|guide|read|jobs course.json|- [concept-id|-] [today]')
 const course=io.readJSON(file),opts=today?{today}:{}
 if(op==='check')return report(course,opts)
 if(op==='jobs')return jobs(course,id,opts)
 const {guide}=compile(course,opts)
 return op==='read'?io.text(fullGuide(guide)):guide
})
