// Resume exact dependency questions. Only the caller can supply or judge evidence.
import { createHash } from 'node:crypto'
import { readFileSync, realpathSync } from 'node:fs'
import { pathToFileURL } from 'node:url'
import { planGuide, renderGuide } from './routes.mjs'

const idPattern = /^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$/
const lanes = ['book', 'learner']
const need = (ok, why) => { if (!ok) throw Error(why) }
const data = x => x !== null && typeof x === 'object' && !Array.isArray(x)
const plain = s => typeof s === 'string' && !!s.trim() && !/[\u0000-\u001f\u007f]/u.test(s)
function keys(o, allowed, where) {
  need(data(o) && Object.keys(o).every(k => allowed.includes(k)), 'invalid ' + where)
}
const digest = (...parts) => createHash('sha256').update(JSON.stringify(parts)).digest('hex')

// Resolve explicitly declared synonyms only. Never infer equivalence from a spelling.
function normalize(raw) {
  const { aliases = {}, ...base } = raw
  need(data(aliases) && Array.isArray(base.concepts), 'invalid aliases or concepts')
  const names = new Set(base.concepts.map(c => c.id))
  const synonyms = new Map(Object.entries(aliases))
  for (const [from, to] of synonyms) {
    need(typeof to === 'string' && idPattern.test(from) && idPattern.test(to), 'invalid alias')
    need(!names.has(from), 'alias shadows lesson ' + from)
  }
  for (const alias of synonyms.keys()) {
    const active = new Set()
    let id = alias
    while (synonyms.has(id)) {
      if (active.has(id)) throw Error('alias cycle: '+[...active,id].join(' -> '))
      active.add(id)
      id = synonyms.get(id)
    }
    need(names.has(id), 'missing alias target ' + id)
    for (const source of active) synonyms.set(source, id)
  }
  const resolve = id => synonyms.get(id) ?? id
  const guide = { ...base, root:resolve(base.root), concepts:base.concepts.map(c => {
    need(Array.isArray(c.links), c.id + ' missing links')
    const links = c.links.map(e => {
      if (e.kind === 'required') need(Number.isSafeInteger(e.step), c.id + ' -> ' + e.to + ' missing step')
      return { ...e, to:resolve(e.to) }
    })
    return { ...c, links }
  }) }
  // Legacy limits remain valid for the compact renderer. This route pages actions, not content.
  if ('limits' in guide) planGuide(guide)
  const n = guide.concepts.length
  guide.limits = { nodes:n, depth:n }
  return guide
}
export function fullGuide(raw) {
  return renderGuide(normalize(raw))
}

function compile(raw) {
  const guide = normalize(raw)
  const { root, order, optional } = planGuide(guide)
  const concepts = new Map(guide.concepts.map(c => [c.id, c]))
  const versions = new Map(), own = new Map(), incoming = new Map()
  const routes = new Map()
  for (const id of order) {
    const c = concepts.get(id)
    const edges = c.links.map((e,i) => ({ ...e, anchor:'#resume-' + id + '-' + (i+1) }))
      .filter(e => e.kind === 'required').sort((a,b) => a.step - b.step)
    routes.set(id, edges)
    own.set(id, digest(c))
    versions.set(id, digest(own.get(id), edges.map(e => versions.get(e.to))))
    incoming.set(id, [])
  }
  // A node is taught once. An edge is retried once for each distinct parent.
  const tasks = new Map(), path = new Map(), seen = new Set([root])
  const stack = [{ id:root, i:0 }]
  while (stack.length) {
    const frame = stack.at(-1), id = frame.id
    const e = routes.get(id)[frame.i]
    if (!e) {
      const task = { key:'study:'+id, kind:'study', id, anchor:'#lesson-'+id, revision:versions.get(id) }
      tasks.set(task.key, task)
      stack.pop()
    } else if (!seen.has(e.to)) {
      seen.add(e.to)
      path.set(e.to, { parent:id, child:e.to, step:e.step, anchor:e.anchor, question:e.resume })
      stack.push({ id:e.to, i:0 })
    } else {
      const task = { key:'retry:'+id+':'+e.to, kind:'retry', id, child:e.to,
        anchor:e.anchor, step:e.step, question:e.resume, why:e.why,
        revision:digest(own.get(id),versions.get(e.to)) }
      tasks.set(task.key, task)
      incoming.get(e.to).push(task)
      frame.i++
    }
  }
  return { root, concepts, order, optional, tasks, path, incoming }
}

function describe(t, g) {
  const c = g.concepts.get(t.id)
  if (t.kind === 'retry') return { ...t, title:c.title, interruptedStep:c.steps[t.step-1],
    childAnchor:'#lesson-' + t.child, childTitle:g.concepts.get(t.child).title }
  return { ...t, title:c.title, question:c.question, steps:c.steps, example:c.example,
    check:c.check, transfer:c.transfer, sources:c.sources, missingAnswers:['answer','transferAnswer'].filter(k=>!plain(c[k])) }
}
const stamp = (lane, seq, t) => digest(lane, seq, t.key, t.revision)
const opening = (lane, seq, t) => digest('reopen', stamp(lane, seq, t))
const blank = () => ({ seq:0, receipts:[], repair:null })
const verdict = lane => lane === 'book' ? 'worked' : 'observed'
function proof(lane, r) {
  need(plain(r.evidence), 'give a specific evidence locator or a reason')
  if (lane === 'learner' && r.action === 'skip') return
  need(r.action === verdict(lane), 'invalid action for ' + lane)
  need(plain(r.changed) && r.changed.trim() !== r.evidence.trim(), 'separate evidence for a changed case is required')
}

function readLane(g, lane, saved, invalidated) {
  keys(saved,['seq','receipts','repair','parked'],lane+' checkpoint')
  need(Number.isSafeInteger(saved.seq) && saved.seq >= 0 && Array.isArray(saved.receipts) &&
    saved.seq >= saved.receipts.length, 'invalid checkpoint cursor')
  const done = new Map()
  const seen = new Set()
  for (const rec of saved.receipts) {
    keys(rec,['key','action','revision','evidence','changed','method','example'], 'receipt')
    need(plain(rec.key) && !seen.has(rec.key), 'duplicate or missing receipt')
    seen.add(rec.key)
    proof(lane,rec)
    if (g.tasks.get(rec.key)?.revision === rec.revision && plain(rec.revision)) done.set(rec.key,rec)
    else invalidated.push({ lane, key:rec.key })
  }
  // A partial checkpoint cannot bypass a missing prerequisite or its parent retry.
  for (const task of g.tasks.values()) {
    if (!done.has(task.key)) continue
    if (task.kind === 'retry') need(done.has('study:'+task.child), 'missing prior lesson for ' + task.key)
    else for (const e of g.concepts.get(task.id).links) if (e.kind === 'required') {
      need(done.has('retry:'+task.id+':'+e.to), 'missing prior retry for ' + task.key)
    }
  }
  const repairs = new Map(), { parked=[] } = saved
  need(Array.isArray(parked),'invalid parked repairs')
  for (const repair of saved.repair===null ? parked : [saved.repair,...parked]) {
    keys(repair,['key','revision','evidence','attempts','method','example','previousMethod','previousExample'], 'repair')
    need(plain(repair.key) && plain(repair.evidence) && Number.isSafeInteger(repair.attempts) &&
      repair.attempts > 0 && !done.has(repair.key), 'invalid repair record')
    if (repair.method !== undefined || repair.example !== undefined)
      need(plain(repair.method) && plain(repair.example), 'incomplete repair')
    need(!repairs.has(repair.key),'duplicate pending repair')
    if (g.tasks.get(repair.key)?.revision !== repair.revision || !plain(repair.revision))
      invalidated.push({ lane, key:repair.key })
    else repairs.set(repair.key,repair)
  }
  return { seq:saved.seq, done, repairs }
}

// Explicitly reopening a lesson also reopens all its required uses, on both arms of a diamond.
function reopen(task,g,done) {
  const up = new Set([task.id])
  if (task.kind === 'retry') done.delete(task.key)
  for (const id of up) {
    done.delete('study:'+id)
    for (const edge of g.incoming.get(id)) {
      done.delete(edge.key)
      up.add(edge.id)
    }
  }
}
function repairCard(g, repair) {
  const prior = g.tasks.get(repair.key), id = prior.child ?? prior.id
  const c = g.concepts.get(id)
  return { key:'repair:'+prior.key, kind:'repair', id, title:c.title, anchor:'#lesson-'+id,
    revision:prior.revision, missed:repair.evidence, attempts:repair.attempts,
    question:c.question, example:c.example, transfer:c.transfer,
    resume:describe(prior,g), instruction:repair.attempts < 2
      ? 'Change representation. Demonstrate the missing action on another example. Then retry the interrupted question.'
      : 'Locate an earlier missing step. Add a required lesson or give a different concrete demonstration. Keep the retry open.' }
}
function nextPending(tasks,done,start=0) {
  while (start < tasks.length && done.has(tasks[start].key)) start++
  return start
}
export function walk(guide, options={}) {
  keys(options,['lane','limit','events','state'],'options')
  const { lane='learner', limit=8, events=[] } = options
  const state = options.state ?? { format:1,book:blank(),learner:blank() }
  keys(state,['format', ...lanes],'checkpoint')
  need(state.format === 1 && lanes.includes(lane) && Number.isSafeInteger(limit) && limit > 0 &&
    Array.isArray(events), 'expected format 1, book or learner, positive limit and events array')
  const g = compile(guide), tasks = [...g.tasks.values()]
  const invalidated = []
  const both = Object.fromEntries(lanes.map(name => [name, readLane(g,name,state[name],invalidated)]))
  const ledger = both[lane], done = ledger.done
  let i = nextPending(tasks,done)
  const current = () => {
    const t = tasks[i], repair = ledger.repairs.get(t?.key)
    if (repair && !repair.method && repair.key === t?.key)
      return repairCard(g,repair)
    return t
  }
  for (const evt of events) {
    keys(evt,['key','ticket','action','evidence','changed','method'], 'event')
    const repair = ledger.repairs.get(tasks[i]?.key)
    const openingTask = evt.action === 'reopen'
    const t = openingTask ? g.tasks.get(evt.key) : current()
    need(t && evt.key === t.key, 'wrong next action or no open task')
    need(evt.ticket === (openingTask ? opening : stamp)(lane,ledger.seq,t), 'stale or wrong-lane ticket')
    need(plain(evt.evidence),'missing evidence')
    if (openingTask) {
      need(done.has(t.key),'cannot reopen an unrecorded task')
      reopen(t,g,done)
      i = nextPending(tasks,done)
    } else if (t.kind === 'repair') {
      need(evt.action==='retaught' && plain(evt.method) && evt.evidence.trim()!==t.example.trim(),
        'supply a different demonstration and method before retrying')
      need(evt.method.trim() !== repair.previousMethod?.trim() &&
        evt.evidence.trim() !== repair.previousExample?.trim(), 'change method and example after another miss')
      ledger.repairs.set(repair.key,{ ...repair, method:evt.method, example:evt.evidence })
    } else if (evt.action === 'miss') {
      need(!repair || repair.key===t.key,'pending earlier repair')
      ledger.repairs.set(t.key,{ key:t.key, revision:t.revision, evidence:evt.evidence,
        attempts:(repair?.attempts??0)+1, previousMethod:repair?.method,
        previousExample:repair?.example })
    } else {
      proof(lane,evt)
      if (lane==='book' && t.kind==='study') {
        const missing=describe(t,g).missingAnswers
        need(!missing.length,'supply '+missing.join(' and ')+' for '+t.id+' and refresh the plan')
      }
      const rec = { key:t.key,revision:t.revision,action:evt.action,evidence:evt.evidence }
      if (evt.action!=='skip') rec.changed = evt.changed
      if (repair?.key === t.key) {
        rec.method = repair.method
        rec.example = repair.example
        ledger.repairs.delete(t.key)
      }
      done.set(t.key,rec)
      i = nextPending(tasks,done,i+1)
    }
    ledger.seq++
    need(Number.isSafeInteger(ledger.seq),'invalid checkpoint cursor')
  }
  const window = [], paused = []
  for (let j=i; j<tasks.length && window.length<limit; j++) {
    const t = tasks[j], repair = ledger.repairs.get(t.key)
    if (done.has(t.key)) continue
    if (repair?.key===t.key && !repair.method) {
      const r = repairCard(g, repair)
      window.push({ ...r,ticket:stamp(lane,ledger.seq+window.length,r) })
      break
    }
    window.push({ ...describe(t,g), ticket:stamp(lane,ledger.seq+window.length,t) })
  }
  for (let id=tasks[i]?.id; g.path.has(id); id=g.path.get(id).parent) paused.push(g.path.get(id))
  const checkpoint = { format:1 }
  const counts = {}
  for (const name of lanes) {
    const { seq, done, repairs } = both[name]
    const repair = repairs.get(tasks[nextPending(tasks,done)]?.key) ?? null
    const parked = [...repairs.values()].filter(r=>r!==repair)
    const receipts = [...done.values()]
    checkpoint[name] = { seq, receipts, repair, parked }
    const skipped = receipts.filter(x => x.action==='skip').length
    counts[name] = { recorded:receipts.length-skipped, skipped, remaining:tasks.length-receipts.length,
      repairOpen:repairs.size>0 }
  }
  const skipped = [...done.values()].filter(r => r.action==='skip').map(r => {
    const t = g.tasks.get(r.key)
    return { key:r.key,anchor:t.anchor,reason:r.evidence,ticket:opening(lane,ledger.seq,t) }
  })
  return { lane, root:g.root, assessment:'unassessed', lessons:g.order.length,
    returns:tasks.length-g.order.length, optional:g.optional, remaining:tasks.length-done.size,
    counts, invalidated, skipped, next:window[0] ?? null, paused, window, state:checkpoint }
}
export function reopenEvent(guide,state,lane,key,evidence) {
  const g = compile(guide), t = g.tasks.get(key)
  need(t && lanes.includes(lane) && plain(evidence), 'invalid reopening request')
  return { action:'reopen', key, ticket:opening(lane,state[lane].seq,t), evidence }
}

const direct=a=>{try{return !!a&&[a,realpathSync(a)].some(p=>pathToFileURL(p).href===import.meta.url)}catch{return false}}
if (direct(process.argv[1])) {
  try {
    const [name,...args]=process.argv.slice(2)
    const read = file => JSON.parse(readFileSync(file==='-'?0:file,'utf8'))
    need(name && !name.startsWith('--'),'Usage: node walk.mjs guide.json [--guide | --lane learner|book --limit n --state previous.json --events events.json]')
    const guide=read(name)
    if (args.length===1 && args[0]==='--guide') process.stdout.write(fullGuide(guide))
    else {
      const options={}
      const flags=new Map()
      for (let i=0;i<args.length;i+=2) {
        const opt=args[i], value=args[i+1]
        need(['--state','--events','--lane','--limit','--reopen','--reason'].includes(opt) && value && !flags.has(opt),
          'invalid or duplicate option '+opt)
        flags.set(opt,value)
        if (opt==='--state') {
          const prior=read(value)
          options.state=prior.state ?? prior
          if (!options.lane && prior.lane) options.lane=prior.lane
        }
        if (opt==='--events') options.events=read(value)
        if (opt==='--lane') options.lane=value
        if (opt==='--limit') options.limit=Number(value)
      }
      if (flags.has('--reopen') || flags.has('--reason')) {
        need(options.state && !options.events && flags.has('--reopen') && flags.has('--reason'),
          'use --reopen and --reason with --state, without --events')
        options.events=[reopenEvent(guide,options.state,options.lane??'learner',flags.get('--reopen'),flags.get('--reason'))]
      }
      process.stdout.write(JSON.stringify(walk(guide,options),null,2)+'\n')
    }
  } catch (error) { console.error(error.message);process.exitCode=1 }
}
