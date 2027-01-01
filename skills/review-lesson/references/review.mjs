// Host-side orchestrator. The host must supply trusted model adapters and isolate their sessions.
// No API, personal data, external message, shell or paid model is used by these functions.
// Every callback gets {signal} last. After timeoutMs its signal aborts and the review stops with that
// stage unfinished. timeoutMs applies to each callback. reviewIndependent shares one budget instead.
import {packets, gate} from '../../teach-topic/scripts/core.mjs';
import {bounded, Deadline, isTimeout, need} from '../../teach-topic/scripts/shared.mjs';
export async function reviewChapter(initial,{runReader,verify,revise,mode='unknown',timeoutMs=45000}){
  need(isTimeout(timeoutMs),'timeout');
  const history=[];
  let draft=structuredClone(initial);
  for(let attempt=0;attempt<=2;attempt++){
    const jobs=packets(draft).map(async packet=>{
      const {role,id,revision}=packet;
      const r=await bounded(signal=>runReader(structuredClone(packet),{signal}),timeoutMs,'reader');
      if(r?.role!==role||r.id!==id||r.revision!==revision)throw Error('reader binding');
      return structuredClone(r);
    });
    const results=await Promise.allSettled(jobs);
    const reports=results.filter(r=>r.status==='fulfilled').map(r=>r.value);
    const missing=packets(draft).filter((_,i)=>results[i].status==='rejected').map(p=>p.role);
    if(missing.length){
      history.push({revision:draft.revision,reports,missing,status:'REVIEW_PENDING'});
      return {status:'REVIEW_PENDING',draft,history};
    }
    let fact,late=false;
    try{fact=await bounded(signal=>verify(structuredClone(draft),structuredClone(reports),{signal}),timeoutMs,'verify')}
    catch(e){if(!(e instanceof Deadline))throw e;late=true}
    // Without a check the gate can only return an objection or VERIFICATION_PENDING.
    const status=gate({draft,reports,mode,verified:fact?.verified,blocker:fact?.blocker,revisionsUsed:attempt});
    history.push({revision:draft.revision,reports,status,verification:structuredClone(fact),
      ...(late?{verificationError:'timeout'}:{})});
    if(status!=='REVISE')return {status,draft,history};
    let next;
    try{next=await bounded(signal=>revise(structuredClone(draft),structuredClone(history.at(-1)),{signal}),timeoutMs,'revise')}
    catch(e){
      if(!(e instanceof Deadline))throw e;
      history.at(-1).revisionError='timeout';
      return {status,draft,history};
    }
    if(next?.id!==draft.id||next.revision!==draft.revision+1)throw Error('bad revision');
    const a=packets(draft)[0], b=packets(next)[0];
    if(JSON.stringify({...a,revision:b.revision})===JSON.stringify(b))throw Error('unchanged lesson');
    draft=structuredClone(next);
  }
}
