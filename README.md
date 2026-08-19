<!-- ww-card:start -->
<p align="center">
  <img src=".github/assets/card.svg" alt="NOR local" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/uniteduprising-coder/nor-local"><img src="https://api.qrserver.com/v1/create-qr-code/?size=180x180&bgcolor=080B10&color=C6FF00&data=https%3A%2F%2Fgithub.com%2Funiteduprising-coder%2Fnor-local" width="140" height="140" alt="Scan nor-local" /></a>
</p>

<p align="center">
  <a href="https://github.com/uniteduprising-coder/nor-local"><b>Open repo</b></a>
  · <a href="https://uniteduprising-coder.github.io/ww-hub/">Hub</a>
  · <a href="https://github.com/uniteduprising-coder">All work</a>
  · <a href="https://github.com/uniteduprising-coder/nor-local">Live / home</a>
</p>

# NOR local

Four quarters. Decision gate. Local-first.

Scan the square or tap a link. Same card on every Wordsworth / United Uprising repo.

<!-- ww-card:end -->

# NOR Local

**A local-first AI assistant whose completion claims are evidence-gated.**

NOR Local is a deliberately small, inspectable reference implementation for a
useful question: how do you keep an AI workflow local, observable, bounded,
and honest about what it has actually done?

It runs a compact Ollama model through a fixed loopback endpoint and wraps it
with deterministic controls rather than asking the model to police itself.

## What it demonstrates

- **Local inference only** — the model endpoint is fixed at `127.0.0.1`; the
  app has no cloud-model configuration or API-key path.
- **Lossless input gate** — accepted UTF-8 input is compressed, decompressed,
  byte-compared, and SHA-256 tagged before inference.
- **Low idle footprint** — short context/output limits and `keep_alive: 0`
  instruct Ollama to release the model after each response.
- **Execution-first behavior** — NOR plans briefly, starts work, and exposes
  only material blockers instead of filling the interaction with debate.
- **Auditable boundary** — malformed, empty, over-limit, and successful gated
  requests are test-covered without requiring a model load.

## Architecture

```text
Browser UI
    ↓
NOR HTTP boundary (loopback only, 48 KB request cap)
    ↓
Lossless gate (normalize → zlib round trip → SHA-256 audit)
    ↓
Fixed local Ollama endpoint
    ↓
Model unload after response
```

The model produces language. Deterministic code owns the boundary, resource
cap, integrity check, and evidence fields.

## Run locally

Prerequisites: Python 3 and Ollama with a local model installed.

```powershell
ollama pull qwen2.5:1.5b
cd nor-local
python app.py
```

Open `http://127.0.0.1:8765`.

## Verify

```powershell
python -m unittest discover -s tests -v
```

The suite uses Python's standard library, an ephemeral loopback server, and a
deterministic inference stub. It does not pull a model, call a cloud service,
or create a database fixture.

See [AUDIT.md](AUDIT.md) for the current evidence and explicit open audit
obligations, and [TEST_ENVIRONMENT.md](TEST_ENVIRONMENT.md) for the test
environment design.

## Honest limits

“Lossless” applies to the gated input bytes, not to language-model semantics
or output quality. “Local” is enforced at this app's inference boundary; a
host-level firewall and browser-console audit are separate controls that must
be verified before a production claim.
