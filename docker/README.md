# Site and optional relay container

From the repository root:

```bash
docker compose -f docker/compose.yaml up --build
```

Open `http://127.0.0.1:8856`. The multi-stage image builds the website and serves it with the Python standard-library server. `/api/chat` provides an optional stateless relay for browser APIs without CORS. Generation and search run in the browser.

Set `PEDAGOGY_ALLOWED_ORIGINS` to the public webpage origin when using a separate Pages site, and optionally restrict API hosts with `PEDAGOGY_ALLOWED_API_HOSTS`. For public use, place the server behind an HTTPS reverse proxy. See [deployment](../docs/deployment.md). The container does not contain a model key.
