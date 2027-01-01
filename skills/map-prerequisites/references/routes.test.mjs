import { test } from 'node:test'
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { planGuide, renderGuide, defaultLabels } from './routes.mjs'

const link = (to, kind = 'required', resume = 'Where do we use ' + to + '?') =>
  ({ to, kind, why: 'We need a way to measure ' + to + '.', resume })
const card = (id, ...links) => ({
  id, title: id.toUpperCase(), question: 'How do we measure ' + id + '?',
  steps: ['Choose a unit.', 'Count the units.'], example: 'Three 1 cm segments give 3 cm.',
  check: 'Measure a pencil.', transfer: 'How would you measure a curved path?',
  sources: [{ title: 'Measuring activity', type: 'Demonstration', locator: 'Step 2' }], links
})
const graph = (...concepts) => ({ root: 'x', concepts })
const chain = () => graph(card('x', link('y')), card('y', link('z')), card('z'))

function checkAnchors(md) {
  const ids = [...md.matchAll(/<a id="([^"]+)"><\/a>/g)].map(m => m[1])
  assert.equal(new Set(ids).size, ids.length, 'duplicate anchor')
  for (const [, target] of md.matchAll(/\]\(#([^)]+)\)/g)) {
    assert.ok(ids.includes(target), 'missing anchor ' + target)
  }
}

test('walk down X → Y → Z and return to the interrupted question before step 2', () => {
  const data = chain()
  data.concepts[0].links[0].step = 2
  data.concepts[0].answer = 'A ruler measures the pencil.'
  data.concepts[0].transferAnswer = 'Lay a string along the path.'
  assert.deepEqual(planGuide(data).order, ['z', 'y', 'x'])
  const md = renderGuide(data)
  checkAnchors(md)
  assert.match(md, /Step 1[\s\S]+id="resume-x-1"><\/a>\n\n\*\*Question\*\* · Where do we use y\?[\s\S]+\(#lesson-y\)[\s\S]+Step 2/)
  assert.ok(md.includes('[Resume · X · Where do we use y?](#resume-x-1)'))
  assert.ok(md.includes('[Resume · Y · Where do we use z?](#resume-y-1)'))
  assert.equal((md.match(/Measuring activity · Step 2 · Demonstration/g) ?? []).length, 3)
  assert.equal((md.match(/Version 1 · Unassessed/g) ?? []).length, 3)
  assert.ok(md.indexOf('## Answer key') > md.indexOf('id="lesson-z"'))
  assert.ok(md.includes('A ruler measures the pencil.') && md.includes('Lay a string along the path.'))
  assert.equal(planGuide(data).assessment, 'unassessed')
})

test('one copy of a shared lesson has one exact return per parent, regardless of array order', () => {
  const data = graph(card('b', link('s', 'required', 'B again?')), card('s'),
    card('x', link('a'), link('b')), card('a', link('s', 'required', 'A again?')), card('unused'))
  const before = JSON.stringify(data)
  assert.deepEqual(planGuide(data).order, ['s', 'a', 'b', 'x'])
  const md = renderGuide(data)
  checkAnchors(md)
  assert.equal((md.match(/id="lesson-s"/g) ?? []).length, 1)
  const child = md.split('id="lesson-s"')[1]
  assert.ok(child.includes('[Resume · A · A again?](#resume-a-1)'))
  assert.ok(child.includes('[Resume · B · B again?](#resume-b-1)'))
  assert.ok(!md.includes('lesson-unused'))
  assert.equal(JSON.stringify(data), before)
})

test('nonrequired cycles and their own prerequisites never gate the goal', () => {
  const data = graph(card('x', link('v', 'alternative'), link('z')), card('v', link('x', 'useful'),
    link('w', 'enrichment'), link('u')), card('z'), card('w'), card('u'))
  const route = planGuide(data)
  assert.deepEqual(route.order, ['z', 'x'])
  assert.deepEqual(route.optional, ['v', 'w', 'u'])
  checkAnchors(renderGuide(data))
  data.limits = { nodes: 2 }
  const capped = planGuide(data)
  assert.deepEqual(capped.included, ['x', 'z'])
  assert.equal(capped.requiredMapped, true)
  assert.equal(capped.frontier[0].blocksRoot, false)
  assert.ok(!renderGuide(data).includes('(#lesson-v)'))
  data.limits.nodes = 3
  assert.ok(planGuide(data).frontier.some(f => f.to === 'u' && !f.blocksRoot))
})

test('missing targets, duplicate edges, duplicate IDs and hard loops fail even outside a window', () => {
  assert.throws(() => planGuide(graph(card('other'))), /missing root x/)
  for (const kind of ['required', 'useful']) {
    assert.throws(() => renderGuide(graph(card('x', link('gone', kind)))), /missing concept x -> gone/)
  }
  assert.throws(() => planGuide(graph(card('x'), card('x'))), /duplicate concept/)
  assert.throws(() => planGuide(graph(card('x', link('x')))), /cycle: x -> x/)
  assert.throws(() => planGuide(graph(card('x', link('y'), link('y')), card('y'))), /duplicate link/)
  const data = chain()
  data.limits = { nodes: 1 }
  data.concepts[2].links.push(link('y'))
  assert.throws(() => renderGuide(data), /cycle: y -> z -> y/)
})

test('depth and node caps hold back the order and leave a printable frontier', () => {
  for (const limits of [{ depth: 1 }, { nodes: 2 }]) {
    const data = { ...chain(), limits }
    const p = planGuide(data)
    assert.equal(p.requiredMapped, false)
    assert.deepEqual(p.order, [])
    assert.deepEqual(p.included, ['x', 'y'])
    assert.deepEqual(p.frontier, [{ from: 'y', to: 'z', kind: 'required', resume: 'Where do we use z?',
      reason: Object.keys(limits)[0], blocksRoot: true }])
    const md = renderGuide(data)
    assert.match(md, /Required route unfinished/)
    assert.ok(!md.includes('Practice order') && !md.includes('(#lesson-z)'))
    checkAnchors(md)
  }
  assert.deepEqual(planGuide({ ...chain(), limits: { depth: 0 } }).included, ['x'])
  assert.equal(planGuide({ ...chain(), limits: { depth: 2, nodes: 3 } }).requiredMapped, true)
})

test('a shared shortcut cannot hide a longer dependency path exceeding the limit', () => {
  const data = chain()
  data.concepts[0].links.unshift(link('z'))
  data.limits = { depth: 1 }
  assert.equal(planGuide(data).requiredMapped, false)
  assert.ok(planGuide(data).frontier.some(f => f.from === 'y' && f.to === 'z' && f.reason === 'depth'))
  checkAnchors(renderGuide(data))
})

test('very deep input is checked iteratively and the default window remains bounded', () => {
  const n = 12000
  const data = { root: 'n0', concepts: Array.from({ length: n }, (_, i) =>
    i + 1 < n ? card('n' + i, link('n' + (i + 1))) : card('n' + i)) }
  const p = planGuide(data)
  assert.equal(p.included.length, 7)
  assert.equal(p.frontier[0].to, 'n7')
  assert.deepEqual(p.limits, { depth: 6, nodes: 24 })
  assert.equal(p.requiredMapped, false)
})

test('schema blocks invalid lesson, link, citation, label and mastery data', () => {
  for (const [mutate, message] of [
    [c => { c.steps = ['One'] }, /x needs at least two steps/], [c => { c.check = c.transfer }, /distinct transfer task/],
    [c => { c.sources = [] }, /at least one source/], [c => { c.sources[0].type = ' ' }, /x.source.type must be/],
    [c => { delete c.sources[0].locator }, /x.source.locator must be/], [c => { c.links[0].step = 3 }, /invalid interruption step/],
    [c => { c.links[0].kind = 'typo' }, /invalid link kind/], [c => { c.links[0].resume = '' }, /x.link.resume must be/],
    [c => { c.version = 0 }, /x.version must be a positive integer/], [c => { c.status = 'mastered' }, /unknown field concept.status/],
    [c => { c.example = 'a\nnew heading' }, /x.example must be/], [c => { c.id = 'a" onclick="bad' }, /invalid concept id/]
  ]) {
    const data = chain()
    mutate(data.concepts[0])
    assert.throws(() => renderGuide(data), message)
  }
  assert.throws(() => planGuide({ ...chain(), labels: { readiness: 'Ready' } }), /unknown field/)
  for (const limits of [{ depth: -1 }, { nodes: 0 }, { nodes: 2.5 }]) {
    assert.throws(() => planGuide({ ...chain(), limits }), /limits/)
  }
})

test('only https source URLs become links and pasted markup remains plain text', () => {
  const data = chain(), s = data.concepts[0].sources[0]
  for (const url of ['javascript:alert(1)', 'data:text/html,x', 'file:///tmp', '//domain', 'https://u:p@host',
    'https://@host', 'https://', 'http://', 'http://example.org/item', 'https://host/a>)(javascript:bad)', 'https://host/\nbad']) {
    s.url = url
    assert.throws(() => renderGuide(data), /absolute https URL|x.source.url must be a nonblank line/)
  }
  s.url = 'https://example.org/item(1)?a=1&b=2#figure'
  data.concepts[0].title = '[read](bad) <img src=x>'
  const md = renderGuide(data)
  assert.ok(md.includes('(<https://example.org/item(1)?a=1&amp;b=2#figure>)'))
  assert.ok(md.includes('\\[read\\](bad) &lt;img src=x&gt;'))
  checkAnchors(md)
})

test('labels and lesson text can use the learner’s script', () => {
  const data = chain()
  data.labels = { goal: 'लक्ष्य', step: 'कदम', unassessed: 'अभी जाँचा नहीं' }
  data.concepts[0].title = 'लंबाई'
  const md = renderGuide(data)
  assert.ok(md.includes('लक्ष्य · [लंबाई](#lesson-x)'))
  assert.ok(md.includes('कदम 1') && md.includes('अभी जाँचा नहीं'))
  assert.ok(!md.includes(defaultLabels.unassessed))
})

test('CLI separates invalid input, unfinished windows and valid maps', () => {
  const script = fileURLToPath(new URL('./routes.mjs', import.meta.url))
  const run = (data, ...args) => spawnSync(process.execPath, [script, ...args, '-'],
    { encoding: 'utf8', input: JSON.stringify(data) })
  const invalid = run(graph(card('x', link('oops'))))
  assert.equal(invalid.status, 1)
  assert.equal(invalid.stdout, '')
  assert.equal(invalid.stderr, 'error: missing concept x -> oops\n')
  const partial = run({ ...chain(), limits: { depth: 0 } }, '--plan')
  assert.equal(partial.status, 2)
  assert.equal(JSON.parse(partial.stdout).requiredMapped, false)
  assert.match(partial.stderr, /unfinished/)
  const complete = run(chain())
  assert.equal(complete.status, 0)
  assert.equal(complete.stdout, renderGuide(chain()))
})
