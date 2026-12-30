# env-drift
Compare .env files across environments and code: missing, empty, placeholder, unused keys, and secrets reused between environments. Values are never printed.

    python envdrift.py sample/dev.env sample/prod.env --code sample/src
    python -m unittest

Sample values are SIMULATED. Exit code 1 on findings, so it can gate CI.

## Limits
- Single-line KEY=value only.
- Finds only os.environ / os.getenv / process.env references by literal name.
- "Secret" is guessed from the key name.
