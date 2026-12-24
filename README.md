# ReconAI — Bank reconciliation & exception review

An educational accounting automation portfolio project: a Streamlit dashboard, deterministic transaction matching in Python, Excel workpaper export, and an optional read-only OpenAI tool-calling investigator. The starter implementation was developed with AI coding assistance. No real employer, bank, or customer data is included.

## Try the built-in demo

1. Select **Built-in fictional demo** and inspect the source records.
2. Click **Run reconciliation**.
3. Review exceptions, select a reference to inspect its source rows, and download the Excel report.
4. If live AI is configured, click **Investigate exceptions with AI** and inspect its tool activity.

Expected results: 10 ledger rows, 11 bank rows, 6 exact matches, 5 exception groups, bank minus ledger = **$1,075.00**. The exception groups include one amount mismatch, one date difference, one ledger-only reference, one duplicate reference and one bank-only reference. A date difference can have a $0 net discrepancy. Duplicate references are suspicious but not automatically proven duplicate payments.

## Quick deploy (no local installation)

1. Create a public GitHub repository named `reconai-bank-reconciliation`, initializing it with a README.
2. Extract the downloaded ZIP, then use Add file > Upload files in your repository. Upload `app.py`, `reconcile.py`, `agent.py`, `requirements.txt`, `test_reconcile.py`, and this `README.md` (replace the placeholder README). The optional `.streamlit/config.toml` and `.gitignore` can also be uploaded if visible. Do not upload credentials. Commit changes.
3. Sign into https://share.streamlit.io/ with GitHub, select Create app, choose your repository and `main` branch, and set the main file path to `app.py`. Deploy. Keep AI disabled initially and run the demo.
4. If offered, select Python 3.12. If the UI names change, use https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy.

## Optional local run

Install Python 3.12 from https://www.python.org/downloads/. Open a terminal in the extracted project directory and run:

Windows:
```
py -m pip install -r requirements.txt
py -m streamlit run app.py
```
macOS/Linux:
```
python3 -m pip install -r requirements.txt
python3 -m streamlit run app.py
```

## Optional live AI — enable only after the free demo works

Create a separate API project/key at https://platform.openai.com/api-keys. API use is billed separately from ChatGPT. Set a small usage budget and alerts; alerts are not necessarily hard spending caps. Disable auto-recharge if available and appropriate. Never commit the API key to GitHub or paste it into chat.

In Streamlit Community Cloud, open app settings > Secrets and add the following privately. For local use only, put the same text in `.streamlit/secrets.toml`, which must not be committed.

```toml
OPENAI_API_KEY = "YOUR_PRIVATE_API_KEY"
OPENAI_MODEL = "gpt-5.4-mini"
ENABLE_DEMO_AI = true
```

The agent is restricted to the fixed fictional sample and receives no visitor uploads. Its first tool call retrieves verified totals and exception groups; it may then select transaction evidence tools. At most four model requests are made per investigation, with a maximum output token setting per request. The server caches a successful investigation for reuse on the fixed sample. Cache loss, failed calls, concurrent first requests, or app restarts can still incur additional charges. For a strictly zero-cost public demo, leave ENABLE_DEMO_AI false; you may enable it privately for testing and record a demonstration. Do not expose an unrestricted public AI endpoint. To turn it off, change ENABLE_DEMO_AI to false or remove the key. A server-side secret is not the same as unlimited safe public access.

## Accounting methodology and limitations

Amounts are signed USD values: positive receipts, negative payments. Arithmetic is performed in integer cents. A unique reference with an identical date and amount on each side is an exact match. Repeated references are grouped rather than arbitrarily paired. Other exceptions are date differences, amount differences, bank-only and ledger-only references. All source rows contribute to the signed difference control. This is transaction-movement reconciliation; opening/closing balances and formal adjusted balance reconciliation are not provided. No fuzzy matching, many-to-one matching, authorization, journal posting, audit opinion or bank integration is provided. All suggested actions require human review.

Uploads support the first worksheet of XLSX or UTF-8 CSV with exactly four ordered headers: `reference,date,description,amount`. Use ISO dates (YYYY-MM-DD), unique references where applicable, plain signed decimal amounts and values only. Limit 2 MB and 2,000 rows per file. Only fictional or anonymized data should be uploaded; the public host processes the files.

## Source files

- `app.py` — dashboard, upload and report interactions.
- `reconcile.py` — matching rules, input validation, exact arithmetic, Excel export.
- `agent.py` — bounded read-only tool-calling investigator.
- `test_reconcile.py` — reproducible unit tests.
- `requirements.txt` — dependencies.

Run tests with `python -m unittest -v` (or `py -m unittest -v` on Windows). The starter's seven local unit tests passed; a browser deployment and live API integration still need verification with the owner's accounts. Do not present the project as production-ready or claim unmeasured savings or accuracy. Explain the matching rules and disclose AI coding assistance if asked.
