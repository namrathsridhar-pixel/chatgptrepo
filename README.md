# Scope | Database privacy scanner for India

A local, single-operator DPDP readiness workbench. Discover personal data, reconcile it with approved processing and consent evidence, and see which fields need action. **Pilot software. No legal certification.** The sample uses fictional records only.

## Run in one command

Download this repository as a ZIP, extract it and open a terminal in the extracted folder. With Python 3.11–3.13 and a modern SQLite build, run:

```sh
python app.py
```

On Windows, `py app.py` also works. Open **http://127.0.0.1:8765** if the browser does not launch. No package installation is required for the sample or SQLite. Stop with Ctrl+C. Use `--no-demo` for an empty workspace, `--no-browser` to skip auto-open and `--port 8877` for a different local port.

1. The initial scan builds a synthetic commerce database and reads 12,528 rows across nine tables. Open **marketing.email** to inspect 42 matching withdrawals.
2. Click **New scan**. Choose SQLite and enter the path to an authorised, consistent local snapshot. Supply a non-personal source label. Test the connection, then start a Full scan.
3. Without a register, detected candidates go to Review. Download the example JSON, map the reviewed register for your exact source label and use **Policy register → Edit & rescan**. No raw subject values belong in that file.
4. Review **Data inventory** for incomplete coverage. Assign findings, rescan and export JSON or CSV before exiting. Only the last 20 reports are kept in process memory.

## What the results mean

- **To fix** indicates a conflict with a configured control, including prohibited storage, a missing required mask or a negative consent event. Verify applicable law, holds and context before action.
- **Review** covers missing proof, undeclared fields, ambiguous data and coverage gaps.
- **Passed** means the observed rows matched the configured checks for that field and category in a full scan. Masking, internal authorisation and processing grounds are evaluated independently.

Full scans read returned rows in batches. Quick checks at most 250 rows per table for discovery. A linked receipt ledger is indexed separately in either mode. Sampled and incomplete reports withhold passes. Views and data hidden by privileges or row filters can be invisible. Readable results cannot establish encryption at rest.

## Additional connectors

Use a clean virtual environment and install only the required adapters from [requirements.txt](requirements.txt) or run `python -m pip install -r requirements.txt`. Remote connections require an explicitly allowed host, a reader account and trusted TLS. SQL Server also requires Microsoft ODBC Driver 18. Use trusted local files only. Never put credentials or real data in this repository.

**Security boundary** — Keep the application on a trusted single-user machine. Do not expose it through a network proxy. Scope performs no source remediation. Database roles and OS permissions must enforce read-only access. Source metadata and reports can still be sensitive.

India only. Review the [Act](https://www.indiacode.nic.in/bitstream/123456789/22037/1/a2023-22.pdf), [final Rules](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf) and [phased commencement](https://egazette.gov.in/WriteReadData/2025/267647.pdf) with counsel. As of 21 December 2026 the core duties mapped in this pilot are scheduled for May 2027. Internal policy controls may already apply.

## Review and verification

- [Connector setup, policy fields, receipt ledger and limitations](docs/operations.md)
- [Compliance review, product comparison and pilot acceptance criteria](docs/research.md)
- [Automated checks](tests/test_scope.py) and [browser workflow](tests/browser_flow.py)

You can map one field from its finding using **Map field to policy**. Record a decision already made by the responsible reviewer, then apply and rescan. This action changes the session register only. It does not alter the source or approve processing.

Run `python -m unittest discover -v` for the automated suite. Local SQLite and DuckDB were scanned directly. A temporary PostgreSQL database verified the query layer and denied-table handling. Remote TLS, MySQL, MariaDB, SQL Server, Oracle and MongoDB require environment-specific validation before use.
