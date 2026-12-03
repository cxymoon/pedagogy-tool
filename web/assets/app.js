/* Offline examples with a step-by-step augmentation interface. */
(() => {
  'use strict';
  const $=id=>document.getElementById(id), messages=window.PEDAGOGY_I18N;
  const esc=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  let records=window.PEDAGOGY_DATA.records.slice(),lang='zh';
  try{lang=new URLSearchParams(location.search).get('lang')||localStorage.getItem('pedagogy-language')||'zh';}catch{}
  if(!['zh','en'].includes(lang))lang='zh';
  const initialParams=new URLSearchParams(location.search),baseRecord=records[1]||records[0],requestedMethod=({direct:'master',tree:'edumcts'})[initialParams.get('mode')]||initialParams.get('method');
  let current=records.find(r=>r.id===initialParams.get('case')&&(!requestedMethod||r.method===requestedMethod))||records.find(r=>r.method===requestedMethod&&r.problem===baseRecord.problem)||records.find(r=>r.method===requestedMethod)||baseRecord;
  let method=current.method,index=0,steps=[],tab='dialogue',busy=false,revision=0;
  let nodeId=null,zoom=1,graphSize={width:900,height:500};
  const paperLinks={master:'https://arxiv.org/abs/2506.02689',edumcts:'assets/papers/edumcts.pdf'};
  const t=key=>messages.ui[key]?.[lang]??key;
  const meta=r=>messages.cases[r.id]||{};
  const title=r=>lang==='zh'?(meta(r).title||r.title||r.id):(meta(r).title_en||r.title||r.id);
  const question=r=>(lang==='zh'&&meta(r).problem||r.problem).split('\n\n')[0];
  const turnText=(r,i)=>lang==='zh'&&meta(r).turns?.[i]||r.turns[i].content;
  const actionLabel=a=>t('action.'+a);
  function toast(text){$('toast').textContent=text;$('toast').classList.add('visible');clearTimeout(toast.timer);toast.timer=setTimeout(()=>$('toast').classList.remove('visible'),2400);}
  function math(el){if(window.renderMathInElement)window.renderMathInElement(el,{delimiters:[{left:'$$',right:'$$',display:true},{left:'\\[',right:'\\]',display:true},{left:'\\(',right:'\\)',display:false},{left:'$',right:'$',display:false}],throwOnError:false,trust:false,strict:'ignore'});}
  function applyLanguage(){
    document.documentElement.lang=lang==='zh'?'zh-CN':'en';document.title='Pedagogy — '+t('brand.title');
    document.querySelectorAll('[data-i18n]').forEach(el=>el.textContent=t(el.dataset.i18n));
    document.querySelectorAll('[data-language]').forEach(b=>{const active=b.dataset.language===lang;b.classList.toggle('active',active);b.setAttribute('aria-pressed',String(active));});
    window.dispatchEvent(new CustomEvent('pedagogy:language',{detail:lang}));
  }
  function setLanguage(value){lang=value;try{localStorage.setItem('pedagogy-language',lang);}catch{}applyLanguage();renderInput();render();}
  function makeSteps(r){
    const result=[{kind:'input'}];
    r.turns.forEach((turn,i)=>{result.push({kind:'turn',turn:i});if(i===0&&r.method==='edumcts'&&Object.keys(r.search?.root_action_stats||{}).length)result.push({kind:'branches'});});
    result.push({kind:'check'},{kind:'output'});return result;
  }
  function selectRecord(id){
    revision++;busy=false;current=records.find(r=>r.id===id)||records[0];method=current.method;index=0;steps=makeSteps(current);tab='dialogue';nodeId=null;zoom=1;renderInput();render();
  }
  function renderInput(){
    const list=records.filter(r=>r.method===method);
    $('example-select').innerHTML=list.map(r=>`<option value="${esc(r.id)}" ${r.id===current.id?'selected':''}>${esc(title(r))}</option>`).join('');
    document.querySelectorAll('[data-method]').forEach(b=>{const active=b.dataset.method===method;b.classList.toggle('active',active);b.setAttribute('aria-pressed',String(active));});
    $('question').textContent=question(current);$('question-original').textContent=current.problem;math($('question'));math($('question-original'));
    $('method-note').textContent=t(method==='edumcts'?'method.edu.note':'method.master.note');
    $('method-description').textContent=t(method==='edumcts'?'method.edu.description':'method.master.description');
    $('method-paper').href='docs.html#papers';
    document.querySelector('[data-tab="tree"]').hidden=method!=='edumcts';
    $('source-id').textContent=current.provenance?.source_id||current.id;
  }
  function turnLabel(r,i){
    const turn=r.turns[i];
    if(turn.role.startsWith('teacher_'))return t('teacher')+' · '+actionLabel(turn.role.slice(8));
    if(turn.label){
      const translated={'Student A':'学生 A','Student B':'学生 B','Student C - Final':t('student.final'),'Dull Student':t('student.first'),'Smart Student - Corrected':t('student.revised')};
      return lang==='zh'?translated[turn.label]||t('student'):turn.label;
    }
    return t(i===0?'student.first':'student');
  }
  function stepName(step){
    if(step.kind==='input')return t('step.input');
    if(step.kind==='branches')return t('step.branches');
    if(step.kind==='check')return t('step.check');
    if(step.kind==='output')return t('step.output');
    return turnLabel(current,step.turn);
  }
  function shownTurns(){return steps.slice(0,index+1).filter(s=>s.kind==='turn').map(s=>s.turn);}
  function render(){
    const last=index===steps.length-1,step=steps[index],visible=shownTurns(),teachers=visible.filter(i=>current.turns[i].role.startsWith('teacher_')).length;
    $('step-count').textContent=`${index} / ${steps.length-1}`;
    $('next-label').textContent=t(busy?'processing':last?'complete':'next');
    $('next-step').classList.toggle('processing',busy);$('next-step').disabled=busy||last;
    $('previous-step').disabled=busy||index===0;$('reset').disabled=busy||index===0;
    $('stage-name').textContent=stepName(step);$('status').textContent=t(busy?'processing':last?'complete':'ready');
    $('progress-summary').textContent=`${t('progress.turns')} ${visible.length}/${current.turns.length} · ${t('progress.feedback')} ${teachers}`;
    $('export-current').disabled=!last;
    document.querySelectorAll('[data-tab]').forEach(b=>{const active=b.dataset.tab===tab;b.classList.toggle('active',active);b.setAttribute('aria-selected',String(active));});
    for(const name of ['dialogue','tree','data'])$('view-'+name).hidden=tab!==name;
    renderScene();if(tab==='tree')renderTree();if(tab==='data')renderData();
  }
  async function advance(){
    if(busy||index>=steps.length-1)return;
    const requestRevision=revision;busy=true;render();
    await new Promise(resolve=>setTimeout(resolve,220));
    if(requestRevision!==revision)return;
    index++;busy=false;nodeId=null;render();
    if(window.matchMedia('(max-width: 800px)').matches)$('result-title').scrollIntoView({behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth',block:'start'});
  }
  function previous(){if(busy||index===0)return;index--;nodeId=null;render();}
  function setTab(name){if(name==='tree'&&method!=='edumcts')return;tab=name;render();}
  function card(i){
    const turn=current.turns[i],teacher=turn.role.startsWith('teacher_');
    return `<article class="interaction ${teacher?'teacher':''} step-enter"><div class="interaction-header"><strong>${esc(turnLabel(current,i))}</strong><span>${i+1} / ${current.turns.length}</span></div><div class="interaction-body math-content">${esc(turnText(current,i))}</div><details class="interaction-original"><summary>${esc(t('original.response'))} · English</summary><div class="interaction-body math-content">${esc(turn.content)}</div></details></article>`;
  }
  function currentAnswer(){
    const answers={'edu-671eaef0db5f':'48 / 24','edu-b32709aeece6':'8','edu-94f6b2b2cbae':'57','edu-1839e874caf6':'13','edu-a0647483a834':'499 / 16154','master-3f76735192ae':'8','master-83109954eed6':'499 / 16154','master-66b85732a837':'406'};return answers[current.id]||'';
  }
  function renderScene(){
    const step=steps[index];let html='';
    if(step.kind==='input')html=`<div class="empty-state"><div><span class="empty-icon" aria-hidden="true"><svg viewBox="0 0 40 40" fill="none" stroke="currentColor" stroke-width="1.5"><rect x="8" y="5" width="24" height="30" rx="3"/><path d="M14 13h12M14 20h12M14 27h7"/></svg></span><p>${esc(t('empty'))}</p></div></div>`;
    else if(step.kind==='turn'){
      const prior=shownTurns().slice(0,-1).at(-1);
      html=(prior!==undefined?`<details class="preceding"><summary>${esc(t('previous.context'))} · ${esc(turnLabel(current,prior))}</summary><div class="math-content">${esc(turnText(current,prior))}</div></details>`:'')+card(step.turn);
    }else if(step.kind==='branches'){
      const selected=selectedActions()[0];
      html=`<p class="step-note">${esc(t('branches.note'))}</p><div class="branch-grid">${['self','hint','critique','socratic'].map(action=>{const s=current.search.root_action_stats[action];return `<button class="branch-card ${action===selected?'selected':''}" data-branch="${action}"><span class="branch-name">${esc(actionLabel(action))}</span><span class="branch-stats"><span><strong>${s?.visits??0}</strong>${esc(t('branches.visits'))}</span><span><strong>${s?.transition_eval?.progress??'—'}</strong>${esc(t('branches.score'))}</span></span><span class="selected-note">${action===selected?'✓ '+esc(t('branches.selected')):'&nbsp;'}</span></button>`;}).join('')}</div><button class="text-button branch-footer" id="view-search">${esc(t('branches.view'))}</button>`;
    }else if(step.kind==='check'){
      html=`<div class="result-check step-enter"><h3>${esc(t('check.title'))}</h3>${currentAnswer()?`<div class="answer">${esc(t('check.answer'))}: ${esc(currentAnswer())}</div>`:''}<p>${esc(t('check.description'))}</p>${current.search?.total_rollouts?`<small>${Math.round(current.search.correct_rate*current.search.total_rollouts)} / ${current.search.total_rollouts} ${esc(t('check.rollouts'))}</small>`:''}</div>`;
    }else{
      const count=current.turns.filter(x=>x.role.startsWith('teacher_')).length;
      html=`<div class="output-summary step-enter"><h3>${esc(t('output.title'))}</h3><p>${esc(t('output.description'))}</p><div class="output-counts"><span><strong>${current.turns.length}</strong>${esc(t('output.turns'))}</span><span><strong>${count}</strong>${esc(t('output.feedback'))}</span></div><button id="view-sample" class="button primary">${esc(t('output.view'))}</button></div>`;
    }
    $('scene').innerHTML=html;math($('scene'));
    $('scene').querySelectorAll('[data-branch]').forEach(button=>button.addEventListener('click',()=>{nodeId='root/'+button.dataset.branch;setTab('tree');}));
    $('view-search')?.addEventListener('click',()=>setTab('tree'));
    $('view-sample')?.addEventListener('click',()=>setTab('data'));
  }
  function selectedActions(){return(current.search?.best_action_sequence||[]).filter(a=>!['initial_self','rollout_self'].includes(a));}
  function selectedIds(){let id='root';const ids=new Set([id]);for(const a of selectedActions()){id+='/'+a;ids.add(id);}return ids;}
  function treeReady(){return steps.slice(0,index+1).some(s=>s.kind==='branches')&&current.tree?.length;}
  function renderTree(){
    const ready=treeReady();$('tree-placeholder').hidden=!!ready;$('tree-workspace').hidden=!ready;if(!ready)return;
    const nodes=current.tree,byId=new Map(nodes.map(n=>[n.node_id,n])),children=new Map(nodes.map(n=>[n.node_id,[]]));
    for(const n of nodes)if(n.parent_id)children.get(n.parent_id)?.push(n.node_id);
    const depth=Math.max(...nodes.map(n=>n.node_id.split('/').length-1),1),layout=new Map();let leaf=0;
    function place(id,d){const c=children.get(id)||[];const ys=c.map(k=>place(k,d+1));const y=ys.length?(ys[0]+ys.at(-1))/2:45+(leaf++)*65;layout.set(id,{x:82+d*190,y});return y;}
    place('root',0);graphSize={width:170+depth*190,height:Math.max(360,leaf*65+35)};
    const chosen=selectedIds();let edges='',boxes='';
    for(const n of nodes){
      const p=layout.get(n.node_id),selected=chosen.has(n.node_id);
      if(n.parent_id){const parent=layout.get(n.parent_id);edges+=`<path d="M${parent.x+56},${parent.y} C${(parent.x+p.x)/2},${parent.y} ${(parent.x+p.x)/2},${p.y} ${p.x-56},${p.y}" fill="none" stroke="${selected?'#2563eb':'#cbd5e1'}" stroke-width="${selected?1.8:1.2}"/>`;}
      const name=n.node_id==='root'?t('tree.initial'):actionLabel(n.action);
      boxes+=`<g class="graph-node ${n.node_id===nodeId?'current':''}" data-node="${esc(n.node_id)}" tabindex="0" role="button" aria-label="${esc(name)}, ${n.visit_count} ${esc(t('tree.visits'))}"><rect x="${p.x-56}" y="${p.y-23}" width="112" height="46" rx="5" fill="${selected?'#eff6ff':'white'}" stroke="${selected?'#93b4ed':'#cbd5e1'}"/><text x="${p.x}" y="${p.y-3}" text-anchor="middle" font-size="12" fill="${selected?'#1d4ed8':'#475569'}">${esc(name)}</text><text x="${p.x}" y="${p.y+13}" text-anchor="middle" font-size="10.5" fill="#94a3b8">${n.visit_count} ${esc(t('tree.visits'))}</text></g>`;
    }
    $('tree-canvas').innerHTML=`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${graphSize.width} ${graphSize.height}" width="${graphSize.width*zoom}" height="${graphSize.height*zoom}" aria-label="Search tree">${edges}${boxes}</svg>`;
    $('zoom-label').textContent=Math.round(zoom*100)+'%';
    $('tree-canvas').querySelectorAll('[data-node]').forEach(el=>{const activate=()=>{nodeId=el.dataset.node;renderTree();};el.addEventListener('click',activate);el.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();activate();}});});
    if(nodeId&&byId.has(nodeId)){
      const n=byId.get(nodeId),parent=byId.get(n.parent_id),delta=parent?n.history.slice(parent.history.length):n.history;
      $('node-inspector').hidden=false;$('node-inspector').innerHTML=`<div class="node-heading"><strong>${esc(n.node_id==='root'?t('tree.initial'):actionLabel(n.action))}</strong><button id="close-node" class="text-button">${esc(t('tree.close'))}</button></div>`+delta.map(turn=>{const i=current.turns.findIndex(t=>t.content===turn.content),text=i>=0?turnText(current,i):turn.content;return `<div class="node-role">${esc(t(turn.role.startsWith('teacher_')?'teacher':'student'))}${i<0?' · English':''}</div><p class="math-content">${esc(text)}</p>`;}).join('');
      math($('node-inspector'));$('close-node').addEventListener('click',()=>{nodeId=null;renderTree();});
    }else $('node-inspector').hidden=true;
    $('root-statistics').innerHTML=`<div class="table-wrapper"><table><thead><tr><th>${esc(t('tree.action'))}</th><th>${esc(t('tree.visits'))}</th><th>${esc(t('tree.score'))}</th><th>${esc(t('tree.q'))}</th></tr></thead><tbody>`+['self','hint','critique','socratic'].map(a=>{const s=current.search.root_action_stats[a];return `<tr class="${a===selectedActions()[0]?'selected-row':''}"><td>${esc(actionLabel(a))}</td><td>${s?.visits??0}</td><td>${s?.transition_eval?.progress??'—'}</td><td>${s?.q_value?.toFixed(3)??'—'}</td></tr>`;}).join('')+'</tbody></table></div>';
  }
  function setZoom(value){zoom=Math.max(.35,Math.min(1.8,value));renderTree();}
  function solution(r){return r.turns.map(turn=>{
    if(r.method==='master')return '['+(turn.label||(turn.role.startsWith('teacher_')?'Teacher':'Student'))+']: '+turn.content;
    return turn.role.startsWith('teacher_')?`<reflection type="${turn.role.slice(8)}">\n${turn.content}\n</reflection>`:turn.content;
  }).join('\n\n');}
  function exportValue(r,format){
    const instruction=r.instruction||'Solve the following problem step by step, showing your reasoning.';
    if(format==='native')return r;
    if(format==='alpaca')return{instruction,input:r.problem,output:solution(r)};
    if(format==='sharegpt')return{conversations:[{from:'human',value:instruction+'\n\n'+r.problem},{from:'gpt',value:solution(r)}]};
    return '# '+(r.title||r.id)+'\n\n'+r.problem+'\n\n'+r.turns.map(turn=>'### '+(turn.label||turn.role)+'\n\n'+turn.content).join('\n\n')+'\n\n## Provenance\n\n```json\n'+JSON.stringify(r.provenance||{},null,2)+'\n```\n';
  }
  function renderData(){
    const ready=index===steps.length-1;$('data-placeholder').hidden=ready;$('data-content').hidden=!ready;
    if(ready){const value=exportValue(current,$('sample-format').value);$('data-preview').textContent=typeof value==='string'?value:JSON.stringify(value,null,2);}
  }
  function download(value,name,mime='application/json'){
    const raw=typeof value==='string'?value:JSON.stringify(value,null,2)+'\n',url=URL.createObjectURL(new Blob([raw],{type:mime}));const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);toast(t('toast.download'));
  }
  function downloadSample(){const format=$('sample-format').value;download(exportValue(current,format),current.id+'-'+format+(format==='markdown'?'.md':'.json'),format==='markdown'?'text/markdown':'application/json');}
  async function copyText(text,target){try{if(!navigator.clipboard)throw new Error();await navigator.clipboard.writeText(text);toast(t('toast.copied'));}catch{const range=document.createRange();range.selectNodeContents(target);getSelection().removeAllRanges();getSelection().addRange(range);toast(t('toast.selected'));}}
  function validateImport(record){
    if(record.schema!=='pedagogy.trajectory/v1'||!['master','edumcts'].includes(record.method)||typeof record.problem!=='string'||!record.problem.trim()||!Array.isArray(record.turns)||!record.turns.length)throw new Error('Invalid native record');
    if(record.turns.some(turn=>typeof turn.role!=='string'||typeof turn.content!=='string'))throw new Error('Invalid turn');
    const nodes=record.tree||[];if(!Array.isArray(nodes))throw new Error('Invalid tree');
    const byId=new Map(nodes.map(n=>[n.node_id,n]));if(byId.size!==nodes.length)throw new Error('Duplicate nodes');
    if(nodes.length&&(nodes.filter(n=>n.parent_id===null).length!==1||!byId.has('root')))throw new Error('Invalid root');
    for(const node of nodes){
      if(!Array.isArray(node.history)||!Number.isFinite(node.visit_count)||node.visit_count<0||!Number.isFinite(node.q_value))throw new Error('Invalid node');
      let p=node,seen=new Set();while(p.parent_id){if(seen.has(p.node_id)||!byId.has(p.parent_id))throw new Error('Invalid tree parent');seen.add(p.node_id);p=byId.get(p.parent_id);}
    }
    return record;
  }
  document.querySelectorAll('[data-language]').forEach(b=>b.addEventListener('click',()=>setLanguage(b.dataset.language)));
  document.querySelectorAll('[data-method]').forEach(b=>b.addEventListener('click',()=>{
    const match=records.find(r=>r.method===b.dataset.method&&r.problem===current.problem);selectRecord((match||records.find(r=>r.method===b.dataset.method)).id);
  }));
  $('example-select').addEventListener('change',e=>selectRecord(e.target.value));
  $('next-step').addEventListener('click',advance);$('previous-step').addEventListener('click',previous);$('reset').addEventListener('click',()=>selectRecord(current.id));
  document.querySelectorAll('[data-tab]').forEach(b=>b.addEventListener('click',()=>setTab(b.dataset.tab)));
  $('zoom-in').addEventListener('click',()=>setZoom(zoom+.1));$('zoom-out').addEventListener('click',()=>setZoom(zoom-.1));$('zoom-fit').addEventListener('click',()=>setZoom(($('tree-canvas').clientWidth-20)/graphSize.width));
  $('sample-format').addEventListener('change',renderData);$('download-data').addEventListener('click',downloadSample);
  $('copy-data').addEventListener('click',()=>copyText($('data-preview').textContent,$('data-preview')));
  $('export-current').addEventListener('click',()=>download(current,current.id+'.json'));
  $('export-all').addEventListener('click',()=>{const format=$('format').value,values=records.map(r=>exportValue(r,format));download(format==='markdown'?values.join('\n\n---\n\n'):values,'pedagogy-'+format+(format==='markdown'?'.md':'.json'),format==='markdown'?'text/markdown':'application/json');});
  $('import-button').addEventListener('click',()=>$('import-file').click());
  $('import-file').addEventListener('change',async e=>{
    const file=e.target.files[0];if(!file)return;
    try{
      const raw=await file.text(),data=file.name.endsWith('.jsonl')?raw.split(/\r?\n/).filter(x=>x.trim()).map(JSON.parse):JSON.parse(raw),values=Array.isArray(data)?data:data.records||[data];
      if(!values.length)throw new Error('Empty import');
      const stamp=Date.now(),prepared=values.map((r,i)=>{validateImport(r);const copy=structuredClone(r);copy.id='local-'+stamp+'-'+i;copy.search=copy.search||{};copy.tree=copy.tree||[];return copy;});
      records.push(...prepared);selectRecord(prepared[0].id);toast(t('toast.import'));
    }catch{toast(t('toast.invalid'));}e.target.value='';
  });
  steps=makeSteps(current);applyLanguage();renderInput();render();
})();
