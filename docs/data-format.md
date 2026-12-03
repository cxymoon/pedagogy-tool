# Data formats

Native records use `schema: "pedagogy.trajectory/v1"` and contain:

| Field | Meaning |
|---|---|
| `id`, `method`, `problem` | Record identity, construction method and question |
| `reference` | Reference used by the construction/evaluation protocol |
| `turns` | Original speaker roles and response text |
| `tree` | Saved nodes, parents, histories and search statistics when available |
| `events` | Transition and backup events when recorded |
| `search` | Rollout counts, selected action sequence and verification metadata |
| `provenance` | Origin, hashes, case checks and implementation notes |

Keep native records to retain tree and evidence metadata. Training formats flatten the interaction into one assistant target:

- **Alpaca:** `instruction`, `input`, `output`.
- **ShareGPT:** one human prompt and one assistant response.
- **Markdown:** readable turn-by-turn text and provenance.

EduMCTS teacher turns are represented as `<reflection type="hint|critique|socratic">…</reflection>`. MASTER retains role labels. The exporter never fills a missing final answer from the reference.

`--student-only` removes teaching text. It does not implement feedback-as-context loss masking, which requires trainer-aware token masking.

```bash
python -m pedagogy_tool convert --input examples/curated.json \
  --format sharegpt --output output/sharegpt.json
python -m pedagogy_tool validate --input examples/curated.json
```

Flattened SFT exports do not retain search metadata on reimport. Chinese website walkthroughs are presentation content, not replacements for original exported targets.
