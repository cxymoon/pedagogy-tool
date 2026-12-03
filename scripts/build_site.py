#!/usr/bin/env python3
"""Build the project site, offline demo, diagrams and a clean source download."""
from __future__ import annotations
from html import escape
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from pedagogy_tool.records import read, validate, summarize
from pedagogy_tool.core import llm_client as prompts
from pedagogy_tool import master_prompts


def flow_svg(record, language, method):
    """Draw a small mechanism view using only recorded roles/actions/visits."""
    font='font-family="Arial, Noto Sans CJK SC, sans-serif"'
    def box(x,y,w,h,label,sub='',selected=False):
        stroke='#8ba8cd' if selected else '#d3d9e1'
        fill='#f1f6fc' if selected else '#fff'
        color='#315c8c' if selected else '#596573'
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="{fill}" stroke="{stroke}"/><text x="{x+w/2}" y="{y+h/2-3 if sub else y+h/2+4}" text-anchor="middle" font-size="12" fill="{color}">{escape(label)}</text>'+ (f'<text x="{x+w/2}" y="{y+h/2+15}" text-anchor="middle" font-size="10" fill="#9aa4b1">{escape(sub)}</text>' if sub else '')
    if method=='master':
        roles=['学生 A','学生 B','综合解答'] if language=='zh' else ['Student A','Student B','Synthesis']
        labels=['B₃ = 27n − 26','n = 8','8 · 22 · 64 · 190']
        content='<path d="M157 112H210 M350 112H403" stroke="#c3ccd8" stroke-width="1.5"/>'
        for x,label,sub in zip([17,210,403],roles,labels):content+=box(x,83,140,59,label,sub)
    else:
        selected=[a for a in record['search']['best_action_sequence'] if a not in ('initial_self','rollout_self')]
        stats=record['search']['root_action_stats'];names={'self':'自主继续','hint':'提示','critique':'检查','socratic':'提问'} if language=='zh' else {'self':'Self','hint':'Hint','critique':'Critique','socratic':'Socratic'}
        nodes={n['node_id']:n for n in record['tree']};ys=dict(zip(['self','hint','critique','socratic'],[22,77,132,187]));edges='';boxes=''
        for a,y in ys.items():
            chosen=bool(selected and selected[0]==a)
            edges+=f'<path d="M110 115C140 115 140 {y+18} 170 {y+18}" fill="none" stroke="{"#7197c4" if chosen else "#d8dee7"}" stroke-width="1.3"/>'
            boxes+=box(170,y,100,36,names[a],str(stats[a]['visits'])+(' 次访问' if language=='zh' else ' visits'),chosen)
        previous=(270,ys[selected[0]]+18);node_id='root/'+selected[0]
        for i,a in enumerate(selected[1:3]):
            node_id+='/'+a
            if node_id not in nodes:raise ValueError('Diagram path missing from archive')
            x=320+i*125;y=ys[selected[0]];edges+=f'<path d="M{previous[0]} {previous[1]}H{x}" stroke="#7197c4" stroke-width="1.3"/>'
            boxes+=box(x,y,96,36,names[a],str(nodes[node_id]['visit_count'])+(' 次访问' if language=='zh' else ' visits'),True);previous=(x+96,y+18)
        content=edges+box(8,96,102,38,'学生初解' if language=='zh' else 'Student state')+boxes
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 230" role="img" aria-label="{method} recorded teaching flow"><g {font}>{content}</g></svg>\n'


def source_archive(destination):
    skip={'.git','.venv','.build','build','dist','output','__pycache__','.pytest_cache'}
    with zipfile.ZipFile(destination,'w',zipfile.ZIP_DEFLATED) as archive:
        for directory,subdirs,files in os.walk(ROOT):
            subdirs[:]=sorted(d for d in subdirs if d not in skip and not d.endswith('.egg-info'))
            for name in sorted(files):
                p=Path(directory)/name
                if p.is_symlink() or name.endswith(('.pyc','.zip')) or (name.startswith('.env') and name!='.env.example'):continue
                archive.write(p,Path('pedagogy-tool')/p.relative_to(ROOT))


def main():
    records=read(ROOT/'examples/curated.json')
    for record in records:validate(record)
    locales=json.loads((ROOT/'site-content/locales.json').read_text())
    locales['showcase']=json.loads((ROOT/'site-content/showcase.json').read_text())
    landing=json.loads((ROOT/'site-content/landing.json').read_text())
    challenges=json.loads((ROOT/'examples/online_challenges.json').read_text())
    if os.environ.get('PEDAGOGY_RELAY_URL'):landing['relayUrl']=os.environ['PEDAGOGY_RELAY_URL']
    for record in records:
        presentation=locales['cases'].get(record['id'])
        if not presentation or len(presentation['turns'])!=len(record['turns']):raise ValueError('Missing Chinese walkthrough: '+record['id'])
        showcase=locales['showcase']['cases'].get(record['id'])
        if showcase:
            teacher_turns=[t for t in record['turns'] if t['role'].startswith('teacher_')]
            if len(showcase['rounds'])!=len(teacher_turns):raise ValueError('Showcase round count differs from archived interventions: '+record['id'])
    demo_html=(ROOT/'web/demo.html').read_text();demo_js=(ROOT/'web/assets/app.js').read_text()
    keys=set(re.findall(r'data-i18n="([^"]+)"',demo_html))
    keys.update(k for k in re.findall(r"\bt\('([^']+)'\)",demo_js) if not k.endswith('.'))
    if keys-locales['ui'].keys():raise ValueError('Missing demo translations: '+str(sorted(keys-locales['ui'].keys())))
    site_keys=set()
    for p in (ROOT/'web').glob('*.html'):site_keys.update(re.findall(r'data-site-i18n="([^"]+)"',p.read_text()))
    if site_keys-landing['ui'].keys():raise ValueError('Missing site translations: '+str(sorted(site_keys-landing['ui'].keys())))
    build_root=ROOT/'.build';build_root.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='site-',dir=build_root) as temp:
        stage=Path(temp)/'dist';shutil.copytree(ROOT/'web',stage,ignore=shutil.ignore_patterns('README.md'))
        assets=stage/'assets';images=assets/'images';images.mkdir(exist_ok=True)
        dataset={'version':landing['version'],'records':records,'summary':summarize(records)}
        for filename,name,value in [('demo-data.js','PEDAGOGY_DATA',dataset),('translations.js','PEDAGOGY_I18N',locales),('site-content.js','PEDAGOGY_SITE',landing),('challenge-data.js','PEDAGOGY_CHALLENGES',challenges)]:
            encoded=json.dumps(value,ensure_ascii=False).replace('\u2028','\\u2028').replace('\u2029','\\u2029')
            (assets/filename).write_text('window.'+name+' = '+encoded+';\n')
        generation_prompts={
            'student':prompts.STUDENT_STEP_SYSTEM_PROMPT,'teacher':prompts.TEACHER_SYSTEM_PROMPT,
            'rollout':prompts.ROLLOUT_SYSTEM_PROMPT,'progress':prompts.PROGRESS_EVALUATOR_SYSTEM_PROMPT,
            'verifier':prompts.SOLUTION_VERIFIER_SYSTEM_PROMPT,
            'directStudent':master_prompts.DULL_STUDENT_SYSTEM,'directTeacher':master_prompts.TEACHER_EC_SYSTEM,
            'directRevision':master_prompts.SMART_STUDENT_SYSTEM,
            'actions':{'hint':'Give ONE directional clue for the current bottleneck. Do not reveal the final answer or a full derivation.',
                       'critique':'Identify ONE concrete error, unsupported assumption or risky step. Do not invent a flaw or provide the full solution.',
                       'socratic':'Ask exactly ONE targeted question about the current bottleneck or assumption. Do not answer it or reveal the final answer.'}}
        (assets/'generation-prompts.js').write_text('window.PEDAGOGY_PROMPTS = '+json.dumps(generation_prompts,ensure_ascii=False)+';\n')
        (assets/'curated.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
        for source,destination in [('README.md','user-guide.md'),('README.zh-CN.md','user-guide.zh-CN.md'),('CITATION.bib','CITATION.bib'),('docs/THIRD_PARTY.md','THIRD_PARTY.md'),('docs/online-challenges.md','online-challenges.md'),('examples/challenge_seeds.json','challenge_seeds.json')]:shutil.copyfile(ROOT/source,assets/destination)
        for language in ['zh','en']:
            for method,id_prefix in [('master','master-3f767'),('edumcts','edu-b327')]:
                record=next(r for r in records if r['id'].startswith(id_prefix))
                (images/f'{method}-flow-{language}.svg').write_text(flow_svg(record,language,method))
        # Content-version scripts/styles so a returning visitor cannot mix the
        # new studio HTML with a cached older app or translation bundle.
        for page in stage.glob('*.html'):
            def version_asset(match):
                attribute,path=match.group(1),match.group(2)
                token=hashlib.sha256((stage/path).read_bytes()).hexdigest()[:12]
                return f'{attribute}="{path}?v={token}"'
            page.write_text(re.sub(r'(src|href)="(assets/[^"?]+\.(?:js|css))"',version_asset,page.read_text()))
        download=assets/'downloads';download.mkdir(exist_ok=True);source_archive(download/'pedagogy-tool-source.zip')
        # Publish only a complete, validated build. Keep the old output until this point.
        destination=ROOT/'dist';backup=build_root/'previous-dist'
        if backup.exists():shutil.rmtree(backup)
        if destination.exists():destination.rename(backup)
        try:stage.rename(destination)
        except BaseException:
            if backup.exists():backup.rename(destination)
            raise
        if backup.exists():shutil.rmtree(backup)
    print(f'Built project site, docs, demo and source archive ({len(records)} example records).')

if __name__=='__main__':main()
