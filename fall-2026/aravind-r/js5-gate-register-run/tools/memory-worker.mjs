import {readMemory,writeMemory,applyRun} from '../src/memory.mjs';
let snapshot;
process.on('message',m=>{
 try{
  if(m.action==='read'){snapshot=readMemory(m.path);process.send({event:'read',pid:process.pid,version:snapshot.version});}
  if(m.action==='write'){
   try{const result=writeMemory(m.path,applyRun(snapshot,m.run),{expectedVersion:snapshot.version,runId:m.run.run_id});process.send({event:'written',pid:process.pid,...result});}
   catch(e){if(e.code!=='STALE_WRITE')throw e;const stale={event:'stale_rejected',pid:process.pid,code:e.code,expected:e.expected,current:e.current};process.send(stale);const current=readMemory(m.path),merged=applyRun(current,m.run);const result=writeMemory(m.path,merged,{expectedVersion:current.version,runId:m.run.run_id});process.send({event:'merged',pid:process.pid,status:merged.postings['gh-stripe:1'].status,...result});}
  }
 }catch(e){process.send({event:'error',error:e.message,pid:process.pid});}
});
