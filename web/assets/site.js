/* Shared navigation, copy controls and bilingual project-page content. */
(() => {
  'use strict';
  const data=window.PEDAGOGY_SITE;if(!data)return;
  let language='zh';try{language=new URLSearchParams(location.search).get('lang')||localStorage.getItem('pedagogy-language')||'zh';}catch{}
  const text=key=>data.ui[key]?.[language]||key;
  function render(value){
    language=['zh','en'].includes(value)?value:'zh';document.documentElement.lang=language==='zh'?'zh-CN':'en';
    document.querySelectorAll('[data-site-i18n]').forEach(el=>el.innerHTML=text(el.dataset.siteI18n));
    document.querySelectorAll('[data-site-language]').forEach(b=>{const active=b.dataset.siteLanguage===language;b.classList.toggle('active',active);b.setAttribute('aria-pressed',String(active));});
    document.querySelectorAll('[data-site-preview]').forEach(img=>img.src='assets/images/demo-preview-'+language+'.png?v='+data.version);
    document.querySelectorAll('[data-site-image]').forEach(img=>img.src='assets/images/'+img.dataset.siteImage+'-'+language+'.svg?v='+data.version);
    document.querySelectorAll('a[href]').forEach(a=>{
      const raw=a.getAttribute('href');if(!raw||raw.startsWith('http')||raw.startsWith('#'))return;
      const [target,hash]=raw.split('#'),[path,query]=target.split('?');if(!path.endsWith('.html'))return;
      const params=new URLSearchParams(query||'');params.set('lang',language);a.setAttribute('href',path+'?'+params.toString()+(hash?'#'+hash:''));
    });
    window.dispatchEvent(new CustomEvent('pedagogy:site-language',{detail:language}));
  }
  document.querySelectorAll('[data-site-language]').forEach(b=>b.addEventListener('click',()=>{
    try{localStorage.setItem('pedagogy-language',b.dataset.siteLanguage);}catch{}render(b.dataset.siteLanguage);
    try{const url=new URL(location.href);url.searchParams.set('lang',language);history.replaceState(null,'',url);}catch{}
  }));
  document.querySelectorAll('[data-copy]').forEach(button=>button.addEventListener('click',async()=>{
    const node=document.getElementById(button.dataset.copy);if(!node)return;
    try{if(!navigator.clipboard)throw new Error();await navigator.clipboard.writeText(node.innerText);button.textContent=text('copied');setTimeout(()=>button.textContent=text('copy'),1500);}
    catch{const range=document.createRange();range.selectNodeContents(node);getSelection().removeAllRanges();getSelection().addRange(range);}
  }));
  window.addEventListener('pedagogy:language',e=>render(e.detail));render(language);
})();
