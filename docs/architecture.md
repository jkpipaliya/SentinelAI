# SentinelAI architecture

Milestone 2 implements ingestion through SQLite and the History read tools. The dashboard, summary and conversational layer are planned.

## Components

```mermaid
flowchart LR
  R[JSON replay] --> V[Frame validation]
  V --> P[Python coordinator]
  P --> X[Groq or labeled replay adapter]
  X --> O[Validated objects]
  O --> P
  P --> T[Tracking and event rules]
  T --> P
  P --> D[(Session SQLite)]
  D --> Q[Read-only query tools]
  Q --> G[Grounded answers and summary]
  Q --> U[Streamlit]
  G --> U
  U -->|Step or reset| P
```

## One processing step

```mermaid
sequenceDiagram
  participant UI as Dashboard
  participant P as Coordinator
  participant DB as SQLite
  participant X as Extraction adapter
  UI->>P: Advance one frame
  P->>DB: Store original frame once
  P->>X: Send current description only
  X-->>P: Object list or failure
  P->>P: Validate, attach frame ID, track and evaluate rules including independent battery checks
  P->>DB: Commit derived records and processing status
  DB-->>UI: Read updated timeline and evidence
```

Use one in-memory database per Streamlit session. Persist the connection and replay cursor across reruns. A reset starts a fresh session. Skip completed IDs on rerun. A failed extraction is distinct from a successful empty observation. Bound retries, show the failure and preserve telemetry alerts. Replay uses separately authored observations, never evaluation labels.

## SQLite schema

All IDs are session-local text. Store timestamps as UTC ISO strings and display in property time (+05:30). Use foreign keys and transactions for linked writes.

| Table | Key and contents |
|---|---|
| frames | frame_id PK, timestamp, description, location, altitude_m, battery_pct, processing_status, error, original_json |
| observations | frame_id PK/FK → frames, source |
| entities | entity_id PK, kind, marker, first_seen, last_seen, observed_seconds, last_transition |
| objects | (frame_id FK → observations, ordinal) PK, kind, description, activity, visible_marker, attributes JSON, entity_id FK |
| events | event_id PK, kind, entity_id nullable, location, started_at, last_seen_at |
| alerts | alert_id PK, event_id FK → events, rule, raised_at, location, severity, reason, recommendation, status. Unique (event_id, rule) |
| event_frames | (event_id FK, frame_id FK) PK |
| alert_frames | (alert_id FK, frame_id FK) PK |

Index frames by timestamp and (location, timestamp), objects by (kind, frame_id), events by (entity_id, kind). Alert evidence captures the trigger even as the event grows. Retrieve ordered evidence by joining frames.

## Default policies for the replay

- Count distinct entry transitions. Reuse a visible unique marker across visits. Color alone cannot establish identity. Keep an anonymous local track only while consecutive observations are compatible and unambiguous.
- Raise loitering after 180 seconds of waiting at the gate during 22:00–06:00 local time. A gap over 60 seconds breaks continuity. Missing observations cannot prove departure.
- Trigger on a person inside restricted storage, visible smoke, or battery at or below 20%. Describe smoke as a potential hazard. These are demo thresholds.
- Raise once per incident. Resolve on explicit clearance or recovery. Keep unknown results distinct from clearance.
- Map follow-ups to validated filters and allowlisted parameterized reads. Count events in SQL. Send only retrieved evidence to the model and verify references. Use session-wide aggregates for the summary.

SQLite keeps exact counts and evidence joins simple. Session storage loses history on restart. For longer patrols, use durable storage with session keys and retain only active tracks in memory. Text descriptions cannot establish physical identity or actual visual accuracy.

## Running and integrating the engine

Use Python 3.13 with the project virtual environment. For core-only setup install the Pydantic, Groq and Pytest constraints in the requirements files. For the full stack use `.venv/bin/python -m pip install -r requirements-dev.txt`.

- Run `.venv/bin/python -m sentinelai --mode replay` for the offline JSON demo. Replay maps exact descriptions to authored objects in data/replay.json.
- With GROQ_API_KEY configured in the environment, optionally set GROQ_MODEL and run `.venv/bin/python -m sentinelai --mode groq --limit 2`. Default SDK timeout is 8 seconds with one retry for transient failures. Failed extractions stay visible. Start a new session to switch modes or rerun failed frames.
- Use `.venv/bin/python -m pytest -q` for offline tests.

```python
from sentinelai.pipeline import Pipeline
from sentinelai.simulation import load_frames

session = Pipeline()
frames = load_frames()
session.process(frames[0])
session.run(frames[1:])
h = session.history
h.frames(start=frames[1].timestamp, end=frames[5].timestamp)
h.objects(kind="vehicle", attributes={"color": "blue"})
h.entity("vehicle:V17")
h.events(kind="entry", entity_id="vehicle:V17")
h.visits("vehicle:V17")
h.evidence(h.alerts(rule="loitering")[0]["alert_id"])
h.stats()
session.close()
```

Keep one Pipeline per user session. Only expose named History reads to future tools. A session accepts one writer at a time. Exact duplicates return the saved result. Conflicting IDs or non-increasing times raise ValueError. Successful empty observations differ from failed extractions. Entity observed_seconds sums adjacent intervals within the gap limit, excluding time away.
