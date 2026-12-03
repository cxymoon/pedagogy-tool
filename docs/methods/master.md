# MASTER

Paper: [MASTER: Enhancing Large Language Model via Multi-Agent Simulated Teaching](https://arxiv.org/abs/2506.02689).

The generator supports three scenarios:

- `error_correction`: initial student response, teacher guidance, revised response.
- `debate`: student A, student B, final synthesis.
- `analogical`: teacher/student turns for a seed and a distinct supplied second problem.

Run with `--method master --config configs/master.json`. The prompts and protocol are adapted from the workspace's archived local reproduction. Its final student receives the reference; new generation uses a longer per-call token limit and removes legacy combined-output clipping. See `PROVENANCE.md` for the exact source lineage.

The saved demo uses complete final responses from individual call records. Earlier drafts remain as recorded.
