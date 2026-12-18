import { fingerprint } from '../src/gate.mjs';
export const NOW = Date.parse('2026-12-13T18:00:00.000Z');
export function proposal() {
 return {schema:'js5-proposal/1',action:'private-research',mode:'synthetic',scope:{boards:['synthetic'],date:'2026-12-13'},persona:{name:'Maya Sehgal',needs_sponsorship:true},created_at:'2026-12-13T17:00:00.000Z',expires_at:'2026-12-14T17:00:00.000Z',items:[{id:'1',board:'synthetic',title:'Product Manager, Payments',text:'We offer visa sponsorship for this role.',location:'San Francisco, CA',location_allowed:true,source_sha256:'a'.repeat(64),source_url:'synthetic:1',relevance:'keep',score_millionths:900000,liveness:{id:'1',board:'synthetic',http_status:200,checked_at:'2026-12-13T17:00:00.000Z',mode:'synthetic'},sponsorship:{value:'yes',verdict:'supported'},evidence_ok:true}]};
}
export function yes(p) {return {schema:'js5-approval/1',actor:'Aravind Ravi',decision:'yes',fingerprint:fingerprint(p),issued_at:'2026-12-13T17:30:00.000Z',expires_at:p.expires_at,revoked:false,mode:'synthetic'};}
