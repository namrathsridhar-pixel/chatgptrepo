# Operator guide

## Start safely

Run **python app.py** with Python 3.11–3.13 and SQLite 3.37 or newer. Use the loopback URL printed to the terminal. Scope binds to 127.0.0.1, checks the Host and origin, and requires a per-process header token for API calls. This is a single-user tool. These checks do not protect against other users or malicious software on the same workstation. Never publish this server, port-forward it, or run it on a shared host.

Before scanning, verify authority for the source, tenant, purpose and processing of evidence. Use a dedicated reader and an isolated snapshot. Limit the process to approved files and network endpoints. Install the drivers in an isolated environment, pin reviewed versions for deployment and keep SQLite and the OS patched. Use only trusted database files and policies. See [SQLite’s security guidance](https://www.sqlite.org/security.html).

## Connector matrix

| Engine | Scope and adapter | Validation in this build |
| --- | --- | --- |
| SQLite | main base tables via standard sqlite3. File URI read-only, query-only, trusted schema off. | Real file, unchanged byte digest, write refusal, late discovery, browser scan |
| DuckDB | Base tables via duckdb with read-only access, external access and automatic extension loading disabled | Real file scan and write refusal |
| PostgreSQL | Visible ordinary physical tables including leaf partitions via psycopg 3. ONLY avoids double counting inherited rows. Read-only transactions and server cursors. | Local temporary PostgreSQL, two readable tables and one denied. Remote TLS handshake untested |
| MySQL / MariaDB | Selected database via PyMySQL, streamed cursor, verified TLS and read-only transaction | Implemented, live testing outstanding |
| SQL Server | Selected database via pyodbc, Microsoft ODBC Driver 18, encrypted connection with read-only routing intent | Implemented, live testing outstanding. Enforce read access through permissions |
| Oracle | Accessible non-system tables via python-oracledb thin mode and TCPS. Use the service name. | Implemented, live testing outstanding |
| MongoDB | Selected database and direct TLS host via PyMongo. Excludes views and system collections. | Implemented, live testing outstanding. Enforce a read-only role |

SQLite and DuckDB accept a local path on the host running the scanner. For server connectors install the relevant drivers in [requirements.txt](../requirements.txt). For example, use **python -m pip install "psycopg[binary]>=3.2.10,<4"** for PostgreSQL.

### Server settings

Set these on the process host before launch. Use a secret manager or an interactive password prompt. Never enter a password into a form, a source label, a policy field or source control.

- **SCOPE_HOSTS** holds exact approved server names separated by commas. No wildcards. Use a network egress allowlist to restrict ports and destinations independently.
- **SCOPE_PASS_DB** holds a read-only password. Alternative variables must start with **SCOPE_PASS_** and use uppercase letters, digits and underscores. Enter the variable name in the connection form.
- **SCOPE_CA** optionally points to a trusted CA bundle for PostgreSQL, MySQL, MariaDB, MongoDB and Oracle. SQL Server uses the installed driver's trust store. Use a current libpq build for system trust.

A Windows PowerShell example follows. Replace the example host with the approved one. The password exists in the child process environment during the session.

~~~powershell
$env:SCOPE_HOSTS = "db.example.invalid"
$credential = Get-Credential -Message "Dedicated database reader"
$env:SCOPE_PASS_DB = $credential.GetNetworkCredential().Password
try {
  py app.py --no-demo
} finally {
  Remove-Item Env:SCOPE_PASS_DB
  Remove-Variable credential
}
~~~

Enter the same reader username in the app. Test connection checks the visible catalog. It does not prove table-level privileges or read-only grants. Use independent DBA verification. Scan one scoped database per run.

## Register contract

Start with discovery. From a finding select **Map field to policy** to record the approved metadata and rescan. The source-wide register can be exported, edited or imported as JSON. A complete example is downloadable in the app. All examples are fictional.

~~~json
{
  "source": "Orders snapshot",
  "version": "2026-Q4-approved",
  "ledger": "receipts",
  "fields": [
    {
      "table": "customers",
      "column": "email",
      "category": "Email",
      "purpose": "Account",
      "purpose_field": "purpose",
      "subject": "ref",
      "decision": "approved",
      "approval": "DEC-042",
      "reviewer": "Legal",
      "valid_until": "2027-06-30",
      "terms": "notice-v3",
      "basis": "consent",
      "collected": "created",
      "storage": "readable",
      "trigger": "created",
      "days": 730
    }
  ]
}
~~~

- Match the source label exactly. Use unique, stable labels. A label is not a cryptographic binding to a physical instance. Verify the intended target independently. Use inventory labels such as public.customers for schema-qualified tables. Unusual identifiers may be replaced with a field_ alias. Column references for row context use actual source column names.
- Each table, column and category has one decision. Duplicate scopes are rejected. Use a separate scoped snapshot for each tenant or purpose when the same field is legitimately used for several purposes. Never combine tenants with overlapping subject keys.
- The purpose must match the observed row column. A term reference must be present. Decisions can be pending, approved, denied or prohibited. Approval requires a reference, Legal or Compliance as reviewer and an inclusive UTC expiry date. Evidence references are assertions that require independent verification.
- The ground is consent or a specific clause from 7(a) through 7(i). For section 7 provide an **authority** reference to a reviewed decision. For consent provide subject, collected and a source-wide ledger. The application does not establish the validity of the underlying decision or consent interaction.
- Storage is **mask** or **readable**. Readable permits a masked representation as well. An opaque token or digest is insufficient evidence. Set a positive internal policy duration in days and its trigger column. Optional **hold** maps a hold indicator. An asserted hold needs review and never grants permission to reuse data. Optional **dob** maps a date of birth.
- Register keys and categories are case-sensitive. Only non-personal policy IDs and metadata belong here. Version the register in the authoritative approval system. The SHA-256 fingerprint supports comparison but is not an approval signature.

## Receipt ledger

Provide a base table or collection in the scanned source. Prepare a trusted, consistent snapshot from the consent system if it lives elsewhere. A separate authoritative ledger may be necessary. Do not put actual subject identifiers in JSON. Use the following exact lowercase column names.

| Column | Meaning |
| --- | --- |
| subject | Stable opaque identifier in the same namespace as the mapped subject field |
| purpose, category | Exact approved purpose and category label, for example Account and Email |
| event_at | ISO 8601 effective event time, preferably with a UTC offset |
| status | granted, withdrawn, denied or expired |
| notice | Applicable terms or notice version for a grant |
| receipt | Nonempty text evidence reference for a grant |
| expires_at | Optional ISO expiry. A missing expiry is treated as open-ended |

The latest effective event as of scan start wins. Future events do not apply. Conflicting states at the same time and invalid event dates are review cases. New grants after collection need historical authority review. UTC is assumed for naive timestamps. Blank keys, unsupported values, absent ledger tables and oversized ledgers cannot improve the result. The in-memory ledger limit is 250,000 events. Receipt references are not fetched or authenticated.

## Data boundaries and limitations

- Full reads all rows returned from visible supported base tables, in batches of 128. Quick examines up to 250 rows per table using the database's natural order. The extra probe row detects truncation. Quick is biased and does not prove absence. The ledger has a separate pass, excluded from displayed discovery row totals.
- Binary values and streaming LOBs are skipped. Text is inspected up to 65,536 characters per cell. Truncation or a read failure marks coverage partial. Nested documents are inspected as text at the parent field, without path-level policy matching. Field hints can miss multilingual names, addresses and contextual identifiers or misclassify non-personal values. A checksum does not authenticate identity.
- Views, inaccessible catalogs, caches, backups, row-level filters, hidden columns, encrypted blobs and downstream copies are outside or may be invisible to this scan. Different tables can be read at different instants. Use a consistent replica. No general statement about the whole organisation follows from a green result.
- Cancellation is cooperative between batches. Blocking database calls may take until a driver timeout. Full scans can impose high I/O. Check capacity with the DBA first. No credentials, source path or cell values are deliberately written into scan reports. Source labels, identifiers, metadata and counts may disclose sensitive context. Protect exports, logs, crash dumps, swap and host memory accordingly.
- JSON includes scope, results, checks, policy metadata and assignment history. CSV is a flat summary. The comparison requires the same connection settings, full coverage and policy fingerprint. It compares field, category and primary reason. A change in row count alone is not a new issue. Verify any apparent closure manually.
- Capture official assignments, approvals and closure evidence in a controlled case system. The in-memory assignment log is for triage only. Stop the app to release the session.

## Test commands

Run **python -m unittest discover -v** for the core suite. Install duckdb to include its integration case. Run **python -m tests.browser_flow** after installing Playwright and Chromium. Set SCOPE_CHROMIUM to an existing Chromium executable if needed. The test covers five widths, exports, filtering, assignment, a file scan, policy updates and rescan.

The optional **python -m tests.postgres_flow** requires pgserver and psycopg on a supported non-root host with loopback port 51369 available. It starts a disposable PostgreSQL cluster and stops it afterward. This is a reader-permission and query test. The production connector separately requires certificate verification.

