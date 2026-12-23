# SentinelAI — Drone Security Analyst Agent

SentinelAI turns simulated drone observations and telemetry into a searchable security timeline. A property owner can review activity, inspect the evidence behind alerts, and find earlier frames by time, object or location.

## Scope and design

The prototype accepts timestamped text descriptions as simulated video frames, with location, altitude and battery telemetry. Groq extracts objects and activities into validated records. Python maintains entity history, calculates durations and entry events, and applies alert rules. SQLite stores original frames before extraction and indexes the derived records. Streamlit presents the timeline, alerts and Frame Explorer. Replay provides authored observations for the supplied synthetic patrol.

The hybrid design keeps counts, timestamps and alert thresholds deterministic. Live model output must pass validation. Visual extraction failures preserve the original frame and telemetry. The complete replay has 32 frames and demonstrates a marked vehicle returning after an exit, a brief wait, a wait crossing midnight, restricted storage entry, smoke and a low battery.

## Rules and evidence

After-hours waiting at the main gate triggers at 180 observed seconds, with a 60-second maximum gap. The replay triggers once at F023 and cites F017–F023. Restricted storage entry triggers at F026. Smoke at the garage triggers at F029. The low battery threshold of 20% triggers at F031. Repeated sightings update an existing incident, and visual clearance resolves the applicable incident. Alerts include severity, location, time, recommendation and frame evidence.

## Verification and experiments

The complete offline test suite passed 88 tests on 2026-12-23. Tests cover input validation, indexing, repeated visits, midnight duration, short waiting, all four alert categories, deduplication, failures, and dashboard retrieval. The Full patrol Replay produces 32 indexed frames, 25 sightings, 9 events and 4 alerts. Frame Explorer filtering by vehicle and main gate returns F002, F006, F008 and F009.

Earlier analyst experiments compared structured planning with a complete small-session context. A paced live Groq run processed 32/32 synthetic frames and produced 26 sightings. The earlier 12-question structured analyst pass answered 8/12 correctly, with rate limits, invalid plans and citation failures recorded in the development log. The current small-session analyst uses one grounded answer request. Live calls remain dependent on provider quota, so the optional Q&A is labeled when local fallback is used.

## AI-assisted development and limitations

Codex helped draft the architecture, data models, tests, dashboard and model prompts. I reviewed the behavior against authored scenarios and revised the approach after manual failures, especially around unsupported vehicle identity, question context, and rate limits. The code and decisions should be explained in the candidate's own words during the walkthrough.

The input consists of synthetic text, so the prototype does not measure computer-vision performance. A visible marker supports V17 tracking, while a similar unmarked pickup remains unconfirmed. Session storage is in memory. A real deployment would need durable storage, stronger identity evidence, and sustained model evaluation on varied patrols.
