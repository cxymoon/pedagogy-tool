# Generation configurations

These JSON files are read by `generate --config`. Explicit CLI flags override config values.

```bash
python -m pedagogy_tool generate --method edumcts \
  --config configs/edumcts.json --rollouts 8 \
  --input examples/seeds.json --output output/run.json --allow-api
```

Supported keys: `rollouts` (integer), `depth` (integer), `seed` (integer), and `scene` (`error_correction`, `debate`, or `analogical`). The defaults are 20, 10, 42, and `error_correction`.

Provider URL, model and API key remain environment variables. Do not put credentials in config files. `--analogy` supplies a distinct second problem when using the MASTER analogy scene.
