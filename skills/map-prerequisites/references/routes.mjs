// A local teaching aid. Input is JSON data. No network, assessment or persistence.
import { readFileSync, realpathSync } from 'node:fs'
import { pathToFileURL } from 'node:url'

export const defaultLabels = Object.freeze({
  goal: 'Goal', route: 'Practice order', optional: 'Optional reading',
  required: 'Required', useful: 'Useful', alternative: 'Alternative', enrichment: 'Enrichment',
  unassessed: 'Unassessed', question: 'Question', why: 'Why this helps', step: 'Step',
  example: 'Worked example', check: 'Try it', transfer: 'Apply it elsewhere',
  sources: 'Sources and evidence', resume: 'Resume', answers: 'Answer key', version: 'Version',
  incomplete: 'Required route unfinished. Open the missing prerequisites in a new window.',
  nextWindow: 'Continue in another window', depth: 'Depth limit', nodes: 'Concept limit'
})

function expect(condition, message) {
  if (!condition) throw new Error(message)
}
function fields(obj, allowed, where) {
  expect(obj && typeof obj === 'object' && !Array.isArray(obj), `${where} must be an object`)
  for (const k of Object.keys(obj)) expect(allowed.includes(k), `unknown field ${where}.${k}`)
}
function line(value, where) {
  expect(typeof value === 'string' && value.trim() &&
    !/[\u0000-\u001F\u007F-\u009F\u2028\u2029]/u.test(value), `${where} must be a nonblank line`)
}
function urlFor(raw) {
  expect(typeof raw === 'string' && /^https?:\/\/[^/\s]/i.test(raw) && !/[\s\\<>]/u.test(raw),
    'source URL must be an absolute HTTP(S) URL')
  const url = new URL(raw)
  expect(url.hostname && !url.username && !url.password, 'source URL must have a host and no credentials')
  return url.href.replaceAll('&', '&amp;')
}

function index(data) {
  fields(data, ['root', 'concepts', 'limits', 'labels'], 'guide')
  const { labels = {}, limits = {}, concepts, root } = data
  fields(labels, Object.keys(defaultLabels), 'labels')
  for (const [k,v] of Object.entries(labels)) line(v, 'labels.' + k)
  fields(limits, ['depth', 'nodes'], 'limits')
  const { depth = 6, nodes = 24 } = limits
  expect(Number.isSafeInteger(depth) && depth >= 0, 'limits.depth must be a nonnegative integer')
  expect(Number.isSafeInteger(nodes) && nodes > 0, 'limits.nodes must be a positive integer')
  expect(Array.isArray(concepts) && concepts.length, 'concepts must be a nonempty array')
  const map = new Map()
  for (const c of concepts) {
    fields(c, ['id', 'title', 'version', 'question', 'steps', 'example', 'check', 'transfer',
      'answer', 'transferAnswer', 'sources', 'links'], 'concept')
    const { id, version = 1, steps, links, sources } = c
    expect(typeof id === 'string' && /^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$/.test(id), 'invalid concept id')
    expect(!map.has(id), 'duplicate concept ' + id)
    expect(Number.isSafeInteger(version) && version > 0, `${id}.version must be a positive integer`)
    for (const key of ['title', 'question', 'example', 'check', 'transfer']) line(c[key], id + '.' + key)
    for (const key of ['answer', 'transferAnswer']) if (key in c) line(c[key], id + '.' + key)
    expect(c.check.trim() !== c.transfer.trim(), id + ' needs a distinct transfer task')
    expect(Array.isArray(steps) && steps.length >= 2, id + ' needs at least two steps')
    for (const s of steps) line(s, id + '.steps')
    expect(Array.isArray(sources) && sources.length, id + ' needs at least one source')
    for (const s of sources) {
      fields(s, ['title', 'type', 'locator', 'url'], id + '.source')
      for (const k of ['title', 'type', 'locator']) line(s[k], id + '.source.' + k)
      if ('url' in s) {
        line(s.url, id + '.source.url')
        urlFor(s.url)
      }
    }
    expect(Array.isArray(links), id + '.links must be an array')
    const seen = new Set()
    for (const e of links) {
      fields(e, ['to', 'kind', 'why', 'resume', 'step'], id + '.link')
      for (const k of ['to', 'why', 'resume']) line(e[k], id + '.link.' + k)
      expect(!seen.has(e.to), `duplicate link ${id} -> ${e.to}`)
      seen.add(e.to)
      expect(['required', 'useful', 'alternative', 'enrichment'].includes(e.kind), id + ' invalid link kind')
      if ('step' in e) expect(Number.isSafeInteger(e.step) && e.step > 0 && e.step <= steps.length,
        id + ' invalid interruption step')
    }
    map.set(id, c)
  }
  expect(map.has(root), 'missing root ' + root)
  for (const c of concepts) {
    for (const e of c.links) expect(map.has(e.to), `missing concept ${c.id} -> ${e.to}`)
  }
  return { map, root, limits: { depth, nodes } }
}

// Validate every hard edge, including those outside the reading window.
// Iterative postorder prevents a long input chain overflowing the JS call stack.
function postorder(map, root) {
  const done = new Set(), active = new Set()
  for (const start of [root, ...map.keys()]) {
    if (done.has(start)) continue
    const stack = [{ id: start, next: 0 }]
    active.add(start)
    while (stack.length) {
      const frame = stack.at(-1)
      const edge = map.get(frame.id).links[frame.next++]
      if (!edge) {
        stack.pop()
        active.delete(frame.id)
        done.add(frame.id)
      } else if (edge.kind === 'required' && !done.has(edge.to)) {
        if (active.has(edge.to)) {
          const path = [...active]
          throw new Error('required cycle: ' + [...path.slice(path.indexOf(edge.to)), edge.to].join(' -> '))
        }
        stack.push({ id: edge.to, next: 0 })
        active.add(edge.to)
      }
    }
  }
  return [...done]
}

function plan({ map, root, limits }) {
  const post = postorder(map, root)
  // A shorter visit to a shared node cannot erase a deeper unresolved path.
  const hardDepth = new Map([[root, 0]])
  for (let i = post.length - 1; i >= 0; i--) {
    const id = post[i]
    if (!hardDepth.has(id)) continue
    for (const { kind, to } of map.get(id).links) {
      if (kind === 'required') hardDepth.set(to, Math.max(hardDepth.get(to) ?? 0, hardDepth.get(id) + 1))
    }
  }

  // Map iteration visits newly appended entries. Reserve the window for required lessons first.
  const included = new Map([[root, 0]])
  for (const hardOnly of [true, false]) {
    for (const [id, depth] of included) {
      if (included.size >= limits.nodes) break
      if (depth >= limits.depth) continue
      for (const { kind, to } of map.get(id).links) {
        if (included.size >= limits.nodes) break
        if (included.has(to) || (hardOnly && kind !== 'required')) continue
        const d = hardDepth.get(to) ?? depth + 1
        if (d <= limits.depth) included.set(to, d)
      }
    }
  }

  const frontier = []
  for (const [id, depth] of included) {
    for (const { to, kind, resume } of map.get(id).links) {
      if (included.has(to)) continue
      const reason = depth >= limits.depth || hardDepth.get(to) > limits.depth ? 'depth' : 'nodes'
      frontier.push({ from: id, to, kind, resume, reason, blocksRoot: hardDepth.has(id) && kind === 'required' })
    }
  }
  const requiredMapped = !frontier.some(f => f.blocksRoot)
  return {
    root, limits, requiredMapped, assessment: 'unassessed',
    order: requiredMapped ? post.filter(id => hardDepth.has(id)) : [],
    included: [...included.keys()], optional: [...included.keys()].filter(id => !hardDepth.has(id)),
    frontier
  }
}

export function planGuide(data) {
  return plan(index(data))
}

// Supplied prose is plain text. Only the renderer creates markup and link destinations.
function text(s) {
  return s.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;')
    .replace(/([\\`*_[\]~|$#])/g, '\\$1')
}
const anchor = id => `<a id="${id}"></a>`
const jump = id => `#lesson-${id}`

function render({ map }, route, labels) {
  const t = { ...defaultLabels, ...labels }
  for (const key of Object.keys(t)) t[key] = text(t[key])
  const name = id => text(map.get(id).title)
  const visit = id => `[${name(id)}](${jump(id)})`
  const out = [`# ${t.goal} · ${visit(route.root)}`, `**${t.unassessed}**`]
  if (route.requiredMapped) out.push(`**${t.route}** · ${route.order.map(visit).join(' → ')}`)
  else out.push(`**${t.incomplete}**`)
  if (route.optional.length) out.push(`**${t.optional}** · ${route.optional.map(visit).join(' · ')}`)

  const parents = new Map(route.included.map(id => [id, []]))
  const stops = new Map(route.frontier.map(f => [f.from + '/' + f.to, f.reason]))
  const pauses = new Map()
  for (const id of route.included) {
    const byStep = new Map()
    pauses.set(id, byStep)
    map.get(id).links.forEach(({ to, kind, why, resume, step = 0 }, i) => {
      const mark = `resume-${id}-${i + 1}`
      const reason = stops.get(id + '/' + to)
      const destination = reason ? `${name(to)} · ${t.nextWindow} (${t[reason]}, \`${to}\`)` : visit(to)
      if (!reason) parents.get(to).push(`- [${t.resume} · ${name(id)} · ${text(resume)}](#${mark})`)
      if (!byStep.has(step)) byStep.set(step, [])
      byStep.get(step).push(anchor(mark), `**${t.question}** · ${text(resume)}`,
        `**${t[kind]}** · ${destination}  \n${t.why} · ${text(why)}`)
    })
  }

  const keys = []
  for (const id of route.included) {
    const c = map.get(id)
    const before = n => pauses.get(id).get(n) ?? []
    out.push(anchor('lesson-' + id), `## ${name(id)}`,
      `${t.version} ${c.version ?? 1} · ${t.unassessed}`, `**${t.question}** · ${text(c.question)}`, ...before(0))
    c.steps.forEach((s, i) => out.push(...before(i + 1), `**${t.step} ${i + 1}** · ${text(s)}`))
    for (const k of ['example', 'check', 'transfer']) out.push(`**${t[k]}** · ${text(c[k])}`)
    out.push(`### ${t.sources}`, c.sources.map(s => {
      const title = s.url ? `[${text(s.title)}](<${urlFor(s.url)}>)` : text(s.title)
      return `- ${title} · ${text(s.locator)} · ${text(s.type)}`
    }).join('\n'))
    if (parents.get(id).length) out.push(`### ${t.resume}`, parents.get(id).join('\n'))
    if (c.answer || c.transferAnswer) {
      keys.push(`### ${visit(id)}`)
      if (c.answer) keys.push(`**${t.check}** · ${text(c.answer)}`)
      if (c.transferAnswer) keys.push(`**${t.transfer}** · ${text(c.transferAnswer)}`)
    }
  }
  if (keys.length) out.push(`## ${t.answers}`, ...keys)
  return out.join('\n\n') + '\n'
}

export function renderGuide(data) {
  const guide = index(data)
  return render(guide, plan(guide), data.labels)
}

const direct=a=>{try{return !!a&&[a,realpathSync(a)].some(p=>pathToFileURL(p).href===import.meta.url)}catch{return false}}
if (direct(process.argv[1])) {
  try {
    const args = process.argv.slice(2)
    const inspect = args[0] === '--plan'
    if (inspect) args.shift()
    expect(args.length === 1, 'Usage: node routes.mjs [--plan] guide.json|-')
    const data = JSON.parse(readFileSync(args[0] === '-' ? 0 : args[0], 'utf8'))
    const guide = index(data), route = plan(guide)
    process.stdout.write(inspect ? JSON.stringify(route, null, 2) + '\n' : render(guide, route, data.labels))
    if (!route.requiredMapped) {
      console.error('Required route unfinished. Inspect the frontier with --plan.')
      process.exitCode = 2
    }
  } catch (error) {
    console.error(error.message)
    process.exitCode = 1
  }
}
