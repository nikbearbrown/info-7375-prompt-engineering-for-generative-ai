import {fork} from 'node:child_process';
import {mkdirSync,writeFileSync,mkdtempSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import assert from 'node:assert/strict';
import {applyRun,emptyMemory,writeMemory,readMemory} from '../src/memory.mjs';
const work=mkdtempSync(join(tmpdir(),'js5-two-writers-')),path=join(work,'memory.json');
const run=(time,listed,liveness=[])=>({run_id:time,method:'api',fetched_at:time,boards:[{board:'gh-stripe',ok:true,url:'https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true',source_file:'SYNTHETIC',postings:listed?[{id:'1',title:'Product Manager',location:'SF'}]:[]}],liveness});
writeMemory(path,applyRun(emptyMemory(),run('2026-12-13T10:00:00.000Z',true)),{expectedVersion:0,runId:'initial-synthetic'});
const a=fork('tools/memory-worker.mjs'),b=fork('tools/memory-worker.mjs'),events=[];
function wait(child,event,send){return new Promise((resolve,reject)=>{const timer=setTimeout(()=>{child.off('message',listen);reject(new Error('worker timeout'));},10000);function listen(m){events.push(m);if(m.event==='error'||m.event===event){clearTimeout(timer);child.off('message',listen);m.event==='error'?reject(new Error(m.error)):resolve(m);}}child.on('message',listen);send();});}
try{
 await Promise.all([wait(a,'read',()=>a.send({action:'read',path})),wait(b,'read',()=>b.send({action:'read',path}))]);
 await wait(a,'written',()=>a.send({action:'write',path,run:run('2026-12-13T12:00:00.000Z',false,[{board:'gh-stripe',id:'1',status:'gone',http_status:404,url:'https://boards-api.greenhouse.io/v1/boards/stripe/jobs/1',checked_at:'2026-12-13T12:01:00.000Z'}])}));
 await wait(b,'merged',()=>b.send({action:'write',path,run:run('2026-12-13T11:00:00.000Z',true)}));
 const final=readMemory(path);assert.equal(final.postings['gh-stripe:1'].status,'gone');assert.ok(events.some(e=>e.event==='stale_rejected'));assert.notEqual(a.pid,b.pid);
 mkdirSync('evidence/two-process-memory',{recursive:true});
 writeFileSync('evidence/two-process-memory/record.json',JSON.stringify({executed_at:new Date().toISOString(),data_mode:'synthetic fixed observations',execution:'two real OS processes, coordinated IPC; not independent model judgments',events,final},null,2)+'\n');
 console.log(JSON.stringify({events,final_status:final.postings['gh-stripe:1'].status}));
}finally{a.kill();b.kill();rmSync(work,{recursive:true,force:true});}
