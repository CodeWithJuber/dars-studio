/**
 * A portable spaced-practice checkpoint. Opt in: make one only when the learner asks to keep their place.
 * It is a small JSON file that the learner holds and can delete. This helper never writes a file,
 * sets a reminder or uses a network. It prints the new state. Node 20+, no packages.
 *
 *   node checkpoint.mjs new > review-1.json
 *   node checkpoint.mjs add review-1.json --id equal-groups --idea-file idea.txt --group ratios > review-2.json
 *   node checkpoint.mjs due review-2.json
 *   node checkpoint.mjs record review-2.json --id equal-groups --outcome unaided > review-3.json
 *
 * Use a fresh output name each time. Redirecting onto the input empties it before it is read.
 * `-` reads the state from standard input. --idea "fixed text" also works. Keep a learner's own words
 * out of the shell with --idea-file path|-. --date YYYY-MM-DD replaces today's local date.
 * --intervals 1,3,7,21,60 replaces the days between checks for `record`.
 *
 * State: {version:1, items:[{id, idea, state, lastShown, nextDue, seed, interval, group?}]}
 *   id, group   lowercase words joined by hyphens. Items in one group use the same kind of method.
 *   idea        one line naming the idea, at most 200 characters. Never a person, a score or an answer.
 *   state       practice, helped, demonstrated or retained
 *   seed        a whole number that rises on every attempt. Use it to pick or vary the next question,
 *               so the learner never repeats the item they have just seen.
 *   interval    days to wait between checks
 *
 * Outcomes of an attempt, as judged by the tutor under ../SKILL.md:
 *   unaided  The learner explained the idea and applied it to a new case, or for a delayed recheck
 *            recalled it on a new item, without help. practice and helped become demonstrated.
 *            demonstrated becomes retained only on or after nextDue, and the interval grows.
 *            An earlier success, such as one on the same day, changes neither state nor schedule.
 *   helped   Correct only after a hint or a shown answer. The state becomes helped. The interval steps down.
 *   missed   Wrong or abandoned. The state returns to practice. The interval returns to the shortest.
 *
 * The expanding default of 1, 3, 7, 21 and 60 days is a simple product choice. It is not a claim
 * that these gaps are best. Change them for a deadline or for how the learner is doing.
 */
import {addDays,hostDate,isDay,isId,isLine,isObject,isPositive,need,readFlags,record as exact,runCLI} from '../../teach-topic/scripts/shared.mjs'

export const defaultIntervals=Object.freeze([1,3,7,21,60])
export const states=Object.freeze(['practice','helped','demonstrated','retained'])
export const outcomes=Object.freeze(['unaided','helped','missed'])
const MAX_DAYS=3650, MAX_IDEA=200
const fields=['id','idea','state','lastShown','nextDue','seed','interval']
const isInterval=n=>isPositive(n)&&n<=MAX_DAYS
const day=(date=hostDate())=>{
  need(isDay(date),'date must be a real day, YYYY-MM-DD')
  return date
}
function steps(intervals=defaultIntervals) {
  need(Array.isArray(intervals)&&intervals.length&&intervals.every(isInterval)&&
    intervals.every((n,i)=>!i||n>intervals[i-1]),`intervals must be rising whole days from 1 to ${MAX_DAYS}`)
  return intervals
}

/** Check a whole state and return a clean copy. Unknown fields, getters and repeated ids are errors. */
export function parse(raw) {
  const {version,items}=exact(raw,['version','items'],{where:'checkpoint'})
  need(version===1,'checkpoint version must be 1')
  need(Array.isArray(items),'checkpoint items must be an array')
  const ids=new Set()
  return {version,items:Array.from(items,(row,i)=>{
    const where=`items[${i}]`,item=exact(row,fields,{optional:['group'],where})
    need(isId(item.id),where+'.id must be lowercase words joined by hyphens')
    need(!ids.has(item.id),'duplicate item '+item.id)
    ids.add(item.id)
    need(isLine(item.idea)&&item.idea.length<=MAX_IDEA,`${where}.idea must be one line of at most ${MAX_IDEA} characters`)
    need(states.includes(item.state),`${where}.state must be one of ${states.join(', ')}`)
    need(isDay(item.lastShown)&&isDay(item.nextDue),where+' needs real days in lastShown and nextDue')
    // A check due on the day of the last attempt would let same-day work count as retained.
    need(item.nextDue>item.lastShown,where+'.nextDue must be after lastShown')
    need(isPositive(item.seed),where+'.seed must be a positive whole number')
    need(isInterval(item.interval),`${where}.interval must be 1 to ${MAX_DAYS} days`)
    if('group' in item)need(isId(item.group),where+'.group must be lowercase words joined by hyphens')
    return item
  })}
}

export const create=()=>({version:1,items:[]})

/** Start following an idea that was taught on `date`. It begins as practice. */
export function add(raw,idea,{date,intervals}={}) {
  const state=parse(raw),today=day(date),first=steps(intervals)[0]
  const item=exact(idea,['id','idea'],{optional:['group'],where:'item'})
  const {group}=item
  return parse({version:1,items:[...state.items,{id:item.id,idea:item.idea,state:'practice',lastShown:today,
    nextDue:addDays(today,first),seed:1,interval:first,...(group===undefined?{}:{group})}]})
}

/** Record one judged attempt, {id, outcome}, and return the new state. The input is not changed. */
export function record(raw,attempt,{date,intervals}={}) {
  const state=parse(raw),today=day(date),gaps=steps(intervals)
  const {id,outcome}=exact(attempt,['id','outcome'],{where:'attempt'})
  need(outcomes.includes(outcome),'outcome must be one of '+outcomes.join(', '))
  const item=state.items.find(x=>x.id===id)
  need(item,'unknown item '+id)
  need(today>=item.lastShown,`${id} was last shown on ${item.lastShown}, after ${today}`)
  const wasDue=today>=item.nextDue,proven=['demonstrated','retained'].includes(item.state)
  item.lastShown=today
  item.seed++
  if(outcome==='unaided'&&proven&&!wasDue)return parse(state)
  if(outcome==='unaided'&&proven){
    item.state='retained'
    item.interval=gaps.find(n=>n>item.interval)??item.interval
  }else if(outcome==='unaided')item.state='demonstrated'
  else{
    item.state=outcome==='helped'?'helped':'practice'
    item.interval=outcome==='helped'?gaps.findLast(n=>n<item.interval)??Math.min(gaps[0],item.interval):Math.min(gaps[0],item.interval)
  }
  item.nextDue=addDays(today,item.interval)
  return parse(state)
}

/**
 * Items due on `date`, longest overdue first, reordered so that neighbours come from different
 * groups whenever some order allows it. An item without a group never clashes with another.
 */
export function due(raw,{date}={}) {
  const state=parse(raw),today=day(date)
  const waiting=state.items.filter(x=>x.nextDue<=today)
    .sort((a,b)=>a.nextDue<b.nextDue?-1:a.nextDue>b.nextDue?1:a.id<b.id?-1:1)
  const left=new Map()
  for(const {group} of waiting)if(group!==undefined)left.set(group,(left.get(group)??0)+1)
  const order=[]
  let last
  while(waiting.length){
    // A group must go now if it would no longer fit into every second place that remains.
    let crowded,most=0
    for(const [group,n] of left)if(group!==last&&n>most){crowded=group;most=n}
    const mustGo=2*most>waiting.length
    let i=waiting.findIndex(x=>mustGo?x.group===crowded:x.group===undefined||x.group!==last)
    if(i<0)i=0
    const [item]=waiting.splice(i,1)
    order.push(item)
    last=item.group
    if(last!==undefined)left.set(last,left.get(last)-1)
  }
  return order
}

const usage='Usage: node checkpoint.mjs new | add state.json|- --id ID (--idea-file idea.txt|- | --idea TEXT) [--group ID] | '+
  'record state.json|- --id ID --outcome unaided|helped|missed | due state.json|-   [--date YYYY-MM-DD] [--intervals 1,3,7]'
runCLI(import.meta.url,([op,...args],io)=>{
  if(op==='new'&&!args.length)return create()
  const allowed={add:{'--id':'id','--idea':'idea','--idea-file':'ideaFile','--group':'group','--date':'date','--intervals':'intervals'},
    record:{'--id':'id','--outcome':'outcome','--date':'date','--intervals':'intervals'},due:{'--date':'date'}}
  const [file,...flags]=args
  need(Object.hasOwn(allowed,op??'')&&file&&!file.startsWith('--'),usage)
  const {id,idea,ideaFile,group,outcome,date,intervals}=readFlags(flags,allowed[op])
  const options={date:day(date),...(intervals?{intervals:intervals.split(',').map(Number)}:{})}
  const state=io.readJSON(file)
  need(isObject(state),'checkpoint must be a JSON object')
  if(op==='due')return {date:options.date,due:due(state,options)}
  need(id,'--id is required')
  if(op==='record'){
    need(outcome,'--outcome is required')
    return record(state,{id,outcome},options)
  }
  need((idea===undefined)!==(ideaFile===undefined),'give the idea with --idea-file or --idea')
  const line=idea??io.readText(ideaFile).replace(/\s+/gu,' ').trim()
  return add(state,{id,idea:line,...(group?{group}:{})},options)
})
