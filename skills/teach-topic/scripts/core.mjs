// Dars Studio. Pure functions. Input files are data. The host owns consent and identity.
import {isObject,isPositive as positive,need,nonblank,runCLI} from './shared.mjs';
export const roles = Object.freeze(['beginner','intermediate','advanced']);
const fail = m => need(false,m);
// Validate the whole graph. `post` lists every prerequisite before the lessons that need it.
function index(nodes){
  if (!Array.isArray(nodes)) fail('nodes required');
  const map=new Map(), post=[];
  for (const n of nodes) {
    if (!isObject(n)||!nonblank(n.id)||map.has(n.id)||!positive(n.version)||!Array.isArray(n.needs)) fail('invalid or duplicate node');
    map.set(n.id,n);
  }
  const color=new Map();
  for (const key of map.keys()){
    if(color.has(key))continue;
    const stack=[{id:key,next:0}]; color.set(key,1);
    while(stack.length){
      const f=stack.at(-1), list=map.get(f.id).needs;
      if(f.next===list.length){color.set(f.id,2);post.push(f.id);stack.pop();continue}
      const child=list[f.next++];
      if(!map.has(child))fail('missing: '+child);
      if(color.get(child)===1)fail('cycle: '+[...stack.map(x=>x.id),child].join(' -> '));
      if(color.get(child)===2)continue;
      stack.push({id:child,next:0});color.set(child,1);
    }
  }
  return {map,post};
}
// For exact return tickets use map-prerequisites/references/walk.mjs.
// The simple planner covers the supplied graph by default. Explicit caps are previews.
// Like planGuide in map-prerequisites/references/routes.mjs, a capped preview reports every link it
// left out, measures a shared lesson by its longest route and never lists a lesson whose own
// prerequisites are outside the window. Unlike planGuide it still lists lessons that are complete
// on their own, so `order` can be nonempty while `planned` is false.
// `frontier` has one entry per link left out. `returnTo` starts at the lesson that needs it.
export function plan({nodes,goal,records=[],skip=[],maxDepth=Number.MAX_SAFE_INTEGER,maxNodes=Number.MAX_SAFE_INTEGER}){
  const {map,post}=index(nodes), seen=new Set(), blocked=new Set(), order=[], bypass=[], known=[], frontier=[];
  if(!map.has(goal)||!positive(maxNodes)||!Number.isSafeInteger(maxDepth)||maxDepth<0) fail('bad goal or limits');
  if(!Array.isArray(skip)||skip.some(s=>!map.has(s))) fail('invalid skip');
  if(!Array.isArray(records)||!records.every(isObject)) fail('invalid records');
  const state=new Map(records.map(r=>[r.id,r])),omit=new Set(skip);
  const isKnown=id=>{const r=state.get(id);return r?.version===map.get(id).version && ['demonstrated','retained'].includes(r.status)};
  const depth=new Map([[goal,0]]);
  for(let i=post.length-1;i>=0;i--){
    const id=post[i];
    if(!depth.has(id)||isKnown(id)||omit.has(id))continue;
    for(const child of map.get(id).needs)depth.set(child,Math.max(depth.get(child)??0,depth.get(id)+1));
  }
  const stack=[{id:goal,next:-1}];
  while(stack.length){
    const f=stack.at(-1),id=f.id,needs=map.get(id).needs;
    if(f.next===-1){
      if(seen.has(id)){stack.pop();continue}
      // Known and skipped lessons are not read, so a cap cannot leave them unfinished.
      if(isKnown(id)){seen.add(id);known.push(id);stack.pop();continue}
      if(omit.has(id)){seen.add(id);bypass.push(id);stack.pop();continue}
      if(depth.get(id)>maxDepth||seen.size>=maxNodes){
        frontier.push({id,returnTo:stack.slice(0,-1).map(s=>s.id).reverse()});
        blocked.add(id);stack.pop();continue;
      }
      seen.add(id);f.next=0;
    }
    if(f.next<needs.length){stack.push({id:needs[f.next++],next:-1});continue}
    if(needs.some(child=>blocked.has(child)))blocked.add(id);
    else order.push(id);
    stack.pop();
  }
  return {order,bypass,known,frontier,planned:frontier.length===0};
}
export function affected(nodes,changed){
  const {map}=index(nodes), stale=new Set(changed),parents=new Map();
  for (const id of stale) if(!map.has(id)) fail('unknown change');
  for (const node of nodes)for(const child of node.needs){
    if(!parents.has(child))parents.set(child,[]);
    parents.get(child).push(node.id);
  }
  for(const id of stale)for(const parent of parents.get(id)??[])stale.add(parent);
  return [...stale];
}
// Invoke after graph edits before re-planning. A changed edge also counts as a content change.
export function refresh(before,after,records){
  const old=index(before).map,current=index(after).map;
  const changed=after.filter(n=>{const p=old.get(n.id);return !p || p.version!==n.version ||
    JSON.stringify(p.needs)!==JSON.stringify(n.needs)}).map(n=>n.id);
  const stale=new Set(affected(after,changed));
  return records.filter(r=>!stale.has(r.id) && current.has(r.id));
}
// Provide ordered, adjudicated events. Host verifies distinct unseen tasks and actual learner identity.
export function assess(events,version){
  if(!positive(version)) fail('version');
  let explain=false, apply=false, status='open', demonstratedAt;
  const seen=new Set();
  let last=-1;
  for(const e of events){
    if(!isObject(e))fail('malformed event');
    if(e.kind!=='learner'||e.version!==version)continue;
    if(!Number.isSafeInteger(e.day)||e.day<last)fail('invalid day sequence');
    last=e.day;
    if(e.type==='skip'){if(status==='open')status='skipped';continue}
    if(e.type==='ambiguous')continue;
    // A direct report of confusion reopens the unit, even after delayed recall.
    if(e.type==='confused'){status='revisit';explain=apply=false;demonstratedAt=undefined;continue}
    if(!['explain','apply','recall'].includes(e.type)||!nonblank(e.item)||typeof e.correct!=='boolean')fail('malformed event');
    const novel=!seen.has(e.item);seen.add(e.item);
    if(!e.correct){status='revisit';explain=apply=false;demonstratedAt=undefined;continue}
    if(status==='open'||status==='skipped') status='practiced';
    if(!novel||e.helped!==false||e.fresh!==true) continue;
    if(e.type==='recall' && demonstratedAt!==undefined && e.day>demonstratedAt)status='retained';
    if(e.type==='explain')explain=true;
    if(e.type==='apply')apply=true;
    if(explain && apply && demonstratedAt===undefined){status='demonstrated';demonstratedAt=e.day}
  }
  return status;
}
export function packets(draft){
  if(!isObject(draft))fail('incomplete draft');
  const {id,revision,objective,language,prior,text,figure='',questions}=draft;
  if(!positive(revision)||![id,objective,language,prior,text].every(nonblank)||typeof figure!=='string'||
    !Array.isArray(questions)||questions.length!==2||!questions.every(nonblank))fail('incomplete draft');
  // Whitelist only. Host sends ONE returned packet per fresh context.
  return roles.map(role=>({role,id,revision,objective,language,prior,text,figure,questions:[...questions]}));
}
export function gate({draft,reports=[],mode,verified,blocker,revisionsUsed=0}){
  packets(draft);
  if(!Number.isSafeInteger(revisionsUsed)||revisionsUsed<0||revisionsUsed>2) fail('revision budget');
  const got=new Set();
  for(const r of reports){
    if(!isObject(r)||r.id!==draft.id||r.revision!==draft.revision||!roles.includes(r.role)||got.has(r.role)||
       !['READY','REVISE'].includes(r.verdict)||!['understood','gap','answer','boundary','edit'].every(f=>nonblank(r[f])))fail('invalid, stale or duplicate report');
    got.add(r.role);
  }
  if(blocker===true||reports.some(r=>r.verdict==='REVISE'))return revisionsUsed>=2?'EDITOR_REQUIRED':'REVISE';
  if(verified!==true||blocker!==false)return 'VERIFICATION_PENDING';
  // The legacy signature has no host receipts or per-probe verification.
  // Only reviewIndependent can authorize a new automatic positive result.
  return 'REVIEW_PENDING';
}
runCLI(import.meta.url,([op,file,...rest],io)=>{
  const run={plan,packets,gate};
  if(!Object.hasOwn(run,op??'')||!file||rest.length) fail('Usage: node core.mjs plan|packets|gate input.json|-');
  const input=io.readJSON(file);
  if(!isObject(input)) fail('input must be a JSON object');
  return run[op](input);
});
