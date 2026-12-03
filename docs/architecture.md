# Architecture

```mermaid
flowchart LR
  User[Question and BYOK connection] --> Browser[Browser augmentation workspace]
  Browser --> Direct[Direct teaching and revision]
  Browser --> Tree[Pedagogical UCT search]
  Direct --> API[User model API]
  Tree --> API
  Direct -. optional .-> Relay[Stateless project relay]
  Tree -. optional .-> Relay
  Relay --> API
  Direct --> Records[Native trajectories]
  Tree --> Records
  Records --> Export[JSON / Alpaca / ShareGPT / Markdown]
  Examples[Archived examples] --> Demo[Next-step example viewer]
```

## Browser workspace

`web/live.html` is the real generation entry point. `assets/generator.js` contains the API client, direct revision protocol and JavaScript UCT port. `assets/live.js` owns form state, cancellation, actual run events, tree inspection and export. Keys and generated runs stay in page memory. The browser sends chat-completion requests directly to the selected API or through the configured relay.

The build compiles the original Python prompt definitions into `assets/generation-prompts.js`. Browser and CLI share these prompts, while their orchestration executes in different runtimes. Browser exports identify `browser-pedagogy/v1`; they do not claim seeded bitwise equivalence to Python runs.

## Optional relay

`pedagogy_tool/web_server.py` serves static files and forwards one API chat call at `/api/chat`. It has no job queue, generation database or credential storage. It validates origins and public target addresses and pins the connection IP while preserving TLS hostname verification. Search remains in the user's browser.

## Python toolkit

`cli.py` handles batch commands/configuration. `generate.py` coordinates direct protocols or the recorded Python search engine. `records.py` normalizes, validates, converts and summarizes native records. Legacy method ids remain compatible with archived data.

## Examples and build

`web/index.html` introduces the unified workflow. `web/demo.html` is the manual Next-step example viewer. `web/docs.html` documents browser use, optional batch processing and research references.

`scripts/build_site.py` validates translations/examples, compiles data and prompts, draws method diagrams, copies paper/documentation assets and creates a clean source archive. A validated staging directory atomically replaces `dist/`. Source archives exclude virtual environments, generated output, caches and private environment files.
