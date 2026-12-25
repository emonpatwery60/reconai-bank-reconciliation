# ReconAI 4.0 | Financial reconciliation workspace

Independent educational accounting portfolio by Emon Patwery, created with AI-assisted coding. Fictional records only. No bank connection, payment execution, ledger write access, or audit opinion.

**Live demo:** https://reconai-emon.streamlit.app/  
**Source:** https://github.com/emonpatwery60/reconai-bank-reconciliation

## Upgrade your existing website

1. Extract `ReconAI_V4.zip` and open the extracted folder. In the existing GitHub repository on branch `main`, choose **Add file > Upload files**. Upload all regular root-level files together in one commit. In particular, `app.py`, `report_v4.py`, `challenge.py`, `requirements.txt` must be siblings. Do not upload the ZIP itself or wrap the files in a new folder. Keep your existing `.streamlit/config.toml`; the included copy is only for a fresh deployment. Do not upload `.streamlit/secrets.toml`.
2. Wait for Streamlit to pick up the commit and install the new `xlsxwriter` package. Existing app URL and secrets stay unchanged. If needed, use Manage app > Reboot. The new header should say Portfolio Edition 4.0.
3. For the safest public portfolio demo, open Streamlit Settings > Secrets and set `ENABLE_DEMO_AI = false`. Keep your existing API key, model and owner password private. All public features work with live AI disabled.
4. For an owner-only live test, use a private app with `ENABLE_DEMO_AI = true`, enter the existing access code (16+ characters) in AI investigator, and ask a question on the built-in case. Return to false before public sharing. This is optional and may consume credits.

## 60-second recruiter walkthrough

- Overview: $1,120 ledger movement, $2,195 bank movement, $1,075 difference, five exceptions, six exact matches out of 11 groups. The bridge is arithmetic, not evidence of resolution. Gross absolute differences are $1,125.
- Transactions: filter by classification or search by reference.
- Review workpaper: choose R008 and inspect the two $650 bank receipts against one book receipt. Save a fictional review note. Reviews are session-local, not a permanent audit log or authorization.
- Closing balances: under explicitly fictional confirmations and $50,000 common opening balance, both adjusted balances are $51,095. Proposed debit and credit totals are $25 each. No entries are posted.
- AI investigator: guided public questions use deterministic responses; the recorded prior AI example is an excerpt of the December 23 live tool-call demo, not a new language-model response. Live AI is owner-only and read-only, and uses the built-in case only.
- Benchmark: run 100, 500 and 1,000 group tests plus five hand-authored accounting edge cases. Expected classifications are set before running the engine. Download measured results.
- Reports: download a formula-driven Excel workbook. About: architecture, creator and limitations.

## Formula-driven Excel report

Eight worksheets for the small demo; six for other cases. Summary, Reconciliation, Ledger evidence, Bank evidence, Review tracking, Session activity, Closing balance scenario, Proposed journal entries.

Calculated teal cells contain real Excel formulas and cached initial values. Exact-reference matching formulas use `SUMPRODUCT` with `EXACT` to preserve literal text, including leading zeros and wildcard characters. Source dates are genuine Excel dates; currency differences are rounded to cents. The Summary sheet checks the movement bridge and coverage of source rows. The closing-balance case links to summary balances and assumed adjustment cells; journal entries link to the assumed book-side changes, with debit/credit and cash-change checks.

This is a fixed-range workpaper, not a live Excel agent. Formulas recalculate existing references, dates and amounts when Excel recalculates. The set of reference groups is a snapshot; re-export after adding or removing rows or changing reference identifiers. Guidance, review notes and source row numbers are snapshots. Do not edit illustrative assumptions or journal classifications without reviewing the supporting evidence. User-provided strings are written as text, not formulas or hyperlinks. Initial cached values have been checked against the Python engine; independent recalculation in Microsoft Excel has not been tested in the development environment.

## Benchmarking and tests

Install packages and run locally:

```bash
python -m pip install -r requirements.txt
python -m unittest discover -v
python -m py_compile *.py
python -m streamlit run app.py
```

26 automated tests passed in the development environment (including mock AI requests, formula/cached-value inspection, text safety and a 1,000-group workbook). Streamlit browser rendering and fresh paid AI requests were not tested locally. The previous Version 3 site and earlier owner-only AI had been deployed by the owner.

- `benchmark_results.csv`: one measured run, seed 42, 100/500/1,000 reference groups; 5% injected exceptions. All 80 injected exceptions across the three independent fixtures detected, no false positives. Timings are median of five engine-only runs after warm-up; exclude input parsing, Excel export, AI, UI and network.
- `challenge_results.csv`: five hand-authored edge cases (21 groups, 12 exceptions): repeated amounts and mismatched IDs; split receipts and reference reuse; offsetting errors with zero net difference; duplicate priority and literal wildcard IDs; cutoff and one-cent mismatches. All 21 expected classifications matched. These validate the conservative reference-based policy, not fuzzy matching or automatic split reconciliation.
- Accuracy compares exact expected labels. Precision and recall concern exception detection. Neither measures live AI accuracy, fraud detection, production performance or manual time savings. Synthetic datasets are not representative of all real-world records.

## Live AI and safety

OpenAI Responses API read-only tools retrieve evidence and a summary. Four model requests max per job; 1,200 output-token setting per request; at most 12 tool calls per response. Owner access code of 16+ characters, process-local allowance of 12 jobs and 10-second cooldown. Restarts reset limits; multiple processes can have separate gates. This is not a hard billing cap or enterprise authentication. Disable live AI before public sharing for zero visitor API charges. Uploaded data never goes to the AI. Do not use real customer, bank or employer records or enter secrets in a question.

## Deployment acceptance checklist

- [ ] Incognito: public app opens and header says 4.0; no login for public demo.
- [ ] Small demo: six matches, five exceptions, positive $1,075 difference, $1,125 gross differences.
- [ ] Transactions filter and reference search work; R008 evidence shows two bank rows.
- [ ] Save a fictional review note; verify session activity.
- [ ] Closing balance case: both adjusted sides $51,095, journal totals $25 each.
- [ ] Benchmark: 1,000 groups, 50 exceptions; edge cases: 21/21 classifications, 12 exceptions. Check downloaded CSVs.
- [ ] Reports: open Excel; click Summary B4 to inspect its formula. Verify cached values and use Excel Calculate Now; confirm formulas recalculate. For an optional edit test, change the R005 bank amount by $1 in a disposable copy and check Summary B4 changes by $1. Do not treat revised illustrative closing assumptions as approved.
- [ ] AI investigator: public guided answers and recorded demonstration open without password; live AI disabled publicly. Optional private owner test with correct and incorrect codes.
- [ ] About page and GitHub link work; review name and description before publishing.

## Main files

- `app.py`: Streamlit interface and owner gating
- `reconcile.py`: input validation and integer-cent matching
- `workpaper.py`: closing scenario and previous export compatibility
- `report_v4.py`: new formula-based Excel report
- `benchmark.py`, `challenge.py`: synthetic and hand-authored validation
- `assistant.py`, `agent.py`: guided public answers and bounded live owner AI
- `test_reconcile.py`, `test_workpaper.py`, `test_v3.py`, `test_v4.py`: regression and new tests
- `requirements.txt`: dependencies, including XlsxWriter for formula exports
- `.streamlit/config.toml`: existing professional theme

Known limitations: no real bank connection, general-ledger write, fuzzy or split matching, multi-currency, production authorization, permanent audit log, or formal audit opinion. This is a portfolio prototype. The live AI has not been retested in Version 4; public functionality is independent of paid AI.
