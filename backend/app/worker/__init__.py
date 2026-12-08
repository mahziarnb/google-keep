"""Background worker: periodic cleanup jobs outside the api process (ADR-006).

Run with `python -m app.worker`; health is checked with
`python -m app.worker.healthcheck` (ADR-008).
"""
