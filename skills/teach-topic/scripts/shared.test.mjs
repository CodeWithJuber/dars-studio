import test from 'node:test'
import assert from 'node:assert/strict'
import {mkdtempSync,readdirSync,readFileSync,rmSync,symlinkSync,writeFileSync} from 'node:fs'
import {spawnSync} from 'node:child_process'
import {tmpdir} from 'node:os'
import {dirname,join} from 'node:path'
import {fileURLToPath,pathToFileURL} from 'node:url'
import {addDays,bounded,Deadline,digest,hostDate,isConcrete,isDay,isId,isLine,isPublicURL,isToken,MAX_INPUT_BYTES,
  normQuestion,publicURL,readFlags,readJSON,readText,record} from './shared.mjs'

const skills=fileURLToPath(new URL('../../',import.meta.url))
const scratch=t=>{
  const d=mkdtempSync(join(tmpdir(),'shared-'))
  t.after(()=>rmSync(d,{recursive:true,force:true}))
  return d
}
// A throwaway script that uses the shared wrapper.
const script=(d,body,name='tool.mjs')=>{
  const file=join(d,name)
  writeFileSync(file,`import {runCLI} from ${JSON.stringify(new URL('./shared.mjs',import.meta.url).href)}\n${body}`)
  return file
}
const run=(file,args=[],input='')=>spawnSync(process.execPath,[file,...args],{encoding:'utf8',input,maxBuffer:32*1024*1024})

test('text rules separate blank, multi-line, filler and real values',()=>{
  for(const v of ['',' ',null,1,'a\nb','a\u0085b','a\u2028b','a\u0000b'])assert.equal(isLine(v),false)
  assert.ok(isLine('एक पंक्ति'))
  for(const v of ['TODO',' tbd ','n/a','???','...','Unknown',''])assert.equal(isConcrete(v),false)
  assert.ok(isConcrete('none'))
  assert.equal(isConcrete('None',{also:['none']}),false)
  assert.ok(isToken('s-1'))
  for(const v of ['a b','a\n','',7])assert.equal(isToken(v),false)
  for(const v of ['A','1a','a--b','a-','a b'])assert.equal(isId(v),false)
  assert.equal(normQuestion(' ＷＨＹ  now?! '),'why now')
})
test('calendar days are real, local and add up across months and leap days',()=>{
  for(const v of ['2026-02-29','2026-2-01','2026-13-01','2026-01-01T00:00',20260101])assert.equal(isDay(v),false)
  assert.equal(addDays('2024-02-28',1),'2024-02-29')
  assert.equal(addDays('2026-12-31',1),'2027-01-01')
  assert.equal(hostDate(new Date(2026,0,5,0,0,1)),'2026-01-05')
})
test('a record copies own data only and never runs a getter',()=>{
  assert.deepEqual(record({a:1},['a'],{optional:['b']}),{a:1})
  const trap=Object.defineProperty({},'a',{enumerable:true,get(){throw Error('ran')}})
  for(const [raw,message] of [[trap,/missing field a/],[Object.create({a:1}),/unexpected shape/],[[1],/unexpected shape/],
    [null,/unexpected shape/],[{a:1,c:2},/unknown field record.c/],[{},/missing field a/],[{a:1,[Symbol('s')]:1},/unknown field/],
    [JSON.parse('{"a":1,"__proto__":{"b":2}}'),/unknown field record.__proto__/]])
    assert.throws(()=>record(raw,['a'],{optional:['b']}),{name:'TypeError',message})
})
test('digests keep their encoding, because saved checkpoints hold them',()=>{
  assert.equal(digest(['a',1]),'135f17a475a61afdeeaf3759ad2e45ad1c7abb192395abe47e41fc8e395dc1a9')
})
test('one link policy: absolute https without credentials',()=>{
  for(const url of ['http://example.org','https://u@example.org','https://u:' + 'p@example.org','https://:' + '@example.org','https://@example.org',
    'https:example.org','https://','//example.org','ftp://example.org','https://example.org/a b','https://a<b','https:\\\\example.org','',null])
    assert.equal(isPublicURL(url),false,String(url))
  assert.throws(()=>publicURL('http://example.org'),/absolute https URL without a user name or password/)
  assert.equal(publicURL('HTTPS://example.org/@name?q=a@b').hostname,'example.org')
})
test('every shipped JSON example follows the link policy',()=>{
  let links=0
  const visit=v=>{
    if(v&&typeof v==='object')for(const [k,x] of Object.entries(v)){
      if(k==='url'){links++;assert.ok(isPublicURL(x),x)}else visit(x)
    }
  }
  for(const name of readdirSync(skills,{recursive:true}))if(name.endsWith('.json'))visit(JSON.parse(readFileSync(join(skills,name),'utf8')))
  assert.ok(links>0)
})
test('bounded returns early results, aborts late ones and refuses a spent budget',async t=>{
  t.mock.timers.enable({apis:['setTimeout']})
  assert.equal(await bounded(async()=>7,1000),7)
  let signal
  const late=bounded(s=>{signal=s;return new Promise(()=>{})},1000,'verify')
  t.mock.timers.tick(999)
  assert.equal(signal.aborted,false)
  t.mock.timers.tick(1)
  await assert.rejects(late,{name:'Deadline',message:'verify timeout'})
  assert.ok(signal.aborted)
  let called=false
  await assert.rejects(bounded(()=>{called=true},0),Deadline)
  await assert.rejects(bounded(()=>{called=true},NaN),/callback timeout/)
  assert.equal(called,false)
  await assert.rejects(bounded(()=>{throw Error('own fault')},1000),/own fault/)
})
test('input is bounded, UTF-8 and named in every error',t=>{
  const d=scratch(t),file=join(d,'in.json')
  writeFileSync(file,'\uFEFF{"a":"é"}')
  assert.deepEqual(readJSON(file),{a:'é'})
  const size=Buffer.byteLength('\uFEFF{"a":"é"}')
  assert.ok(readText(file,{limit:size}))
  assert.throws(()=>readText(file,{limit:size-1}),/in\.json is larger than the 12 byte input limit/)
  writeFileSync(file,Buffer.from([0x22,0xff,0x22]))
  assert.throws(()=>readText(file),/in\.json is not UTF-8 text/)
  writeFileSync(file,'{"a":')
  assert.throws(()=>readJSON(file),/in\.json is not valid JSON/)
  assert.throws(()=>readText(join(d,'absent')),/cannot read .*absent.*ENOENT/)
  assert.throws(()=>readText(d),/cannot read .*EISDIR/)
})
test('every command refuses more than 5 MB from a file and from standard input',t=>{
  const d=scratch(t),big=' '.repeat(MAX_INPUT_BYTES+1),file=join(d,'big.json')
  writeFileSync(file,big)
  const at=p=>join(skills,p)
  for(const [tool,before,after,status] of [
    ['teach-topic/scripts/core.mjs',['plan'],[],2],
    ['map-prerequisites/references/routes.mjs',[],[],1],
    ['map-prerequisites/references/walk.mjs',[],[],1],
    ['specialist-review/scripts/specialists.mjs',['prepare'],[join(d,'out')],1],
    ['research-topic/scripts/audit.mjs',[],[],1],
    ['research-topic/scripts/plan.mjs',['--topic-file'],[],2],
    ['master-a-topic/scripts/course.mjs',['check'],[],2],
    ['check-learning/scripts/checkpoint.mjs',['due'],[],2]
  ])for(const source of [file,'-']){
    const r=run(at(tool),[...before,source,...after],source==='-'?big:'')
    assert.equal(r.status,status,tool)
    assert.match(r.stderr,/^error: .* is larger than the 5242880 byte input limit\n$/,tool)
    assert.equal(r.stdout,'')
  }
})
test('flags are known, single and filled',()=>{
  const names={'--a':'a','--b':'b'}
  assert.deepEqual(readFlags(['--a','1','--b','2'],names),{a:'1',b:'2'})
  for(const [args,message] of [[['--c','1'],/unknown option --c/],[['toString','1'],/unknown option/],[['--a','1','--a','2'],/repeated option --a/],
    [['--a'],/missing value for --a/],[['--a',' '],/missing value for --a/]])
    assert.throws(()=>readFlags(args,names),message)
})
test('the wrapper prints JSON or text, and one clean error line with the chosen status',t=>{
  const d=scratch(t)
  const tool=script(d,`runCLI(import.meta.url,([op],io)=>{
    if(op==='text')return io.text('# Title\\n')
    if(op==='twice')return [io.readText('-'),io.readText('-')]
    if(op==='bad')throw Error('first\\n\\u001b[31msecond')
    return {op}
  })`)
  assert.deepEqual(JSON.parse(run(tool,['x']).stdout),{op:'x'})
  assert.equal(run(tool,['text']).stdout,'# Title\n')
  const bad=run(tool,['bad'])
  assert.deepEqual([bad.status,bad.stdout,bad.stderr],[2,'','error: first [31msecond\n'])
  assert.match(run(tool,['twice'],'in').stderr,/only one input/)
  const old=script(d,`runCLI(import.meta.url,()=>{throw Error('no')},{badInput:1})`,'old.mjs')
  assert.equal(run(old).status,1)
})
test('a script runs through a symlinked folder and stays quiet when imported',t=>{
  const d=scratch(t),tool=script(d,`runCLI(import.meta.url,()=>({ran:true}))\nexport const loaded=1`)
  const link=join(d,'linked')
  try{symlinkSync(dirname(tool),link,'dir')}catch{t.skip('symlinks are not available here');return}
  assert.deepEqual(JSON.parse(run(join(link,'tool.mjs')).stdout),{ran:true})
  writeFileSync(join(d,'importer.mjs'),`import ${JSON.stringify(pathToFileURL(tool).href)}\nconsole.log('only me')`)
  assert.equal(run(join(d,'importer.mjs')).stdout,'only me\n')
})
