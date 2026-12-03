# Deployment

## GitHub Pages: website users need no installation

1. Place this directory at the root of a GitHub repository.
2. Select **Settings → Pages → GitHub Actions**.
3. Push to `main`, or run **Publish static showcase** from Actions.
4. Add the returned Pages URL to the repository's About/Website field.

The workflow builds `index.html`, `live.html`, `demo.html` and `docs.html`, validates the source/evidence and uploads `dist/`. All assets use relative paths. A visitor opens **Augment**, enters their own API connection and question, and runs generation in the browser.

The README itself cannot execute a form. GitHub Pages is static hosting and does not execute Python. Direct browser API calls work when the model provider allows CORS from the Pages origin. See [browser generation](browser-generation.md) for connection details.

## Optional project-hosted relay

One relay hosted by the project maintainer can serve every visitor whose API does not support CORS. Visitors still use only the webpage.

The Python server already serves `/api/chat`:

```bash
export PEDAGOGY_ALLOWED_ORIGINS='https://YOUR-ACCOUNT.github.io'
# Optional: restrict which model hosts the relay accepts.
export PEDAGOGY_ALLOWED_API_HOSTS='api.your-provider.example,another-provider.example'
python -m pedagogy_tool serve --host 127.0.0.1 --port 8856
```

Publish the server behind your existing HTTPS reverse proxy, then provide the full URL, such as `https://YOUR-RELAY-DOMAIN/api/chat`, to visitors. These are deployment placeholders, not an already hosted service. `PEDAGOGY_ALLOWED_ORIGINS` contains origins without repository paths; multiple origins are comma-separated. Static serving and the relay use the same process, so a directly hosted site can use its own `/api/chat` endpoint.

To prefill a known project relay in the Pages build:

```bash
PEDAGOGY_RELAY_URL='https://YOUR-RELAY-DOMAIN/api/chat' make build
```

For the included Pages workflow, set the repository Actions variable `PEDAGOGY_RELAY_URL` to the same public URL, then rerun the workflow. This URL is public configuration; never put a model key in it.

The relay forwards a single OpenAI-compatible chat request using the user's supplied Bearer key. It accepts public HTTPS API hosts by default, rejects private/reserved DNS destinations, pins the validated address for the connection, verifies TLS using the target hostname and does not follow redirects. The relay has bounded request/response sizes, a timeout and a concurrent-call limit. It stores neither keys nor generated runs. API error bodies are redacted rather than forwarded.

`PEDAGOGY_RELAY_ALLOW_PRIVATE=1` enables HTTP/private endpoints for a trusted local setup or local tests. Leave it unset on a public deployment.

## Local development

```bash
make build
make serve PORT=8856
# http://127.0.0.1:8856
```

The default server binds to loopback. For a remote server, use an SSH/IDE port forward to access it from your computer.

## Docker

```bash
PEDAGOGY_ALLOWED_ORIGINS='https://YOUR-ACCOUNT.github.io' \
  docker compose -f docker/compose.yaml up --build
```

The image builds the site and includes the standard-library relay. Container port 8080 maps to host loopback port 8856. Model credentials are supplied by each user's browser, not baked into the image.

No public relay, repository push or GitHub deployment is created merely by preparing these files.
