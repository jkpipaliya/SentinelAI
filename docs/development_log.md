# Development log

### 2026-12-23 · Final validation and deployment check

Inspected the code, project instructions, assignment PDF, tests, README, and prior experiment log. Ran `.venv/bin/python -m pytest -q` with 88 passed in 3.30s. Ran a separate full 32-frame Replay check. It produced 25 sightings, 9 events, 4 alerts and one open incident. Human-readable F002 log described a blue pickup V17 entering the main gate at 12:00:30 PM IST. V17 had two recorded entries. Alert triggers were F023 loitering, F026 restricted access, F029 smoke and F031 low battery. Time search F026–F028 returned all three frames, vehicle pickup search returned ten sightings, and restricted-storage location search returned F026–F028.

Live Groq mode processed F001 and F002 successfully with no extraction errors. F002 was extracted as a vehicle entering. An unavailable-client full run retained all 32 raw frames, marked 32 visual extractions failed, and produced the F031 low-battery alert. Explicit Replay remains the supported offline mode for visual observations and all four rules. Streamlit AppTest loaded and processed 32 frames without exceptions; a rerun kept all counts unchanged. A local Streamlit server returned HTTP 200 and `ok` from its health endpoint. `.venv/bin/python -m pip check` reported no broken requirements. Git ignored the private PDF, `.env`, and Streamlit secrets; a scan found no apparent key values in publishable text files.

No Git commit, remote, GitHub CLI or connected Streamlit deployment was available. Public deployment and signed-out URL verification remain pending. The live check covered two frames and does not establish full-run live extraction accuracy. API quota can still affect optional summary and conversational answers. Historical QA experiments remain recorded below.

### 2026-12-23 · Final submission preparation

Reviewed the assignment requirements and the local submission state. The repository is on `main`, has no commits, and has no GitHub remote. The `gh` command is unavailable. Added a concise report draft and a three-link submission checklist. Updated the compliance matrix to reflect the current 88-test suite and the pending public deliverables.

Executed `.venv/bin/python -m pytest -q` with 88 passed in 3.26 seconds. `.venv/bin/python -m pip check` found no broken requirements. The local reference PDF, `.env`, and `.streamlit/secrets.toml` remain excluded by Git ignore rules. No public deployment, external report sharing, or video recording was performed. Those deliverables and signed-out link checks remain unverified.

### 2026-12-23 · Replace prose-derived hard scopes with structured turn memory

Review confirmed the earlier contextual fix could constrain a new question merely because it contained “those” or “their”. It parsed frame IDs out of generated answers rather than maintaining verified turn state. That was a narrow regression fix with a broader correctness risk.

The dashboard analyst now stores validated evidence IDs with each answer. It sends numbered turn records and the complete small-session evidence to the model. The response explicitly selects independent, continue, or ambiguous, with a referenced turn for continuations. Only a valid continuation receives an evidence restriction. Missing legacy frame state and ambiguous references request clarification. Contextual alert checks use SQLite evidence membership after reference resolution. New topics retain access to the current session. Provider failure never creates a guessed reference. No extra framework was added.

Reviewed the assignment PDF again. The target remains a simulated monitoring prototype with mandatory processing, alerting and indexing; conversational intelligence is a bonus. Consulted LangChain short-term memory documentation for thread-scoped state and message history patterns. These patterns informed structured turn storage without introducing LangGraph or a multi-agent runtime.

Verification: `.venv/bin/python -m pytest -q` passed 88 tests in 2.86s. Added independent-topic and ambiguous/legacy-memory tests and changed the two earlier scope tests to verify structured state. A live three-turn attempt returned all ten pickup frames correctly on turn one. Turns two and three hit HTTP 429 and displayed explicit local fallback messages. Live contextual resolution therefore remains unverified in this run. Tests use controlled responses to verify reference enforcement, not a claim of general semantic accuracy. A model can still select an incorrect reference; robust validation of all natural-language claims remains a prototype limitation.

## 2026-12-22 · Milestone 1

The developer approved a hybrid design and reduced the working window to 7–9 hours. Codex reviewed the local brief, proposed alternatives, and drafted the feature spec, architecture, Pydantic records, replay, evaluation labels and offline tests. The developer requested separate labels and a review before pipeline work.

- Chose one JSON sequence over a streaming service. Two observation windows include a long gap and a midnight crossing. V17 is a visible marking. An unmarked lookalike exercises uncertainty.
- Proposed 180 seconds of continuous after-hours waiting and battery ≤20% as demo policies. Expected outcomes are authored fixtures, not measured predictions.
- Used Python 3.13.2 in the existing virtual environment. From the project root, run `.venv/bin/python -m pip install -r requirements-dev.txt` for the full stack. Only test and validation dependencies were needed and installed today.

| Command | Observed outcome |
|---|---|
| `.venv/bin/python -m pip install --disable-pip-version-check 'pydantic>=2.10,<3' 'pytest>=8.3,<10'` | Sandbox DNS failed. Approved retry installed Pydantic 2.14.4 and Pytest 9.2.0 plus dependencies. |
| `.venv/bin/python -m pytest -q` | 25 passed in 0.78s. Checked validation, chronological replay, invalid data and fixture consistency. |
| `.venv/bin/python -m pip check` | No broken requirements among installed packages. |
| `git status --short -uall` and `git check-ignore docs/refrence/FlytBase_Assignment.pdf .streamlit/secrets.toml .env` | Private PDF and both secret paths ignored. |

No live inference, behavior evaluation, SQLite writes or deployment yet. Groq and Streamlit versions remain unverified. The synthetic labels need independent review before using them for performance claims.

## 2026-12-22 · Milestone 2

The developer requested a core engine using the existing contracts, constrained queries and offline tests. Codex reviewed the guidelines, specification, architecture, models, inputs and tests. It extended the contracts, authored description-keyed replay observations, implemented the SDK adapter, SQL session, tracking, rules, CLI and read tools, and wrote scenario and mocked SDK tests. Evaluation labels were read only by tests.

- Separate raw and derived commits preserve inputs on failure. Store UTC timestamps and use UTC+05:30 for the configured hours. Keep alert evidence fixed while event evidence grows.
- Use one synchronous writer per session. A unique marker links visits. Repeated entry requires an intervening exit for the same marker. Anonymous people can continue across compatible consecutive sightings. Anonymous vehicles remain independent.
- A failed extraction cannot clear an incident. A successful observation is treated as covering its zone. Smoke and restricted access are zone incidents. Loitering belongs to a track. Battery checks follow the drone across zones.
- Model output is filtered by quotations, lexicon and marker matching. These English heuristics can miss paraphrases and cannot prove all claims. Exact replay has no unseen-scene generalization. In-memory sessions disappear on close.

| Command or check | Actual outcome |
|---|---|
| `.venv/bin/python -m pip install --disable-pip-version-check --retries 1 'groq>=0.20,<2'` | Sandbox DNS failed. Approved retry without the retries flag installed Groq 1.7.0. |
| `.venv/bin/python -m pytest -q` | Original 25 passed in 0.10s. Expanded suite passed 45 in 0.50s. |
| `.venv/bin/python -m pytest -q --tb=no` | 5 failed and 45 passed in 0.42s after adding adversarial cases. Three fragments hid context, an omitted smoke observation looked clear and a new waiter extended the old incident. |
| `.venv/bin/python -m pytest -q` | After checking sentence context, missing kinds and track continuity, 50 passed in 0.44s. Added marker preservation and shared grounding checks for replay. Final 51 passed in 0.45s. |
| `.venv/bin/python -m sentinelai --mode replay` | 32 indexed, 32 observations, 25 objects, 8 session entities, 9 events, zero failures. Two V17 entries. Four alerts at F023, F026, F029 and F031. Only low battery remained open. |
| `.venv/bin/python -m sentinelai --mode groq --limit 2` | No key available. Two indexed frames, two extraction failures and zero observations. No provider request or live performance measurement. |
| `.venv/bin/python -m pip check` | No broken requirements found. |

The SDK tests use an offline HTTP transport, including a simulated 503 with one retry. Live model availability, output quality and latency remain unverified. Replay demonstrates engine behavior only.

### Live Groq verification after credential setup

Codex ran `git check-ignore .env` and `git ls-files .env` (ignored and untracked). An inline `.venv/bin/python -` check loaded only the two Groq settings from .env, called GroqAgent with retries disabled and processed F001, F002 and F029 through Pipeline. The sandbox connection failed. The approved network run received three completions. F001 was clear (0.69s), F002 logged blue pickup V17 entering (0.59s), and F029 failed local grounding (0.77s). Two additional live F029 diagnostics reproduced rejection. Groq identified smoke as moving, but the moving vocabulary omits “rises”. No smoke alert was stored. These are individual checks, not a performance benchmark. No application changes made during verification.

### Milestone 3 · Interactive dashboard and analyst

Codex reused the session Pipeline and History interfaces, added five Streamlit tabs, input controls, constrained query planning, follow-up context and a summary refresh. Button and form submissions control writes and API calls. Dataset validation now accepts uploaded bytes. Grounding accepts rising smoke as movement, with a regression test for the earlier live failure.

- Installed Streamlit 1.69.0 using `.venv/bin/python -m pip install -r requirements.txt`.
- Ran `.venv/bin/python -m pytest -q`. Initial backend suite passed 51 tests. First expanded run passed 55 and failed one because AppTest resolved the entry point relative to tests/. Corrected the path. Final run passed all 56 in 2.23s, including app reruns, full playback, chat, summary and reset.
- Started `.venv/bin/streamlit run app.py --server.headless=true --server.address=127.0.0.1 --server.port=18537`. The local health endpoint returned HTTP 200 and ok. Stopped the server after verification.
- Executed an inline Python check using Groq against the 32-frame replay database. The live planner selected the V17 visit query and returned 2 entries and 210 observed seconds. Live summary returned 32 frames, 25 sightings, 9 events and 4 alerts with 1 open.
- Summary generation constrains Groq to ordering verified aggregate clauses. Answer wording uses deterministic read results. Freeform reasoning, persistent sessions and pagination are outside this milestone. Responses display the first 12 matching rows. Browser visual layout was not manually inspected. The live dashboard checks used replay-derived records. Full live extraction and cloud deployment remain pending.

Added severity-filtered alert evidence retrieval after the question “What are the critical signaled frames” returned insufficient evidence. The full replay returns F029; a session ending at F028 reports no matching critical alerts. Tested offline routing and a controlled Groq planning miss. Ran `.venv/bin/python -m pytest -q` with 57 passing in 2.18s.

Corrected analyst routing for observed vehicles and named loitering incidents, added deterministic minimum/maximum battery retrieval and anchored “today” to the latest processed property-local date. An extrema tie returns the earliest matching frame. Ran `.venv/bin/python -m pytest -q` (60 passed in 2.45s) and asked the three reported questions sequentially through live Groq against the full replay. Results were zero vehicle sightings on Dec 21, resolved A5 with F017–F023, and 18% at F032.

### Analyst investigation and four-turn regression

Manual results supplied by the developer showed truncated session records, entry counts without times and two irrelevant entity histories. Code review found a single read-tool planner, twelve-row display truncation, generic history formatting, UTC strings and swallowed planning exceptions. Live inference was conditional on starting a Live Groq session. Historical errors were unavailable.

Codex added session summaries, latest sightings and marked/unmarked comparisons, event-based entry timestamps, IST presentation, bounded conversation context, Groq answer synthesis and per-turn diagnostics. The dashboard shows safe exception types and local fallback status. Compound intents operate on session-scoped History methods. The observation pipeline was reused.

Ran the four questions sequentially using live Groq on a database populated by all 32 replay frames. First run retrieved the summary and entry times but missed the latest sighting and comparison due to extraneous model filters. Corrected intent argument selection. Second run retrieved all evidence but two synthesized answers failed checks and used local wording. After improving citation rendering, the final live run returned all four with live planning and synthesis, zero reported errors. Summary retrieval covered 32 frames, 25 sightings and four alerts. V17 entered at 12:00:30 PM and 12:04:00 PM IST on Dec 20 (F002, F009), was last parked at the garage at 12:05:30 PM (F012), and could not be linked to the unmarked pickup (F008 versus F002). Removed ambiguous leading yes/no wording from uncertain comparisons after this run.

The initial pytest run had 59 passes and one mismatch in the expected mode label for synthesis fallback. Updated that assertion and added a controlled four-turn test. Live verification used replay-derived observations. Identity comparison currently supports marked versus unmarked vehicles. Free-form synthesis validation checks citations and selected fields and does not verify every sentence semantically.
Final offline run: 61 passed in 2.13s using .venv/bin/python -m pytest -q.

### 2026-12-23 · Dashboard runtime and twelve-question evaluation

The developer reported 3 fully correct, 4 partial and 5 failed answers. Prior browser session state and provider traces were unavailable. A fresh Streamlit AppTest confirmed Replay and an offline analyst. The original Live Groq selector only applied when the setup form was submitted. The analyst shared the extraction client, inherited its credentials and model, and skipped Groq in Replay. This shell had a project .env but no exported GROQ_API_KEY. A key on disk alone did not initialize the previous dashboard client.

Code inspection found additional failure paths: keyword/tool disagreements raised ValueError, time ranges required offset-aware model values with no local-date resolver, alert reads did not retrieve the clearance frame or policy threshold, and the telemetry formatter omitted time. These mechanisms can produce different failures with identical input depending on the active session.

Codex implemented per-stage diagnostics, a separate QA inference selector, local credential loading, bounded multi-call plans and session-scoped retrieval for durations, incident timelines and requested metadata. The pipeline still owns identity, policy and raw frame indexing. Relative time ranges use the simulated local calendar and include both endpoints. One test parameterizes the threshold and patrol dates to check that the results come from the records.

Commands: `.venv/bin/python -m pytest -q` (75 passed in 2.50s); `.venv/bin/python -m evaluation.run_analyst` (32 replay frames, all 12 required-fact and evidence checks passed, mean 0.00225 s/turn). Both offline and live cases use representative wording based on the reported scenarios. Required-term checks accompany individual outputs for semantic review; they do not constitute a general accuracy benchmark. The offline sequence made zero provider calls.

An initial unpaced live extraction accepted 10/32 frames in 7.56 seconds. The old extractor sanitized all failure types into one message, so the 22 causes cannot be attributed retrospectively. A separate diagnostic request confirmed planner RateLimitError HTTP 429 with successful local telemetry retrieval. A subsequent provider probe identified requests per minute and a six-second Retry-After. No secrets, raw provider payloads or model reasoning were recorded.

**Paced live pass on all 12 questions (intermediate build).** Ran `.venv/bin/python -m evaluation.run_analyst --live` with actual Groq extraction, configured model, 3s pacing between frames and 4s between turns. 32/32 frames completed, with 26 objects and four alerts. The planner accepted 10/12 plans. Two planning requests returned HTTP 400. Synthesis received 8/8 responses on attempted calls; 5 passed validation and three had invalid citations. Two other turns had an empty retrieval and skipped synthesis. The 12 final answers comprised five accepted live answers, five local fallbacks (two planner failures, three validation failures), and two empty results. Average turn latency was 10.736s, median 13.364s, range 0.965–14.269s; this includes SDK retries but excludes the evaluation's between-turn pacing.

Reviewed the recorded calls, answers and required frame references against the simulation. Eight of 12 turns retrieved sufficient evidence for the requested answer; eight answered the question and eight cited the required evidence. “Matched” alone was insufficient: the marked-only attribute lookup and the restricted-storage attribute lookup both found records but missed relevant frames. Other misses were irrelevant requested metadata fields on loitering and telemetry calls. The evidence measure is per question (required supporting references present and relevant), not per-token citation precision. The 400s did not expose their provider subcode in this run.

Corrected these four plan errors with explicit operation and filter checks, preserved mixed valid operations, and added diagnostics for local adjustments to live plans. Added regression coverage based on the observed erroneous plans. A multi-call regression exposed “visitors” matching “visits”; the router now recognizes whole words. Focused tests include shifted dates, a changed threshold, a different vehicle marker, an unseen battery tie, selected anonymous individuals, timezone offsets and a simulated HTTP 429. Final expanded suite at this point: 79 passed in 2.90 seconds.

**Focused live retest after plan corrections.** Re-extracted the 13 frames needed for the four missed answers using actual Groq, then ran cases 4, 6, 7 and 9 with live planning and synthesis. All 13 extractions completed. Four of four planners and synthesis requests succeeded. Two generated texts passed validation; two failed citation validation and were replaced by retrieved evidence. All four final responses answered the question and cited the expected evidence: F008 versus F002 (identity uncertain), 180 seconds at the 180-second threshold (F017–F023), storage entry/movement/empty scene (F026–F028), and 18% at 12:05:30 AM IST (F032). Mean QA latency 14.134s. These were selected failure cases and do not establish a post-fix 12/12 live score. One model presented the identity answer with an ambiguous leading “No,” followed by the correct uncertainty statement. After the retest, primary intent selection was corrected for plans that put an auxiliary read first, applying the existing comparison validation/wording consistently. Final offline suite: 79 passed in 3.36s. The final primary-intent selection change was verified offline only.

Artifacts: evaluation/analyst_cases.json, offline_results.json, live_results.json and live_retest.json. The live run records the intermediate build at execution time. The later retest is stored separately. The live and offline extraction models yielded 26 versus 25 object sightings respectively. Frame counts and successful validation do not measure extraction accuracy.

### Submission audit and small-session analyst

Re-read the local assignment; see docs/compliance.md for the deliverable matrix. Mandatory processing, rules and indexing were already implemented. The main demo gap was a timeline of technical database columns. Codex added readable observation logs with property-local time, activity, object, location and frame ID, and tested the real Frame Explorer controls without Groq. No pipeline or rule rewrite was needed.

For the bonus analyst, the new dashboard entry point uses the entire current session (up to 48 frames and 32,000 serialized bytes) for one Groq answer request with cited evidence. Larger sessions keep the earlier structured retrieval workflow. Local fallback supports a short list of reliable lookup questions. Earlier planner experiments, saved results and test suites remain available for comparison. The simpler path reduces round trips but a full-context call uses more input tokens. Evidence membership checks do not certify semantic accuracy.

- Ran the full replay. 32 indexed frames, 25 sightings, 9 events, 4 alerts, one open. Tested the missing-key Live session across all 32 frames: raw indexing and battery alert continued, visual extractions were marked failed. Explicit replay restored all four alerts.
- Initial submission-test run: three passed, one failed because the test inspected an alert evidence table. Scoped it to the Frame Explorer tab. Full suite: 83 passed in 2.91s. Core and submission selection: 55 passed in 1.95s.
- Live QA using the replay database: “How many times did V17 enter the property?” returned 2 with F002 and F009. The battery and driver questions encountered HTTP 429. The local battery lookup returned 18% at F032 at 00:05:30 IST on Dec 21; driver identity received the limited-lookup message. A separate live summary returned one sentence reporting 32 frames, 25 sightings, 9 events and 4 alerts (1 open).
- git check-ignore confirmed the private PDF, .env and Streamlit secrets paths were ignored. Deployment, public link checks, final submission report and narrated recording remain outstanding.

### 2026-12-23 · Time-range fallback correction

Manual testing exposed a fallback routing gap. The deterministic analyst already parsed and retrieved the requested inclusive window correctly, returning F026–F028 with descriptions when called directly. The small-session wrapper only allowed four narrow offline question patterns. After Groq returned HTTP 429, the valid time-range request was rejected and the generic limitation message was shown. Added time-range questions to the offline route and a regression test using the exact question. The test returned F026, F027 and F028 with their original descriptions during a simulated unavailable-Groq session. Full suite result after the correction: 84 passed.

### 2026-12-23 · Follow-up frame-scope correction

A manual follow-up asked whether alerts existed for previously returned pickup frames. The model answered with A7/F026, which did not intersect the prior F002/F003/F004/F005/F006/F008/F009/F010/F011/F012 set. The root cause was that conversation history was supplied as context but had no deterministic frame boundary. The complete session still contained all alerts, allowing an unrelated alert to be selected.

Added context-frame extraction from the previous answer. Follow-up questions containing references such as “those frames” now create a hard evidence scope. Alert follow-ups are resolved deterministically against the scoped alert evidence before Groq is called. Other contextual questions send the scope to the model and reject citations outside it. The user receives a clear no-alert answer when no scoped alert exists. Added regressions reproducing the exact pickup-frame question and a scoped contextual question. Full suite result: 86 passed.
