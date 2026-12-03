# Quick start

## Use the website

Open **Augment** on the project website, enter your API URL, key, model and question, and select direct or tree augmentation. No local installation is needed. See [browser generation](browser-generation.md) and [Pages deployment](deployment.md). The instructions below are for maintainers and batch-tool users.

## Install

Use Python 3.10+ in the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

The CLI's offline workflows use the standard library. Optional live generation is installed with `python -m pip install -e '.[api]'`.

## Run the project site

```bash
make build
make serve PORT=8856
```

Open `http://127.0.0.1:8856`. `index.html`, `live.html`, `demo.html` and `docs.html` are the project, application and documentation entry points. The built pages also work with `file://`.

## Run the example pipeline

```bash
make examples
make smoke
```

`output/trajectories.json` contains the saved real examples. `output/train-alpaca.json` is the training export. `output/summary.json` aggregates the supplied records. `synthetic-smoke.json` separately checks the actual MCTS implementation with a toy client.

## Generate with your model

Configure `PEDAGOGY_API_KEY`, `PEDAGOGY_BASE_URL`, and `PEDAGOGY_MODEL` in the shell. `.env.example` lists their names; the CLI does not automatically load `.env`.

```bash
python -m pedagogy_tool generate --method edumcts \
  --config configs/edumcts.json --rollouts 8 \
  --input examples/seeds.json --output output/edu.json --allow-api

python -m pedagogy_tool generate --method master \
  --config configs/master.json --scene debate \
  --input examples/seeds.json --output output/master.json --allow-api
```

The explicit `--rollouts` and `--scene` override the JSON configuration. To run a distinct analogy: use `--scene analogical --analogy examples/analogy.json`. Live calls are enabled with `--allow-api`; outputs are checkpointed after each completed problem. Execution is sequential, and interrupted partial problems are not automatically resumed.
