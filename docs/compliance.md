# Submission readiness

The synthetic full patrol is ready for a local demonstration. Use Replay → Process remaining. No Groq key is required for the mandatory walkthrough.

| Assignment requirement | Demonstration and verification | Status |
|---|---|---|
| Feature spec and architecture | docs/features.md gives owner value and three requirements. docs/architecture.md covers the pipeline, memory, indexing and alerts. | Ready |
| Simulated frames and telemetry | 32 original frames with timestamp, description, zone, altitude and battery. Field validation, unique IDs and ordering tested. | Ready |
| Identify objects and activities; log context | Groq extracts structured observations; labeled replay supplies authored observations offline. Read the Activity Timeline, e.g. F002 shows blue pickup V17 entering the main gate at 12:00:30 PM IST. Full replay yields 25 sightings. | Ready |
| Temporal context | V17 entered at F002 and F009 after exiting at F006. F008 has no confirmed marker. Nine V17 sightings represent two entries. | Ready |
| Security rules | Loitering triggers once at F023 after 180 seconds across midnight, evidence F017–F023. Restricted access triggers at F026. Both resolve on clearance. Brief waiting produces no alert. | Ready |
| Safety rules | Smoke triggers at F029 and clears at F031. Battery reaches 20% at F031 and remains open at F032. Both continuing conditions produce one alert each. Also tested fire, recovery and extraction failure. | Ready |
| Frame-by-frame index and search | Frame Explorer shows 32/32 raw frames. Vehicle + main gate returns F002, F006, F008, F009. Adding the inclusive F006–F008 time window returns F006 and F008. UI test performs the search offline. | Ready |
| Behavioral tests and AI assistance | Full suite passed 88 tests on 2026-12-23. docs/development_log.md records AI contributions, observed failures and corrections. | Ready |
| Optional UI, summary and follow-ups | Dashboard uses stored records. Live summary returned actual totals. One-call small-session QA returned the two entry references; rate-limit and offline behavior tested. | Demo available; live features depend on provider quota |
| Submission package | Local entry point app.py returned HTTP 200. No Git commit or remote exists yet. Public app URL, shared report and candidate-narrated 5–8 minute video require completion and signed-out verification. | Pending |

**Outage behavior.** Full offline analysis uses the explicit Replay session for authored descriptions. In a Live session with extraction unavailable, original frames and telemetry remain searchable, battery rules continue, and visual extraction failures are visible. Restart in Replay to demonstrate visual observations and all four rules. Unknown custom descriptions have no authored replay observation.

**Scope.** Results apply to simulated text. Session data lives in memory. Whole-session QA checks evidence references; a valid reference alone cannot verify every factual claim made by a model.
