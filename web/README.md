# Web sources

- `index.html`: project homepage and method overview.
- `live.html`: real API augmentation, actual search events, cancellation and export.
- `demo.html`: question selection, Next-step interaction, tree inspection and exports.
- `docs.html`: bilingual quick-start and command reference.
- `assets/site.css`, `assets/site.js`: shared project-site design and language behavior.
- `assets/generator.js`, `assets/live.js`, `assets/live.css`: browser generation and UI.
- `assets/style.css`, `assets/app.js`: the demo workbench.
- `assets/vendor/`: local math rendering and retained asset notices.
- `assets/images/`: actual product screenshots. Method diagrams are generated from archived records.

Run `make build` from the repository root. The builder copies these sources to `dist/`, validates and compiles the content in `site-content/`, exports example data, draws the method diagrams, and prepares a source archive. No Node.js build or online asset service is required.

Do not edit generated files in `dist/`; edit `web/` or `site-content/` and rebuild.
