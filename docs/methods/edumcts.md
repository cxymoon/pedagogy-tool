# EduMCTS

Paper: [EduMCTS: Improving Large Language Model Reasoning through Adaptive Pedagogical Interaction](https://openreview.net/forum?id=lwoSRI7U8V).

The bundled implementation starts from one autonomous student step. A state can expand four equally available actions: `self`, `hint`, `critique`, and `socratic`. A teaching action produces feedback followed by one student reasoning step.

Transition progress is rated on −2…+2 and normalized to −1…+1. Search uses standard UCT over the return:

```text
G = terminal_correctness + 0.25 × mean_path_progress
```

The final path follows visit counts, with Q as a tie-break and the implementation's successful-node fallback. It does not apply a post-hoc teacher-count reranker. `generate.py` records nodes and backups without changing selection decisions.

Defaults in `configs/edumcts.json` are 20 rollouts, depth 10 and seed 42. These describe the concrete bundled local implementation, not a substituted claim about every historical paper configuration. Generated failed searches remain inspectable with `provenance.retained=false`.
