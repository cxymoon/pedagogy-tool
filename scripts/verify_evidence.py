#!/usr/bin/env python3
"""Check exact turn text, evidence hashes, selected paths and replay totals."""
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from pedagogy_tool.records import read,validate

def verify():
    records=read(ROOT/'examples/curated.json');files=set();node_count=0
    for r in records:
        validate(r);originals=[]
        for ref in r['provenance']['sources']:
            path=ROOT/ref['path'];raw=path.read_bytes()
            assert hashlib.sha256(raw).hexdigest()==ref['sha256'],f'Changed evidence: {path}'
            files.add(str(path));originals.append(json.loads(raw))
        if r['method']=='master':
            assert [t['content'] for t in r['turns']]==[v['result'] for v in originals],r['id']+' MASTER text mismatch'
            continue
        assert r['turns']==originals[0]['result']['best_trajectory'],r['id']+' text mismatch'
        assert r['tree']==originals[1]['nodes'],r['id']+' tree mismatch'
        assert r['events']==originals[2],r['id']+' event mismatch'
        nodes={n['node_id']:n for n in r['tree']};node_count+=len(nodes);path='root'
        for action in r['search']['best_action_sequence']:
            if action not in ('initial_self','rollout_self'):
                path+='/'+action;assert path in nodes,'Exported path missing from tree'
        history=nodes[path]['history']
        assert r['turns'][:len(history)]==history,'Trajectory does not descend from selected node'
        backups=sorted([e for e in r['events'] if e['kind']=='backup'],key=lambda e:e['rollout'])
        n=r['search']['total_rollouts'];assert len(backups)==n
        assert [e['rollout'] for e in backups]==list(range(n))
        assert sum(e['reward']>0 for e in backups)==round(r['search']['correct_rate']*n)
        totals={k:[0,0.] for k in nodes}
        for e in backups:
            node=nodes[e['node_id']]
            while node:
                acc=totals[node['node_id']];acc[0]+=1;acc[1]+=e['search_return'];node=nodes.get(node['parent_id'])
        for key,node in nodes.items():
            v,total=totals[key];assert v==node['visit_count'],(r['id'],key,'visits')
            assert abs(total-node['q_value']*v)<1e-8,(r['id'],key,'Q')
        for action,stats in r['search']['root_action_stats'].items():
            child=nodes['root/'+action]
            assert stats['visits']==child['visit_count'] and abs(stats['q_value']-child['q_value'])<1e-8
    print(f'Verified {len(records)} records, {node_count} nodes, {len(files)} evidence files: hashes, exact text, paths, backup counts and returns.')
if __name__=='__main__':verify()
