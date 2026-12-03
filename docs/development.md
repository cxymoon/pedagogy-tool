# Development

## Work in source directories

- Edit the project site in `web/index.html` and `web/assets/site.*`.
- Edit real generation in `web/live.html`, `web/assets/{generator.js,live.js,live.css}`.
- Edit the demo in `web/demo.html` and `web/assets/{app.js,style.css}`.
- Edit copy and walkthroughs in `site-content/`.
- Edit Python behavior in `pedagogy_tool/`.
- Keep new examples native and attach their provenance.

Build with `make build`. The generator writes `dist/`; changes made only there will be replaced by the next build. This project does not require Node.js or an external asset CDN.

## Checks

```bash
make test
make verify
make smoke
python scripts/browser_qa.py --chrome /path/to/chrome
python scripts/live_browser_qa.py --chrome /path/to/chrome
```

The Python tests cover the data pipeline, configuration precedence, export integrity and static-site package. Evidence verification recomputes hashes, selected paths, visit counts and returns from archived files. Browser QA exercises both languages, responsive layouts, Next-step controls, graph inspection and export.

The GitHub CI workflow runs the build and Python/evidence checks with Python 3.10 and 3.11. The Pages workflow is manually dispatched.

## Add an example

Add a validated native record to `examples/curated.json` and a matching Chinese walkthrough under the same id in `site-content/locales.json`. The build checks that its turn count matches the record. Attach original source/projection files and hashes if claiming an archived example.

The current original-archive extraction script is `scripts/curate_local.py`; it is intended for the original workspace, not required by ordinary users.
