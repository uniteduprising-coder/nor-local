# NOR Local architecture note

NOR Local separates generative behavior from deterministic accountability.

The local model receives only a bounded conversation window. It does not get
to decide whether a request exceeded the size limit, whether bytes survived
compression, which endpoint it can call, or whether external inference tokens
were used. Those claims are emitted by the application boundary.

## Request contract

1. The server accepts a loopback HTTP request of at most 48,000 bytes.
2. Input is normalized, capped at 24,000 UTF-8 bytes, compressed with zlib,
   decompressed, and compared byte-for-byte.
3. A SHA-256 tag, input-byte count, compressed-byte count, and lossless flag
   are returned with the response.
4. The only inference endpoint is `http://127.0.0.1:11434/api/chat`.
5. The inference request asks Ollama to unload the model after the response.

## Why this matters

An AI assistant should not claim completion merely because it generated a
convincing sentence. NOR's broader design direction is an outcome-responsible
system: discover dependencies widely, mutate only within authority, record
evidence, and distinguish implemented from tested and verified.

This repository is the smallest runnable slice of that idea.
