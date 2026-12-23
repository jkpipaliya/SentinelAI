# SentinelAI development

- Work within the approved milestone. Explain the approach and trade-offs first, then stop for review at the milestone boundary.
- Use the project virtual environment and run `.venv/bin/python -m pytest -q` from the repository root. Test each change, including error paths. Keep routine tests offline.
- Record decisions, AI contributions, commands, observed results and limitations in docs/development_log.md. Separate measured results from plans.
- Keep the Streamlit UI separate from validation, storage, model calls and deterministic policies. Prefer small Python modules and the standard library.
- Treat model output as untrusted. Validate it with Pydantic. Keep timestamps, IDs, counts and alert decisions under application control.
- Keep evaluation/ out of runtime inputs, prompts and replay. Use synthetic inputs only. Never publish private assignment material, secrets, local databases or raw provider errors.
- Scope queries to one monitoring session. Use parameterized, allowlisted reads for investigation. Never execute model-generated SQL.
- Check staged files before committing. Obtain approval before publishing or deploying.
