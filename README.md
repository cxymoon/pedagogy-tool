<div align="center">

# Pedagogy

**Better reasoning begins with teaching.**

[Online workspace](https://cxymoon.github.io/pedagogy-tool/live.html) · [Try the examples](https://cxymoon.github.io/pedagogy-tool/demo.html) · [Documentation](docs/index.md) · [Research](docs/research.md) · [中文](README.zh-CN.md)

</div>

![Project homepage](docs/assets/home-en.png)

A well-timed hint can reveal a missed condition. A question can move a stalled solution forward. Pedagogy brings classroom learning into data generation, creating examples of how reasoning develops through feedback and revision. Explore a worked example, or bring your model and a question to create your own training data.

| | Direct augmentation | Tree augmentation |
|---|---|---|
| Workflow | First attempt → teaching feedback → revised solution | Compare self-continuation, hints, critiques and questions with UCT search |
| Inspect | Feedback and the revised reasoning | Actual nodes, progress scores, visits, rollouts and selected path |
| Export | Native JSON, Alpaca, ShareGPT, Markdown | Native JSON, Alpaca, ShareGPT, Markdown |

## Generate in your browser

Open the [online augmentation workspace](https://cxymoon.github.io/pedagogy-tool/live.html):

1. Enter your OpenAI-compatible **API URL**, **API key** and **model name**.
2. Enter a question and, optionally, a reference answer.
3. Select **Direct augmentation** or **Tree augmentation**, then click **Generate**.
4. Inspect the generated dialogue/search and download your data.

The browser runs the generation workflow and sends requests to your chosen API. No Python installation is needed. Keys remain in the current page only; they are not saved in browser storage, exports or GitHub Actions. Reloading clears the connection fields and generated run.

Your API must allow browser cross-origin requests (CORS). For providers that do not, the project host can supply a stateless relay URL under **Generation & connection settings**. HTTPS webpages require an HTTPS API or relay. See [browser generation](docs/browser-generation.md).

Direct augmentation normally uses four model calls. Tree augmentation uses more calls; its rollout count, depth and response-token limit are editable. Stop aborts an in-flight browser request. Verification results are model judgments, with or without the supplied reference; they are preserved in native JSON.

![Teaching feedback and student response](docs/assets/teaching-proof.png)

![Browser generation workspace](docs/assets/live-en.png)

The **GitHub Pages website** runs the form. Enable **Settings → Pages → Source → GitHub Actions** once; subsequent pushes to `main` build and publish it automatically. [Deployment status](https://github.com/cxymoon/pedagogy-tool/actions/workflows/pages.yml) · [Deployment guide](docs/deployment.md).

Try [six reviewed questions from the retained dataset](docs/online-challenges.md) directly in the workbench. Start with the [tetrahedron problem](https://cxymoon.github.io/pedagogy-tool/live.html?mode=tree&challenge=tetrahedron&profile=original): its archived teaching search had 20/20 verifier-accepted rollouts, versus 4/20 for self-only search at the same budget. Loading a question starts no requests; your API generates a fresh interaction.

## Explore the examples

Open **Examples**, choose an augmentation mode and a saved question, then click **Next step**. Teacher feedback and the student’s response appear together, alongside a stage rail and selected-path map. Bottleneck and outcome notes make each exchange readable; action comparisons expose actual successor reasoning. The full tree and original responses remain inspectable. Language switches preserve progress.

Eight archived cases are bundled: five tree searches and three direct teaching/dialogue cases. Examples work offline; the browser generation workspace uses your API and your question.

## Run locally or develop

Python **3.10+**, from the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
make build
make serve
# http://127.0.0.1:8856
```

Website entry points:

- `dist/index.html` — product overview.
- `dist/live.html` — real API generation and export.
- `dist/demo.html` — saved Next-step examples.
- `dist/docs.html` — bilingual usage and research references.

The pages can also be opened as local files; API access still depends on the provider's CORS policy. `make serve` additionally provides an optional stateless relay at `/api/chat`.

## Data toolkit

```bash
make examples
make smoke
make test
make verify

python -m pedagogy_tool export \
  --input output/trajectories.json --format sharegpt \
  --output output/train-sharegpt.json
```

The Python CLI also supports batch generation and full configuration files. It is optional for website users. See [quick start](docs/quickstart.md) for commands. Legacy `master` and `edumcts` method identifiers remain in native records and CLI options for compatibility.

## Repository

```text
web/                  Homepage, real generation workspace, examples and docs
  assets/generator.js Browser API client and pedagogical UCT implementation
  assets/live.js      Generation UI, run state, tree inspector and export
pedagogy_tool/        Python generation, formats, validation and summaries
  core/               Adapted reference search implementation
  web_server.py       Static serving and optional stateless API relay
configs/              Python generation settings
examples/             Archived trajectories, seeds and source evidence
site-content/         Bilingual content
scripts/              Build and browser QA
  build_site.py       Assets, shared prompts, diagrams and source archive
docs/                 Usage, research, architecture, deployment and validation
docker/               Site and relay container
.github/              CI, optional Pages deployment and issue templates
tests/                Pipeline, configuration, packaging and relay checks
```

No Node.js or CDN is required. The website build compiles prompts from the Python source, so browser and CLI share the same core prompt definitions. The browser search is a JavaScript port of the bundled UCT policy and records its implementation/version in exported provenance.

## Research and contributions

[Research references](docs/research.md) cite the two underlying papers. [Provenance](docs/PROVENANCE.md) documents the archived examples. [Source notices](docs/THIRD_PARTY.md) retain upstream notices. Use [CITATION.bib](CITATION.bib) for citations.

See [architecture](docs/architecture.md), [development](docs/development.md), [validation](docs/QA.md) and [CONTRIBUTING.md](CONTRIBUTING.md).
