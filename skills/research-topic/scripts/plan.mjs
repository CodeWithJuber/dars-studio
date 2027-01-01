/** Build search assignments from a topic. Does not make requests. */
import {day,hostDate} from './audit.mjs'
import {pathToFileURL} from 'node:url'
import {realpathSync} from 'node:fs'

export function plan(topic,options={}) {
  const today=options.today??hostDate(), asOf=options.asOf??today
  if (typeof topic!=='string' || !topic.trim() || !day(today) || !day(asOf))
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

const direct=a=>{try{return !!a&&[a,realpathSync(a)].some(p=>pathToFileURL(p).href===import.meta.url)}catch{return false}}
if (direct(process.argv[1])) {
  try {
    const [topic,...args]=process.argv.slice(2)
    const opts={},names=new Map([['--today','today'],['--as-of','asOf']])
    if (!topic || args.length%2) throw Error('Usage: node plan.mjs "topic" [--as-of YYYY-MM-DD] [--today YYYY-MM-DD]')
    for (let i=0;i<args.length;i+=2) {
      const name=names.get(args[i])
      if(!name || name in opts) throw Error('Invalid or repeated flag '+args[i])
      opts[name]=args[i+1]
    }
    console.log(JSON.stringify(plan(topic,opts),null,2))
  } catch(err) {console.error(err.message);process.exitCode=1}
}
