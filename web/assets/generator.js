/* Browser-native pedagogical generation. Every response comes from the supplied API.
 * Prompts are compiled from the Python implementation by build_site.py.
 * The browser search is a port of the bundled UCT policy, not a Python execution.
 */
(() => {
  'use strict';
  const clone=x=>JSON.parse(JSON.stringify(x));
  const actions=['self','hint','critique','socratic'];
  const history=h=>h.map(t=>`[${t.role.toUpperCase()}]${t.truncated?' [PARTIAL: repair before proceeding]':''}\n${t.content}`).join('\n\n')||'(No previous reasoning.)';
  const final=t=>/FINAL ANSWER:/i.test(t.content)&&!t.truncated;
  function endpoint(raw){
    const u=new URL(raw.trim());
    if(!['https:','http:'].includes(u.protocol)||u.username||u.password||u.search||u.hash)throw new Error('Use an HTTP(S) API URL without credentials, query parameters or fragments.');
    u.pathname=u.pathname.replace(/\/+$/,'');
    if(!u.pathname.endsWith('/chat/completions'))u.pathname+='/chat/completions';
    return u.href;
  }
  function makeChat(config,signal,onUsage=()=>{}){
    const target=endpoint(config.baseUrl),proxy=config.proxyUrl?.trim();
    if(location.protocol==='https:'&&!proxy&&target.startsWith('http:'))throw new Error('HTTPS pages cannot call HTTP APIs. Use an HTTPS API or the project relay.');
    if(proxy){const u=new URL(proxy,location.href);if(!['https:','http:'].includes(u.protocol)||u.username||u.password||u.hash||u.search)throw new Error('Invalid relay URL.');}
    let calls=0,tokens=0,completeUsage=true;
    return async(system,user,temperature=.2)=>{
      signal?.throwIfAborted();
      const reasoning=/^(gpt-5|o[1-9])/i.test(config.model);
      const body={model:config.model,messages:[{role:'system',content:system},{role:'user',content:user}],stream:false};
      body[reasoning?'max_completion_tokens':'max_tokens']=config.maxTokens||2048;
      if(!reasoning)body.temperature=temperature;
      const timeout=AbortSignal.timeout?AbortSignal.timeout(180000):null;
      // A dedicated controller lets Cancel abort both a direct call and a relay call.
      const controller=new AbortController();
      const abort=()=>controller.abort(signal?.aborted?signal.reason:timeout?.reason);
      signal?.addEventListener('abort',abort,{once:true});timeout?.addEventListener('abort',abort,{once:true});
      try{
        let response;
        try{response=await fetch(proxy||target,{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+config.key},body:JSON.stringify(proxy?{base_url:config.baseUrl,request:body}:body),signal:controller.signal,credentials:'omit',referrerPolicy:'no-referrer'});}
        catch(e){if(controller.signal.aborted)throw controller.signal.reason||e;throw new Error('The API could not be reached. Check the URL and browser CORS permissions, or use the project relay.');}
        if(!response.ok){
          // Provider bodies may echo request details: never render or persist them.
          const labels={401:'API key rejected',403:'API access denied',404:'Model or API path not found',429:'API rate limit or quota exceeded'};
          throw new Error(labels[response.status]||`API request failed (HTTP ${response.status}). Check model and parameter compatibility.`);
        }
        let data;try{data=await response.json();}catch{throw new Error('The API returned invalid JSON.');}
        const choice=data?.choices?.[0],content=choice?.message?.content;
        if(typeof content!=='string'||!content.trim())throw new Error('The API returned no visible answer. Check the model and increase the token limit if needed.');
        calls++;const usage=data.usage?.total_tokens;
        if(typeof usage==='number'&&Number.isFinite(usage)&&usage>=0)tokens+=usage;else completeUsage=false;
        onUsage({calls,tokens:completeUsage?tokens:null});
        return {text:content.trim(),truncated:choice.finish_reason==='length',finish_reason:choice.finish_reason};
      }finally{signal?.removeEventListener('abort',abort);timeout?.removeEventListener('abort',abort);}
    };
  }
  async function generate(options,{chat,onEvent=()=>{},signal}={}){
    const P=window.PEDAGOGY_PROMPTS,events=[];
    if(!P)throw new Error('Generation prompts are missing. Rebuild the website.');
    const problem=options.problem?.trim(),reference=options.reference?.trim()||'';
    if(!problem)throw new Error('Enter a question.');
    const mode=options.mode||'direct',budget=Number(options.rollouts||8),depth=Number(options.depth||4);
    if(!['direct','tree'].includes(mode)||!Number.isInteger(budget)||budget<1||budget>64||!Number.isInteger(depth)||depth<2||depth>12)throw new Error('Invalid generation mode or search budget.');
    let calls=0;
    const emit=e=>{signal?.throwIfAborted();events.push({...e});onEvent(clone(e));};
    const request=async(system,user,temp)=>{signal?.throwIfAborted();emit({kind:'request',call:calls+1});const r=await chat(system,user,temp);signal?.throwIfAborted();calls++;return r;};
    const turn=(role,g,extra={})=>({role,content:g.text,truncated:!!g.truncated,...extra});
    async function judgment(system,user,field){
      for(let attempt=0;attempt<2;attempt++){
        const r=await request(system,user+(attempt?'\nReturn only the requested valid JSON object.':''),0);
        try{const data=JSON.parse(r.text.replace(/^```(?:json)?\s*/i,'').replace(/\s*```$/,''));
          if(!r.truncated&&((field==='correct'&&typeof data.correct==='boolean')||(field==='progress'&&Number.isInteger(data.progress)&&data.progress>=-2&&data.progress<=2)))return data;
        }catch{}
      }
      throw new Error('The evaluator returned invalid or truncated JSON twice. This run was not marked successful.');
    }
    const verify=async h=>h.at(-1)?.truncated?{correct:false,reason:'The final response was truncated.'}:judgment(P.verifier,`PROBLEM:\n${problem}\n\nREFERENCE (if supplied):\n${reference||'(Not supplied; check the solution independently.)'}\n\nSOLUTION:\n${history(h)}`,'correct');
    const record={schema:'pedagogy.trajectory/v1',id:'web-'+(crypto.randomUUID?.()||Date.now().toString(36)),method:mode==='tree'?'edumcts':'master',problem,reference,turns:[],tree:[],events:[],search:{},provenance:{origin:'new API generation',implementation:'browser-pedagogy/v1',mode,created_utc:new Date().toISOString(),model:options.model||'',max_tokens_per_call:Number(options.maxTokens||2048),reference_visible_to_final_student:mode==='direct'&&!!reference,verification:reference?'model judgment with user reference':'model judgment without reference',retained:false}};
    if(mode==='direct'){
      const first=turn('student',await request(P.directStudent,`Question: ${problem}`,.8),{label:'Dull Student'});record.turns.push(first);emit({kind:'turn',turn:first});
      const guide=turn('teacher_guidance',await request(P.directTeacher,`Question: ${problem}\n\n${reference?'Standard Answer: '+reference+'\n\n':''}Student's Answer: ${first.content}\n\nGuide the student without giving the answer.`,.2),{label:'Teacher Guidance'});record.turns.push(guide);emit({kind:'turn',turn:guide});
      const revised=turn('student',await request(P.directRevision,`Question: ${problem}\n\nYour previous answer: ${first.content}\n\nTeacher's guidance: ${guide.content}\n\n${reference?'Standard Answer: '+reference+'\n\n':''}Correct your reasoning and provide the complete solution.`,.2),{label:'Smart Student - Corrected'});record.turns.push(revised);emit({kind:'turn',turn:revised});
      // The discarded first attempt may be truncated; only the revised answer is verified.
      const verdict=await verify([revised]);record.search.best_verifier=verdict;record.provenance.retained=verdict.correct&&!guide.truncated;record.scene='error_correction';
    }else{
      const nodes=[],node=(id,parent,h,step,action=null,evaluation=null)=>{
        const n={id,parent,history:h,step,action,evaluation,children:[],visits:0,total:0,terminal:false,verdict:null,success:null};nodes.push(n);return n;
      };
      const first=turn('student',await request(P.student,`PROBLEM:\n${problem}\n\nProduce the first atomic reasoning step.`,.75),{source:'initial_self'});
      const root=node('root',null,[first],1);emit({kind:'turn',turn:first});
      if(final(first)){root.verdict=await verify(root.history);root.terminal=root.verdict.correct;}
      const mean=n=>{let sum=0,count=0;while(n.parent){sum+=(n.evaluation?.progress||0)/2;count++;n=n.parent;}return count?sum/count:0;};
      const q=n=>n.visits?n.total/n.visits:0;
      const best=list=>list.reduce((a,b)=>b.visits>a.visits||(b.visits===a.visits&&q(b)>q(a))?b:a);
      async function simulate(n){
        if(n.terminal)return {turns:clone(n.history),verdict:n.verdict};
        const completion=turn('student',await request(P.rollout,`PROBLEM:\n${problem}\n\nREASONING / TUTOR HISTORY:\n${history(n.history)}\n\nFinish the remaining solution.`,.7),{source:'rollout',action:'self'}),h=[...clone(n.history),completion];
        const verdict=final(completion)?await verify(h):{correct:false,reason:completion.truncated?'Rollout truncated.':'Missing FINAL ANSWER marker.'};
        return {turns:h,verdict};
      }
      const snapshot=()=>nodes.map(n=>({node_id:n.id,parent_id:n.parent?.id||null,action:n.action,history:clone(n.history),step_count:n.step,visit_count:n.visits,q_value:q(n),transition_progress:(n.evaluation?.progress||0)/2,transition_eval:n.evaluation,is_terminal:n.terminal,is_correct:n.verdict?.correct??null}));
      let correct=0,done=0;
      if(!root.terminal)for(let i=0;i<budget;i++){
        signal?.throwIfAborted();let n=root;
        while(!n.terminal&&n.step<depth&&n.children.length===actions.length){
          n=n.children.reduce((a,b)=>q(b)+1.4*Math.sqrt(Math.log(n.visits+1)/Math.max(1,b.visits))>q(a)+1.4*Math.sqrt(Math.log(n.visits+1)/Math.max(1,a.visits))?b:a);
        }
        if(!n.terminal&&n.step<depth){
          const untried=actions.filter(a=>!n.children.some(c=>c.action===a)),action=untried[Math.floor(Math.random()*untried.length)],h=clone(n.history);let feedback=null;
          if(action!=='self'){
            feedback=turn('teacher_'+action,await request(P.teacher,`PROBLEM:\n${problem}\n\nCURRENT REASONING:\n${history(h)}\n\n${P.actions[action]}`,.35),{source:'tree_teacher'});h.push(feedback);
          }
          const student=turn('student',await request(P.student,`PROBLEM:\n${problem}\n\nREASONING / TUTOR HISTORY:\n${history(h)}\n\nProduce the next atomic reasoning step.`,.75),{source:'tree_step',action});h.push(student);
          const evaluation=feedback?.truncated||student.truncated?{progress:-2,reason:'Truncated transition.'}:await judgment(P.progress,`PROBLEM:\n${problem}\n\nREFERENCE (evaluator only):\n${reference||'(None supplied; evaluate independently.)'}\n\nBEFORE REASONING:\n${history(n.history)}\n\nCONTROL ACTION: ${action}\n\nTEACHER INTERVENTION:\n${feedback?.content||'(none; Self)'}\n\nNEW STUDENT RESPONSE:\n${student.content}`,'progress');
          const child=node(n.id+'/'+action,n,h,n.step+1,action,evaluation);n.children.push(child);n=child;
          if(final(student)){n.verdict=await verify(n.history);n.terminal=n.verdict.correct;}
          emit({kind:'transition',node_id:n.id,action,evaluation,turns:feedback?[feedback,student]:[student]});
        }
        const outcome=await simulate(n),reward=(outcome.verdict.correct?1:0)+.25*mean(n);
        if(outcome.verdict.correct){correct++;if(!n.success)n.success=clone(outcome);}
        for(let p=n;p;p=p.parent){p.visits++;p.total+=reward;}
        done++;emit({kind:'backup',rollout:done,node_id:n.id,correct_count:correct,search_return:reward,tree:snapshot()});
      }
      let leaf=root;while(leaf.children.length)leaf=best(leaf.children);
      let selection='principal_visits',outcome=root.terminal?{turns:clone(root.history),verdict:root.verdict}:leaf.success;
      if(!outcome){outcome=await simulate(leaf);selection='principal_visits_fresh_rollout';}
      if(!outcome.verdict.correct){const successful=nodes.filter(n=>n.success);if(successful.length){leaf=best(successful);outcome=leaf.success;selection='successful_visit_fallback';}}
      record.turns=outcome.turns;record.tree=snapshot();
      const path=[];for(let n=leaf;n.parent;n=n.parent)path.unshift(n.action);
      record.search={best_verifier:outcome.verdict,best_reward:outcome.verdict.correct?1:0,correct_rate:done?correct/done:root.terminal?1:0,total_rollouts:done,best_action_sequence:['initial_self',...path,...(record.turns.at(-1).source==='rollout'?['rollout_self']:[])],final_selection:root.terminal?'initial_self':selection,mean_progress:mean(leaf),root_action_stats:Object.fromEntries(root.children.map(n=>[n.action,{visits:n.visits,q_value:q(n),progress:n.evaluation?.progress??0}]))};
      record.provenance.retained=outcome.verdict.correct;record.provenance.search_config={num_rollouts:budget,max_depth:depth,exploration_c:1.4,progress_weight:.25};
      emit({kind:'selected',node_id:leaf.id,tree:record.tree});
    }
    record.search.llm_calls=calls;record.events=events.filter(e=>e.kind!=='request').map(({tree,...e})=>e);
    emit({kind:'complete',record});return record;
  }
  function exportRecord(record,format){
    if(format==='native')return record;
    const instruction='Solve the following problem step by step, showing your reasoning.';
    const output=record.turns.map(t=>record.method==='master'?`[${t.label||t.role}]: ${t.content}`:t.role.startsWith('teacher_')?`<reflection type="${t.role.slice(8)}">\n${t.content}\n</reflection>`:t.content).join('\n\n');
    if(format==='alpaca')return {instruction,input:record.problem,output};
    if(format==='sharegpt')return {conversations:[{from:'human',value:instruction+'\n\n'+record.problem},{from:'gpt',value:output}]};
    return '# '+record.problem+'\n\n'+output;
  }
  window.PedagogyLive={endpoint,makeChat,generate,exportRecord};
})();
