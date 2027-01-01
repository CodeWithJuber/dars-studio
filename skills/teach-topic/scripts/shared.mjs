// Rules shared by every Dars Studio helper. Node 20+, no packages, no network.
// Each check lives here once. Where two helpers differ on purpose, the difference is a named option.
import { createHash } from 'node:crypto'
import { closeSync, openSync, readSync, realpathSync } from 'node:fs'
import { pathToFileURL } from 'node:url'

// --- Values -------------------------------------------------------------------

export function need(ok, message, Kind = Error) {
  if (!ok) throw new Kind(message)
}
export const nonblank = v => typeof v === 'string' && v.trim().length > 0
// Nonblank text on one line, without control characters or Unicode line separators.
export const isLine = v => nonblank(v) && !/[\u0000-\u001F\u007F-\u009F\u2028\u2029]/u.test(v)
// Opaque host identifiers, such as session IDs. Any characters except white space.
export const isToken = v => nonblank(v) && !/\s/u.test(v)
// Lesson and item IDs. They become anchors and file-safe keys.
export const isId = v => typeof v === 'string' && /^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$/.test(v)
export const isPositive = v => Number.isSafeInteger(v) && v > 0

// Words that fill a field without answering it. A record may allow a word that a lesson may not:
// "none" can be a true answer in a research ledger, so lessons add their stricter list as `also`.
const fillers = ['todo', 'tbd', 'fixme', 'n/a', 'unknown']
export function isConcrete(v, { also = [] } = {}) {
  if (!nonblank(v)) return false
  const word = v.trim().toLowerCase()
  return ![...fillers, ...also].includes(word) && !/^(?:\?+|\.{3})$/.test(word)
}

// Compare wording, not typing: width, case and spacing are ignored.
export const norm = s => s.normalize('NFKC').toLowerCase().replace(/\s+/gu, ' ').trim()
// Two questions that differ only in closing punctuation are the same question.
export const normQuestion = s => norm(s).replace(/[?؟.!]+$/u, '').trim()
export const isUnique = list => new Set(list).size === list.length
// Saved checkpoints and receipts hold these digests. Changing the encoding invalidates them.
export const digest = v => createHash('sha256').update(JSON.stringify(v)).digest('hex')

// --- Calendar days ------------------------------------------------------------

const DAY_MS = 86400000
export const isDay = v => typeof v === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(v) &&
  Number.isFinite(Date.parse(v)) && new Date(v).toISOString().slice(0, 10) === v
// The learner's local calendar day. Read the clock once per operation and pass the result on.
// Two separate reads can fall on two sides of midnight.
export function hostDate(now = new Date()) {
  return [String(now.getFullYear()).padStart(4, '0'),
    ...[now.getMonth() + 1, now.getDate()].map(n => String(n).padStart(2, '0'))].join('-')
}
export const addDays = (day, count) => new Date(Date.parse(day) + count * DAY_MS).toISOString().slice(0, 10)

// --- Objects ------------------------------------------------------------------

export const isObject = v => v !== null && typeof v === 'object' && !Array.isArray(v)
// No inherited behaviour: a class instance or a crafted prototype is not plain.
export const isPlain = v => isObject(v) && [Object.prototype, null].includes(Object.getPrototypeOf(v))
// Read an own data property without running a getter.
export function own(object, key) {
  const d = Object.getOwnPropertyDescriptor(object, key)
  need(d && Object.hasOwn(d, 'value'), 'missing field ' + key, TypeError)
  return d.value
}
// Copy a plain record that has exactly these fields. Anything extra, inherited or computed is an error.
export function record(raw, required, { optional = [], where = 'record' } = {}) {
  need(isPlain(raw), 'unexpected shape for ' + where, TypeError)
  const names = [...required, ...optional.filter(k => Object.hasOwn(raw, k))]
  const extra = Reflect.ownKeys(raw).find(k => !names.includes(k))
  need(extra === undefined, `unknown field ${where}.${String(extra)}`, TypeError)
  return Object.fromEntries(names.map(k => [k, own(raw, k)]))
}
// Reject unknown fields in an object whose own checks follow. Missing fields are left to those checks.
export function onlyFields(object, allowed, where) {
  need(isObject(object), where + ' must be an object')
  for (const k of Object.keys(object)) need(allowed.includes(k), `unknown field ${where}.${k}`)
}

// --- Links --------------------------------------------------------------------

// One policy for every source link: absolute https, a host, and no user name or password.
export function publicURL(raw) {
  const rule = 'source URL must be an absolute https URL without a user name or password'
  need(typeof raw === 'string' && /^https:\/\/[^/?#\s]/i.test(raw) && !/[\s\\<>]/u.test(raw) &&
    !/^https:\/\/[^/?#]*@/i.test(raw) && URL.canParse(raw), rule)
  return new URL(raw)
}
export function isPublicURL(raw) {
  try { publicURL(raw); return true } catch { return false }
}

// --- Callbacks with a deadline ------------------------------------------------

export const MAX_TIMEOUT_MS = 600000
export const isTimeout = v => isPositive(v) && v <= MAX_TIMEOUT_MS
export class Deadline extends Error {
  constructor(what = 'callback') { super(what + ' timeout'); this.name = 'Deadline' }
}
// Run one host callback with an AbortSignal. Past the limit it is aborted and Deadline is thrown.
// The timer never outlives the call. Synchronous work in a callback cannot be interrupted.
export async function bounded(callback, ms, what) {
  if (!(ms > 0)) throw new Deadline(what)
  const end = performance.now() + ms
  const control = new AbortController()
  let timer
  const timeout = new Promise((_, reject) => {
    timer = setTimeout(() => { reject(new Deadline(what)); control.abort() }, Math.ceil(ms))
  })
  try {
    const result = await Promise.race([callback(control.signal), timeout])
    if (performance.now() >= end) { control.abort(); throw new Deadline(what) }
    return result
  } finally { clearTimeout(timer) }
}

// --- Files and standard input -------------------------------------------------

export const MAX_INPUT_BYTES = 5 * 1024 * 1024
const pause = () => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 10)

// Read UTF-8 text from a path, or from standard input for `-`. Reading stops at the limit,
// so an endless pipe or a huge file is refused without being loaded.
export function readText(source, { limit = MAX_INPUT_BYTES } = {}) {
  const name = source === '-' ? 'standard input' : source
  const chunks = []
  let size = 0, fd
  try {
    fd = source === '-' ? 0 : openSync(source, 'r')
    for (;;) {
      const chunk = Buffer.allocUnsafe(Math.min(65536, limit + 1 - size))
      let n
      try { n = readSync(fd, chunk, 0, chunk.length, null) } catch (e) {
        if (e.code === 'EAGAIN') { pause(); continue } // a pipe with nothing to read yet
        if (e.code !== 'EOF') throw e // Windows reports a closed pipe this way
        n = 0
      }
      if (!n) break
      chunks.push(chunk.subarray(0, n))
      size += n
      if (size > limit) break
    }
  } catch (e) {
    throw new Error(`cannot read ${name}: ${e.message}`)
  } finally { if (fd) closeSync(fd) }
  need(size <= limit, `${name} is larger than the ${limit} byte input limit`)
  try { return new TextDecoder('utf-8', { fatal: true }).decode(Buffer.concat(chunks)) } catch {
    throw new Error(name + ' is not UTF-8 text')
  }
}
export function readJSON(source, options) {
  const text = readText(source, options)
  try { return JSON.parse(text) } catch (e) {
    throw new Error(`${source === '-' ? 'standard input' : source} is not valid JSON: ${e.message}`)
  }
}

// --- Command line -------------------------------------------------------------

// True when Node was started with this module, also through a symlinked skills folder.
export function isMain(moduleURL, started = process.argv[1]) {
  try {
    return !!started && [started, realpathSync(started)].some(p => pathToFileURL(p).href === moduleURL)
  } catch { return false }
}

// Read `--flag value` pairs. `names` maps each flag to its option name.
export function readFlags(args, names) {
  const options = {}
  for (let i = 0; i < args.length; i += 2) {
    const flag = args[i], value = args[i + 1]
    need(Object.hasOwn(names, flag), 'unknown option ' + flag)
    need(!Object.hasOwn(options, names[flag]), 'repeated option ' + flag)
    need(nonblank(value), 'missing value for ' + flag)
    options[names[flag]] = value
  }
  return options
}

// Exit status: 0 done, 2 usage or bad input. Four helpers (routes, walk, audit, specialists) had
// already published 1 for bad input, and all but walk use 2 for "valid but unfinished".
// They pass badInput: PUBLISHED_BAD_INPUT so existing callers keep working.
export const PUBLISHED_BAD_INPUT = 1

class PlainText { constructor(text) { this.text = text } }
// Run `main(args, io)` when the module was started as a script. The result is printed as JSON,
// or as it is when wrapped in io.text. Any error becomes one `error: <message>` line on stderr.
export function runCLI(moduleURL, main, { badInput = 2 } = {}) {
  if (!isMain(moduleURL)) return
  let stdinUsed = false
  const once = read => source => {
    if (source === '-') {
      need(!stdinUsed, 'standard input can supply only one input')
      stdinUsed = true
    }
    return read(source)
  }
  // A reader that closes the pipe early, such as `head`, is not a failure.
  process.stdout.on('error', e => { if (e.code !== 'EPIPE') throw e })
  try {
    const out = main(process.argv.slice(2), { readText: once(readText), readJSON: once(readJSON),
      text: value => new PlainText(value) })
    process.stdout.write(out instanceof PlainText ? out.text : JSON.stringify(out, null, 2) + '\n')
  } catch (e) {
    const message = String(e?.message ?? e).replace(/[\u0000-\u001F\u007F-\u009F\u2028\u2029]+/gu, ' ').trim()
    process.stderr.write(`error: ${message}\n`)
    process.exitCode = badInput
  }
}
