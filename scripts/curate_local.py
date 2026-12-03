#!/usr/bin/env python3
"""Re-extract the explicitly selected historical examples. No model calls."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pedagogy_tool.records import normalize, write, validate

EDU = [
    ("671eae", "A proof needs its missing condition", "Algebra", "Hint → critique → Socratic question", "Counting invertible matrices is only the first step. The selected dialogue makes the student establish surjectivity before using the determinant map.", "(9−1)(9−3)=48; diag(1,1), diag(1,2) prove surjectivity; the kernel has 48/2=24 elements."),
    ("b32709", "Teach the changing structure", "Recurrences", "Socratic question → two hints", "A question redirects attention from the number of bushes to the changing number of gaps. Two local hints help turn this structural insight into a recurrence.", "Bₖ₊₁=3Bₖ−2; starting from 8 gives 8, 22, 64, 190."),
    ("94f6b", "Make the integer constraint explicit", "Number theory", "Hint → critique", "A global counting identity narrows the problem; a critique then asks which repeated sum actually satisfies the integer constraint.", "4T=182+x with x∈{44,45,46,47}; only x=46 works, giving T=57 and entries 10,11,11,12,13."),
    ("1839", "From one solution to a complete argument", "Diophantine equations", "Socratic question → hint", "The student is asked to find feasible integer solutions, then to check whether any other solution satisfies the twenty-problem limit.", "8x−5y=13 implies x=1+5k,y=−1+8k. Nonnegativity and x+y≤20 leave k=1: 6 correct, 7 incorrect, 13 attempted."),
    ("a0647", "Work backward before moving forward", "Sequences", "Two directional hints", "Two short hints prompt the inverse operation at consecutive steps; the student then completes the requested forward calculation.", "a₃=2014 gives a₂=1004 and a₁=499; a₄=4034,a₅=8074,a₆=16154."),
]
MASTER = [
    ("b32709", "Reason together, then synthesize", "Recurrences", "Peer debate", "Two student perspectives develop the recurrence; a final synthesis checks the initial value by replaying all three hours."),
    ("a0647", "A second route to the same answer", "Sequences", "Teacher-guided revision", "The teacher discusses forward and backward reasoning. The revised response makes the inverse steps explicit."),
    ("d24a", "Connect the equation to the story", "Ratios", "Teacher-guided revision", "A complete coin-value calculation is revisited through a ratio parameterization and checked against the original conditions."),
]


def main():
    ap = argparse.ArgumentParser();ap.add_argument("--workspace", type=Path, default=ROOT.parent);args=ap.parse_args()
    w=args.workspace;b=w/'rebuttal/E2/runs/openrouter_20261107';e=w/'rebuttal/E3/openrouter_20261107_edu'
    evidence=ROOT/'examples/evidence';evidence.mkdir(parents=True,exist_ok=True)
    records=[];manifest=[];edu_by_prefix={}
    def capture(path):
        raw=path.read_bytes();name=hashlib.sha256(raw).hexdigest()+'.json';(evidence/name).write_bytes(raw)
        value={'path':'examples/evidence/'+name,'sha256':hashlib.sha256(raw).hexdigest(),'source':str(path.relative_to(w))}
        manifest.append(value);return value
    for prefix,title,topic,feature,note,check in EDU:
        f=next((b/'edu/results').glob(prefix+'*.json'));raw=json.loads(f.read_text());d=raw['result'];r=normalize(raw)
        r.update(id='edu-'+f.stem[:12],title=title,topic=topic,feature=feature,editorial=note)
        treefile=e/'trees'/f.name;r['tree']=json.loads(treefile.read_text())['nodes']
        # Include the persisted transition and backup events, in recorded timestamp order.
        events=[]
        for p in (e/'events'/f.stem).glob('*.json'):
            v=json.loads(p.read_text())
            if v.get('kind') in ('transition','backup'):
                events.append({k:v[k] for k in ('kind','time_ns','node_id','parent_id','rollout','action','reward','correct_count','mean_progress','search_return','evaluation') if k in v})
        r['events']=sorted(events,key=lambda x:x['time_ns'])
        evfile=evidence/(f.stem+'-events.json');write(evfile,r['events'])
        refs=[capture(f),capture(treefile)]
        refs.append({'path':str(evfile.relative_to(ROOT)),'sha256':hashlib.sha256(evfile.read_bytes()).hexdigest(),'source':str((e/'events'/f.stem).relative_to(w))+' (transition/backup projection)'})
        manifest.append(refs[-1])
        r['provenance']={'origin':'archived recorded EduMCTS search','recorded_run':'openrouter_20261107','source_id':f.stem,'sources':refs,'selection':'Curated: complete selected trajectory, teaching turns, high recorded search success; not a random sample.', 'verification':'Archived terminal model verifier + independent arithmetic/structural case check','case_check':check,'tree_kind':'complete persisted tree snapshot','text_policy':'Original turn text; titles and annotations are editorial.'}
        validate(r);records.append(r);edu_by_prefix[prefix]=d
    seeds=json.loads((b/'master/seeds_aligned.json').read_text())
    for prefix,title,topic,feature,note in MASTER:
        if prefix in edu_by_prefix:d=edu_by_prefix[prefix]
        else:d=json.loads(next((b/'edu/results').glob(prefix+'*.json')).read_text())['result']
        seed=next(s for s in seeds if s['sample']['input']==d['problem']);ops=sorted((b/'master/operations'/seed['id']).glob('*.json'));labels=['Dull Student','Teacher Guidance','Smart Student - Corrected'] if seed['scene']=='error_correction' else ['Student A','Student B','Student C - Final']
        turns=[];refs=[]
        for f,label in zip(ops,labels):
            turns.append({'role':'teacher_guidance' if label=='Teacher Guidance' else 'student','label':label,'content':json.loads(f.read_text())['result'],'source':'archived_operation'})
            refs.append(capture(f))
        r=dict(schema='pedagogy.trajectory/v1',id='master-'+seed['id'][:12],method='master',problem=d['problem'],reference=seed['sample']['output'],turns=turns,tree=[],events=[],search={},title=title,topic=topic,feature=feature,scene=seed['scene'],editorial=note)
        r['provenance']={'origin':'archived MASTER reproduction, individual call outputs','recorded_run':'openrouter_20261107','source_id':seed['id'],'sources':refs,'selection':'Curated complete final responses; preceding calls may contain an unfinished draft. No corpus-level success rate is available.','verification':'Final mathematical result checked against the problem; no recorded terminal model verifier.','reference_visible_to_final_student':True,'case_check': 'For the recurrence and sequence examples, checks match their EduMCTS counterpart. For coins: 174+116=290; 116/4×2=174/3=58; 174+2×116=406.', 'text_policy':'Original per-call text, before historical 2,500-character training-output clipping; no completions added.'}
        validate(r);records.append(r)
    write(ROOT/'examples/curated.json',records)
    write(ROOT/'examples/source-manifest.json',{'selection_date':'2026-12-03','scope':'8 hand-picked educational examples, not a benchmark','records':[{'id':r['id'],'method':r['method'],'source_id':r['provenance']['source_id']} for r in records],'files':manifest})
    print('Saved',len(records),'curated records.')
if __name__=='__main__':main()
