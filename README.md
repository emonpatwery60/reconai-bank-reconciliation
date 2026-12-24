# ReconAI — Financial Reconciliation Workspace (v2)

Educational accounting automation portfolio. All examples are fictional. No bank connection, payment authority or ledger write access.

## Upgrade an existing Streamlit deployment
1. Keep the existing GitHub repository and Streamlit app. Extract this ZIP and upload the files `app.py`, `workpaper.py`, `test_workpaper.py`, and `README.md` to the root of the existing repository, replacing existing files with matching names. Other files are unchanged from v1.
2. Commit changes to `main`. Streamlit normally redeploys automatically; use the app management menu to reboot if needed.
3. Open the site and select **Run reconciliation**. Try each of the six workspace sections. No API credentials are required for the public demonstration.
4. If you want to test live AI, keep the app private during setup. Existing secrets are retained. Add a strong random owner code (16 characters minimum) in Streamlit **Settings → Secrets**. Do not upload secrets to GitHub.

```toml
OPENAI_API_KEY = "your existing private key"
OPENAI_MODEL = "gpt-5.4-mini"
ENABLE_DEMO_AI = true
OWNER_AI_CODE = "replace-with-a-long-random-private-password"
```

Use your own actual private code; do not use the example. Enter it only in the owner access field in the app. Set `ENABLE_DEMO_AI = false` to disable all live calls before sharing publicly. Public visitors can still use all accounting tools and the recorded excerpt of the prior live agent test. The owner code is not enterprise authentication or a hard spending cap. Disable automatic API recharge if desired and monitor usage separately.

## Accounting controls
- Integer cents for transaction calculations; conservative unique reference/date/amount matching.
- All differences accounted for in the movement bridge; unresolved items are not automatically cleared.
- Separate fictional closing-balance case: common opening balance $50,000; bank closing $52,195; book closing $51,120. Assumed confirmations result in adjusted bank and book balances of $51,095. The confirmations are not inferred from the raw data.
- Illustrative journal entries: debit vendor expense $10 and bank fees expense $15; credit cash for each. No entry is posted. Outstanding check and bank duplicate are bank-side adjustments in this scenario.
- Review tracking and activity are browser-session-only. Not a permanent or tamper-evident audit log; export before leaving.
- Uploaded fictional CSV/XLSX files never go to the AI. Public visitors can inspect deterministic guidance and a labeled replay of selected findings from the December 23, 2026 owner test.

## Local setup
Python 3.11 or 3.12 recommended. `pip install -r requirements.txt`, then `streamlit run app.py`. Run `python -m unittest -v` for the accounting, export and tool tests. No API usage is needed for those tests. The v2 app has not been exercised in a live browser in the development environment.

## Files
- `app.py`: Streamlit interface and access control
- `reconcile.py`: deterministic reconciliation, input validation, original workbook export
- `agent.py`: bounded OpenAI tool-calling agent for the fictional dataset
- `workpaper.py`: closing balance scenario, review events and expanded export
- `test_reconcile.py`, `test_workpaper.py`: automated tests
- `requirements.txt`: Python dependencies
