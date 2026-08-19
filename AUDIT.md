# NOR Local — lightweight test environment and initial audit

## Test environment

- Python standard library only (`unittest`, `http.client`, `unittest.mock`).
- Ephemeral loopback HTTP server on a random local port.
- No Docker, browser runtime, model inference, cloud API, database fixture, or external network call.
- Successful chat route uses an in-process deterministic model stub; the real model remains unloaded.

## Initial control audit

| Control | Test | Status |
|---|---|---|
| UI identity | GET `/` includes NOR and execution-first labels | passed |
| Input boundary | Empty, malformed, and over-limit requests return HTTP 400 | passed |
| Lossless gate | UTF-8 input is compress/decompress byte-checked and hash-audited | passed |
| Inference boundary | Fixed loopback Ollama endpoint; no cloud hosts in source | passed |
| Idle footprint | Request declares `keep_alive: 0`; `ollama ps` empty after test | passed |
| API contract | Gated successful route returns reply, hash audit, and `external_tokens: 0` without model load | passed |

## Remediated finding

The first audit found that the handler read an arbitrary declared HTTP body
before its payload gate ran. NOR now rejects any request outside 1–48,000
bytes before reading it, and the regression test validates that boundary.

## Run evidence

- `python -m unittest discover -s tests -v`: **8 passed** in **0.546s**.
- Production NOR restarted after the patch; `GET http://127.0.0.1:8765/`: **HTTP 200**.
- `ollama ps` after the test: **no loaded model**.

## Open audit obligations

- **Browser-console / visual audit:** blocked. The required `agent-browser`
  executable is absent from this machine, so no false browser-pass is claimed.
- **Host egress firewall:** not yet inspected or enforced outside the app's
  fixed loopback model endpoint.
- **Live-model quality and latency:** intentionally deferred in this
  low-footprint test pass; contract tests use a deterministic stub.

## Audit boundary

This initial audit verifies NOR's present web/API and local-inference controls. It does not certify host firewall policy, dependency supply chain, browser console behavior, model quality, or operator-access controls. Those remain separate required obligations before a VERIFIED release.
