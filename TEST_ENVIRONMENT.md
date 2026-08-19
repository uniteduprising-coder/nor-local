# NOR Local test environment

## Run

```powershell
cd C:\Users\User\Projects\neura_local
python -m unittest discover -s tests -v
```

## Design

- Starts an ephemeral HTTP server on `127.0.0.1` and a random port.
- Uses only Python's standard library.
- Mocks model inference for the success-path contract test.
- Shuts down the test server when the run ends.

This avoids a model download/load, Docker image, browser automation process,
cloud dependency, or persistent test database.
