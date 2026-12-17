"use strict";
// Project Humanity: synthetic finite-horizon dependency DAG scheduling study.
// Node.js 18+; no dependencies. node coordination.cjs [--trials N] [--json] [--test]
// Ground truth below exists ONLY in the simulator, never in the scheduler.
const hash=(...a)=>{
 let h=0x811c9dc5;
 for(const v of a){h=Math.imul(h^v,0x01000193);h=Math.imul(h^(v>>>16),0x01000193);}
 h=Math.imul(h^(h>>>16),0x85ebca6b);h=Math.imul(h^(h>>>13),0xc2b2ae35);
 return ((h^(h>>>16))>>>0)/4294967296;
};
const clamp=(v,lo,hi)=>Math.min(hi,Math.max(lo,v));
const range=n=>Array.from({length:n},(_,i)=>i);
const ROLE_COUNT=4;
const defaults={workers:24,steps:68,width:8,depth:6,reviewers:6,
 dropout:.10,dup:.16,fault:.18,biasedReview:.07,correlation:.25,arrivals:true,
 indegree:2,authorLift:0,validatorQuality:0,auditableFraction:.42};
const policies={
 "issues-fifo":{matching:false,gate:true,risk:false},
 "issues-claims":{matching:false,gate:true,risk:false,noDup:true},
 "fit-direct":{matching:true,gate:false,risk:false},
 "fit-fifo":{matching:true,gate:true,risk:false},
 "fit-risk":{matching:true,gate:true,risk:true},
 "fit-risk-audit":{matching:true,gate:true,risk:true,audit:true}
};
function world(seed,c){
 const u=(...a)=>hash(seed,...a);
 const tasks=range(c.width*c.depth).map(j=>{
  const layer=Math.floor(j/c.width),slot=j%c.width;
  const parent=(layer-1)*c.width;
  const dep=layer===0?[]:[...new Set([parent+slot,...(c.indegree>=2?[parent+Math.floor(u(1,j)*c.width)]:[]),
      ...(c.indegree>=2&&layer>1&&u(2,j)<.25?[parent-c.width+Math.floor(u(3,j)*c.width)]:[])])];
  return {j,layer,dep,children:[],role:Math.floor(u(4,j)*ROLE_COUNT),
   diff:.18+.7*u(5,j),risk:.15+.68*u(6,j),popular:u(7,j),
   value:layer===c.depth-1?4:1,epoch:c.arrivals&&layer===0&&slot%3===2?17:0,
   shared:u(8,j)<c.correlation,auditable:u(9,j)<c.auditableFraction};
 });
 for(const t of tasks)for(const p of t.dep)tasks[p].children.push(t.j);
 for(const t of tasks.slice().reverse()){
  t.path=1+Math.max(0,...t.children.map(k=>tasks[k].path));
  t.weight=t.value + .55*Math.log2(1+t.children.length) + .50*(t.path-1);
 }
 const people=range(c.workers).map(i=>{
  const skill=range(ROLE_COUNT).map(d=>.12+.48*u(20,i,d));
  const local=i<c.reviewers?i:i-c.reviewers;
  const role=local%ROLE_COUNT; skill[role]=.62+.35*u(21,i);
  // Phone-executable roles share the same benchmark clock but no compute skill.
  const phone=i>=c.reviewers&&local%3===0;if(phone){skill[2]=0;skill[3]=0;skill[role%2]=Math.max(skill[role%2],.68+.25*u(22,i));}
  const canReview=i<c.reviewers;
  const biased=canReview&&u(23,i)<c.biasedReview;
  const start=c.arrivals&&i%5===4?13+Math.floor(9*u(24,i)):0;
  return {i,skill,phone,canReview,biased,start,avail:.67+.30*u(25,i),
   unreliable:u(26,i)<.20?1.65:1,group:Math.floor(u(27,i)*3)};
 });
 return {tasks,people,u};
}
function simulate(seed,config,policyName,trace=false){
 const c={...defaults,...config}, p=policies[policyName];if(!p)throw Error("Unknown policy");
 const {tasks,people,u}=world(seed,c);
 const stats={verifiedTrue:0,acceptedWrong:0,acceptedTrue:0,terminalTrue:0,terminalWrong:0,
  considered:0,started:0,produced:0,duplicate:0,redundantDone:0,workDrop:0,reviewDrop:0,
  workTicks:0,reviewTicks:0,selfServeTicks:0,coordTicks:0,reviewed:0,rejected:0,
  falseRejection:0,reviewLag:0,peakPending:0,finalPending:0,
  volunteerTicks:0,reviewerTicks:0,idleReviewerTicks:0,phoneAccepted:0,firstTerminal:c.steps+1,
  auditTicks:0,audits:0,retractedTrue:0,retractedWrong:0,cancelledOnRevision:0,terminalEverTrue:0};
 const q=tasks.map(()=>({accept:null,proposal:null,inflight:0,attempt:0,version:0,audit:null,auditPending:false}));
 const jobs=people.map(()=>null);
 const events=[];
 const log=(e)=>{if(trace)events.push(e);};
 const fits=(w,t)=>w.skill[t.role]>.05;
 const ready=(t,now)=>t.epoch<=now&&t.dep.every(k=>q[k].accept!==null);
 function invalidate(root,now){
  const affected=new Set();
  const visit=id=>{if(affected.has(id))return;affected.add(id);for(const child of tasks[id].children)visit(child);};
  visit(root.j);
  for(const id of affected){
   const r=q[id],t=tasks[id];r.version++;r.proposal=null;r.auditPending=false;
   if(!r.accept)continue;
   if(r.accept.good){stats.acceptedTrue-=t.value;stats.retractedTrue+=t.value;
    if(r.accept.wasReviewed)stats.verifiedTrue-=t.value;
    if(t.layer===c.depth-1)stats.terminalTrue--;
    if(people[r.accept.worker].phone)stats.phoneAccepted--;
   }else {stats.acceptedWrong-=t.value;stats.retractedWrong+=t.value;if(t.layer===c.depth-1)stats.terminalWrong--;}
   log({type:'invalidate',root:root.j,id,at:now});r.accept=null;
  }
 }
 function accept(t,x,now,wasReviewed){
  const record=q[t.j]; if(record.accept!==null)throw Error("double accept");
  record.accept={good:x.good,worker:x.worker,time:now,wasReviewed};record.proposal=null;
  if(x.good){stats.acceptedTrue+=t.value;if(wasReviewed)stats.verifiedTrue+=t.value;
   if(people[x.worker].phone)stats.phoneAccepted++;
  }else stats.acceptedWrong+=t.value;
  if(t.layer===c.depth-1){
   if(x.good){stats.terminalTrue++;stats.terminalEverTrue++;stats.firstTerminal=Math.min(stats.firstTerminal,now);}
   else stats.terminalWrong++;
  }
  log({type:"accept",id:t.j,worker:x.worker,reviewed:wasReviewed,good:x.good,at:now,who:x.reviews.map(r=>r.worker)});
 }
 const need=t=>p.risk&& (t.risk>.60||(t.layer===c.depth-1&&t.risk>.44))?2:1;
 for(let now=0;now<c.steps;now++){
  // Busy capacity and dropout use exogenous availability by time/worker. Busy
  // workers who aren't here pause unless they drop their lease.
  for(const w of people){
   const k=jobs[w.i]; if(w.start>now)continue;
   const present=u(30,w.i,now)<w.avail;
   if(present){stats.volunteerTicks++;if(w.canReview)stats.reviewerTicks++;}
   if(!k||k.end<0)continue;
   const {t}=k,r=q[t.j],x=k.x;
   const cancel=u(31,w.i,now,k.type==="review"?2:k.type==="audit"?3:1)<c.dropout*.24*w.unreliable;
   if(cancel||k.type==="review"&&r.proposal!==x||k.type==="audit"&&r.accept!==x||k.type==="work"&&r.version!==k.version){
    if(k.type==="work"){r.inflight--;if(cancel)stats.workDrop++;else stats.cancelledOnRevision++;}
    else if(k.type==="audit"){if(r.accept===x)r.auditPending=false;}
    else {if(r.proposal===x)x.busy=false; stats.reviewDrop++;}
    jobs[w.i]=null;continue;
   }
   if(!present)continue;
   if(k.type==="work")stats.workTicks++;else if(k.type==="audit")stats.auditTicks++;else stats.reviewTicks++;
   k.end--;if(k.end>0)continue;
   jobs[w.i]=null;
   if(k.type==="work"){
    r.inflight--;stats.produced++;
    if(r.proposal||r.accept){stats.redundantDone++;continue;}
    const parentGood=t.dep.every(d=>q[d].accept.good);
    // Shared faults arise from task-level method ambiguity; an author retry
    // does not erase them. Specialists can still reject them in validation.
    const prob=clamp(.37+.65*w.skill[t.role]-.32*t.diff-(t.shared?c.fault*.55:0)+c.authorLift,.04,.97);
    const good=parentGood&&u(32,t.j,w.i,k.attempt)<prob;
    const xnew={good,worker:w.i,when:now,attempt:k.attempt,busy:false,reviews:[]};
    if(p.gate)r.proposal=xnew;else accept(t,xnew,now,false);
   }else if(k.type==="audit"){
    r.auditPending=false;r.audit=x;stats.audits++;
    // This lane models a trusted, deterministic external acceptance test on
    // a classified subset; it is NOT another opinion or general truth oracle.
    if(!x.good)invalidate(t,now);
   }else{
    stats.reviewed++;x.busy=false;
    const rs=w.skill[t.role];
    // Latent task-level signal creates correlated misses across reviewers.
    const common=t.shared&&u(33,t.j)<.62;
    const pass=u(34,t.j,w.i,x.attempt);
    const fp=w.biased? .93:clamp(.41-.46*rs+(common?.46:0)+c.fault*.15-c.validatorQuality,.025,.98);
    const fn=w.biased?.02:clamp(.20-.16*rs-c.validatorQuality*.45,.018,.22);
    const ok=pass<(x.good?1-fn:fp);
    x.reviews.push({worker:w.i,ok,group:w.group});
    log({type:"review",id:t.j,worker:w.i,author:x.worker,ok,good:x.good,at:now});
    if(!ok){
     stats.rejected++;if(x.good)stats.falseRejection++;r.proposal=null;
    }else if(x.reviews.length>=need(t)){
     stats.reviewLag+=now-x.when;accept(t,x,now,true);
    }
   }
  }
  const pending=tasks.filter(t=>q[t.j].proposal!==null);
  stats.peakPending=Math.max(pending.length,stats.peakPending);
  const order=people.slice().sort((a,b)=>u(35,now,a.i)-u(35,now,b.i));
  for(const w of order){
   if(w.start>now||jobs[w.i]||u(30,w.i,now)>=w.avail)continue;
   if(w.canReview&&p.gate){
    if(p.audit&&u(39,w.i,now)<.28){
     const check=tasks.filter(t=>{
      const r=q[t.j];return t.auditable&&r.accept&&r.audit!==r.accept&&!r.auditPending&&r.accept.worker!==w.i;
     }).sort((a,b)=>(b.weight+b.risk+.08*(now-q[b.j].accept.time))-(a.weight+a.risk+.08*(now-q[a.j].accept.time))||a.j-b.j)[0];
     if(check){
      const r=q[check.j];r.auditPending=true;
      jobs[w.i]={type:"audit",t:check,x:r.accept,end:2};continue;
     }
    }
    const next=pending.filter(t=>{
     const x=q[t.j].proposal;
     return x&&!x.busy&&x.worker!==w.i&&!x.reviews.some(y=>y.worker===w.i)
       &&(!p.risk||w.skill[t.role]>=.30)
       &&(!p.risk||!x.reviews.some(y=>y.group===w.group));
    }).sort((a,b)=>p.risk?
      (b.weight+.8*b.risk+(now-q[b.j].proposal.when)*.06)
        -(a.weight+.8*a.risk+(now-q[a.j].proposal.when)*.06)
      :q[a.j].proposal.when-q[b.j].proposal.when || a.j-b.j)[0];
    if(next){
     const x=q[next.j].proposal;x.busy=true;
     jobs[w.i]={type:"review",t:next,x,end:Math.ceil(1+1.4*next.diff/(.38+w.skill[next.role]))};
     continue;
    }
    stats.idleReviewerTicks++;
   }
   // Dedicated reviewer time remains ring-fenced across policies, including
   // direct posting. Report the otherwise-idle opportunity cost explicitly.
   if(w.canReview)continue;
   // Search/coordination consume otherwise usable volunteer time. A round is
   // an abstract step, not a minute. Gate costs are counted separately.
   if(u(36,w.i,now)<(p.matching?.04:.10)){
    if(p.matching)stats.coordTicks++;else stats.selfServeTicks++;
    continue;
   }
   const visible=tasks.filter(t=>{
    const r=q[t.j];
    return ready(t,now)&&fits(w,t)&&!r.accept&&!r.proposal&&
      (!r.inflight||(!p.matching&&!p.noDup&&r.inflight===1&&u(37,t.j,w.i,now)<c.dup));
   });
   stats.considered+=visible.length;
   const fitScore=t=>(.38+w.skill[t.role])*t.weight/(1+.55*t.diff) -.06*q[t.j].attempt;
   const pressure=Math.max(0,pending.length/Math.max(1,c.reviewers)-1);
   const score=t=>p.matching?fitScore(t)*(p.risk?1/(1+.50*pressure*(need(t)-1)+.1*t.risk):1)
     :(.7*t.popular+.23*w.skill[t.role]+.65*u(38,now,w.i,t.j));
   const t=visible.sort((a,b)=>score(b)-score(a)||a.j-b.j)[0];if(!t)continue;
   const r=q[t.j]; if(r.inflight)stats.duplicate++;
   r.inflight++; r.attempt++;stats.started++;
   jobs[w.i]={type:"work",t,attempt:r.attempt,version:r.version,
     end:Math.ceil(1.4+2.4*t.diff/(.35+w.skill[t.role]))};
   log({type:"start",id:t.j,worker:w.i,at:now,parents:t.dep.slice(),notBefore:t.epoch});
  }
 }
 stats.finalPending=q.filter(x=>x.proposal).length;
 return {stats,events,weightedMax:tasks.reduce((a,t)=>a+t.value,0),tasks:tasks.length};
}
const scenarios={
 "balanced":{},
 "review-scarce":{workers:24,reviewers:2},
 "review-rich":{workers:32,reviewers:10},
 "volunteer-surge":{workers:55,reviewers:6},
 "dropout":{dropout:.47},
 "shared-error":{correlation:.85,fault:.37,biasedReview:.15},
 "small-community":{workers:10,reviewers:2,width:6,depth:5},
 "zero-review":{reviewers:0},
 "short-window":{steps:29},
 "sparse-calibrated":{indegree:1,steps:92,authorLift:.20,validatorQuality:.12,correlation:.12},
 "no-external-tests":{auditableFraction:0}
};
const fields=["acceptedTrue","acceptedWrong","terminalTrue","terminalWrong","peakPending","finalPending",
 "workTicks","reviewTicks","idleReviewerTicks","duplicate","redundantDone","workDrop","reviewDrop",
 "reviewed","rejected","falseRejection","phoneAccepted","firstTerminal","selfServeTicks","coordTicks",
 "auditTicks","audits","retractedTrue","retractedWrong","cancelledOnRevision","terminalEverTrue"];
function summary(x){
 const n=x.length,m=x.reduce((a,b)=>a+b,0)/n;
 const sd=n>1?Math.sqrt(x.reduce((a,b)=>a+(b-m)**2,0)/(n-1)):0;
 const e=1.96*sd/Math.sqrt(n);
 return [m,m-e,m+e].map(v=>Math.round(v*1000)/1000);
}
function run(trials=96,offset=0){
 const reports={};
 for(const [sc,cfg] of Object.entries(scenarios)){
  const runs={};for(const pol of Object.keys(policies))runs[pol]=range(trials).map(i=>simulate(offset+10000+i,cfg,pol).stats);
  const out={};for(const [pol,res] of Object.entries(runs)){
   const base=runs["issues-fifo"], ablation=runs["fit-fifo"];
   const byField=Object.fromEntries(fields.map(k=>[k,summary(res.map(v=>v[k]))]));
   const deltaFields=["acceptedTrue","acceptedWrong","terminalTrue","terminalWrong","finalPending"];
   const deltas=(target)=>Object.fromEntries(deltaFields.map(k=>[k,summary(res.map((v,i)=>v[k]-target[i][k]))]));
   out[pol]={meanAnd95CI:byField,pairedDeltaVsIssues:deltas(base),pairedDeltaVsFitFIFO:deltas(ablation)};
  }
  reports[sc]=out;
 }
 return {note:"Synthetic; normal 95% Monte Carlo intervals, not real-world uncertainty. Numbers are [mean,low,high]. Policy effects paired by world seed. firstTerminal uses horizon+1 for misses; not a survival estimate.",trials,offset,defaults,scenarios,reports};
}
function tests(assert){
 const z=simulate(2345,{},"fit-risk",true),equal=simulate(2345,{},"fit-risk",true);
 assert(JSON.stringify(z)===JSON.stringify(equal),"replay exact");
 const accepted=new Set();
 const graph=world(2345,defaults).tasks;
 for(const e of z.events){
  if(e.type==="start")assert(e.at>=e.notBefore&&e.parents.every(p=>accepted.has(p)),"ready-only execution");
  if(e.type==="review")assert(e.worker!==e.author,"no self review");
  if(e.type==="accept"){
    const t=graph[e.id];
    const n=t.risk>.60 || t.layer===defaults.depth-1&&t.risk>.44?2:1;
    assert(!accepted.has(e.id)&&e.reviewed&&e.who.length===n&&new Set(e.who).size===n,"gated unique acceptance");
    accepted.add(e.id);
  }
 }
 assert(z.stats.acceptedTrue+z.stats.acceptedWrong<=z.weightedMax,"bounded total");
 assert(z.stats.duplicate===0,"claimed policy no duplicate");
 const audited=simulate(2345,{auditableFraction:1},"fit-risk-audit",true);
 assert(audited.stats.audits>0&&audited.stats.retractedWrong>0,"objective audit and retraction");
 for(const e of audited.events){if(e.type==="invalidate")assert(e.root>=0&&e.at>=0,"traceable revision");}
 const noOracle=simulate(2345,{auditableFraction:0},"fit-risk-audit").stats;
 const noOracleC=simulate(2345,{auditableFraction:0},"fit-risk").stats;
 assert(JSON.stringify(noOracle)===JSON.stringify(noOracleC),"audit no-op without external test");
 const ng=simulate(2345,{reviewers:0},"fit-risk").stats;
 assert(!ng.acceptedTrue&&!ng.acceptedWrong&&ng.finalPending>0,"can't gate if no reviewers");
 const direct=simulate(2345,{reviewers:0},"fit-direct").stats;
 assert(direct.acceptedTrue>0&&direct.reviewTicks===0,"ungated can publish, not evidence");
 const stress=simulate(2500,{dup:1},"issues-fifo").stats;
 assert(stress.duplicate>0,"duplicate stress observable");
 assert(JSON.stringify(summary([2,2,2]))==="[2,2,2]","summary sanity");
 return "10 invariants and event-trace safety checks passed";
}
if(typeof module!=="undefined"){
 module.exports={simulate,run,tests};
 if(require.main===module || require.main===undefined&&process.argv[1]==="-"){
  const a=process.argv.slice(2);
  if(a.includes("--test"))console.log(tests(require("node:assert").ok));
  else {
   const pos=a.indexOf("--trials"),s=a.indexOf("--seed-offset");
   const n=pos<0?96:Number(a[pos+1]),offset=s<0?0:Number(a[s+1]);
   if(!Number.isInteger(n)||n<2||n>1000||!Number.isInteger(offset))throw Error("Use 2–1000 trials and integer seed offset");
   const result=run(n,offset);
   if(a.includes("--json"))console.log(JSON.stringify(result,null,2));
   else for(const [caseName,tab] of Object.entries(result.reports)){
    console.log(caseName);
    for(const [name,r] of Object.entries(tab)){
     const m=r.meanAnd95CI;
     console.log(name.padEnd(14),["acceptedTrue","acceptedWrong","terminalTrue","finalPending","reviewTicks","duplicate"].map(k=>k+"="+m[k][0]).join(" "));
    }
   }
  }
 }
}
