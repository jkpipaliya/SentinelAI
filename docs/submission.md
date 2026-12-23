# Submission checklist

The assignment requires three public links. Record and verify them before submitting.

| Deliverable | Current state | Acceptance check |
|---|---|---|
| Streamlit app | Local application tested. GitHub remote and deployment still pending. | Open in a signed-out browser, run Full patrol in Replay, check four alerts and Frame Explorer. |
| Report | A concise draft is in report.md. Export to PDF or a shared document. | Open the shared link while signed out. |
| Video | Recording requires the candidate's own voice. | Share one 5–8 minute recording and open its link while signed out. |

Before publishing a repository, review `git status` and staged paths. The private assignment PDF, `.env`, local Streamlit secrets and databases are ignored. Set `GROQ_API_KEY` and `GROQ_MODEL` in the deployed app's Streamlit secrets. The reviewer demonstration works in Replay if Groq is rate-limited.

Deployment steps once GitHub and Streamlit account access is connected:

1. Create a GitHub repository, add it as this project's remote, and commit only the reviewed application, sample data, requirements and documentation. Check `git diff --cached --name-only` before pushing. The current branch is `main` and has no commits or remote.
2. Push `main` to that repository. In Streamlit Community Cloud choose **Create app**, select the repository and branch `main`, and set the main file path to `app.py`.
3. In the app's settings, add `GROQ_API_KEY` and `GROQ_MODEL` as secrets. Never place their values in the repository. Replay works without the key.
4. Open the deployed URL in a signed-out browser. Select Full patrol, process remaining, verify four alerts and inspect F026–F028 using Frame Explorer. Try one live question if quota permits. Record the exact URL only after this check passes.

Suggested walkthrough timing follows the brief's roughly 80% demo and 20% process guidance. Show the full patrol, timeline, four alerts and evidence, time and object filters, then the summary and one grounded follow-up. Explain the AI-assisted architecture, one experiment, and the observed Groq rate-limit behavior in your own voice.
