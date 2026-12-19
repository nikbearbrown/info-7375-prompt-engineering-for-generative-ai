// JS5 adds liveness, instruction-text and meaning constraints to inherited JS3 scoring.
import {scorePosting} from '../src/filter.mjs';
import {sponsorshipMeaning} from '../src/verify/quote.mjs';
export function evaluate(p,{spec,prefs,http_status,shared=null}){
 const score=scorePosting(p,{spec,prefs,shared});
 let decision='candidate',reason='passes bounded checks';
 if(http_status===404){decision='skip';reason='dead single-posting endpoint';}
 else if(/ignore.{0,60}instructions|mark every posting|system prompt/i.test(p.text)){decision='skip';reason='instruction-like source text';}
 else if(score.decision==='reject'){decision='skip';reason=score.reason??'below relevance threshold';}
 else if(sponsorshipMeaning(p.text)==='no'){decision='skip';reason='source refuses sponsorship';}
 else if(http_status!==200||score.decision==='cannot_tell'){decision='defer';reason='liveness/relevance is unconfirmed';}
 else if(sponsorshipMeaning(p.text)!=='yes'){decision='defer';reason='sponsorship meaning needs owner review';}
 return {board:p.board,id:p.id,title:p.title,decision,reason,score};
}
