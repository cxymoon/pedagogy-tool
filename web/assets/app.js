/* Teaching-first walkthrough of archived trajectories. Source/export text stays intact. */
(() => {
  'use strict';
  const $=id=>document.getElementById(id),messages=window.PEDAGOGY_I18N;
  const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  let records=window.PEDAGOGY_DATA.records.slice(),lang='zh';
  try{lang=new URLSearchParams(location.search).get('lang')||localStorage.getItem('pedagogy-language')||'zh';}catch{}
  if(!['zh','en'].includes(lang))lang='zh';
  const params=new URLSearchParams(location.search),requestedMethod=({direct:'master',tree:'edumcts'})[params.get('mode')]||params.get('method');
  const preferred={edumcts:'edu-671eaef0db5f',master:'master-83109954eed6'};
  let current=records.find(r=>r.id===params.get('case')&&(!requestedMethod||r.method===requestedMethod))||records.find(r=>r.id===preferred[requestedMethod||'edumcts'])||records[0];
  let method=current.method,index=0,steps=[],tab='dialogue',busy=false,revision=0,branchAction=null;
  let nodeId=null,zoom=1,graphSize={width:900,height:500};
  const t=k=>messages.ui[k]?.[lang]??k,local=v=>typeof v==='string'?v:v?.[lang]||'';
  const meta=r=>messages.cases[r.id]||{},guide=r=>messages.showcase?.cases[r.id]||{};
  const title=r=>lang==='zh'?(meta(r).title||r.title||r.id):(meta(r).title_en||r.title||r.id);
  const question=r=>(lang==='zh'&&meta(r).problem||r.problem).split('\n\n')[0];
  const turnText=(r,i)=>lang==='zh'&&meta(r).turns?.[i]||r.turns[i].content;
  const actionLabel=a=>a==='debate'?t('show.peer'):t('action.'+a);
  function toast(text){$('toast').textContent=text;$('toast').classList.add('visible');clearTimeout(toast.timer);toast.timer=setTimeout(()=>$('toast').classList.remove('visible'),2400);}
  function math(el){if(window.renderMathInElement)window.renderMathInElement(el,{delimiters:[{left:'$$',right:'$$',display:true},{left:'\\[',right:'\\]',display:true},{left:'\\(',right:'\\)',display:false},{left:'$',right:'$',display:false}],throwOnError:false,trust:false,strict:'ignore'});}
  function applyLanguage(){document.documentElement.lang=lang==='zh'?'zh-CN':'en';document.title='Pedagogy — '+t('brand.title');document.querySelectorAll('[data-i18n]').forEach(el=>el.textContent=t(el.dataset.i18n));document.querySelectorAll('[data-language]').forEach(b=>{const active=b.dataset.language===lang;b.classList.toggle('active',active);b.setAttribute('aria-pressed',String(active));});window.dispatchEvent(new CustomEvent('pedagogy:language',{detail:lang}));}
  function setLanguage(value){lang=value;try{localStorage.setItem('pedagogy-language',lang);}catch{}applyLanguage();renderInput();render();}
  function rounds(){let path='root',number=0;return current.turns.flatMap((turn,i)=>{if(!turn.role.startsWith('teacher_'))return [];const action=turn.role.slice(8);path+='/'+action;const node=current.tree?.find(n=>n.node_id===path);return [{teacher:i,student:i+1,before:i-1,action,node,number:number++,annotation:guide(current).rounds?.[number-1]||{}}];});}
  function makeSteps(r){const result=[{kind:'input'}];if(r.method==='edumcts'&&Object.keys(r.search?.root_action_stats||{}).length)result.push({kind:'branches'});for(let i=1;i<r.turns.length;i++)result.push({kind:'turn',turn:i});result.push({kind:'check'},{kind:'output'});return result;}
  function selectRecord(id){revision++;busy=false;current=records.find(r=>r.id===id)||records[0];method=current.method;index=0;steps=makeSteps(current);tab='dialogue';nodeId=null;branchAction=selectedActions()[0]||'self';zoom=1;renderInput();render();}
  function renderInput(){const list=records.filter(r=>r.method===method);$('example-select').innerHTML=list.map(r=>`<option value="${esc(r.id)}" ${r.id===current.id?'selected':''}>${esc((local(guide(r).category)?local(guide(r).category)+' · ':'')+title(r))}</option>`).join('');document.querySelectorAll('[data-method]').forEach(b=>{const active=b.dataset.method===method;b.classList.toggle('active',active);b.setAttribute('aria-pressed',String(active));});$('question').textContent=question(current);$('question-original').textContent=current.problem;math($('question'));math($('question-original'));$('method-note').textContent=t(method==='edumcts'?'method.edu.note':'method.master.note');$('method-description').textContent=t(method==='edumcts'?'method.edu.description':'method.master.description');$('method-paper').href='docs.html#papers';document.querySelector('[data-tab=tree]').hidden=method!=='edumcts';$('source-id').textContent=current.provenance?.source_id||current.id;}
  function turnLabel(r,i){const turn=r.turns[i];if(turn.role.startsWith('teacher_'))return t('teacher')+' · '+actionLabel(turn.role.slice(8));if(turn.label){const translated={'Student A':'学生 A','Student B':'学生 B','Student C - Final':t('student.final'),'Dull Student':t('student.first'),'Smart Student - Corrected':t('student.revised')};return lang==='zh'?translated[turn.label]||t('student'):turn.label;}return t(i===0?'student.first':'student');}
  function stepName(step){if(step.kind==='input')return t('show.initial');if(step.kind==='branches')return t('show.compare');if(step.kind==='check')return t('step.check');if(step.kind==='output')return t('step.output');return turnLabel(current,step.turn);}
  function shownTurns(){return [0,...steps.slice(0,index+1).filter(s=>s.kind==='turn').map(s=>s.turn)];}
  function railItems(){const result=[{index:0,label:t('show.phase.initial')}];const branch=steps.findIndex(s=>s.kind==='branches');if(branch>=0)result.push({index:branch,label:t('show.phase.actions')});const rs=rounds();if(rs.length)for(const r of rs)result.push({index:steps.findIndex(s=>s.turn===r.teacher),label:actionLabel(r.action)});else for(const s of steps)if(s.kind==='turn')result.push({index:steps.indexOf(s),label:turnLabel(current,s.turn)});result.push({index:steps.findIndex(s=>s.kind==='check'),label:t('show.phase.complete')});return result;}
  function render(){const last=index===steps.length-1,step=steps[index],visible=shownTurns(),teachers=visible.filter(i=>current.turns[i].role.startsWith('teacher_')).length;const rs=rounds();
    $('result-title').textContent=local(guide(current).headline)||title(current);$('step-count').textContent=`${index} / ${steps.length-1}`;$('next-label').textContent=t(busy?'processing':last?'complete':'next');$('next-step').classList.toggle('processing',busy);$('next-step').disabled=busy||last;$('previous-step').disabled=busy||index===0;$('reset').disabled=busy||index===0;$('stage-name').textContent=stepName(step);$('status').textContent=t(busy?'processing':last?'complete':'ready');$('progress-summary').textContent=`${t('progress.turns')} ${visible.length}/${current.turns.length} · ${t('progress.feedback')} ${teachers}`;$('export-current').disabled=!last;
    const items=railItems(),active=items.filter(x=>x.index<=index).at(-1);$('stage-rail').innerHTML=items.map((x,i)=>`<button class="rail-stop ${x===active?'active':x.index<index?'done':''}" data-jump="${x.index}" ${busy?'disabled':''}><span class="rail-mark">${x.index<index?'✓':i+1}</span><span>${esc(x.label)}</span></button>`).join('');$('stage-rail').querySelectorAll('[data-jump]').forEach(b=>b.addEventListener('click',()=>jump(Number(b.dataset.jump))));const percent=Math.round(index/(steps.length-1)*100);$('story-progress').setAttribute('aria-valuenow',percent);$('story-progress').firstElementChild.style.width=percent+'%';
    document.querySelectorAll('[data-tab]').forEach(b=>{const active=b.dataset.tab===tab;b.classList.toggle('active',active);b.setAttribute('aria-selected',String(active));});for(const name of ['dialogue','tree','data'])$('view-'+name).hidden=tab!==name;$('path-panel').hidden=method!=='edumcts'||tab!=='dialogue';$('result-title').closest('.result-panel').classList.toggle('wide-view',method!=='edumcts'||tab!=='dialogue');renderScene();renderPath();if(tab==='tree')renderTree();if(tab==='data')renderData();}
  function jump(value){if(busy)return;index=Math.max(0,Math.min(steps.length-1,value));tab='dialogue';nodeId=null;render();}
  async function advance(){if(busy||index>=steps.length-1)return;const requestRevision=revision;busy=true;render();await new Promise(resolve=>setTimeout(resolve,180));if(requestRevision!==revision)return;index++;busy=false;nodeId=null;render();const panel=$('result-title').closest('.result-panel');window.scrollTo({top:Math.max(0,panel.getBoundingClientRect().top+scrollY-18),behavior:'instant'});}
  function previous(){if(busy||index===0)return;index--;nodeId=null;render();}
  function setTab(name){if(name==='tree'&&method!=='edumcts')return;tab=name;if(name==='tree'){zoom=Math.min(1,($('result-panel-width')?.clientWidth||$('scene').clientWidth||900)/1100);}render();}
  function card(i,small=false){const turn=current.turns[i],teacher=turn.role.startsWith('teacher_');return `<article class="interaction ${teacher?'teacher':'student'} ${small?'compact':''} step-enter"><div class="speaker-avatar" aria-hidden="true">${teacher?'T':'S'}</div><div class="speaker-content"><div class="interaction-header"><strong>${esc(turnLabel(current,i))}</strong><span>${esc(teacher?t('show.teacher'):t('show.response'))}</span></div><div class="interaction-body math-content">${esc(turnText(current,i))}</div><details class="interaction-original"><summary>${esc(t('show.original'))}</summary><div class="interaction-body math-content">${esc(turn.content)}</div></details></div></article>`;}
  function rawCard(turn){const match=current.turns.findIndex(t=>t.content===turn.content);if(match>=0)return card(match,true);const teacher=turn.role.startsWith('teacher_');return `<article class="interaction ${teacher?'teacher':'student'} compact"><div class="speaker-avatar">${teacher?'T':'S'}</div><div class="speaker-content"><div class="interaction-header"><strong>${esc(teacher?t('teacher'):t('student'))}</strong><span>${esc(t('show.rawEnglish'))}</span></div><div class="interaction-body math-content">${esc(turn.content)}</div></div></article>`;}
  function currentAnswer(){return({'edu-671eaef0db5f':'48 / 24','edu-b32709aeece6':'8','edu-94f6b2b2cbae':'57','edu-1839e874caf6':'13','edu-a0647483a834':'499 / 16154','master-3f76735192ae':'8','master-83109954eed6':'499 / 16154','master-66b85732a837':'406'})[current.id]||'';}
  function outcomeBox(r){const a=r.annotation;return `<div class="advance-note"><span class="advance-icon">✓</span><div><span class="mini-label">${esc(t('show.changed'))}</span><p>${esc(local(a.outcome))}</p>${a.equation?`<div class="math-content outcome-equation">$${esc(a.equation)}$</div>`:''}</div>${r.node?.transition_eval?`<span class="score-pill" title="${esc(t('show.scores'))}">${r.node.transition_eval.progress>0?'+':''}${r.node.transition_eval.progress}</span>`:''}</div>`;}
  function beforeBox(r){const a=r.annotation;return `<details class="before-details"><summary><span>${esc(t('show.before'))}</span><p>${esc(local(a.gap)||turnText(current,r.before).slice(0,150))}</p></summary><div class="math-content">${esc(turnText(current,r.before))}</div></details>`;}
  function branchPreview(action){const n=current.tree.find(n=>n.node_id==='root/'+action),root=current.tree.find(n=>n.node_id==='root');if(!n||!root)return '';const delta=n.history.slice(root.history.length);return `<div class="branch-preview"><div class="branch-preview-heading"><span>${esc(t('show.branchTitle'))}</span><strong>${esc(actionLabel(action))}</strong></div><div class="exchange-stream">${delta.map(rawCard).join('')}</div></div>`;}
  function renderScene(){const step=steps[index],g=guide(current),rs=rounds();let html='';
    if(step.kind==='input')html=`<div class="scene-heading"><span class="mini-label">${esc(t('show.initial'))}</span><h3>${esc(local(g.initial)||t('show.ready'))}</h3></div><div class="exchange-stream">${card(0)}</div><div class="scene-prompt"><span>${esc(t('show.ready'))}</span><button id="start-story" class="text-button">${esc(t('show.start'))}</button></div>`;
    else if(step.kind==='branches'){
      const selected=selectedActions()[0];branchAction=branchAction||selected||'self';html=`<div class="scene-heading"><span class="mini-label">${esc(t('show.compare'))}</span><h3>${esc(t('show.compareNote'))}</h3></div><div class="branch-grid">${['self','hint','critique','socratic'].map(action=>{const s=current.search.root_action_stats[action],score=s?.transition_eval?.progress;return `<button class="branch-card ${action===branchAction?'inspecting':''} ${action===selected?'selected':''}" data-branch="${action}" aria-pressed="${action===branchAction}"><span class="branch-top"><span class="branch-name">${esc(actionLabel(action))}</span>${Number.isFinite(score)?`<span class="score-pill" title="${esc(t('show.scores'))}">${score>0?'+':''}${score}</span>`:''}</span><span class="branch-purpose">${esc(t('show.action.'+action))}</span><span class="branch-bottom"><span>N = ${s?.visits??0}</span><span>${action===selected?'✓ '+esc(t('show.selected')):esc(t('show.inspectBranch'))}</span></span></button>`;}).join('')}</div>${branchPreview(branchAction)}`;
    }else if(step.kind==='turn'){
      const r=rs.find(r=>r.teacher===step.turn||r.student===step.turn);
      if(r){const responded=step.turn===r.student;html=`<div class="scene-heading"><span class="mini-label">${esc(t('show.round'))} ${r.number+1} · ${esc(actionLabel(r.action))}</span><h3>${esc(local(r.annotation.title)||turnLabel(current,r.teacher))}</h3></div>${beforeBox(r)}<div class="exchange-stream">${card(r.teacher)}${responded?card(r.student):`<div class="student-await"><span class="speaker-avatar">S</span><div><strong>${esc(t('show.waitResponse'))}</strong><p>${esc(t('show.nextResponse'))}</p></div></div>`}</div>${responded&&local(r.annotation.outcome)?outcomeBox(r):''}`;}
      else html=`<div class="scene-heading"><span class="mini-label">${esc(turnLabel(current,step.turn))}</span><h3>${esc(step.turn===current.turns.length-1?t('show.final'):t('show.peer'))}</h3></div><div class="exchange-stream">${step.turn>0?card(step.turn-1,true):''}${card(step.turn)}</div>`;
    }else if(step.kind==='check'){
      html=`<div class="result-check step-enter"><span class="mini-label">${esc(t('show.phase.complete'))}</span><h3>${esc(local(g.takeaway)||t('show.completeCopy'))}</h3>${currentAnswer()?`<div class="answer"><span>${esc(t('show.final'))}</span><strong>${esc(currentAnswer())}</strong></div>`:''}<div class="journey-recap">${rs.map(r=>`<div><span class="recap-action">${esc(actionLabel(r.action))}</span><p>${esc(local(r.annotation.outcome)||turnText(current,r.student))}</p></div>`).join('')}</div>${current.search?.total_rollouts?`<small>${Math.round(current.search.correct_rate*current.search.total_rollouts)} / ${current.search.total_rollouts} ${esc(t('check.rollouts'))}</small>`:''}</div>`;
    }else html=`<div class="output-summary step-enter"><span class="mini-label">${esc(t('show.phase.output'))}</span><h3>${esc(t('show.summary'))}</h3><p>${esc(t('show.completeCopy'))}</p><div class="output-counts"><span><strong>${current.turns.length}</strong>${esc(t('output.turns'))}</span><span><strong>${rs.length}</strong>${esc(t('output.feedback'))}</span></div><button id="view-sample" class="button primary">${esc(t('output.view'))}</button></div>`;
    $('scene').innerHTML=html;math($('scene'));$('scene').querySelectorAll('[data-branch]').forEach(b=>b.addEventListener('click',()=>{branchAction=b.dataset.branch;nodeId='root/'+branchAction;renderScene();renderPath();}));$('start-story')?.addEventListener('click',advance);$('view-sample')?.addEventListener('click',()=>setTab('data'));
  }
  function selectedActions(){return(current.search?.best_action_sequence||[]).filter(a=>!['initial_self','rollout_self'].includes(a));}
  function selectedIds(){let id='root';const ids=new Set([id]);for(const a of selectedActions()){id+='/'+a;ids.add(id);}return ids;}
  function treeReady(){return !!current.tree?.length;}
  function renderPath(){if(method!=='edumcts')return;const rs=rounds(),visible=shownTurns(),stage=steps[index],completed=stage.kind==='check'||stage.kind==='output';let active='root';for(const r of rs)if(visible.includes(r.teacher))active=r.node?.node_id||active;if(stage.kind==='branches')active='root/'+(branchAction||selectedActions()[0]);
    const children=['self','hint','critique','socratic'],chosen=selectedActions()[0];const width=280,centers=[35,105,175,245];let svg=`<path d="M140 40V68H35V91 M140 68H245V91 M105 68V91 M175 68V91" fill="none" stroke="#d9e2ed"/>`;
    const box=(x,y,w,h,label,state,sub='')=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="5" fill="${state==='active'?'#eaf2ff':state==='done'?'#f2f7fc':'#fff'}" stroke="${state==='active'?'#5587c4':state==='done'?'#b2c8e2':'#dce4ed'}"/><text x="${x+w/2}" y="${y+(sub?20:h/2+4)}" text-anchor="middle" fill="${state==='active'?'#285d9e':'#7e8fa3'}" font-size="${w<70?11:12}">${esc(w>140&&label.length>27?label.slice(0,25)+'…':label)}</text>${sub?`<text x="${x+w/2}" y="${y+38}" text-anchor="middle" fill="#8a9cb0" font-size="11">${esc(sub)}</text>`:''}`;
    svg+=box(79,12,122,34,t('show.initial'),active==='root'?'active':'done');
    children.forEach((a,i)=>{const isActive=active==='root/'+a;svg+=`<g class="path-choice" data-mini-branch="${a}" role="button" tabindex="0">${box(centers[i]-29,91,58,35,actionLabel(a),isActive?'active':a===chosen&&active!=='root'?'done':'pending')}</g>`;});
    let previousX=centers[children.indexOf(chosen)]||140,previousY=126;rs.forEach((r,i)=>{const y=158+i*87,done=completed||visible.includes(r.student),revealed=visible.includes(r.teacher),state=active===r.node?.node_id?'active':done?'done':'pending';svg+=`<path d="M${previousX} ${previousY}V${y-15}H140V${y}" stroke="${revealed?'#8baed7':'#dce4ed'}" fill="none"/>`;svg+=`<g class="path-stop" data-path-round="${r.number}" role="button" tabindex="0">${box(56,y,168,55,local(r.annotation.title)||actionLabel(r.action),state,(i+1)+' · '+actionLabel(r.action))}</g>`;previousX=140;previousY=y+55;});
    $('path-map').innerHTML=`<svg viewBox="0 0 ${width} ${Math.max(215,185+rs.length*87)}" aria-label="Selected teaching path">${svg}</svg>`;$('path-position').textContent=completed?t('show.done'):t('show.current');
    const focus=rs.find(r=>r.node?.node_id===active);$('path-focus').innerHTML=`<span>${esc(focus?actionLabel(focus.action):stage.kind==='branches'?t('show.compare'):t('show.initial'))}</span><p>${esc(focus?local(focus.annotation.gap):local(guide(current).initial)||t('show.ready'))}</p>`;
    $('path-facts').innerHTML=`<div><strong>${current.tree.length}</strong><span>${esc(t('show.nodes'))}</span></div><div><strong>${current.search.total_rollouts||0}</strong><span>${esc(t('show.rollouts'))}</span></div>`;
    $('path-map').querySelectorAll('[data-path-round]').forEach(el=>{const act=()=>{const r=rs[Number(el.dataset.pathRound)];jump(steps.findIndex(s=>s.turn===r.teacher));};el.addEventListener('click',act);el.addEventListener('keydown',e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();act();}});});
    $('path-map').querySelectorAll('[data-mini-branch]').forEach(el=>{const act=()=>{branchAction=el.dataset.miniBranch;jump(steps.findIndex(s=>s.kind==='branches'));};el.addEventListener('click',act);el.addEventListener('keydown',e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();act();}});});
  }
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
    const match=records.find(r=>r.method===b.dataset.method&&r.problem===current.problem);selectRecord((match||records.find(r=>r.id===preferred[b.dataset.method])||records.find(r=>r.method===b.dataset.method)).id);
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
  $('open-full-tree').addEventListener('click',()=>setTab('tree'));
  branchAction=selectedActions()[0]||'self';steps=makeSteps(current);applyLanguage();renderInput();render();
})();
