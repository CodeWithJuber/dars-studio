// Host-side orchestrator. The host must supply trusted model adapters and isolate their sessions.
// No API, personal data, external message, shell or paid model is used by these functions.
import {packets, gate} from '../../teach-topic/scripts/core.mjs';
export async function reviewChapter(initial,{runReader,verify,revise,mode='unknown',timeoutMs=45000}){
  if(!Number.isSafeInteger(timeoutMs)||timeoutMs<1||timeoutMs>600000) throw Error('timeout');
  const history=[];
  let draft=structuredClone(initial);
  for(let attempt=0;attempt<=2;attempt++){
    const jobs=packets(draft).map(async packet=>{
      const role=packet.role,id=packet.id,revision=packet.revision;
      const controller=new AbortController();
      let timer;
      const timeout=new Promise((_,reject)=>{
        timer=setTimeout(()=>{controller.abort();reject(Error('reader timeout'))},timeoutMs);
      });
      try{
        const r=await Promise.race([runReader(structuredClone(packet),{signal:controller.signal}),timeout]);
        if(r?.role!==role||r.id!==id||r.revision!==revision)throw Error('reader binding');
        return structuredClone(r);
      }finally{clearTimeout(timer)}
    });
    const results=await Promise.allSettled(jobs);
    const reports=results.filter(r=>r.status==='fulfilled').map(r=>r.value);
    const missing=packets(draft).filter((_,i)=>results[i].status==='rejected').map(p=>p.role);
    if(missing.length){
      history.push({revision:draft.revision,reports,missing,status:'REVIEW_PENDING'});
      return {status:'REVIEW_PENDING',draft,history};
    }
    const fact=await verify(structuredClone(draft),structuredClone(reports));
    const status=gate({draft,reports,mode,verified:fact.verified,blocker:fact.blocker,revisionsUsed:attempt});
    history.push({revision:draft.revision,reports,status,verification:structuredClone(fact)});
    if(status!=='REVISE')return {status,draft,history};
    const next=await revise(structuredClone(draft),structuredClone(history.at(-1)));
    if(next.id!==draft.id||next.revision!==draft.revision+1)throw Error('bad revision');
    const a=packets(draft)[0], b=packets(next)[0];
    if(JSON.stringify({...a,revision:b.revision})===JSON.stringify(b))throw Error('unchanged lesson');
    draft=structuredClone(next);
  }
}
