# Archive and implementation provenance

The demonstration contains **8 curated records**: 5 EduMCTS searches and 3 MASTER dialogues. It illustrates mechanisms rather than estimating generalization performance or comparing model rankings.

## EduMCTS records

The sources are local recorded runs:

- `rebuttal/E2/runs/openrouter_20261107/edu/results/<problem-id>.json`
- `rebuttal/E3/openrouter_20261107_edu/trees/<problem-id>.json`
- Transition and backup event projections from `rebuttal/E3/openrouter_20261107_edu/events/<problem-id>/`

Each included search has a successful exported trajectory, explicit teaching turns, no truncated selected turns, and a recorded successful-rollout proportion of 0.90 or 1.00. The gallery deliberately selects these favorable, interpretable examples. These proportions use the archived model verifier; repeated rollouts may reuse an already verified terminal state. They are neither fresh independent success trials nor a held-out benchmark score.

The saved trees contain 97 nodes across the five records. Their histories, transition evaluations, visit counts and Q values are archived values. SVG node positions are computed solely for display. The tree view shows the authoritative saved snapshot and marks the final selected path. Backup events remain available in native exports. No unrecorded selection timestamps or teacher intentions are reconstructed.

The main matrix-group example has **18/20** successful recorded rollouts. Its exported sequence is hint → critique → Socratic question. The question is answered with 48 and 24. The other selected examples concern bush-growth recurrences, repeated four-sums, feasible integer solutions, and backward sequence reasoning.

Final mathematical outcomes were checked case by case using short arithmetic/structural arguments stored in `provenance.case_check`. This is not a certification of every intermediate sentence or every teacher action. The demo presents the generated text unchanged, with separate editorial titles and annotations.

## MASTER records

The sources are the local reproduction's `operations/<problem-id>/000*_master_generation.json` files under `rebuttal/E2/runs/openrouter_20261107/master/`. They contain individual LLM call outputs before the legacy 2,500-character combined training-output clip. Speaker roles are assigned from the recorded scenario order. Some early drafts end mid-derivation because of the old token cap; they are shown verbatim. Selected final responses are complete.

The three cases show one peer debate and two teacher-guided revisions. Their final numerical outcomes were checked. They have no archived terminal-verifier outcome or comparable search-rollout metric; none is invented. The reproduction supplies the standard answer to the final student, and that fact is included in the evidence metadata.

The analogy scene is supported in the new generator but is not represented by a curated case. The old archive's retrieval frequently selected the same problem. The new generator requires an explicitly supplied distinct analogy.

## Source checks

`examples/evidence/` bundles the original selected result/tree/call-output files and the event projection. `provenance.sources` points to their SHA-256 hashes. `scripts/verify_evidence.py` checks hashes, exact text preservation, selected-path presence, final node/root statistics, and replayed backup totals. Example download files expose the record-level lineage, without the original archive's HTTP headers, endpoints, or credentials.

`examples/source-manifest.json` contains the explicit chosen source IDs. `scripts/curate_local.py` documents all case titles, selection conditions, and arithmetic checks. It does not call a model.

## Bundled engine

`pedagogy_tool/core/{mcts,llm_client,harvester,config}.py` are adapted from the workspace's current implementation. `docs/core-sources.json` records the source-file hashes. Imports are package-relative; provider credentials are removed, and API configuration comes from environment variables. Search selection, simulation, progress evaluation and harvesting logic are retained. `generate.py` adds snapshots and recording hooks without changing UCT decisions.

The current local engine uses maximum student-tree depth 10 and 20 rollouts by default, with return `correctness + 0.25 × mean normalized transition progress`. Its local process rating is raw −2…+2, normalized to −1…+1. Final path selection follows visits, then Q, with the implementation's successful-node fallback. This toolkit describes that concrete implementation; it does not silently substitute a different historical paper configuration.

MASTER prompts were extracted from the local `baselines/generate_master.py`. New generation retains scenario structure and reference-aware supervision, uses 1,600 tokens per call instead of the archive's 800, and removes global output clipping. No claim of bit-for-bit reproduction of original paper runs is made.

## Step-by-step interface (v0.3)

The page now advances only on **Next step**. Each stage corresponds to an input, saved student/teacher turn, root-action comparison, result check, or exportable record. The brief processing indicator is a UI transition; no model API call is made by this static demo. Chinese walkthroughs in `site-content/locales.json` summarize the original English turns; source responses remain expandable and all training exports retain the original text.

The tree tab uses the full saved snapshot and highlights the selected path. Its node histories, visits, Q values and progress evaluations are recorded values. Geometry is for display. The root statistics are available in a collapsed table.

The page links MASTER to `https://arxiv.org/abs/2506.02689`. `dist/assets/papers/edumcts.pdf` is copied from the workspace's `21005_EduMCTS_Improving_Large_.pdf`, whose title is *EduMCTS: Improving Large Language Model Reasoning through Adaptive Pedagogical Interaction*. It is the existing manuscript, not a newly produced revision.

## Browser workspace (v0.5)

The public interface presents direct and tree augmentation under one Teaching Data Augmentation workflow. Archived method ids and exact original responses are preserved. New browser runs use `browser-pedagogy/v1`, with API-returned messages, actual search events, model-verification basis and non-retained status for rejected completions. Browser workspace QA uses separate fixtures and is not added to the archived gallery. The EduMCTS webpage was identified from the official OpenReview search response: submission 21005, forum `lwoSRI7U8V`, exact title and venue `ICLR.cc/2027/Conference/Submission`.

## Teaching-first studio (v0.6)

`site-content/showcase.json` contains editorial presentation annotations for the existing five tree cases, not additional generated training responses. The studio derives teaching pairs, selected node ids and displayed progress scores from the original archived records. The default case is `edu-671eaef0db5f`, whose second exchange addresses the determinant map's surjectivity. Stage progress is walkthrough progress; miniature-map highlights do not simulate new rollouts or alter saved visit counts. Native records and exported training text are preserved.
