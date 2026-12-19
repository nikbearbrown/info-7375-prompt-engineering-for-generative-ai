import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {contentHash} from './canonical.mjs';
import {sponsorshipMeaning} from './verify/quote.mjs';
import {postingUrl} from './policy.mjs';
const DAY=86400000;
export const OWNER='Aravind Ravi';
function jsonOnly(v) {
 if(v===null||typeof v==='string'||typeof v==='boolean')return;
 if(typeof v==='number'&&Number.isFinite(v))return;
 if(Array.isArray(v)){for(const x of v)jsonOnly(x);return;}
 if(typeof v==='object'&&Object.getPrototypeOf(v)===Object.prototype){for(const x of Object.values(v))jsonOnly(x);return;}
 throw new Error('finite JSON values required');
}
export function fingerprint(p){jsonOnly(p);return contentHash(p);}
const result=(outcome,reason)=>({outcome,reason});
const nonemptyString = value => typeof value === 'string' && value.trim().length > 0;
const boards = new Map(JSON.parse(readFileSync(new URL('../config/boards.json',import.meta.url),'utf8')).map(b=>[b.id,b]));
function checkItem(x,p,keys,now) {
   const key=`${x.board}:${x.id}`;
   if(!p.scope.boards.includes(x.board)||typeof x.id!=='string'||!x.id||keys.has(key))return result('REFUSE','item identity/scope is invalid or duplicated');
   keys.add(key);
   if(x.location_allowed===false||x.sponsorship?.value==='no'||x.liveness?.http_status===404)return result('REFUSE',`known mismatch or dead posting: ${key}`);
   const l=x.liveness,t=Date.parse(l?.checked_at);
   if(p.mode==='live'&&l?.url!==postingUrl(boards.get(x.board).system,boards.get(x.board).token,x.id))return result('DEFER',`liveness endpoint does not match posting: ${key}`);
   if(x.relevance!=='keep')return result('DEFER',`relevance is not established: ${key}`);
   const meaning=sponsorshipMeaning(x.text);
   if(meaning==='no')return result('REFUSE',`source denies sponsorship: ${key}`);
   if(x.evidence_ok !== true || ![x.title, x.text, x.location, x.source_url].every(nonemptyString) ||
     !Number.isInteger(x.score_millionths) || x.score_millionths < 0 || x.score_millionths > 1_000_000 ||
     typeof x.source_sha256 !== 'string' || !/^[a-f0-9]{64}$/.test(x.source_sha256)||!l||l.id!==x.id||l.board!==x.board||l.mode!==p.mode||l.http_status!==200||!Number.isFinite(t)||t>now||now-t>DAY||x.location_allowed!==true)return result('DEFER',`missing, stale or mismatched evidence: ${key}`);
   if(meaning!=='yes'||x.sponsorship?.value!=='yes'||x.sponsorship?.verdict!=='supported')return result('ESCALATE',`sponsorship meaning requires a person: ${key}`);
}
export function checkGate(p,a,{now=Date.now()}={}) {
 try {
  const digest=fingerprint(p);
  if(!Number.isFinite(now)||p?.schema!=='js5-proposal/1'||!Array.isArray(p.items)||!p.scope||!Array.isArray(p.scope.boards)||!p.persona)return result('REFUSE','malformed proposal');
  if(p.action!=='private-research')return result('REFUSE','action is outside private research');
  const modes=['synthetic','seeded','live'];
  const allowed=p.mode==='synthetic'?['synthetic']:[...boards.keys()];
  if(!modes.includes(p.mode)||!p.scope.boards.length||p.scope.boards.some(b=>!allowed.includes(b))||new Set(p.scope.boards).size!==p.scope.boards.length)return result('REFUSE','scope is not allowed');
  const created=Date.parse(p.created_at),expires=Date.parse(p.expires_at);
  if(!Number.isFinite(created)||!Number.isFinite(expires)||created>now||expires<=now||expires<=created||expires-created>DAY||p.scope.date!==new Date(created).toISOString().slice(0,10))return result('REFUSE','invalid or expired proposal interval/date');
  // A supplied approval must bind even a currently empty/overlong proposal.
  if(a&&a.fingerprint!==digest)return result('REFUSE','proposal fingerprint changed');
  if(a?.revoked===true||a?.decision==='no')return result('REFUSE','owner refused or revoked');
  if(!p.items.length)return result('DEFER','no items to approve');
  if(p.items.length>3)return result('DEFER','attention budget exceeded; create separately approved batches');
  const keys = new Set();
  const blockers = [];
  for (const item of p.items) {
   const issue = checkItem(item, p, keys, now);
   if (issue) blockers.push({board:item.board, id:item.id, ...issue});
  }
  if (blockers.length) {
   const priority = {REFUSE: 0, ESCALATE: 1, DEFER: 2};
   const primary = blockers.reduce((a,b) => priority[a.outcome] <= priority[b.outcome] ? a : b);
   return {...result(primary.outcome,primary.reason), blockers};
  }
  if(!a)return result('DEFER','human approval not supplied');
  if(a.actor!==OWNER)return result('ESCALATE','unrecognized approver; identity cannot be inferred');
  if(a.schema!=='js5-approval/1'||a.mode!==p.mode||a.revoked!==false||!['yes','later','escalate'].includes(a.decision))return result('REFUSE','invalid approval schema/mode/decision');
  const issued=Date.parse(a.issued_at),ae=Date.parse(a.expires_at);
  if(!Number.isFinite(issued)||!Number.isFinite(ae)||issued<created||issued>now||ae<=now||ae>expires||ae<=issued)return result('REFUSE','invalid or expired approval interval');
  if(a.decision==='later')return result('DEFER','owner deferred');
  if(a.decision==='escalate')return result('ESCALATE','owner requested escalation');
  return {...result('APPROVE','exact proposal cleared for private research only'),fingerprint:digest,mode:p.mode};
 }catch(e){return result('REFUSE',`invalid proposal: ${e.message}`);}
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 try{const [p,a]=process.argv.slice(2);const r=checkGate(JSON.parse(readFileSync(p,'utf8')),a?JSON.parse(readFileSync(a,'utf8')):null);console.log(JSON.stringify(r,null,2));process.exitCode=r.outcome==='APPROVE'?0:2;}catch(e){console.error(e.message);process.exitCode=2;}
}
