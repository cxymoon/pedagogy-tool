# Validation report

Validated on 2026-12-03 using Python 3.11 and Chromium 145, for version 0.7.1.

## Data, configuration and build

All 20 unittest checks pass. They cover:

- Archived evidence hashes, exact original turn text and saved tree consistency.
- Six retained test questions: exact archived counts, source-record hashes, reviewed seed inputs and explicit recurrence-index normalization.
- SFT round trips, preserved assistant targets and student-only exports.
- Rejection of missing tree parents and cycles.
- Aggregate reports that preserve the distinction between recorded MASTER and EduMCTS outcomes.
- The real MCTS engine with an offline toy client, and all three MASTER protocols with a mock client.
- CLI replay, import/export, summary and the live-API guard.
- JSON configuration defaults, explicit CLI overrides and invalid-option rejection before API setup.
- Resolving local links across homepage, demo and web docs.
- A source download containing the runnable repository, without virtual environments, generated output or private environment files.
- Bundled paper PDF, bilingual method diagrams and build metadata.
- Every showcased teaching round aligns with the saved teacher/student pair and exact selected-node history.
- Relay origin/authentication checks, private-address rejection, pinned target resolution and local upstream HTTP forwarding/error redaction.

Evidence verification covers 8 records, 97 nodes and 24 source/projection files. Selected actions map to saved nodes, exported trajectories descend from selected nodes, and replayed backups reproduce saved visits and Q values. The example replay/export/summary pipeline also completes locally.

## Browser

[The machine-readable report](browser-qa.json) records the checks. The self-contained site was exercised through `file://` in Chinese and English at 1440×1000, 768×1000 and 390×844.

- Homepage, method-specific demo links, shared navigation and web documentation work in both languages.
- Switching a method or question selects the corresponding examples.
- The first student attempt is visible on load. Next step advances one stage; previous, reset and stage-rail navigation work, with no automatic playback.
- Teacher feedback and the resulting student response share a view. The miniature path map highlights the current teaching node.
- Action comparison displays actual successor turns. The featured proof-gap exchange displays the archived +2 score, alongside the concrete student construction.
- Changing an input cancels a pending step. Language switches preserve progress.
- Every one of the 8 examples completes in both languages.
- Four root-action comparisons, tree nodes, the node inspector and zoom controls work.
- Training preview, original-text exports, bulk export and native JSON import work.
- The research documentation links to MASTER on arXiv and the verified EduMCTS ICLR 2027 OpenReview submission (number 21005, forum `lwoSRI7U8V`). The manuscript PDF remains bundled.
- There were no browser exceptions, failed resource requests or document-wide horizontal overflow in the checked layouts.

Screenshots in `docs/assets/` include `home.png`, `home-en.png`, `home-mobile.png`, `home-tablet.png`, `docs.png`, `desktop.png`, `interaction.png`, `branches.png`, `search.png`, `output.png`, `english.png`, `mobile.png`, `mobile-interaction.png` and `tablet.png`. The homepage preview is captured from the actual proof-repair exchange, with teacher/student cards and the synchronized path map.

A temporary static HTTP server was separately checked: every built HTML, JavaScript, image, font, PDF and source-archive response matched its built file byte for byte. Browser interaction QA uses direct files; HTTP checks bypass this environment's loopback proxy. The artifact has no server-dependent demo behavior.

To repeat:

```bash
make build
make test
make verify
python scripts/browser_qa.py --chrome /path/to/chrome
```

The optional browser script uses a standard-library CDP client and cleans up its browser process and temporary profile.

## Browser generation and relay

`live-browser-qa.json` records the separate generation-workspace check. Chromium exercised real application orchestration using intercepted chat-completion responses, with no external model calls. It covers direct generation, eight-rollout UCT, all four actions, root visit conservation, node inspection, selected paths, initial-correct early termination, a rejected complete run, invalid evaluator JSON, API 401 errors, cancellation, proxy transport, all four export formats, absence of credentials in storage/exports, and bilingual responsive layouts. `live.png` and `live-en.png` show the actual empty generation form, without synthetic success claims.

The relay tests use a local HTTP upstream to check forwarding and sanitized upstream errors. Other checks confirm CORS origin rejection, authentication, static serving and public/private target validation. Public HTTPS forwarding is implemented with pinned address/TLS validation but was not tested against a billable provider.

## Teaching-first presentation

The featured tree example is the archived invertible-matrix case. Its second teaching round critiques the unverified surjectivity premise and is followed by the student's concrete diagonal-matrix construction. Its displayed score is read from the saved `root/hint/critique` transition. No new responses, judgments or search statistics were synthesized for the presentation.

`site-content/showcase.json` supplies bilingual editorial headings, bottleneck descriptions and mathematical takeaways for the five existing tree cases. The builder checks round counts, and a test checks exact saved-node/turn alignment. Original English records and all training exports remain unchanged. Full original responses and the complete tree remain inspectable.

## Validation scope

Docker and Compose configuration are supplied, but the image was not built or run: this account cannot access the local Docker daemon socket. The Pages workflow has successfully published earlier releases; the current release is validated locally before publication.

Generation validation used no billable model calls or model training. The repository and Pages website were subsequently published through GitHub Actions. Live generators were checked with test doubles; these software checks do not measure model-dependent generation quality.

## Reviewed online test questions

The live-workspace browser check also covers all six question options, original/quick budgets, Chinese input, reference opt-out, preserved API settings, shareable links without automatic requests, and clearing previous results before a new question. All generation requests in this QA are intercepted fixtures; no new model-quality results are claimed for the selected questions. Original archived rollout counts and reference-review details are in [the selection notes](online-challenges.md).
