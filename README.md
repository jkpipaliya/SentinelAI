# SentinelAI
An interactive analyst for simulated drone patrols. The dashboard indexes text frames and telemetry in a session-local SQLite database. Python handles tracking and alert thresholds. Groq extracts observations and selects historical retrieval tools.

## Run locally
From the repository root with Python 3.13 and the project virtual environment:

```sh
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/streamlit run app.py
```

Replay works offline. For live inference, load the trusted local environment file in the same terminal before launching Streamlit:

```sh
set -a
source .env
set +a
.venv/bin/streamlit run app.py
```

Use GROQ_API_KEY and optionally GROQ_MODEL. Keep credentials outside Git. For Community Cloud use root-level Streamlit secrets with the same names.

## Try the patrol
Select a scenario and inference mode, then **Start / reset session**. **Process remaining** completes the patrol. For uploaded JSON use the array format in data/frames.json with unique frame IDs and strictly increasing timezone-aware timestamps. Replay recognizes the supplied descriptions exactly. Use live inference for new descriptions.

Explore sightings and transitions in Activity Timeline, expand a Security Alerts entry for its evidence, or filter Frame Explorer by time, attributes and location. Activity logs show property-local IST. Frame Explorer labels its time range in UTC. Each browser session owns its own history. Reset and reconnect discard it.

For the mandatory walkthrough and submission checklist, see [the compliance matrix](docs/compliance.md).

In AI Security Analyst try “How many visits did V17 make?”, “Show evidence for A5” or “Show session statistics”. Small live sessions send the complete current patrol, including original descriptions, telemetry, sightings, computed statistics, events, alerts and policy, in a single answer request. The app checks the returned evidence IDs. Sessions above 48 frames or 32,000 serialized bytes use the structured read tools. Local fallback supports narrowly defined lookups and explains its limits. Refresh the one-sentence summary explicitly after advancing the patrol.

## Verification
Run `.venv/bin/python -m pytest -q` for offline backend, analyst and Streamlit interaction tests. See docs/development_log.md for measured results. The deployment entry point is app.py.

### Analyst modes and evaluation
The sidebar sets the frame-extraction mode when you start a session. In the AI Security Analyst tab, select **Live Groq** to use live QA even with replayed frames, or **Offline** for deterministic reads. Follow patrol mode uses the active session choice. The dashboard checks the server environment, Streamlit secrets and project-local .env for Groq configuration. Turn on **Show analyst diagnostics** to inspect each stage, safe error categories, selected calls, record counts and evidence IDs.

Run the earlier structured-analyst comparison with `.venv/bin/python -m evaluation.run_analyst`. For a live run, export the configured Groq variables first and append `--live`. This sends 32 synthetic descriptions and the analyst questions to Groq. Runs write evaluation/offline_results.json or evaluation/live_results.json. Each file records request mode, latency, evidence checks and failures. Time ranges use inclusive endpoints; unqualified times use Asia/Kolkata.
