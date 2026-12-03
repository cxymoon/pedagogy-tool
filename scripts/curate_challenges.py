#!/usr/bin/env python3
"""Package selected retained questions, archived counts and reviewed references.

Requires the original workspace only when re-curating. Website builds use the
bundled JSON. Does not call a model or import any historical solution into prompts.
"""
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
MODEL='qwen3-235b-a22b-instruct-2507'
SPECS=[
 {'source_id':1723,'id':'tetrahedron','title':{'zh':'正四面体中的直角点','en':'A right-angle point in a tetrahedron'},'topic':{'zh':'空间几何','en':'Solid geometry'},'tier':'recommended',
  'why':{'zh':'需要正确定位顶点、参数化轴线上点，并把直角条件转为内积约束。','en':'Locate the apex, parametrize an axial point and translate a right angle into a dot-product constraint.'},
  'problem_zh':r'棱长为 $1$ 的正四面体 $ABCD$ 中，$G$ 是底面 $ABC$ 的重心。点 $M$ 在线段 $DG$ 上，且 $\angle AMB=90^\circ$。求 $DM$。',
  'answer':r'\frac{\sqrt6}{6}',
  'reference':r'DM=\sqrt6/6. With G=(0,0,0), choose A=(1/\sqrt3,0,0), B=(-1/(2\sqrt3),1/2,0), D=(0,0,\sqrt{2/3}), and M=(0,0,h). Then MA dot MB=h^2-1/6=0. As M lies on DG, h=1/\sqrt6, so DM=\sqrt{2/3}-1/\sqrt6=1/\sqrt6. A complete solution must distinguish GM from DM.'},
 {'source_id':1444,'id':'positive-recurrence','title':{'zh':'所有项均为正的递推数列','en':'A recurrence positive at every index'},'topic':{'zh':'数列与全局约束','en':'Recurrences and global constraints'},'tier':'recommended',
  'why':{'zh':'求出特征根还不够，必须利用“对所有 n 均为正”证明初值的唯一性。','en':'Finding characteristic roots is insufficient: positivity at every index must force a unique initial value.'},
  'problem_zh':r'设 $p,q>0$。正数列满足 $a_0=1$，且对所有整数 $n\ge0$，有 $a_{n+2}=pa_n-qa_{n+1}$。求 $a_1$ 的全部可能值。',
  'answer':r'\frac{-q+\sqrt{q^2+4p}}2',
  'reference':r'The only value is a1=(-q+sqrt(q^2+4p))/2. Let r+>0>r- solve r^2+qr-p=0. Since r++r-=-q<0, |r-|>r+. Every solution is an=A r+^n+B r-^n, A+B=1. If B is nonzero the negative-root term dominates and changes sign with parity, forcing negative terms eventually. Thus B=0, A=1. Conversely an=r+^n is positive for every n. Both necessity and sufficiency are required.',
  'normalization':'The recurrence index is explicitly n>=0, matching the interpretation in the archived construction.'},
 {'source_id':772,'id':'symmetric-powers','title':{'zh':'高次对称式的降阶与唯一性','en':'Reducing a symmetric high-degree expression'},'topic':{'zh':'代数换元','en':'Algebraic substitutions'},'tier':'recommended',
  'why':{'zh':'需要两层换元、筛掉不合法的二次根，并证明目标量的唯一性。','en':'Use two substitutions, reject an infeasible quadratic root and establish uniqueness of the target quantity.'},
  'problem_zh':r'已知 $x>0$，且 $x^{10}+x^5+x^{-5}+x^{-10}=15250$。求 $x+x^{-1}$。',
  'answer':'3',
  'reference':r'Let y=x^5+x^-5>=2. Then y^2+y-15252=0, so y=123 rather than -124. For t=x+x^-1>=2, y=t^5-5t^3+5t. This equals 123 at t=3. Its derivative is 5(t^4-3t^2+1)>0 for t>=2, so the admissible t is uniquely 3. It is not enough merely to guess t=3.'},
 {'source_id':1629,'id':'weighted-hemisphere','title':{'zh':'非均匀密度半球的重心','en':'The centroid of a nonuniform hemisphere'},'topic':{'zh':'多重积分','en':'Multivariable integration'},'tier':'recommended',
  'why':{'zh':'必须同时处理球坐标 Jacobian、随半径变化的密度，以及质量与一阶矩。','en':'Combine the spherical Jacobian, radial density, total mass and first moment.'},
  'problem_zh':r'实体上半球为 $x^2+y^2+z^2\le R^2,\ z\ge0$，其中 $R>0$。体密度与点到原点的距离成正比，即 $\rho=k\sqrt{x^2+y^2+z^2}$，$k>0$。求重心坐标。',
  'answer':r'(0,0,\tfrac25R)',
  'reference':r'The centroid is (0,0,2R/5). By symmetry xbar=ybar=0. In spherical coordinates rho=kr and dV=r^2 sin(theta) dr dtheta dphi for 0<=r<=R, 0<=theta<=pi/2, 0<=phi<=2pi. Total mass M=k*pi*R^4/2. The first moment integral of z*rho is k*pi*R^5/5. Their ratio is 2R/5. Using the uniform-solid-hemisphere value 3R/8 ignores the given nonuniform density.'},
 {'source_id':1324,'id':'halving-lines','title':{'zh':'平面点集平分线的最小数量','en':'The minimum number of halving lines'},'topic':{'zh':'离散几何证明','en':'Discrete geometry proof'},'tier':'stretch',
  'why':{'zh':'需要同时证明任意配置的下界，并构造恰好达到下界的配置。','en':'Prove a lower bound for every configuration and construct one attaining it.'},
  'problem_zh':r'平面上有 $2n$ 个点（$n\ge1$），任意三点不共线。若经过其中恰好两点的一条直线两侧各有 $n-1$ 个点，就称其为平分线。这样的点集最少可以有多少条平分线？请证明下界并给出达到下界的配置。',
  'answer':'n',
  'reference':r'The minimum is n. For each fixed point P, rotate an oriented line through P by pi, starting away from all other points. The difference between the counts on its two sides is odd and reverses sign. Since no three points are collinear, crossings occur one point at a time, changing this difference by 2. At a transition between +1 and -1 the line passes through another point Q and leaves n-1 points on each side. Thus every point is incident to a halving line. Each such line has exactly two points, giving at least n lines. For n=1 the line through the two points attains the bound. For n>=2 a convex 2n-gon has exactly n halving lines, joining pairs of cyclically opposite vertices. A complete solution must prove the general lower bound, not merely count the convex example.',
  'review_note':'The archived selected response states the correct result but its general lower-bound argument is vague. The reference above supplies a concrete rotation proof; archived acceptance counts are not treated as a proof-quality guarantee.'},
 {'source_id':1388,'id':'guaranteed-qualification','title':{'zh':'双循环赛保证晋级的胜场数','en':'Wins that guarantee qualification'},'topic':{'zh':'极值组合与构造','en':'Extremal counting and construction'},'tier':'stretch',
  'why':{'zh':'必须考虑最不利的同分抽签，证明足够的胜场数，并构造少一胜仍可能出局的局面。','en':'Handle adverse tie-breaking, prove sufficiency and construct a failure case with one fewer win.'},
  'problem_zh':r'16 支篮球队进行双循环赛，每两队交手两次，每场一胜一负。按胜场排名，前 8 名晋级；胜场相同则抽签决定名次。一支队伍至少赢多少场，才能保证晋级？',
  'answer':'23',
  'reference':r'The threshold is 23 wins. Any set of nine teams can obtain at most 9*8=72 wins internally and 9*7*2=126 wins against the other seven teams, for a total of 198=9*22. Hence nine teams cannot all reach 23 wins, so 23 guarantees a top-eight position. To show 22 does not suffice, choose nine teams that beat the other seven in both games; within those nine, split each pair of games one win each. Each has 14+8=22 wins, so one can be eliminated by the tie draw. Both the upper-bound argument and this feasible construction are required.',
  'review_note':'The archived response reaches 23 but only asserts the 22-win tie is possible. The reviewed reference includes an explicit schedule construction.'}
]


def canonical(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def write(path,value):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--workspace',type=Path,default=ROOT.parent);a=ap.parse_args();w=a.workspace
 original_path=w/'output/run_1800_r20_d10/raw_search_results.json';control_path=w/'output/ablation/search_only_1080_r20_d10/raw_search_results.json'
 original=json.loads(original_path.read_text());control=json.loads(control_path.read_text());retained=json.loads((w/'ablation/data/edumcts_retained_1080.manifest.json').read_text());members={str(i) for i in retained['original_problem_ids']}
 by_id={str(r['problem_id']):(i,r) for i,r in enumerate(original)};by_problem={r['problem']:(i,r) for i,r in enumerate(control)}
 source_hashes={str(p.relative_to(w)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [original_path,control_path]}
 cases=[]
 for spec in SPECS:
  item=dict(spec);sid=str(item['source_id']);assert sid in members
  index,r=by_id[sid];ci,c=by_problem[r['problem']]
  assert r['best_reward']==1 and r['correct_rate']>=.85 and r['total_rollouts']==20 and r['teacher_turns']>=2
  evidence={'source_run_sha256':source_hashes,'edu_source_index':index,'self_source_index':ci,'edu_record':r,'self_record':c}
  evpath=ROOT/'examples/challenge_evidence'/f'{sid}.json';write(evpath,evidence)
  item['problem_original']=r['problem'];item['problem']=r['problem']
  if sid=='1444':item['problem']=item['problem'].replace(r'(n \in \mathbf{N})',r'(n=0,1,2,\ldots)')
  item['historical']={'model':MODEL,'rollouts':20,'max_depth':10,'edu_verified_rollouts':round(20*r['correct_rate']),'edu_rollout_rate':r['correct_rate'],'self_verified_rollouts':round(20*c['correct_rate']),'self_rollout_rate':c['correct_rate'],'teacher_turns':r['teacher_turns'],'selected_actions':r['best_action_sequence'],'metric':'Model-verifier accepted rollouts in one archived adaptive search, not independent search runs.'}
  item['source']={'retained_original_problem_id':int(sid),'retained_in_1080':True,'evidence':str(evpath.relative_to(ROOT)),'evidence_sha256':hashlib.sha256(evpath.read_bytes()).hexdigest(),'edu_record_sha256':hashlib.sha256(canonical(r)).hexdigest(),'self_record_sha256':hashlib.sha256(canonical(c)).hexdigest()}
  item['profiles']={'quick':{'rollouts':8,'depth':4,'max_tokens':2048},'original':{'rollouts':20,'depth':10,'max_tokens':2048}}
  cases.append(item)
 data={'version':'1','selection_date':'2026-12-03','population':'1080 retained EduMCTS synthetic examples from the 1800-question construction run','selection':'Archived EduMCTS acceptance >=85%, 20 rollouts, >=2 teaching turns, followed by mathematical-structure and reference review. All source difficulty labels are hard and were not used to rank questions.','source_hashes':source_hashes,'records':cases}
 write(ROOT/'examples/online_challenges.json',data)
 write(ROOT/'examples/challenge_seeds.json',[{'problem':c['problem'],'reference':c['reference']} for c in cases])
 print('Packaged',len(cases),'reviewed questions; no model calls.')
 for c in cases:print(c['id'],c['historical']['edu_verified_rollouts'],'/20; self',c['historical']['self_verified_rollouts'],'/20')
if __name__=='__main__':main()
