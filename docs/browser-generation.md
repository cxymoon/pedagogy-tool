# Browser generation

The `live.html` workspace runs on GitHub Pages and on the included server. Users enter an OpenAI-compatible API base URL, key, model name and question. An optional reference is used for evaluation. Responses are rendered as text/math; model output is never executed as HTML.

## Modes

**Direct augmentation** obtains an initial student answer, teaching feedback, a revised solution and a model verification judgment. This normally makes four calls; malformed evaluator JSON can add one format-retry call.

**Tree augmentation** starts from one student step and expands `self`, `hint`, `critique` and `socratic` actions. Each transition is scored on −2…+2. Autonomous rollouts are verified, and standard UCT uses:

```text
return = terminal_correctness + 0.25 × mean_normalized_progress
exploration coefficient = 1.4
```

The path follows visit counts and Q tie breaks. A successful-node fallback is used when the principal leaf cannot yield a verified completion. A correct first answer terminates immediately without inventing search rollouts. The current browser defaults are 8 rollouts and depth 4; settings allow 1–64 rollouts and depth 2–12. Browser expansion uses browser randomness; it does not reproduce Python's seeded random stream.

The original core prompt definitions are compiled into `generation-prompts.js`. The browser implementation is in `web/assets/generator.js`; the CLI retains the Python implementation. The browser response limit is user-configurable and is recorded in the result. Search history, scores, actual visits and model judgments are retained in native exports.

## Connection

Direct calls go from the user's browser to `{API URL}/chat/completions`. A full chat-completions URL is also accepted. The client sends `Authorization: Bearer …`, `stream: false`, model/messages and a token limit. Recognized GPT-5/o-series names use `max_completion_tokens` without temperature; other models use `max_tokens` and role-specific temperatures. Providers must support this chat-completions contract.

The API must allow the webpage's origin and `Authorization` / `Content-Type` request headers through CORS. An HTTPS page cannot call an HTTP-only endpoint. Browser-local files can also be subject to provider origin restrictions. See [MDN CORS](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS).

For providers without browser CORS, the project maintainer can deploy the included relay once. Visitors then enter its full `/api/chat` URL under connection settings. They do not install Python or deploy their own backend. The relay forwards one API call at a time; the augmentation/search orchestration remains in the browser. See [deployment](deployment.md).

## Keys and run data

Keys are held in the page's password input and request closure. The application does not store them in localStorage, sessionStorage, cookies, exported records or Actions inputs. There are no analytics or external page scripts. Direct mode sends the key to the chosen API; relay mode sends it to the relay and onward to that API. The relay has no credential database or disk output and does not log request bodies or authorization headers. Project operators should likewise avoid credential/body logging in their reverse proxy.

Refresh clears the form and current run; download data before leaving. Stop aborts the current HTTP request and prevents another search iteration. A provider may already have started processing an aborted request. Partial or failed runs remain visibly incomplete and are not marked successful. Evaluator parse failures stop the run rather than being treated as mathematical failures or successful labels.

Exports include native JSON, Alpaca, ShareGPT and Markdown. Native JSON includes verification and provenance. Model verification is a model judgment, not an external ground-truth guarantee; when no reference is supplied this is recorded explicitly. A rejected complete run remains downloadable for inspection and is marked `retained: false` in native JSON.

## GitHub Pages

GitHub Pages hosts static HTML/JS; the README cannot run interactive forms. The included Pages workflow builds all four pages and shared assets. Browser generation needs no server when the selected API supports CORS. A relay is a separately hosted service; Pages does not run Python. See [GitHub documentation](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site).
