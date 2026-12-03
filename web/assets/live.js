/* User-facing API workbench. Keys stay in the password field/closure only. */
(() => {
  'use strict';
  const $=id=>document.getElementById(id),E=window.PedagogyLive;
  const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  let record=null,controller=null,tree=[],selected=null,calls=0,tokens=0,rollouts=0,phase='ready';
  const zh=()=>document.documentElement.lang==='zh-CN';
  const t=key=>window.PEDAGOGY_SITE.ui[key]?.[zh()?'zh':'en']||key;
  const label=a=>({self:zh()?'自主继续':'Self',hint:zh()?'提示':'Hint',critique:zh()?'检查':'Critique',socratic:zh()?'提问':'Question',guidance:zh()?'引导':'Guidance'})[a]||a;
  const math=el=>window.renderMathInElement?.(el,{delimiters:[{left:'$$',right:'$$',display:true},{left:'\\[',right:'\\]',display:true},{left:'$',right:'$',display:false},{left:'\\(',right:'\\)',display:false}],throwOnError:false,trust:false});
  const challenges=window.PEDAGOGY_CHALLENGES?.records||[];
  const challenge=()=>challenges.find(r=>r.id===$('challenge-select').value);
  function renderChallenges(){
    const value=$('challenge-select').value,language=zh()?'zh':'en';
    $('challenge-select').replaceChildren(new Option(t('challenge.custom'),''),...challenges.map(r=>new Option(r.title[language]+(r.tier==='stretch'?' · '+t('challenge.stretch'):''),r.id)));
    $('challenge-select').value=value;const r=challenge();$('load-challenge').disabled=!r;$('challenge-info').hidden=!r;
    if(r){const h=r.historical;$('challenge-reason').textContent=r.why[language];
      $('challenge-stats').innerHTML=`<div class="challenge-stat"><strong>${h.edu_verified_rollouts}/${h.rollouts}</strong><span>${esc(t('challenge.edu'))}</span></div><div class="challenge-stat"><strong>${h.self_verified_rollouts}/${h.rollouts}</strong><span>${esc(t('challenge.self'))}</span></div>`;
    }
    if(!$('challenge-loaded').hidden)$('challenge-loaded').textContent=t('challenge.loaded');
  }
  function loadChallenge(){
    const r=challenge();if(!r||controller)return;
    const profile=r.profiles[$('challenge-profile').value]||r.profiles.quick;
    $('problem').value=$('challenge-language').value==='zh'?r.problem_zh:r.problem;
    $('reference').value=$('challenge-with-reference').checked?r.reference:'';
    document.querySelector('[name=mode][value=tree]').checked=true;
    $('rollouts').value=profile.rollouts;$('depth').value=profile.depth;$('max-tokens').value=profile.max_tokens;
    record=null;tree=[];selected=null;calls=0;tokens=0;rollouts=0;phase='ready';
    $('live-turns').replaceChildren();$('live-node').replaceChildren();$('live-node').hidden=true;
    $('live-empty').hidden=false;$('live-error').hidden=true;$('live-verdict').hidden=true;$('live-download').disabled=true;
    renderTree();preview();metrics();tab('dialogue');
    $('challenge-loaded').hidden=false;$('challenge-loaded').textContent=t('challenge.loaded');
    // Bookmark only a public example ID and budget. Connection fields never enter the URL.
    if(location.protocol!=='file:'){
      const url=new URL(location.href);url.search='';url.searchParams.set('mode','tree');url.searchParams.set('challenge',r.id);url.searchParams.set('profile',$('challenge-profile').value);
      history.replaceState(null,'',url);
    }
  }
  function metrics(){
    $('call-count').textContent=t('live.calls')+': '+calls;$('token-count').textContent=t('live.usedTokens')+': '+(tokens??'—');
    $('rollout-count').textContent=rollouts?t('live.rollouts')+': '+rollouts:'';$('run-state').textContent=t('live.state.'+phase);
    const mode=document.querySelector('[name=mode]:checked').value;
    $('budget-note').textContent=mode==='tree'?t('live.treeBudget'):t('live.directBudget');
  }
  function appendTurn(turn,parent=$('live-turns')){
    $('live-empty').hidden=true;const article=document.createElement('article');article.dataset.role=turn.role;article.className='live-turn'+(turn.role.startsWith('teacher')?' teacher':'');
    const title=turn.role.startsWith('teacher')?t('live.teacher')+' · '+label(turn.role.slice(8)):t('live.student');
    article.innerHTML=`<div class="live-turn-header"><span>${esc(title)}</span><small>${esc(turn.truncated?t('live.truncated'):'')}</small></div><div class="live-turn-body"></div>`;
    const body=article.querySelector('.live-turn-body');body.textContent=turn.content;parent.append(article);math(body);
  }
  function log(text){$('live-empty').hidden=true;const e=document.createElement('p');e.className='live-event';e.textContent=text;$('live-turns').append(e);}
  function renderTree(){
    if(!tree.length){$('live-graph').replaceChildren();return;}
    const children=new Map(tree.map(n=>[n.node_id,[]]));for(const n of tree)if(n.parent_id)children.get(n.parent_id)?.push(n);
    const positions=new Map();let row=0;
    function layout(n,depth){const list=children.get(n.node_id);const ys=list.map(c=>layout(c,depth+1));const y=ys.length?(ys[0]+ys.at(-1))/2:35+row++*75;positions.set(n.node_id,{x:25+depth*180,y});return y;}
    const root=tree.find(n=>!n.parent_id);layout(root,0);const width=230+Math.max(...[...positions.values()].map(p=>p.x)),height=Math.max(160,row*75+30);
    let paths='',nodes='';
    for(const n of tree){const p=positions.get(n.node_id),active=selected&&(selected===n.node_id||selected.startsWith(n.node_id+'/'));
      if(n.parent_id){const a=positions.get(n.parent_id);paths+=`<path d="M${a.x+140},${a.y}C${a.x+160},${a.y} ${p.x-20},${p.y} ${p.x},${p.y}" fill="none" stroke="${active?'#6e99ce':'#d2dce8'}" stroke-width="1.5"/>`;}
      nodes+=`<g data-node="${esc(n.node_id)}" tabindex="0" role="button" aria-label="${esc(n.node_id)}"><rect x="${p.x}" y="${p.y-24}" width="140" height="49" rx="4" fill="${active?'#eef5fd':'white'}" stroke="${active?'#8eafd8':'#cfdbe9'}"/><text x="${p.x+70}" y="${p.y-2}" text-anchor="middle" fill="#47617f" font-size="13">${esc(n.action?label(n.action):t('live.initial'))}</text><text x="${p.x+70}" y="${p.y+16}" text-anchor="middle" fill="#8c9daf" font-size="11">N=${n.visit_count} · Q=${Number(n.q_value||0).toFixed(2)}</text></g>`;
    }
    $('live-graph').innerHTML=`<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" style="font-family:inherit">${paths}${nodes}</svg>`;
    for(const g of $('live-graph').querySelectorAll('[data-node]')){
      const inspect=()=>{const n=tree.find(n=>n.node_id===g.dataset.node);$('live-node').hidden=false;$('live-node').textContent=n.node_id+'\n\n'+n.history.map(x=>'['+x.role+']\n'+x.content).join('\n\n');math($('live-node'));};
      g.addEventListener('click',inspect);g.addEventListener('keydown',e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();inspect();}});
    }
  }
  function preview(){const value=record&&E.exportRecord(record,$('live-format').value);$('live-preview').textContent=value?(typeof value==='string'?value:JSON.stringify([value],null,2)):'';}
  function tab(name){document.querySelectorAll('[data-live-tab]').forEach(b=>{const active=b.dataset.liveTab===name;b.classList.toggle('active',active);b.setAttribute('aria-selected',String(active));});for(const n of ['dialogue','tree','data'])$('live-'+n).hidden=n!==name;}
  function event(e){
    if(e.kind==='request'){$('run-state').textContent=t('live.request')+' '+e.call;}
    if(e.kind==='turn')appendTurn(e.turn);
    if(e.kind==='transition'){log(label(e.action)+' · '+t('live.score')+' '+e.evaluation.progress+' / '+e.node_id);for(const turn of e.turns)appendTurn(turn);}
    if(e.kind==='backup'){rollouts=e.rollout;tree=e.tree;metrics();renderTree();log(t('live.rolloutDone')+' '+e.rollout+' · '+t('live.verifiedRollouts')+' '+e.correct_count);}
    if(e.kind==='selected'){tree=e.tree;selected=e.node_id;renderTree();}
    if(e.kind==='complete'){
      record=e.record;record.provenance.usage={completed_calls:calls,total_tokens:tokens};phase='complete';$('live-download').disabled=false;preview();metrics();
      $('live-empty').hidden=true;$('live-turns').replaceChildren();record.turns.forEach(turn=>appendTurn(turn));
      const verified=record.provenance.retained;$('live-verdict').hidden=false;$('live-verdict').classList.toggle('rejected',!verified);
      $('live-verdict').textContent=t(verified?'live.passed':'live.notPassed')+' '+(record.search.best_verifier?.reason||'');
      if(record.tree.length){tree=record.tree;renderTree();}
    }
  }
  $('generate-form').addEventListener('submit',async e=>{
    e.preventDefault();if(controller)return;
    let key=$('api-key').value.trim();const config={baseUrl:$('api-url').value.trim(),model:$('model').value.trim(),key,proxyUrl:$('proxy-url').value.trim(),maxTokens:Number($('max-tokens').value)};
    if(!key||!config.model){$('live-error').hidden=false;$('live-error').textContent=t('live.required');return;}
    controller=new AbortController();record=null;tree=[];selected=null;calls=0;tokens=0;rollouts=0;phase='running';
    $('run-settings').disabled=true;$('run').disabled=true;$('cancel').disabled=false;$('live-download').disabled=true;
    $('live-error').hidden=true;$('live-verdict').hidden=true;$('live-node').hidden=true;$('live-turns').replaceChildren();$('live-empty').hidden=false;renderTree();preview();metrics();tab('dialogue');
    try{
      const chat=E.makeChat(config,controller.signal,usage=>{calls=usage.calls;tokens=usage.tokens;metrics();});
      await E.generate({problem:$('problem').value,reference:$('reference').value,model:config.model,maxTokens:config.maxTokens,mode:document.querySelector('[name=mode]:checked').value,rollouts:Number($('rollouts').value),depth:Number($('depth').value)},{chat,onEvent:event,signal:controller.signal});
    }catch(error){
      phase=controller.signal.aborted?'cancelled':'failed';$('live-error').hidden=false;
      let message=controller.signal.aborted?t('live.cancelled'):String(error.message||t('live.failed'));
      // Keys are never rendered, even if an unusual provider/error happens to echo one.
      if(key)message=message.split(key).join('[redacted]');$('live-error').textContent=message;
    }finally{
      controller=null;config.key='';key='';$('run-settings').disabled=false;$('run').disabled=false;$('cancel').disabled=true;metrics();
    }
  });
  $('cancel').addEventListener('click',()=>controller?.abort());
  $('live-format').addEventListener('change',preview);
  $('live-download').addEventListener('click',()=>{
    if(!record)return;const format=$('live-format').value,value=E.exportRecord(record,format),text=typeof value==='string'?value:JSON.stringify([value],null,2);
    const blob=new Blob([text],{type:format==='markdown'?'text/markdown':'application/json'}),url=URL.createObjectURL(blob),a=document.createElement('a');
    a.href=url;a.download='pedagogy-'+record.provenance.mode+'-'+record.id+(format==='markdown'?'.md':'.json');a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  });
  document.querySelectorAll('[data-live-tab]').forEach(b=>b.addEventListener('click',()=>tab(b.dataset.liveTab)));
  document.querySelectorAll('[name=mode]').forEach(r=>r.addEventListener('change',metrics));
  window.addEventListener('pedagogy:site-language',()=>{
    metrics();renderTree();renderChallenges();
    document.querySelectorAll('.live-turn').forEach(article=>article.querySelector('.live-turn-header span').textContent=article.dataset.role.startsWith('teacher')?t('live.teacher')+' · '+label(article.dataset.role.slice(8)):t('live.student'));
    if(record)$('live-verdict').textContent=t(record.provenance.retained?'live.passed':'live.notPassed')+' '+(record.search.best_verifier?.reason||'');
  });
  const mode=new URLSearchParams(location.search).get('mode');if(['direct','tree'].includes(mode))document.querySelector(`[name=mode][value=${mode}]`).checked=true;
  if(window.PEDAGOGY_SITE.relayUrl)$('proxy-url').value=window.PEDAGOGY_SITE.relayUrl;
  $('challenge-select').addEventListener('change',()=>{$('challenge-loaded').hidden=true;renderChallenges();});
  $('load-challenge').addEventListener('click',loadChallenge);
  renderChallenges();
  const params=new URLSearchParams(location.search);
  if(challenges.some(r=>r.id===params.get('challenge'))){
    $('challenge-select').value=params.get('challenge');
    if(['quick','original'].includes(params.get('profile')))$('challenge-profile').value=params.get('profile');
    renderChallenges();loadChallenge();
  }
  // No local/session storage for API fields, prompts, generated data or credentials.
  metrics();
})();
