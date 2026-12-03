# 在线 EduMCTS 测试候选题

从最终保留的 1,080 条合成数据中筛出 6 道题，用于测试在线树增强。优先考虑需要多步推导、全局约束或上下界证明的题目，同时要求原教学搜索至少有 85% 的 rollout 通过终局验证、至少包含两次教师介入。原始难度字段全部是 `hard`，因此按实际数学结构复筛，没有用该字段给题目排序。

建议顺序：**正四面体 → 正项递推 → 非均匀半球重心**。高次对称式适合观察换元与唯一性检查；最后两题适合进一步检查完整证明。

| ID | 题目 | EduMCTS | 纯自推搜索 | 复核答案 |
|---|---|---:|---:|---|
| 1723 | [正四面体中的直角点](https://cxymoon.github.io/pedagogy-tool/live.html?mode=tree&challenge=tetrahedron&profile=original) | 20/20 | 4/20 | $\frac{\sqrt6}{6}$ |
| 1444 | [所有项均为正的递推数列](https://cxymoon.github.io/pedagogy-tool/live.html?mode=tree&challenge=positive-recurrence&profile=original) | 20/20 | 19/20 | $\frac{-q+\sqrt{q^2+4p}}2$ |
| 772 | [高次对称式的降阶与唯一性](https://cxymoon.github.io/pedagogy-tool/live.html?mode=tree&challenge=symmetric-powers&profile=original) | 20/20 | 20/20 | $3$ |
| 1629 | [非均匀密度半球的重心](https://cxymoon.github.io/pedagogy-tool/live.html?mode=tree&challenge=weighted-hemisphere&profile=original) | 20/20 | 20/20 | $(0,0,\tfrac25R)$ |
| 1324 | [平面点集平分线的最小数量](https://cxymoon.github.io/pedagogy-tool/live.html?mode=tree&challenge=halving-lines&profile=original) | 17/20 | 0/20 | $n$ |
| 1388 | [双循环赛保证晋级的胜场数](https://cxymoon.github.io/pedagogy-tool/live.html?mode=tree&challenge=guaranteed-qualification&profile=original) | 17/20 | 7/20 | $23$ |

表中数字是**原构建过程中，同一棵自适应搜索树内通过模型终局验证的 rollout 数**。这些 rollout 共享树状态，不是 20 次独立重跑，也不是本次在线实测。对照来自同一题目的 `search_only` 搜索，两个实验使用同一模型 `qwen3-235b-a22b-instruct-2507`、20 轮搜索和最大深度 10。候选集按历史表现选取，适合展示和调试，不用于估计总体性能。

## 如何测试

1. 打开表内题目链接，或在在线工作台的候选题下拉框中选择。
2. 可选择原始英文或中文题面，点击“载入此题”。加载只填入题目、复核参考与预算，并选择树增强；不会请求模型。
3. 填写自己的 API URL、Key 和模型名，点击“开始增强”，重新生成教师—学生交互。历史答案和轨迹不会作为学生前缀载入。
4. 快速配置为 8 轮、深度 4；原轮数与深度配置为 20 轮、深度 10。两者默认单次输出上限均为 2,048 tokens，可在高级设置调整。
5. 默认参考答案只进入树增强的过程评价与终局验证请求，不进入教师或学生生成请求。也可取消参考答案，观察无参考评价。
6. 查看选中轨迹并导出 JSON。除终局答案外，检查教师是否指出真实问题、学生是否落实反馈，以及关键证明是否完成。

在线模型、输出长度与浏览器实现可能和原构建不同；本候选集尚未通过新的真实 API 实测。历史高通过率用于选题，不代表新调用必然成功。

## 题目与检查要点

### 1723 · 正四面体中的直角点

棱长为 $1$ 的正四面体 $ABCD$ 中，$G$ 是底面 $ABC$ 的重心。点 $M$ 在线段 $DG$ 上，且 $\angle AMB=90^\circ$。求 $DM$。

**值得观察：**需要正确定位顶点、参数化轴线上点，并把直角条件转为内积约束。

**复核参考：** DM=\sqrt6/6. With G=(0,0,0), choose A=(1/\sqrt3,0,0), B=(-1/(2\sqrt3),1/2,0), D=(0,0,\sqrt{2/3}), and M=(0,0,h). Then MA dot MB=h^2-1/6=0. As M lies on DG, h=1/\sqrt6, so DM=\sqrt{2/3}-1/\sqrt6=1/\sqrt6. A complete solution must distinguish GM from DM.

**历史选中动作：** `initial_self → critique → hint → rollout_self`。

### 1444 · 所有项均为正的递推数列

设 $p,q>0$。正数列满足 $a_0=1$，且对所有整数 $n\ge0$，有 $a_{n+2}=pa_n-qa_{n+1}$。求 $a_1$ 的全部可能值。

**值得观察：**求出特征根还不够，必须利用“对所有 n 均为正”证明初值的唯一性。

**复核参考：** The only value is a1=(-q+sqrt(q^2+4p))/2. Let r+>0>r- solve r^2+qr-p=0. Since r++r-=-q<0, |r-|>r+. Every solution is an=A r+^n+B r-^n, A+B=1. If B is nonzero the negative-root term dominates and changes sign with parity, forcing negative terms eventually. Thus B=0, A=1. Conversely an=r+^n is positive for every n. Both necessity and sufficiency are required.

**历史选中动作：** `initial_self → critique → critique → rollout_self`。

题面明确递推从 $n=0$ 开始，与原搜索采用的解释一致。原文只写 $n\in\mathbf N$；原文与明确后的题面都保存在候选 JSON 中。

### 772 · 高次对称式的降阶与唯一性

已知 $x>0$，且 $x^{10}+x^5+x^{-5}+x^{-10}=15250$。求 $x+x^{-1}$。

**值得观察：**需要两层换元、筛掉不合法的二次根，并证明目标量的唯一性。

**复核参考：** Let y=x^5+x^-5>=2. Then y^2+y-15252=0, so y=123 rather than -124. For t=x+x^-1>=2, y=t^5-5t^3+5t. This equals 123 at t=3. Its derivative is 5(t^4-3t^2+1)>0 for t>=2, so the admissible t is uniquely 3. It is not enough merely to guess t=3.

**历史选中动作：** `initial_self → critique → hint → rollout_self`。

### 1629 · 非均匀密度半球的重心

实体上半球为 $x^2+y^2+z^2\le R^2,\ z\ge0$，其中 $R>0$。体密度与点到原点的距离成正比，即 $\rho=k\sqrt{x^2+y^2+z^2}$，$k>0$。求重心坐标。

**值得观察：**必须同时处理球坐标 Jacobian、随半径变化的密度，以及质量与一阶矩。

**复核参考：** The centroid is (0,0,2R/5). By symmetry xbar=ybar=0. In spherical coordinates rho=kr and dV=r^2 sin(theta) dr dtheta dphi for 0<=r<=R, 0<=theta<=pi/2, 0<=phi<=2pi. Total mass M=k*pi*R^4/2. The first moment integral of z*rho is k*pi*R^5/5. Their ratio is 2R/5. Using the uniform-solid-hemisphere value 3R/8 ignores the given nonuniform density.

**历史选中动作：** `initial_self → socratic → socratic → rollout_self`。

### 1324 · 平面点集平分线的最小数量

平面上有 $2n$ 个点（$n\ge1$），任意三点不共线。若经过其中恰好两点的一条直线两侧各有 $n-1$ 个点，就称其为平分线。这样的点集最少可以有多少条平分线？请证明下界并给出达到下界的配置。

**值得观察：**需要同时证明任意配置的下界，并构造恰好达到下界的配置。

**复核参考：** The minimum is n. For each fixed point P, rotate an oriented line through P by pi, starting away from all other points. The difference between the counts on its two sides is odd and reverses sign. Since no three points are collinear, crossings occur one point at a time, changing this difference by 2. At a transition between +1 and -1 the line passes through another point Q and leaves n-1 points on each side. Thus every point is incident to a halving line. Each such line has exactly two points, giving at least n lines. For n=1 the line through the two points attains the bound. For n>=2 a convex 2n-gon has exactly n halving lines, joining pairs of cyclically opposite vertices. A complete solution must prove the general lower bound, not merely count the convex example.

**历史选中动作：** `initial_self → hint → socratic → self`。

**原轨迹复核说明：** The archived selected response states the correct result but its general lower-bound argument is vague. The reference above supplies a concrete rotation proof; archived acceptance counts are not treated as a proof-quality guarantee.

### 1388 · 双循环赛保证晋级的胜场数

16 支篮球队进行双循环赛，每两队交手两次，每场一胜一负。按胜场排名，前 8 名晋级；胜场相同则抽签决定名次。一支队伍至少赢多少场，才能保证晋级？

**值得观察：**必须考虑最不利的同分抽签，证明足够的胜场数，并构造少一胜仍可能出局的局面。

**复核参考：** The threshold is 23 wins. Any set of nine teams can obtain at most 9*8=72 wins internally and 9*7*2=126 wins against the other seven teams, for a total of 198=9*22. Hence nine teams cannot all reach 23 wins, so 23 guarantees a top-eight position. To show 22 does not suffice, choose nine teams that beat the other seven in both games; within those nine, split each pair of games one win each. Each has 14+8=22 wins, so one can be eliminated by the tie draw. Both the upper-bound argument and this feasible construction are required.

**历史选中动作：** `initial_self → critique → socratic → hint`。

**原轨迹复核说明：** The archived response reaches 23 but only asserts the 22-win tie is possible. The reviewed reference includes an explicit schedule construction.

## 来源与复现

- 原教学搜索：`output/run_1800_r20_d10/raw_search_results.json`。
- 纯自推对照：`output/ablation/search_only_1080_r20_d10/raw_search_results.json`。
- 保留集成员关系：`ablation/data/edumcts_retained_1080.manifest.json`。
- [候选数据](https://github.com/cxymoon/pedagogy-tool/blob/main/examples/online_challenges.json)：原始题面、中英文题面、复核参考、原始统计、来源哈希。
- [CLI 输入](https://github.com/cxymoon/pedagogy-tool/blob/main/examples/challenge_seeds.json)：仅题目与复核参考。
- [逐题原始记录](https://github.com/cxymoon/pedagogy-tool/blob/main/examples/challenge_evidence/)：教学搜索与纯自推原记录，保留原始文本；网页加载器不读取这些历史轨迹。
- 原工作区中运行 `python scripts/curate_challenges.py --workspace /path/to/edumcts_clean` 可重新打包；普通网站构建只需要仓库中的 JSON。

参考解答经过数学推导复核，不是新的人工逐 rollout 标注。两道证明挑战题的历史选中轨迹存在论证省略，已在上方说明，并在新参考中补全必要步骤。
