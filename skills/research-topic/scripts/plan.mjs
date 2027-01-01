/** Build search assignments from a topic. Does not make requests. */
import {hostDate,isDay as day,need,nonblank,readFlags,runCLI} from '../../teach-topic/scripts/shared.mjs'

export function plan(topic,options={}) {
  const today=options.today??hostDate(options.clock?.()), asOf=options.asOf??today
  if (!nonblank(topic) || !day(today) || !day(asOf))
    throw Error('Provide a topic and use YYYY-MM-DD dates.')
  const cutoff=asOf>today ? today : asOf
  const start=String(Math.max(1,Number(cutoff.slice(0,4))-1)).padStart(4,'0')+'-01-01'
  const issue=topic.trim()
  const assignments=[
    ['history','Historian','origin earlier methods dated records terminology','Trace the motivating problem and what changed. Search alternate names and languages.'],
    ['primary','Field researcher','original study source edition standard method','Open the relevant page. Trace any provisional claim to its version and later status.'],
    ['counter','Critical reader','counterexample dispute correction erratum competing explanation','Check what fails after one condition changes and whether the strongest rival uses different premises.'],
    ['frontier','Current researcher','research review replication new method revision','Scan the recent interval, then the entire history. Compare a new result with the previous baseline and revisit its definitions.'],
    ['article','Explanation scout','worked example explanation common mistakes','Identify a specific step the article explains and one it leaves implicit.'],
    ['video','Visual scout','demonstration lecture animation transcript','Inspect a segment and separate what can be seen from what is only said.'],
    ['community','Doubt scout','expert discussion why misconception counterexample','Find a real point of confusion and test the proposed answer independently.']
  ].map(([channel,role,hints,task])=>({
    channel,role,query:issue+' '+hints,task,
    ...(channel==='frontier'?{initialWindow:[start,cutoff]}:{}),through:cutoff
  }))
  return {topic:issue,today,requested:asOf,cutoff,remaining:asOf>today?'Future evidence unavailable':null,
    status:'planned',assignments,
    next:'Select suitable sources for the domain and language. Run the searches only when allowed, inspect hits and record dated decisions. Plans contain no evidence.'}
}

// A learner's own words can contain quotes or shell syntax. Send them by file or standard input.
const usage='Usage: node plan.mjs --topic-file topic.txt|- | - | "fixed topic" [--as-of YYYY-MM-DD] [--today YYYY-MM-DD]'
runCLI(import.meta.url, (args,io)=>{
  const given=args.length && !args[0].startsWith('--') ? args.shift() : undefined
  const {file,...opts}=readFlags(args,{'--topic-file':'file','--as-of':'asOf','--today':'today'})
  need((given===undefined)!==(file===undefined), usage)
  const source=file ?? (given==='-' ? '-' : undefined)
  return plan(source===undefined ? given : io.readText(source),opts)
})
