# ReconAI 3.0 | Financial reconciliation workspace

Independent educational accounting portfolio project. Created with AI-assisted coding and intended for fictional records only. No bank connection, payment execution, ledger write access, or audit opinion.

## Upgrade an existing Version 2 deployment

1. Extract the ZIP. In the existing GitHub repository, upload **all root-level files** from the extracted folder in one commit (not the ZIP and not the containing folder). Existing names are replaced. Keep the file paths at the repository root; app.py, benchmark.py, assistant.py, agent.py, reconcile.py and workpaper.py must be siblings. Do not delete working repository files before committing. Streamlit should redeploy automatically.
2. Optional but recommended: install the included `.streamlit/config.toml` to set a professional light theme and 2 MB upload limit. If GitHub web upload does not show the hidden folder, select Add file > Create new file and type `.streamlit/config.toml` as the name; paste the file contents. If the file already exists, edit it instead. Do not upload `.streamlit/secrets.toml`.
3. In Streamlit Settings > Secrets, leave existing OPENAI_API_KEY, OPENAI_MODEL and OWNER_AI_CODE private. Set `ENABLE_DEMO_AI = false` during public testing. The public guided assistant, reconciliation, benchmark, recorded AI example and report still work. Reboot if needed.
4. When privately testing the live AI, set `ENABLE_DEMO_AI = true`, ensure the existing owner access code is at least 16 characters, and open the built-in fictional demo > AI investigator. Enter the private code, ask a question, and inspect Question tool activity. Wait at least ten seconds between requests. Return `ENABLE_DEMO_AI` to false before public sharing for zero visitor API charges.

## Recruiter-facing features

- Built-in training case with 11 reference groups and five exceptions. Ledger movement $1,120; bank movement $2,195; difference $1,075.
- Synthetic benchmark fixtures of 100, 500 and 1,000 reference groups; generated CSV files and an independently assigned expected-status key.
- Deterministic matching uses unique shared reference, signed amount and date. Duplicates, missing sides, amount differences and date differences are flagged. Integer cents and movement bridge control are used.
- Review notes and events last only for the current browser session. No identity verification, persistent audit log or approval authority.
- Closing balance workpaper for the small case only, using explicitly assumed supporting evidence and $50,000 common opening balance. Both adjusted balances $51,095. Proposed entries are illustrative, not posted.
- Interactive public assistant answers guided questions with computed results. It is rule-based, not a live language model. The recorded AI example is an excerpt and tool trace from the owner's earlier live test.
- Owner-only free-form live accounting questions and investigation memo use the fixed built-in fictional case. Tool calls retrieve verified summaries and evidence. Questions are independent; no conversation memory. No uploaded file content is sent to the API.
- Excel report contains source evidence, review notes, session events, and (small case only) closing workpaper and illustrative journal entries.

## Testing and benchmarking

Run `python -m unittest discover -v` (19 tests, including mocked API calls, no paid requests) and `python -m py_compile *.py`. Install dependencies first. For a local website: `python -m pip install -r requirements.txt` then `python -m streamlit run app.py`.

The Benchmark page measures a warm-up plus five timed reconciliation runs per fixture. Median times exclude generation, parsing, exports, AI, network and UI. Seed 42, 5% exception groups, split evenly among five exception classes. Classification accuracy uses exact expected and actual labels; precision and recall measure exception detection. `benchmark_results.csv` contains one local measurement. It is not a guarantee of hosting performance, production accuracy, fraud detection or manual time savings. Larger cases evaluate deterministic matching only, not AI performance. The simple reference-based engine does not handle fuzzy matching, split payments or multi-currency reconciliation.

## Live AI controls and limits

The OpenAI SDK uses the Responses API with read-only function tools. Each owner job is bounded to four model requests, a 1,200 output-token setting per request, and at most 12 tool calls in a response. Process-local gate permits at most 12 jobs per running server process and a 10-second cooldown. Process restart resets the gate; multiple instances may have separate gates. The fixed memo may be cached. These are not a hard spending limit or enterprise authentication. Keep auto-recharge disabled if appropriate and monitor actual usage. For the safest public demonstration set ENABLE_DEMO_AI=false. Never share the key or access code. Only fictional data and non-sensitive questions should be used.

## Manual release checklist (not confirmed yet)

- In an incognito window, confirm the website opens without login.
- Confirm small case numbers and large case 1,000 groups / 50 exceptions.
- Run all benchmarks and download benchmark CSV.
- Review R005, save a note, and confirm the session event.
- Open Closing balances and confirm both $51,095 under training assumptions.
- Open Reports, download workbook, verify review note and journal sheet.
- Open AI investigator, confirm public guided answers and recorded example without password. With live AI disabled no paid buttons should appear. If testing enabled, check a wrong code cannot unlock the buttons and correct code can; use a private app for this test.
- Ask the live AI a specific question, check evidence and tool activity. Disable live AI again before public sharing.

## Files

- app.py: interface, state and owner gating
- reconcile.py: input validation, matching and export
- workpaper.py: fictional closing case, review and extended Excel export
- benchmark.py: fixtures, ground truth, scoring and timing
- assistant.py: public guided responses and process-local request gate
- agent.py: bounded OpenAI tool-calling integration
- test_reconcile.py, test_workpaper.py, test_v3.py: automated tests
- benchmark_results.csv: local benchmark results
- requirements.txt: dependencies
- .streamlit/config.toml: optional theme / upload config

Version 3 automated tests passed in the development environment; Streamlit browser rendering and new live API questions have not been tested there. Verify after deployment. The earlier Version 2 live integration was demonstrated by the owner.
