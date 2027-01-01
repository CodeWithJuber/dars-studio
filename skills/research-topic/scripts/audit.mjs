/**
 * Dars research ledger. Offline structural audit only. Node 18+, no packages.
 * Never runs code from inputs or retrieves a URL.
 */
import {readFileSync,realpathSync} from 'node:fs'
import {pathToFileURL} from 'node:url'

const tracks = ['history', 'foundation', 'change', 'application', 'doubt', 'frontier']
const channels = ['history', 'primary', 'counter', 'frontier', 'article', 'video', 'community']
const kinds = ['primary', 'authority', 'history', 'synthesis', 'article', 'video', 'community', 'local']
const access = ['full', 'section', 'abstract', 'transcript', 'observed', 'blocked']
const dayMs = 86400000
const object = x => x !== null && typeof x === 'object' && !Array.isArray(x)
const text = x => typeof x === 'string' && x.trim().length > 0 && !/^(todo|tbd|fixme|n\/a|unknown|\?+|\.{3})$/i.test(x.trim())
export const day = s => typeof s === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(s)
  && Number.isFinite(Date.parse(s)) && new Date(s).toISOString().slice(0,10) === s
function dateRange(s) {
  if (day(s)) return [s,s]
  if (typeof s !== 'string') return null
  if (/^\d{4}$/.test(s)) return [s+'-01-01',s+'-12-31']
  if (/^\d{4}-\d{2}$/.test(s) && day(s+'-01')) {
    const t = new Date(s+'-01')
    t.setUTCMonth(t.getUTCMonth()+1,0)
    return [s+'-01',t.toISOString().slice(0,10)]
  }
  return null
}
export function hostDate() {
  const d = new Date()
  return [d.getFullYear(), ...[d.getMonth()+1,d.getDate()].map(n=>String(n).padStart(2,'0'))].join('-')
}
function webURL(x) {
  if (!text(x)) return false
  try {
    const u = new URL(x)
    return u.protocol === 'https:' && u.hostname && !u.username && !u.password
  } catch { return false }
}

export function audit(record, options = {}) {
  const today = options.today ?? hostDate()
  const asOf = options.asOf ?? today
  const age = options.maxAgeDays ?? 30
  const issues = [], coverage = [], origins = []
  const add = (severity,path,reason) => issues.push({severity,path,reason})
  const bad = (p,m) => add('invalid',p,m)
  const gap = (p,m) => add('open',p,m)
  const report = () => ({
    status: issues.some(i=>i.severity==='invalid') ? 'invalid' : issues.length ? 'partial' : 'structurally-ready',
    today, asOf, maxAgeDays:age, coverage, origins, issues,
    limits:'Recorded structure only. No online retrieval, truth check, ranking, reviewer execution or learner assessment.'
  })
  if (!day(today) || !day(asOf) || !Number.isSafeInteger(age) || age < 0) {
    bad('options','Use calendar days YYYY-MM-DD and a nonnegative integer maxAgeDays.')
    return report()
  }
  if (!object(record)) { bad('record','Expected an object.'); return report() }
  if (asOf > today) gap('asOf','The requested horizon is in the future.')
  if (!day(record.cutoff)) bad('cutoff','Missing or invalid cutoff.')
  else {
    if (record.cutoff > today) bad('cutoff','A completed ledger cannot cover a future date.')
    if (record.cutoff !== asOf) gap('cutoff','Reconcile the saved search with the requested cutoff.')
  }
  const limit = [asOf, today, day(record.cutoff) ? record.cutoff : today].sort()[0]
  const horizon = Math.min(Date.parse(today),Date.parse(asOf))
  function required(o,fields,path) {
    for (const f of fields) if (!text(o[f])) bad(path+'.'+f,'A concrete value is required.')
  }
  function checked(s,path) {
    if (!day(s) || s>today) bad(path,'Unknown date or future access.')
    else if (horizon-Date.parse(s)>age*dayMs) gap(path,'Outside the chosen review window. Reopen the item.')
  }
  function rows(key,withIDs=true) {
    const value=record[key], found=new Map()
    if (!Array.isArray(value)) {bad(key,'Expected an array.');return found}
    if (!value.length) gap(key,'No records supplied.')
    value.forEach((o,i)=>{
      const path=key+'['+i+']'
      if (!object(o)) {bad(path,'Expected an object.');return}
      const id=withIDs ? o.id : i
      if (withIDs && (!text(id) || id !== id.trim())) bad(path,'Missing or untrimmed ID.')
      else if (found.has(id)) bad(path,'Duplicate ID.')
      else found.set(id,o)
    })
    return found
  }
  required(record,['topic','scope'],'record')
  const units=rows('units'), sources=rows('sources'), searches=rows('searches',false), claims=rows('claims')
  const dates=new Map(), blocked=new Set()
  for (const [id,u] of units) required(u,['question','at'],'units.'+id)
  for (const [id,s] of sources) {
    const path='sources.'+id
    required(s,['title','issuer','edition','origin','kind','access'],path)
    if (!kinds.includes(s.kind) || !access.includes(s.access)) bad(path,'Unknown kind or access level.')
    if (s.kind==='local') required(s,['localRef','replay'],path)
    else if (!webURL(s.url)) bad(path+'.url','Supply a public https URL without embedded credentials.')
    checked(s.checked,path+'.checked')
    if (s.access==='blocked') {
      required(s,['reason','next'],path)
      blocked.add(id)
      gap(path,'No readable content. '+(s.reason??'')+' '+(s.next??''))
    }
    if (s.kind==='video' && ['full','section','abstract'].includes(s.access)) {
      bad(path,'Use observed or transcript for video, or blocked when only metadata is visible.')
    }
    let prior
    for (const field of ['published','updated']) {
      if (field==='updated' && s[field]===undefined) continue
      if (s[field]===null) {
        required(s,['dateNote'],path)
        continue
      }
      const span=dateRange(s[field])
      if (!span) {bad(path+'.'+field,'Provide a year, month, day or explicit null with a dateNote.');continue}
      if (prior && span[1]<prior[0]) bad(path+'.updated','Revision predates publication of this source.')
      if (span[0]>s.checked) bad(path+'.'+field,'The cited version postdates its inspection.')
      prior=span
    }
    if (prior) dates.set(id,prior)
  }
  const channelsFound=new Set()
  for (const [index,q] of searches) {
    const path='searches['+index+']'
    required(q,['channel','where','query','decision'],path)
    checked(q.checked,path+'.checked')
    if (!channels.includes(q.channel)) bad(path+'.channel','Unknown research channel.')
    if (!Array.isArray(q.hits)) {bad(path+'.hits','Use source IDs, or [] for no results.');continue}
    const unique=new Set(q.hits)
    if (unique.size!==q.hits.length) bad(path+'.hits','Repeated source ID.')
    let examined=0
    for (const id of unique) {
      const s=sources.get(id)
      if (!s) {bad(path+'.hits','Unknown source ID.');continue}
      if (['article','video','community'].includes(q.channel) && s.kind!==q.channel) {
        bad(path+'.hits','Explanation channel and source kind differ.')
      }
      if (!blocked.has(id)) examined++
    }
    if (['frontier','counter'].includes(q.channel) && q.checked<limit)
      gap(path+'.checked','Repeat this time-sensitive search through the cutoff.')
    if (['article','video','community'].includes(q.channel)) {
      required(q,['cue','risk'],path)
      if (!examined) gap(path,'No inspected teaching resource for this channel.')
    }
    channelsFound.add(q.channel)
  }
  for (const name of channels) if (!channelsFound.has(name)) gap('searches','Missing '+name+' search.')
  const done=new Map([...units.keys()].map(id=>[id,new Set()]))
  for (const [id,c] of claims) {
    const path='claims.'+id
    required(c,['unit','track','statement','at','status','boundary'],path)
    if (!units.has(c.unit)) bad(path+'.unit','Unknown unit.')
    if (!tracks.includes(c.track)) bad(path+'.track','Unknown track.')
    if (!['supported','reported','contested','open'].includes(c.status)) bad(path+'.status','Unknown status.')
    if (['open','contested'].includes(c.status)) {
      required(c,['next'],path)
      if (c.status==='contested') required(c,['alternative'],path)
      gap(path,'Qualify the uncertainty at first use. '+(c.next??''))
    }
    if (!Array.isArray(c.evidence)) {bad(path+'.evidence','Expected an array.');continue}
    const groups=new Set(), used=new Set()
    let direct=false
    for (const [i,ref] of c.evidence.entries()) {
      const loc=path+'.evidence['+i+']'
      if (!object(ref)) {bad(loc,'Expected an object.');continue}
      required(ref,['source','edition','locator','fit'],loc)
      const s=sources.get(ref.source)
      if (!s) {bad(loc,'Unknown source ID.');continue}
      if (used.has(ref.source)) bad(loc,'Duplicate citation. Combine locators for a single edition.')
      used.add(ref.source)
      if (ref.edition!==s.edition) {gap(loc,'Edition changed. Re-read the passage and downstream lessons.');continue}
      if (blocked.has(ref.source)) {gap(loc,'Inaccessible material cannot support this claim.');continue}
      const span=dates.get(ref.source)
      if (span && span[1]>limit) {
        gap(loc,span[0]>limit?'Evidence postdates the cutoff.':'Date precision straddles the cutoff.')
        continue
      }
      if (!span && (['history','change','frontier'].includes(c.track)||limit<today)) {
        gap(loc,'Check the time of the source before using this claim.');continue
      }
      if (s.kind==='community' && c.track!=='doubt') {
        gap(loc,'A discussion can document a question. Check its answer elsewhere.');continue
      }
      if (s.access==='abstract' && c.status==='supported') {
        gap(loc,'Use reported for an abstract alone or inspect the underlying item.');continue
      }
      if (s.access==='transcript' && ref.visual===true) {
        gap(loc,'A transcript alone cannot verify a visual action.');continue
      }
      if (['primary','authority','local'].includes(s.kind)) direct=true
      groups.add(s.origin)
    }
    if (!groups.size) gap(path,'No usable evidence linked.')
    if (['foundation','change','application','frontier'].includes(c.track) && !direct)
      gap(path,'Check a primary item, authoritative source or reproducible demonstration.')
    if (c.track==='frontier' && ![...used].some(k=>['primary','authority'].includes(sources.get(k)?.kind) && !blocked.has(k)))
      gap(path,'A local demonstration cannot establish the state of the field.')
    if (c.independent!==undefined && typeof c.independent!=='boolean') bad(path+'.independent','Expected a boolean.')
    if (c.independent===true && groups.size<2) gap(path,'Mirrors and derivative accounts do not provide independent support.')
    origins.push({claim:id,distinctOrigins:groups.size})
    if (groups.size && !issues.some(x=>x.path===path||x.path.startsWith(path+'.'))) done.get(c.unit)?.add(c.track)
  }
  for (const [id,got] of done) {
    const missing=tracks.filter(track=>!got.has(track))
    coverage.push({unit:id,recorded:[...got],missing})
    if (missing.length) gap('units.'+id,'Reopen '+missing.join(', ')+'.')
  }
  return report()
}

const direct=a=>{try{return !!a&&[a,realpathSync(a)].some(p=>pathToFileURL(p).href===import.meta.url)}catch{return false}}
if (direct(process.argv[1])) {
  try {
    const [filename,...flags]=process.argv.slice(2)
    const opts={}, names=new Map([['--as-of','asOf'],['--today','today'],['--max-age-days','maxAgeDays']])
    if (!filename || flags.length%2) throw Error('Usage: node audit.mjs ledger.json [--as-of YYYY-MM-DD] [--today YYYY-MM-DD] [--max-age-days N]')
    for (let i=0;i<flags.length;i+=2) {
      const k=names.get(flags[i])
      if (!k || k in opts || flags[i+1].trim()==='') throw Error('Invalid or duplicate flag '+flags[i])
      opts[k]=k==='maxAgeDays'?Number(flags[i+1]):flags[i+1]
    }
    const result=audit(JSON.parse(readFileSync(filename,'utf8')),opts)
    console.log(JSON.stringify(result,null,2))
    process.exitCode=result.status==='invalid'?1:result.status==='partial'?2:0
  } catch (err) {
    console.error(err.message);process.exitCode=1
  }
}
